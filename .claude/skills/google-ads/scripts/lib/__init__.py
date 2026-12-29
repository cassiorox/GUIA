#!/usr/bin/env python3
"""
Google Ads GUIA - Biblioteca compartilhada
Auth (google-ads SDK), .env loader, GAQL runner, output helpers, error handling
"""

import json
import re
from datetime import date
from importlib import metadata
import os
import sys
import time

# ---------------------------------------------------------------------------
# Dependency check
# ---------------------------------------------------------------------------

API_VERSION = "v26"
SDK_VERSION = "35.2.0"


def ensure_sdk():
    """Confere a versão que contém os tipos da v26.3, sem usar credenciais."""
    try:
        installed = metadata.version("google-ads")
        from google.ads.googleads import v26
    except ImportError:
        installed = "ausente ou incompatível"
    if installed != SDK_VERSION:
        print(f"ERRO: google-ads {installed}. Esperado {SDK_VERSION}. "
              "Instale o requirements.txt da skill com Python 3.10 a 3.14.", file=sys.stderr)
        sys.exit(1)
    return True


# ---------------------------------------------------------------------------
# .env loader (sem depender de python-dotenv)
# ---------------------------------------------------------------------------

from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[5] / ".kit"))
import guia_config as config


def _load_env_file():
    return config.load(config.GOOGLE)


def mask_token(token):
    """Não exibe fragmentos de credenciais."""
    return "***"


# ---------------------------------------------------------------------------
# Auth & SDK init
# ---------------------------------------------------------------------------

_client = None


def init_client():
    """Inicializa o GoogleAdsClient com o .env da raiz."""
    global _client
    if _client is not None:
        return _client

    ensure_sdk()
    from google.ads.googleads.client import GoogleAdsClient

    # Tenta carregar do .env primeiro
    env_file = _load_env_file()

    dev_token = os.environ.get("GOOGLE_ADS_DEVELOPER_TOKEN")
    client_id = os.environ.get("GOOGLE_ADS_CLIENT_ID")
    client_secret = os.environ.get("GOOGLE_ADS_CLIENT_SECRET")
    refresh_token = os.environ.get("GOOGLE_ADS_REFRESH_TOKEN")
    login_customer_id = os.environ.get("GOOGLE_ADS_LOGIN_CUSTOMER_ID")

    # O developer token deixou de ser obrigatorio: o Google aposentou os tokens em 09/09/2026 e o nivel
    # de acesso passou a ser do projeto Cloud que gerou as credenciais OAuth. A lib google-ads aceita
    # chamada sem ele a partir da 32.0.0. Se o token estiver no .env ainda e enviado (aceito e ignorado).
    if client_id and client_secret and refresh_token:
        # Build from env vars
        sdk_config = {
            "client_id": client_id,
            "client_secret": client_secret,
            "refresh_token": refresh_token,
            "use_proto_plus": True,
        }
        if login_customer_id:
            sdk_config["login_customer_id"] = login_customer_id.replace("-", "")
        if dev_token:
            sdk_config["developer_token"] = dev_token

        try:
            _client = GoogleAdsClient.load_from_dict(sdk_config, version=API_VERSION)
        except Exception:
            raise SystemExit("Falha ao iniciar o Google Ads. Confira as credenciais e o acesso OAuth.") from None
        source = env_file or "env vars"
        token_info = f" (token: {mask_token(dev_token)})" if dev_token else " (sem developer token)"
        print(f"Client inicializado via {source}{token_info}", file=sys.stderr)
        return _client

    print("ERRO: Credenciais Google Ads nao encontradas.", file=sys.stderr)
    print("  Crie o arquivo .env na raiz do GUIA com:", file=sys.stderr)
    print('  GOOGLE_ADS_CLIENT_ID="seu-client-id"', file=sys.stderr)
    print('  GOOGLE_ADS_CLIENT_SECRET="seu-secret"', file=sys.stderr)
    print('  GOOGLE_ADS_REFRESH_TOKEN="seu-refresh-token"', file=sys.stderr)
    print('  GOOGLE_ADS_LOGIN_CUSTOMER_ID="1234567890"  # so se usar MCC', file=sys.stderr)
    print("", file=sys.stderr)
    print("  GOOGLE_ADS_DEVELOPER_TOKEN deixou de ser obrigatorio em 09/09/2026.", file=sys.stderr)
    print("  O nivel de acesso agora e do projeto Cloud:", file=sys.stderr)
    print("  https://console.cloud.google.com/google/ads-apis/overview", file=sys.stderr)
    print("", file=sys.stderr)
    print("  Ou rode: /google-ads setup", file=sys.stderr)
    sys.exit(1)


def get_default_customer_id():
    """Retorna o customer ID padrao da env var GOOGLE_ADS_CUSTOMER_ID."""
    _load_env_file()
    customer_id = os.environ.get("GOOGLE_ADS_CUSTOMER_ID")
    if not customer_id:
        print("ERRO: Nenhuma conta informada.", file=sys.stderr)
        print("  Use --customer-id 1234567890 ou defina GOOGLE_ADS_CUSTOMER_ID.", file=sys.stderr)
        sys.exit(1)
    return customer_id.replace("-", "")


def resolve_customer_id(args_customer_id=None):
    """Resolve customer ID: argumento CLI > env var."""
    if args_customer_id:
        return args_customer_id.replace("-", "")
    return get_default_customer_id()


# ---------------------------------------------------------------------------
# GAQL query runner
# ---------------------------------------------------------------------------

def run_query(customer_id, query):
    """Executa uma query GAQL e retorna lista de rows como dicts."""
    client = init_client()
    service = client.get_service("GoogleAdsService")

    results = []
    try:
        response = service.search(customer_id=customer_id, query=query)
        for row in response:
            results.append(_row_to_dict(row))
    except Exception as e:
        handle_google_error(e)

    return results


def _row_to_dict(row):
    """Converte uma row protobuf para dict legivel."""
    from google.protobuf.json_format import MessageToDict
    return MessageToDict(row._pb, preserving_proto_field_name=True)


# ---------------------------------------------------------------------------
# Cost conversion
# ---------------------------------------------------------------------------

def micros_to_currency(micros):
    """Converte cost_micros para valor monetario (/ 1_000_000)."""
    if micros is None:
        return 0.0
    try:
        return float(micros) / 1_000_000
    except (ValueError, TypeError):
        return 0.0


def format_cost(micros):
    """Formata cost_micros como string com 2 casas decimais."""
    return f"{micros_to_currency(micros):.2f}"


def convert_costs_in_row(row):
    """Preserva os micros originais e fornece valores na moeda da conta."""
    if not isinstance(row, dict):
        return row
    for key, value in list(row.items()):
        if isinstance(value, dict):
            convert_costs_in_row(value)
        elif key.endswith("_micros"):
            row.setdefault(key.removesuffix("_micros"), micros_to_currency(value))
        elif key in ("average_cpc", "cost_per_conversion"):
            row.setdefault(key + "_currency", micros_to_currency(value))
    return row


# ---------------------------------------------------------------------------
# Output helpers
# ---------------------------------------------------------------------------

def print_json(obj):
    """Serializa e printa qualquer objeto para stdout."""
    if isinstance(obj, list):
        obj = [convert_costs_in_row(row) for row in obj]
    elif isinstance(obj, dict):
        obj = convert_costs_in_row(obj)
    print(json.dumps(obj, indent=2, ensure_ascii=False, default=str))


def _safe_message(value):
    """Oculta credenciais conhecidas e URLs em mensagens de erro de bibliotecas."""
    from urllib.parse import quote, quote_plus
    text = str(value)
    for key in ("GOOGLE_ADS_CLIENT_ID", "GOOGLE_ADS_CLIENT_SECRET",
                "GOOGLE_ADS_REFRESH_TOKEN", "GOOGLE_ADS_DEVELOPER_TOKEN"):
        secret = os.environ.get(key)
        if secret:
            for form in (secret, quote(secret, safe=""), quote_plus(secret)):
                text = text.replace(form, "***")
    return re.sub(r"https?://[^\s]+", "[URL omitida]", text, flags=re.I)


def print_error(msg):
    """Exibe uma mensagem sem o material de autenticação do cliente."""
    print(f"ERRO: {_safe_message(msg)}", file=sys.stderr)


# ---------------------------------------------------------------------------
# Error handling
# ---------------------------------------------------------------------------

def handle_google_error(error):
    """Trata erros do Google Ads API e exibe mensagem util."""
    ensure_sdk()
    from google.ads.googleads.errors import GoogleAdsException

    if isinstance(error, GoogleAdsException):
        error_data = {
            "error": True,
            "message": "O Google Ads recusou a operação.",
            "errors": [],
        }
        for ga_error in error.failure.errors:
            err = {
                "error_code": str(ga_error.error_code),
                "message": _safe_message(ga_error.message),
            }
            if ga_error.location:
                err["field_path"] = str(ga_error.location)
            error_data["errors"].append(err)

        # Rate limiting
        if "RESOURCE_EXHAUSTED" in str(error):
            error_data["hint"] = "Limite atingido. Confira o painel antes de repetir uma alteração."

        # Auth errors
        if "AUTHENTICATION_ERROR" in str(error) or "AUTHORIZATION_ERROR" in str(error):
            error_data["hint"] = "Erro de autenticacao. Verifique as permissões do projeto Cloud e a autorização OAuth."

        # Permission
        if "PERMISSION_DENIED" in str(error):
            error_data["hint"] = "Sem permissao. Verifique se o login_customer_id (MCC) tem acesso a esta conta."

        print(json.dumps(error_data, indent=2, ensure_ascii=False, default=str))
        sys.exit(1)
    else:
        print_error(str(error))
        sys.exit(1)


def handle_google_error_decorator(func):
    """Decorator que trata erros do Google Ads API."""
    def wrapper(*args, **kwargs):
        ensure_sdk()
        from google.ads.googleads.errors import GoogleAdsException
        try:
            return func(*args, **kwargs)
        except GoogleAdsException as e:
            handle_google_error(e)
        except Exception as e:
            print_error(str(e))
            sys.exit(1)
    return wrapper


# ---------------------------------------------------------------------------
# Rate limiting helpers
# ---------------------------------------------------------------------------

def safe_delay(seconds=1):
    """Delay entre operacoes de escrita para evitar rate limiting."""
    time.sleep(seconds)


# ---------------------------------------------------------------------------
# Common argparse helpers
# ---------------------------------------------------------------------------

def add_customer_arg(parser, required=False):
    """Adiciona argumento --customer-id ao parser."""
    parser.add_argument(
        "--customer-id",
        required=required,
        help="Google Ads customer ID (sem hifens). Padrao: GOOGLE_ADS_CUSTOMER_ID"
    )


def add_date_args(parser):
    """Adiciona argumentos de data ao parser."""
    parser.add_argument(
        "--date-range",
        default="LAST_30_DAYS",
        help="Periodo: LAST_7_DAYS, LAST_14_DAYS, LAST_30_DAYS, THIS_MONTH, LAST_MONTH, etc (default: LAST_30_DAYS)"
    )
    parser.add_argument("--since", help="Data inicio (YYYY-MM-DD)")
    parser.add_argument("--until", help="Data fim (YYYY-MM-DD)")


def positive_int(value):
    if not re.fullmatch(r"[0-9]+", value) or int(value) <= 0:
        raise ValueError("Esperado inteiro positivo")
    return int(value)


def add_limit_arg(parser, default=None):
    """Adiciona argumento --limit ao parser."""
    parser.add_argument("--limit", type=positive_int, default=default, help="Limite de resultados")


def add_campaign_filter(parser):
    """Adiciona argumento --campaign-id ao parser."""
    parser.add_argument("--campaign-id", type=positive_int, help="Filtrar por campaign ID")


DATE_RANGES = {
    "TODAY", "YESTERDAY", "LAST_7_DAYS", "LAST_14_DAYS", "LAST_30_DAYS",
    "THIS_MONTH", "LAST_MONTH", "LAST_BUSINESS_WEEK", "THIS_WEEK_SUN_TODAY",
    "THIS_WEEK_MON_TODAY", "LAST_WEEK_SUN_SAT", "LAST_WEEK_MON_SUN",
}


def campaign_clause(args):
    """Filtro opcional aplicado antes de ORDER BY e LIMIT."""
    return f"AND campaign.id = {args.campaign_id}" if args.campaign_id else ""


def build_date_clause(args):
    """Evita consultar um período diferente se as datas estiverem incompletas."""
    if args.since is not None or args.until is not None:
        if not args.since or not args.until:
            raise ValueError("Informe --since e --until juntos (AAAA-MM-DD).")
        start, end = date.fromisoformat(args.since), date.fromisoformat(args.until)
        if start > end:
            raise ValueError("--since precisa ser anterior ou igual a --until.")
        return f"segments.date BETWEEN '{start}' AND '{end}'"
    period = args.date_range.upper()
    if period not in DATE_RANGES:
        raise ValueError("Período GAQL inválido. Use --since e --until para datas específicas.")
    return f"segments.date DURING {period}"


def parse_json_arg(json_str, arg_name="argumento"):
    """Faz parse de um argumento JSON string."""
    if not json_str:
        return None
    try:
        return json.loads(json_str)
    except json.JSONDecodeError as e:
        print_error(f"JSON invalido no argumento {arg_name}: {e}")
        sys.exit(1)
