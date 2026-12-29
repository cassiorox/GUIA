"""Prévias e limites das operações de escrita do GUIA na Meta."""
import argparse
import hashlib
import hmac
import json
import os
import re

from facebook_business.api import FacebookAdsApi

from . import config, print_json


def object_id(value):
    if not re.fullmatch(r"[0-9]{1,24}", str(value)) or not int(value):
        raise SystemExit("Informe um ID numérico positivo.")
    return str(value)


def account_id(value):
    return "act_" + object_id(str(value).removeprefix("act_"))


def write_args(parser):
    parser.add_argument("--account", type=account_id, required=True,
                        help="Conta de anúncios explícita, por exemplo act_123")
    parser.add_argument("--aplicar", "--apply", metavar="CODIGO",
                        help="Aplicar a prévia aprovada. Sem este código, o comando apenas consulta.")


def read_node(node_id, fields):
    response = FacebookAdsApi.get_default_api().call(
        "GET", (node_id,), params={"fields": ",".join(dict.fromkeys(["id", *fields]))})
    data = response.json()
    if not isinstance(data, dict) or str(data.get("id")) != node_id:
        raise SystemExit("Não foi possível confirmar o ID retornado pela Meta.")
    return data


def check_owner(account, data):
    if str(data.get("account_id")) != account.removeprefix("act_"):
        raise SystemExit("O objeto não pertence à conta indicada ou a Meta não confirmou a conta. Operação bloqueada.")


def owned(account, node_id, fields=()):
    data = read_node(object_id(node_id), ["account_id", *fields])
    check_owner(account, data)
    return data


def check_creative(account, creative):
    if not isinstance(creative, dict) or not creative:
        raise SystemExit("Informe o criativo em JSON.")
    for key in ("creative_id", "id"):
        if key in creative:
            owned(account, creative[key])


def approved(args, action, before, change, *, private=None):
    """Somente a execução com o código do plano atual pode prosseguir."""
    account = account_id(args.account)
    details = read_node(account, ["name", "currency"])
    if not details.get("currency"):
        raise SystemExit("A Meta não confirmou a moeda da conta.")
    plan = {"account": details, "action": action, "before": before, "change": change,
            "amount_unit": "unidade mínima da moeda da conta (BRL usa centavos)"}
    # Dados de contatos participam da conferência sem entrar na saída.
    raw = json.dumps([plan, private], sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    code = hmac.new(os.environ["META_ADS_TOKEN"].encode(),
                    b"GUIA/meta/v1/" + raw.encode(), hashlib.sha256).hexdigest()[:16]
    if args.aplicar is None:
        print_json({"preview": plan, "apply": "--aplicar " + code})
        return False
    if not hmac.compare_digest(args.aplicar.encode(), code.encode()):
        raise SystemExit("O código está incorreto ou o plano mudou. Revise uma nova prévia.")
    config.require_write("meta", account)
    return True


def positive_amount(value):
    if not re.fullmatch(r"[0-9]{1,18}", value) or int(value) <= 0:
        raise argparse.ArgumentTypeError("Use um inteiro positivo na unidade mínima da moeda.")
    return int(value)
