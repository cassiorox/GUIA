#!/usr/bin/env python3
"""Duplicações pausadas e troca de tags com prévia vinculada à conta."""
import argparse
import sys

from facebook_business.adobjects.ad import Ad
from facebook_business.adobjects.adaccount import AdAccount
from facebook_business.adobjects.adset import AdSet
from facebook_business.adobjects.campaign import Campaign

from lib import init_api, print_json, handle_fb_error, safe_delay
from lib.writes import approved, check_owner, object_id, owned, write_args

SET_FIELDS = ["optimization_goal", "billing_event", "targeting", "daily_budget", "lifetime_budget",
              "bid_amount", "bid_strategy", "promoted_object", "destination_type"]
AD_FIELDS = ["creative", "tracking_specs", "conversion_domain"]
CAMPAIGN_FIELDS = ["objective", "special_ad_categories", "special_ad_category_country",
                   "promoted_object", "daily_budget", "lifetime_budget", "bid_strategy",
                   "buying_type", "spend_cap"]
STATE = ["name", "status", "updated_time"]


def copy_fields(source, fields):
    return {key: source[key] for key in fields if source.get(key) is not None}


def creative_id(ad):
    ref = ad.get("creative") or {}
    return object_id(ref.get("id") or ref.get("creative_id"))


def creative_copy(account, source, tags):
    fields = ["name", "object_story_spec", "asset_feed_spec", "url_tags", "degrees_of_freedom_spec",
              "call_to_action", "image_hash", "image_url", "object_story_id", "instagram_user_id",
              "link_url", "title", "body"]
    data = owned(account, source, fields)
    params = copy_fields(data, fields)
    if params.get("object_story_spec"):
        params.pop("object_story_id", None)
    params.update(name=f"{data.get('name', 'creative')} [url_tags_fix]", url_tags=tags)
    return params, data.get("url_tags")


def create(method, params):
    result = method(params=params)
    new_id = object_id(result["id"])
    print(f"Criado {new_id}", file=sys.stderr, flush=True)
    safe_delay(1)
    return new_id


def copy_ad_params(data):
    return {**copy_fields(data, ["name", "tracking_specs", "conversion_domain"]),
            "status": "PAUSED", "creative": {"creative_id": creative_id(data)}}


@handle_fb_error
def cmd_ad(args):
    init_api()
    data = owned(args.account, args.id, [*STATE, *AD_FIELDS, "adset_id"])
    source = creative_id(data)
    is_swap = args.command == "swap-url-tags"
    plan = {}
    if not is_swap:
        target = object_id(args.adset or data.get("adset_id"))
        owned(args.account, target)
        plan["ad"] = {**copy_ad_params(data), "adset_id": target,
                      "name": args.name or f"{data['name']} - Copy"}
    new_creative = None
    if args.url_tags is not None:
        new_creative, data["url_tags"] = creative_copy(args.account, source, args.url_tags)
        plan["creative"] = {"source": source, "url_tags": args.url_tags}
    else:
        owned(args.account, source)
    if not approved(args, args.command, data, plan, private=new_creative):
        return
    account = AdAccount(args.account)
    if new_creative:
        source = create(account.create_ad_creative, new_creative)
    if is_swap:
        # Os dois POSTs são independentes. Se o anúncio mudou, preserve-o.
        current = owned(args.account, args.id, [*STATE, *AD_FIELDS, "adset_id"])
        if current != {k: v for k, v in data.items() if k != "url_tags"}:
            raise SystemExit(f"O anúncio mudou. Criativo {source} criado, sem troca no anúncio.")
        Ad(args.id).api_update(params={"creative": {"creative_id": source}})
        safe_delay(1)
        final = owned(args.account, args.id, ["creative", "status"])
        if creative_id(final) != source:
            raise SystemExit("Troca não confirmada. Verifique o anúncio antes de repetir.")
        print_json(final)
    else:
        params = plan["ad"]
        params["creative"]["creative_id"] = source
        print_json({"id": create(account.create_ad, params), **params})


def set_params(source):
    params = copy_fields(source, ["name", *SET_FIELDS])
    params["status"] = "PAUSED"
    for key in ("daily_budget", "lifetime_budget"):
        if params.get(key) in (0, "0"):
            params.pop(key)
    return params


@handle_fb_error
def cmd_duplicate_adset(args):
    init_api()
    data = owned(args.account, args.id, [*STATE, *SET_FIELDS, "campaign_id"])
    target = object_id(args.campaign or data.get("campaign_id"))
    owned(args.account, target)
    params = {**set_params(data), "name": args.name or f"{data['name']} - Copy", "campaign_id": target}
    if not approved(args, args.command, data, params):
        return
    print_json({"id": create(AdAccount(args.account).create_ad_set, params), **params})


def children(api_method, account, fields):
    cursor = api_method(fields=["id", "account_id", *STATE, *fields],
                        params={"effective_status": ["ACTIVE", "PAUSED"]})
    result = []
    for item in cursor:
        data = item.export_all_data()
        check_owner(account, data)
        object_id(data["id"])
        result.append(data)
    return sorted(result, key=lambda obj: obj["id"])


def deep_plan(account, campaign_id):
    plan = []
    checked = set()
    for adset in children(Campaign(campaign_id).get_ad_sets, account, SET_FIELDS):
        ads = children(AdSet(adset["id"]).get_ads, account, AD_FIELDS)
        for ad in ads:
            source = creative_id(ad)
            if source not in checked:
                owned(account, source)
                checked.add(source)
        plan.append({"adset": adset, "ads": ads})
    return plan


@handle_fb_error
def cmd_duplicate_campaign(args):
    init_api()
    source = owned(args.account, args.id, [*STATE, *CAMPAIGN_FIELDS, "is_adset_budget_sharing_enabled"])
    params = copy_fields(source, CAMPAIGN_FIELDS)
    params.update(name=args.name or f"{source.get('name', 'campaign')} - Copy", status="PAUSED")
    params.setdefault("special_ad_categories", [])
    for key in ("daily_budget", "lifetime_budget", "spend_cap"):
        if params.get(key) in (0, "0"):
            params.pop(key)
    if not (params.get("daily_budget") or params.get("lifetime_budget")):
        params["is_adset_budget_sharing_enabled"] = source.get("is_adset_budget_sharing_enabled", False)
        params.pop("bid_strategy", None)
    nested = deep_plan(args.account, args.id) if args.deep else []
    if not approved(args, args.command, source, {"campaign": params, "deep": args.deep,
                                                 "copy_paused": nested}):
        return
    account = AdAccount(args.account)
    campaign_id = create(account.create_campaign, params)
    result = {"campaign": {"id": campaign_id, "name": params["name"], "status": "PAUSED"},
              "adsets": []}
    for item in nested:
        adset = {**set_params(item["adset"]), "campaign_id": campaign_id}
        sid = create(account.create_ad_set, adset)
        entry = {"id": sid, "name": adset["name"], "ads": []}
        for ad in item["ads"]:
            copied = {**copy_ad_params(ad), "adset_id": sid}
            entry["ads"].append({"id": create(account.create_ad, copied), "name": copied["name"]})
        result["adsets"].append(entry)
    print_json(result)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    for command, func in (("swap-url-tags", cmd_ad), ("duplicate-ad", cmd_ad),
                          ("duplicate-adset", cmd_duplicate_adset),
                          ("duplicate-campaign", cmd_duplicate_campaign)):
        p = sub.add_parser(command)
        write_args(p)
        swap = command == "swap-url-tags"
        p.add_argument("--ad" if swap else "--id", dest="id", required=True, type=object_id)
        if not swap:
            p.add_argument("--name")
        if func == cmd_ad:
            p.add_argument("--url-tags", required=swap)
            if not swap:
                p.add_argument("--adset", type=object_id)
        elif command == "duplicate-adset":
            p.add_argument("--campaign", type=object_id)
        else:
            p.add_argument("--deep", action="store_true")
        p.set_defaults(func=func)
    args = parser.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
