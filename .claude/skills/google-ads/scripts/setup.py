#!/usr/bin/env python3
"""
Google Ads GUIA - Setup interativo
Verifica dependencias, gera refresh token via OAuth2 e testa a conexao.

Uso:
  python3 setup.py check      # Verifica .env e dependencias
  python3 setup.py oauth       # Gera refresh token via OAuth2
  python3 setup.py test        # Testa conexao com Google Ads API
  python3 setup.py full        # check + oauth (se necessario) + test
"""

import secrets
import os
import socket
import sys
import webbrowser
from urllib.parse import parse_qs, urlsplit

# ---------------------------------------------------------------------------
# Paths
# ---------------------------------------------------------------------------

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
SCOPE = "https://www.googleapis.com/auth/adwords"
SERVER = "127.0.0.1"

# Adiciona scripts/ ao path pra importar lib
sys.path.insert(0, SCRIPT_DIR)
from lib import _load_env_file, mask_token, config, ensure_sdk, API_VERSION, SDK_VERSION
ENV_PATH = config.ENV_PATH


# ---------------------------------------------------------------------------
# Check: dependencias e .env
# ---------------------------------------------------------------------------

def check_dependencies():
    """Verifica se os pacotes necessarios estao instalados."""
    ensure_sdk()
    try:
        import google_auth_oauthlib  # noqa: F401
    except ImportError:
        print("Instale o requirements.txt da skill para incluir google-auth-oauthlib.")
        return False
    print(f"OK: google-ads {SDK_VERSION}, API {API_VERSION} (v26.3)")
    return True


def check_env():
    """Verifica variaveis no .env e retorna dict com status."""
    values = config.values(config.GOOGLE)
    # Obrigatorias. O developer token saiu da lista em 09/09/2026 (aposentado pelo Google) e o
    # LOGIN_CUSTOMER_ID so e necessario pra quem consulta contas atraves de um MCC.
    keys = [
        "GOOGLE_ADS_CLIENT_ID",
        "GOOGLE_ADS_CLIENT_SECRET",
        "GOOGLE_ADS_REFRESH_TOKEN",
    ]
    opcionais = [
        "GOOGLE_ADS_LOGIN_CUSTOMER_ID",
        "GOOGLE_ADS_DEVELOPER_TOKEN",
    ]
    status = {}
    for key in keys:
        val = values.get(key)
        present = bool(val and val.strip())
        status[key] = present
        icon = "OK" if present else "FALTA"
        display = mask_token(val) if present and "TOKEN" in key else ("OK" if present else "")
        print(f"  {icon}: {key} {display}")
    for key in opcionais:
        val = values.get(key)
        present = bool(val and val.strip())
        display = mask_token(val) if present and "TOKEN" in key else ("OK" if present else "nao usado")
        print(f"  opcional: {key} {display}")
    return status


def cmd_check():
    """Subcomando: verifica tudo."""
    print("=== Dependencias ===")
    deps_ok = check_dependencies()
    print()
    print("=== .env ===")
    if not os.path.isfile(ENV_PATH):
        print(f"  FALTA: Arquivo .env nao encontrado em {ENV_PATH}")
        print("  Execute: python3 .kit/guia_config.py (na raiz)")
        return
    status = check_env()
    print()

    # Resumo
    missing = [k for k, v in status.items() if not v]
    if not deps_ok:
        print("PROXIMO PASSO: Instalar dependencias (ver comando acima)")
    elif missing:
        if missing == ["GOOGLE_ADS_REFRESH_TOKEN"]:
            print("PROXIMO PASSO: Rodar 'python3 setup.py oauth' pra gerar o refresh token")
        else:
            print(f"PROXIMO PASSO: Preencher no .env: {', '.join(missing)}")
    else:
        print("TUDO OK! Rode 'python3 setup.py test' pra confirmar a conexao.")
        print()
        print("Se o teste falhar com CLOUD_PROJECT_NOT_APPROVED_FOR_PRODUCTION, o projeto do")
        print("Google Cloud ainda esta em Test. Peca o nivel Explorer em:")
        print("  https://console.cloud.google.com/google/ads-apis/overview")


# ---------------------------------------------------------------------------
# OAuth: gerar refresh token
# ---------------------------------------------------------------------------

def _callback_code(line, state):
    method, path, protocol = line.decode("ascii").strip().split(" ")
    url = urlsplit(path)
    if (method != "GET" or not protocol.startswith("HTTP/") or url.scheme or url.netloc
            or url.path != "/" or url.fragment):
        raise ValueError("Callback inválido")
    params = parse_qs(url.query, keep_blank_values=True, max_num_fields=32)
    if params.get("state") != [state] or "error" in params:
        raise ValueError("Autorização inválida")
    codes = params.get("code", [])
    if len(codes) != 1 or not codes[0]:
        raise ValueError("Código ausente ou ambíguo")
    return codes[0]


def run_oauth():
    """Autorização local com PKCE, estado descartável e espera limitada."""
    from google_auth_oauthlib.flow import Flow

    values = config.values(("GOOGLE_ADS_CLIENT_ID", "GOOGLE_ADS_CLIENT_SECRET"))
    client_id = values.get("GOOGLE_ADS_CLIENT_ID", "").strip()
    secret = values.get("GOOGLE_ADS_CLIENT_SECRET", "").strip()
    if not client_id or not secret:
        sys.exit("Preencha GOOGLE_ADS_CLIENT_ID e GOOGLE_ADS_CLIENT_SECRET no editor.")
    installed = {
        "client_id": client_id, "client_secret": secret,
        "auth_uri": "https://accounts.google.com/o/oauth2/v2/auth",
        "token_uri": "https://oauth2.googleapis.com/token",
    }
    try:
        flow = Flow.from_client_config({"installed": installed}, scopes=[SCOPE],
                                       autogenerate_code_verifier=True)
        # Reserve a porta antes de abrir o navegador. Não registre URLs nem o callback.
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as listener:
            listener.bind((SERVER, 0))
            listener.settimeout(180)
            listener.listen(1)
            flow.redirect_uri = f"http://{SERVER}:{listener.getsockname()[1]}/"
            state = secrets.token_urlsafe(32)
            url, _ = flow.authorization_url(access_type="offline", state=state, prompt="consent")
            print("Confira a conta e autorize no navegador em até 3 minutos.")
            if not webbrowser.open(url):
                sys.exit("Não consegui abrir o navegador. Execute o setup em um terminal local com navegador.")
            connection, _ = listener.accept()
            with connection:
                connection.settimeout(5)
                with connection.makefile("rb") as stream:
                    line = stream.readline(8193)
                    if len(line) > 8192 or not line.endswith(b"\n"):
                        raise ValueError("Callback incompleto")
                    code = _callback_code(line, state)
                connection.sendall(
                    b"HTTP/1.1 200 OK\r\nContent-Type: text/plain; charset=utf-8\r\n"
                    b"Cache-Control: no-store\r\nConnection: close\r\n\r\n"
                    b"Resposta recebida. Confira o resultado no terminal e feche esta aba."
                )
        flow.fetch_token(code=code, timeout=30)
        token = flow.credentials.refresh_token
    except KeyboardInterrupt:
        sys.exit("Autorização cancelada.")
    except TimeoutError:
        sys.exit("Tempo de autorização esgotado. Recomece o fluxo.")
    except Exception:
        # O erro da biblioteca pode incluir a URL de retorno, código e credenciais.
        raise SystemExit("Falha na autorização. Confira o cliente OAuth e tente novamente.") from None
    if not token:
        sys.exit("O Google não retornou o refresh token. Confira as permissões da conta.")
    return token


def save_refresh_token(token):
    """Salva o refresh token no .env existente."""
    config.save_token("GOOGLE_ADS_REFRESH_TOKEN", token)
    print(f"Salvo em {ENV_PATH}")


def cmd_oauth():
    """Subcomando: gera refresh token e salva no .env."""
    token = run_oauth()
    print()
    save_refresh_token(token)
    print()
    print("Proximo passo: rode 'python3 setup.py test' pra confirmar a conexao.")


# ---------------------------------------------------------------------------
# Test: testar conexao
# ---------------------------------------------------------------------------

def cmd_test():
    """Subcomando: testa conexao listando contas acessiveis."""
    from lib import init_client

    print("Testando conexao...")
    try:
        client = init_client()
        service = client.get_service("CustomerService")
        response = service.list_accessible_customers(timeout=30)
    except Exception:
        raise SystemExit("Falha ao consultar as contas. Confira a autorização e o acesso à API.") from None

    accounts = response.resource_names
    print(f"\nConexao OK! {len(accounts)} conta(s) acessivel(is):")
    for acc in accounts:
        # customers/1234567890 -> 123-456-7890
        cid = acc.split("/")[-1]
        formatted = f"{cid[:3]}-{cid[3:6]}-{cid[6:]}" if len(cid) == 10 else cid
        print(f"  {formatted}")


# ---------------------------------------------------------------------------
# Full: check + oauth + test
# ---------------------------------------------------------------------------

def cmd_full():
    """Subcomando: fluxo completo de setup."""
    print("=== 1/3 Verificando dependencias e .env ===\n")
    deps_ok = check_dependencies()
    if not deps_ok:
        sys.exit(1)

    if not os.path.isfile(ENV_PATH):
        print(f"\nERRO: .env nao encontrado em {ENV_PATH}")
        print("Execute: python3 .kit/guia_config.py (na raiz)")
        sys.exit(1)

    status = check_env()
    print()

    # Checa pre-requisitos do OAuth
    for key in ["GOOGLE_ADS_CLIENT_ID", "GOOGLE_ADS_CLIENT_SECRET"]:
        if not status.get(key):
            print(f"ERRO: {key} precisa estar preenchido antes de gerar o refresh token.")
            sys.exit(1)

    # Gera refresh token se necessario
    if not status.get("GOOGLE_ADS_REFRESH_TOKEN"):
        print("=== 2/3 Gerando refresh token ===\n")
        cmd_oauth()
        # Recarrega env depois de salvar
        os.environ.pop("GOOGLE_ADS_REFRESH_TOKEN", None)
        _load_env_file()
    else:
        print("=== 2/3 Refresh token ja existe, pulando OAuth ===\n")

    print("=== 3/3 Testando conexao ===\n")
    cmd_test()
    print()
    print("=" * 60)
    print("  SETUP COMPLETO!")
    print("=" * 60)


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

COMMANDS = {
    "check": cmd_check,
    "oauth": cmd_oauth,
    "test": cmd_test,
    "full": cmd_full,
}

if __name__ == "__main__":
    if sys.argv[1:] == ["--check-version"]:
        sys.exit(0 if check_dependencies() else 1)
    config.initialize()
    if len(sys.argv) < 2 or sys.argv[1] not in COMMANDS:
        print("Uso: python3 setup.py <comando>")
        print()
        print("Comandos:")
        print("  --check-version  Verifica o SDK sem acessar credenciais")
        print("  check   Verifica dependencias e .env")
        print("  oauth   Gera refresh token via OAuth2")
        print("  test    Testa conexao com Google Ads API")
        print("  full    Fluxo completo (check + oauth + test)")
        sys.exit(1)

    try:
        COMMANDS[sys.argv[1]]()
    except Exception:
        raise SystemExit("Configuração interrompida. Verifique as dependências e o arquivo local.") from None
