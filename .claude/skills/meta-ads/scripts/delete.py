#!/usr/bin/env python3
"""Meta Ads GUIA — exclusão de um único objeto após conferência."""
import argparse

from facebook_business.api import FacebookAdsApi

from lib import handle_fb_error, init_api, print_json
from lib.writes import approved, object_id, owned, write_args


@handle_fb_error
def cmd_delete(args):
    init_api()
    kind = args.kind if args.command == "object" else "audience"
    # Campos específicos impedem tratar uma campanha como outro tipo de objeto.
    fields = {
        "campaign": ["status", "updated_time", "objective"],
        "adset": ["status", "updated_time", "campaign_id", "optimization_goal"],
        "ad": ["status", "updated_time", "adset_id"],
        "creative": ["status", "object_story_id"],
        "audience": ["time_updated", "subtype"],
    }
    before = owned(args.account, args.id, ["name", *fields[kind]])
    if not approved(args, "delete-" + kind, before, {"delete_id": args.id}):
        return
    # Não repetir a operação com outro método em caso de resposta incerta.
    response = FacebookAdsApi.get_default_api().call("DELETE", (args.id,)).json()
    if response is not True and not (isinstance(response, dict) and response.get("success") is True):
        raise SystemExit("Exclusão não confirmada. Confira o Gerenciador antes de repetir.")
    print_json({"deleted": True, "account": args.account, "id": args.id, "type": kind})


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    for command in ("object", "audience"):
        p = sub.add_parser(command)
        write_args(p)
        p.add_argument("--id", type=object_id, required=True)
        if command == "object":
            p.add_argument("--kind", choices=["campaign", "adset", "ad", "creative"], required=True)
    cmd_delete(parser.parse_args())


if __name__ == "__main__":
    main()
