#!/usr/bin/env python3
"""Meta Ads GUIA — simular e aplicar alterações em uma conta explícita."""
import argparse
import json
import re
import sys

from facebook_business.adobjects.ad import Ad
from facebook_business.adobjects.adset import AdSet
from facebook_business.adobjects.campaign import Campaign
from facebook_business.adobjects.customaudience import CustomAudience

from lib import handle_fb_error, init_api, parse_json_arg, print_json, safe_delay
from lib.writes import approved, check_creative, object_id, owned, positive_amount, write_args

OBJECTS = {"campaign": Campaign, "adset": AdSet, "ad": Ad}
MONEY = {"daily_budget", "lifetime_budget", "bid_amount", "spend_cap"}


@handle_fb_error
def cmd_update(args):
    params = {key: value for key, value in vars(args).items()
              if key not in ("command", "account", "id", "aplicar") and value is not None}
    if not params:
        raise SystemExit("Informe pelo menos uma alteração.")
    for key in ("targeting", "tracking_specs", "creative"):
        if key in params:
            params[key] = parse_json_arg(params[key], "--" + key.replace("_", "-"))
            if not params[key]:
                raise SystemExit(f"Valor vazio em {key}.")
    init_api()
    fields = ["name", "status", "updated_time", *params]
    if args.command in ("campaign", "adset"):
        fields.extend(["daily_budget", "lifetime_budget"])
    before = owned(args.account, args.id, fields)
    if "creative" in params:
        check_creative(args.account, params["creative"])
    if not approved(args, "update-" + args.command, before, params):
        return
    OBJECTS[args.command](args.id).api_update(params=params)
    safe_delay(1)
    after = owned(args.account, args.id, fields)
    for key in (MONEY | {"status", "name"}).intersection(params):
        if str(after.get(key)) != str(params[key]):
            raise SystemExit(f"Não foi possível confirmar {key}. Confira a Meta antes de repetir.")
    print_json({"id": args.id, "account": args.account, "after": after})


@handle_fb_error
def cmd_audience_users(args):
    schema = [s.strip().upper() for s in args.schema.split(",")]
    allowed = {"EMAIL", "PHONE", "FN", "LN", "FI", "CT", "ST", "ZIP", "COUNTRY",
               "GEN", "DOBY", "DOBM", "DOBD"}
    if not set(schema) <= allowed or len(set(schema)) != len(schema):
        raise SystemExit("Use colunas únicas e compatíveis com a lista de clientes da Meta.")
    if sys.stdin.isatty():
        raise SystemExit("Use --stdin com a entrada redirecionada de um arquivo privado.")
    try:
        rows = json.load(sys.stdin)
    except (ValueError, OSError):
        raise SystemExit("Entrada inválida. Use uma lista JSON de linhas.") from None
    if (not isinstance(rows, list) or not 1 <= len(rows) <= 10_000
            or any(not isinstance(row, list) or len(row) != len(schema)
                   or not all(isinstance(x, str) and x.strip() for x in row) for row in rows)):
        raise SystemExit("Use de 1 a 10.000 linhas com uma string por coluna.")
    if args.pre_hashed and not all(re.fullmatch("[0-9a-f]{64}", x) for row in rows for x in row):
        raise SystemExit("Com --pre-hashed use SHA-256 em hexadecimal minúsculo.")
    init_api()
    before = owned(args.account, args.id, ["name", "time_updated"])
    change = {"schema": schema, "rows": len(rows), "pre_hashed": args.pre_hashed}
    if not approved(args, "audience-users-" + args.action, before, change, private=rows):
        return
    audience = CustomAudience(args.id)
    method = audience.add_users if args.action == "add" else audience.remove_users
    # Com schema de múltiplas colunas o SDK 27.0.2 requer is_raw=True
    # para normalizar e calcular hashes antes de transmitir os dados.
    result = method(schema=schema, users=rows, is_raw=True, pre_hashed=args.pre_hashed).json()
    print_json({"audience_id": args.id, "action": args.action,
                "num_received": result.get("num_received"), "num_invalid_entries": result.get("num_invalid_entries")})


def main():
    if any(arg == "--data" or arg.startswith("--data=") for arg in sys.argv[1:]):
        raise SystemExit("Não use --data. Redirecione o arquivo local para --stdin.")
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    for kind in (*OBJECTS, "audience-users"):
        p = sub.add_parser(kind, allow_abbrev=False)
        write_args(p)
        p.add_argument("--id", type=object_id, required=True)
        if kind == "audience-users":
            p.add_argument("--schema", required=True, help="Colunas separadas por vírgula, como EMAIL,PHONE")
            p.add_argument("--stdin", required=True, action="store_true", help="JSON pela entrada padrão")
            p.add_argument("--pre-hashed", action="store_true", help="Dados já normalizados com SHA-256")
            p.add_argument("--action", default="add", choices=["add", "remove"])
            continue
        p.add_argument("--name")
        p.add_argument("--status", choices=["ACTIVE", "PAUSED", "ARCHIVED"])
        if kind == "ad":
            p.add_argument("--creative")
            p.add_argument("--tracking-specs")
            continue
        budget = p.add_mutually_exclusive_group()
        budget.add_argument("--daily-budget", type=positive_amount)
        budget.add_argument("--lifetime-budget", type=positive_amount)
        p.add_argument("--bid-strategy")
        p.add_argument("--start-time")
        if kind == "campaign":
            p.add_argument("--spend-cap", type=positive_amount)
            p.add_argument("--stop-time")
        else:
            p.add_argument("--targeting")
            p.add_argument("--bid-amount", type=positive_amount)
            p.add_argument("--optimization-goal")
            p.add_argument("--end-time")
    args = parser.parse_args()
    if args.command == "audience-users":
        cmd_audience_users(args)
    else:
        cmd_update(args)


if __name__ == "__main__":
    main()
