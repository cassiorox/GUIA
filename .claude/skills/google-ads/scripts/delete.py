#!/usr/bin/env python3
"""Exibe a prévia de remoção. Use --apply CODIGO após a aprovação."""
import argparse

from lib.changes import add_change, object_id


def build_parser():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    sub = parser.add_subparsers(dest="command", required=True)
    for command in ("campaign", "ad-group", "keyword", "negative", "ad"):
        p = sub.add_parser(command, allow_abbrev=False)
        add_change(p, remove=True)
        if command == "campaign":
            p.add_argument("--campaign-id", required=True, type=object_id)
        elif command == "negative":
            p.add_argument("--criterion-id", required=True, type=object_id)
            p.add_argument("--level", required=True, choices=["campaign", "ad-group", "ad_group"])
            p.add_argument("--parent-id", required=True, type=object_id)
        else:
            p.add_argument("--ad-group-id", required=True, type=object_id)
            if command != "ad-group":
                p.add_argument(f"--{command}-id", required=True, type=object_id)
    return parser


if __name__ == "__main__":
    args = build_parser().parse_args()
    args.func(args)
