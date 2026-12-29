#!/usr/bin/env python3
"""Consulta a conta e exibe a prévia. Use --apply CODIGO após a aprovação."""
import argparse

from lib import positive_int
from lib.changes import add_change, cpc_micros, object_id


def build_parser():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    sub = parser.add_subparsers(dest="command", required=True)
    for command in ("campaign", "ad-group", "keyword", "ad"):
        p = sub.add_parser(command, allow_abbrev=False)
        add_change(p, remove=False)
        if command == "campaign":
            p.add_argument("--campaign-id", required=True, type=object_id)
            p.add_argument("--budget", type=positive_int, help="Orçamento diário em centavos")
        else:
            p.add_argument("--ad-group-id", required=True, type=object_id)
        if command in ("campaign", "ad-group"):
            p.add_argument("--name", help="Novo nome")
        if command in ("ad-group", "keyword"):
            p.add_argument("--bid" if command == "keyword" else "--cpc-bid", type=cpc_micros,
                           dest="cpc_bid_micros", metavar="VALOR", help="CPC na moeda da conta")
        if command in ("keyword", "ad"):
            p.add_argument(f"--{command}-id", required=True, type=object_id)
    return parser


if __name__ == "__main__":
    args = build_parser().parse_args()
    args.func(args)
