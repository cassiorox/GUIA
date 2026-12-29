#!/usr/bin/env python3
"""
Google Ads GUIA - Create operations (7 subcommands)
Subcommands: campaign, ad-group, keyword, rsa, sitelink, callout, negative

Campanhas, grupos, palavras-chave positivas e anúncios começam pausados.
"""

import argparse
from decimal import Decimal
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from lib import (
    init_client,
    positive_int,
    config,
    print_json,
    print_error,
    handle_google_error_decorator,
    safe_delay,
)
from lib.changes import add_account, cpc_micros, object_id, preview_creation


# ---------------------------------------------------------------------------
# 1. campaign
# ---------------------------------------------------------------------------

def build_campaign_request(client, customer_id, args):
    """Cria orçamento próprio e campanha no mesmo lote, sem falhas parciais."""
    service = client.get_service("GoogleAdsService")
    request = client.get_type("MutateGoogleAdsRequest")
    request.customer_id = customer_id
    request.partial_failure = False
    request.validate_only = args.validate_only

    budget_op = client.get_type("MutateOperation")
    budget = budget_op.campaign_budget_operation.create
    budget.resource_name = service.campaign_budget_path(customer_id, "-1")
    budget.amount_micros = args.budget * 10_000
    budget.explicitly_shared = False
    budget.delivery_method = client.enums.BudgetDeliveryMethodEnum.STANDARD
    request.mutate_operations.append(budget_op)

    campaign_op = client.get_type("MutateOperation")
    campaign = campaign_op.campaign_operation.create
    campaign.name = args.name
    campaign.resource_name = service.campaign_path(customer_id, "-2")
    campaign.campaign_budget = budget.resource_name
    campaign.status = client.enums.CampaignStatusEnum.PAUSED
    political = client.enums.EuPoliticalAdvertisingStatusEnum
    campaign.contains_eu_political_advertising = (
        political.CONTAINS_EU_POLITICAL_ADVERTISING if args.eu_political_ads == "yes"
        else political.DOES_NOT_CONTAIN_EU_POLITICAL_ADVERTISING
    )

    pmax = args.type in ("PMAX", "PERFORMANCE_MAX")
    channel = "PERFORMANCE_MAX" if pmax else args.type
    campaign.advertising_channel_type = client.enums.AdvertisingChannelTypeEnum[channel]
    if channel == "SEARCH":
        campaign.network_settings.target_google_search = True
        campaign.network_settings.target_search_network = True
        campaign.network_settings.target_content_network = False

    if args.target_cpa is not None:
        amount = Decimal(args.target_cpa) * 1_000_000
        if not amount.is_finite() or amount <= 0 or amount != amount.to_integral_value():
            raise ValueError("Use um CPA positivo com até seis casas decimais.")
        # O esquema de CPA padrão depende do canal, mesmo quando o rótulo na UI é igual.
        if channel == "DISPLAY":
            campaign.target_cpa.target_cpa_micros = int(amount)
        else:  # Search e Performance Max
            campaign.maximize_conversions.target_cpa_micros = int(amount)
    elif pmax or args.maximize_conversions:
        campaign.maximize_conversions = client.get_type("MaximizeConversions")
    else:
        campaign.manual_cpc = client.get_type("ManualCpc")

    assets = [("BUSINESS_NAME", args.business_name_asset_id), ("LOGO", args.logo_asset_id)]
    if pmax:
        if args.no_brand_guidelines:
            if any(asset_id for _, asset_id in assets):
                raise ValueError("Use os assets de marca ou --no-brand-guidelines, nunca ambos.")
        elif not all(asset_id for _, asset_id in assets):
            raise ValueError("PMAX exige --business-name-asset-id e --logo-asset-id "
                             "ou a opção explícita --no-brand-guidelines.")
        campaign.brand_guidelines_enabled = not args.no_brand_guidelines
    elif args.no_brand_guidelines or any(asset_id for _, asset_id in assets):
        raise ValueError("As opções de marca são exclusivas de Performance Max.")
    request.mutate_operations.append(campaign_op)

    if pmax and campaign.brand_guidelines_enabled:
        for field, asset_id in assets:
            link_op = client.get_type("MutateOperation")
            link = link_op.campaign_asset_operation.create
            link.campaign = campaign.resource_name
            link.asset = service.asset_path(customer_id, str(asset_id))
            link.field_type = client.enums.AssetFieldTypeEnum[field]
            request.mutate_operations.append(link_op)
    return request


@handle_google_error_decorator
@preview_creation
def cmd_campaign(args):
    """Valida ou cria campanha PAUSED (Search, Display ou PMax padrão)."""
    customer_id = args.customer_id
    client = init_client()
    request = build_campaign_request(client, customer_id, args)
    if not args.validate_only:
        config.require_write("google", customer_id)
    response = client.get_service("GoogleAdsService").mutate(request=request, retry=None)
    if args.validate_only:
        print_json({"status": "validated", "campaign_name": args.name})
        return
    results = response.mutate_operation_responses
    print_json({
        "status": "created",
        "resource_name": results[1].campaign_result.resource_name,
        "budget_resource": results[0].campaign_budget_result.resource_name,
        "campaign_name": args.name,
        "note": "Campanha criada com status PAUSED. Revise antes de ativar."
    })


# ---------------------------------------------------------------------------
# 2. ad-group
# ---------------------------------------------------------------------------

@handle_google_error_decorator
@preview_creation
def cmd_ad_group(args):
    """Cria ad group PAUSED."""
    client = init_client()
    customer_id = args.customer_id

    ad_group_service = client.get_service("AdGroupService")
    campaign_service = client.get_service("GoogleAdsService")

    operation = client.get_type("AdGroupOperation")
    ad_group = operation.create
    ad_group.name = args.name
    ad_group.campaign = campaign_service.campaign_path(customer_id, args.campaign_id)
    ad_group.status = client.enums.AdGroupStatusEnum.PAUSED
    ad_group.type_ = client.enums.AdGroupTypeEnum[args.type + "_STANDARD"]

    if args.cpc_bid:
        ad_group.cpc_bid_micros = args.cpc_bid

    config.require_write("google", customer_id)
    response = ad_group_service.mutate_ad_groups(
        customer_id=customer_id, operations=[operation], retry=None
    )
    result = response.results[0]
    print_json({
        "status": "created",
        "resource_name": result.resource_name,
        "ad_group_name": args.name,
        "note": "Ad group criado com status PAUSED."
    })


# ---------------------------------------------------------------------------
# 3. keyword
# ---------------------------------------------------------------------------

@handle_google_error_decorator
@preview_creation
def cmd_keyword(args):
    """Adiciona keyword a um ad group."""
    client = init_client()
    customer_id = args.customer_id

    service = client.get_service("AdGroupCriterionService")
    ga_service = client.get_service("GoogleAdsService")

    operation = client.get_type("AdGroupCriterionOperation")
    criterion = operation.create
    criterion.ad_group = ga_service.ad_group_path(customer_id, args.ad_group_id)
    criterion.status = client.enums.AdGroupCriterionStatusEnum.PAUSED
    criterion.keyword.text = args.text

    match_type = args.match_type.upper()
    if match_type == "EXACT":
        criterion.keyword.match_type = client.enums.KeywordMatchTypeEnum.EXACT
    elif match_type == "PHRASE":
        criterion.keyword.match_type = client.enums.KeywordMatchTypeEnum.PHRASE
    elif match_type == "BROAD":
        criterion.keyword.match_type = client.enums.KeywordMatchTypeEnum.BROAD
    else:
        criterion.keyword.match_type = client.enums.KeywordMatchTypeEnum.PHRASE

    if args.bid:
        criterion.cpc_bid_micros = args.bid

    config.require_write("google", customer_id)
    response = service.mutate_ad_group_criteria(
        customer_id=customer_id, operations=[operation], retry=None
    )
    result = response.results[0]
    print_json({
        "status": "created",
        "resource_name": result.resource_name,
        "keyword": args.text,
        "match_type": match_type,
    })


# ---------------------------------------------------------------------------
# 4. rsa (Responsive Search Ad)
# ---------------------------------------------------------------------------

@handle_google_error_decorator
@preview_creation
def cmd_rsa(args):
    """Cria Responsive Search Ad (ate 15 headlines + 4 descriptions)."""
    client = init_client()
    customer_id = args.customer_id

    service = client.get_service("AdGroupAdService")
    ga_service = client.get_service("GoogleAdsService")

    operation = client.get_type("AdGroupAdOperation")
    ad_group_ad = operation.create
    ad_group_ad.ad_group = ga_service.ad_group_path(customer_id, args.ad_group_id)
    ad_group_ad.status = client.enums.AdGroupAdStatusEnum.PAUSED

    ad = ad_group_ad.ad
    ad.final_urls.append(args.url)

    # Headlines (pipe-separated)
    headlines = [h.strip() for h in args.headlines.split("|") if h.strip()]
    if not 3 <= len(headlines) <= 15 or any(len(h) > 30 for h in headlines):
        raise ValueError("RSA exige de 3 a 15 títulos de até 30 caracteres.")
    for text in headlines:
        headline = client.get_type("AdTextAsset")
        headline.text = text
        ad.responsive_search_ad.headlines.append(headline)

    # Descriptions (pipe-separated)
    descriptions = [d.strip() for d in args.descriptions.split("|") if d.strip()]
    if not 2 <= len(descriptions) <= 4 or any(len(d) > 90 for d in descriptions):
        raise ValueError("RSA exige de 2 a 4 descrições de até 90 caracteres.")
    for text in descriptions:
        desc = client.get_type("AdTextAsset")
        desc.text = text
        ad.responsive_search_ad.descriptions.append(desc)

    if args.path1:
        ad.responsive_search_ad.path1 = args.path1
    if args.path2:
        ad.responsive_search_ad.path2 = args.path2

    config.require_write("google", customer_id)
    response = service.mutate_ad_group_ads(
        customer_id=customer_id, operations=[operation], retry=None
    )
    result = response.results[0]
    print_json({
        "status": "created",
        "resource_name": result.resource_name,
        "headlines_count": len(headlines),
        "descriptions_count": len(descriptions),
        "note": "RSA criado com status PAUSED. Revise antes de ativar."
    })


# ---------------------------------------------------------------------------
# 5. sitelink
# ---------------------------------------------------------------------------

@handle_google_error_decorator
@preview_creation
def cmd_sitelink(args):
    """Cria sitelink asset e vincula a campanha."""
    client = init_client()
    customer_id = args.customer_id

    asset_service = client.get_service("AssetService")
    ga_service = client.get_service("GoogleAdsService")

    # Create sitelink asset
    asset_operation = client.get_type("AssetOperation")
    asset = asset_operation.create
    asset.sitelink_asset.link_text = args.text
    asset.sitelink_asset.description1 = args.desc1 or ""
    asset.sitelink_asset.description2 = args.desc2 or ""
    asset.final_urls.append(args.url)

    config.require_write("google", customer_id)
    asset_response = asset_service.mutate_assets(
        customer_id=customer_id, operations=[asset_operation], retry=None
    )
    asset_resource = asset_response.results[0].resource_name
    safe_delay()

    # Link to campaign
    campaign_asset_service = client.get_service("CampaignAssetService")
    link_operation = client.get_type("CampaignAssetOperation")
    link = link_operation.create
    link.campaign = ga_service.campaign_path(customer_id, args.campaign_id)
    link.asset = asset_resource
    link.field_type = client.enums.AssetFieldTypeEnum.SITELINK

    config.require_write("google", customer_id)
    link_response = campaign_asset_service.mutate_campaign_assets(
        customer_id=customer_id, operations=[link_operation], retry=None
    )
    result = link_response.results[0]
    print_json({
        "status": "created",
        "asset_resource": asset_resource,
        "link_resource": result.resource_name,
        "sitelink_text": args.text,
    })


# ---------------------------------------------------------------------------
# 6. callout
# ---------------------------------------------------------------------------

@handle_google_error_decorator
@preview_creation
def cmd_callout(args):
    """Cria callout asset e vincula a campanha."""
    client = init_client()
    customer_id = args.customer_id

    asset_service = client.get_service("AssetService")
    ga_service = client.get_service("GoogleAdsService")

    # Create callout asset
    asset_operation = client.get_type("AssetOperation")
    asset = asset_operation.create
    asset.callout_asset.callout_text = args.text

    config.require_write("google", customer_id)
    asset_response = asset_service.mutate_assets(
        customer_id=customer_id, operations=[asset_operation], retry=None
    )
    asset_resource = asset_response.results[0].resource_name
    safe_delay()

    # Link to campaign
    campaign_asset_service = client.get_service("CampaignAssetService")
    link_operation = client.get_type("CampaignAssetOperation")
    link = link_operation.create
    link.campaign = ga_service.campaign_path(customer_id, args.campaign_id)
    link.asset = asset_resource
    link.field_type = client.enums.AssetFieldTypeEnum.CALLOUT

    config.require_write("google", customer_id)
    link_response = campaign_asset_service.mutate_campaign_assets(
        customer_id=customer_id, operations=[link_operation], retry=None
    )
    result = link_response.results[0]
    print_json({
        "status": "created",
        "asset_resource": asset_resource,
        "link_resource": result.resource_name,
        "callout_text": args.text,
    })


# ---------------------------------------------------------------------------
# 7. negative
# ---------------------------------------------------------------------------

@handle_google_error_decorator
@preview_creation
def cmd_negative(args):
    """Adiciona negative keyword (campaign ou ad group level)."""
    client = init_client()
    customer_id = args.customer_id
    ga_service = client.get_service("GoogleAdsService")

    match_type_str = args.match_type.upper()
    match_type_map = {
        "EXACT": client.enums.KeywordMatchTypeEnum.EXACT,
        "PHRASE": client.enums.KeywordMatchTypeEnum.PHRASE,
        "BROAD": client.enums.KeywordMatchTypeEnum.BROAD,
    }
    match_type = match_type_map.get(match_type_str, client.enums.KeywordMatchTypeEnum.PHRASE)

    if args.ad_group_id:
        # Ad group level negative
        service = client.get_service("AdGroupCriterionService")
        operation = client.get_type("AdGroupCriterionOperation")
        criterion = operation.create
        criterion.ad_group = ga_service.ad_group_path(customer_id, args.ad_group_id)
        criterion.negative = True
        criterion.keyword.text = args.text
        criterion.keyword.match_type = match_type

        config.require_write("google", customer_id)
        response = service.mutate_ad_group_criteria(
            customer_id=customer_id, operations=[operation], retry=None
        )
        level = "ad_group"
    else:
        # Campaign level negative
        service = client.get_service("CampaignCriterionService")
        operation = client.get_type("CampaignCriterionOperation")
        criterion = operation.create
        criterion.campaign = ga_service.campaign_path(customer_id, args.campaign_id)
        criterion.negative = True
        criterion.keyword.text = args.text
        criterion.keyword.match_type = match_type

        config.require_write("google", customer_id)
        response = service.mutate_campaign_criteria(
            customer_id=customer_id, operations=[operation], retry=None
        )
        level = "campaign"

    result = response.results[0]
    print_json({
        "status": "created",
        "resource_name": result.resource_name,
        "keyword": args.text,
        "match_type": match_type_str,
        "level": level,
    })


# ---------------------------------------------------------------------------
# CLI parser
# ---------------------------------------------------------------------------

def build_parser():
    parser = argparse.ArgumentParser(
        description="Prévia de criação. Para gravar, repita com --aplicar CODIGO.",
        allow_abbrev=False,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    sub = parser.add_subparsers(dest="command", required=True)

    # 1. campaign
    p = sub.add_parser("campaign", allow_abbrev=False, help="Create campaign (PAUSED)")
    add_account(p)
    p.add_argument("--name", required=True, help="Campaign name")
    p.add_argument("--type", type=str.upper, default="SEARCH",
                   choices=("SEARCH", "DISPLAY", "PMAX", "PERFORMANCE_MAX"))
    p.add_argument("--budget", type=positive_int, required=True, help="Orçamento por dia em centavos")
    p.add_argument("--eu-political-ads", required=True, choices=("yes", "no"),
                   help="Contém publicidade política da UE?")
    p.add_argument("--validate-only", action="store_true", help="Valida pela API sem criar recursos")
    p.add_argument("--business-name-asset-id", type=positive_int, help="ID do nome empresarial (PMax)")
    p.add_argument("--logo-asset-id", type=positive_int, help="ID do logotipo quadrado (PMax)")
    p.add_argument("--no-brand-guidelines", action="store_true", help="Desativa diretrizes de marca no PMax")
    bids = p.add_mutually_exclusive_group()
    bids.add_argument("--target-cpa", help="CPA na moeda da conta (ex. 25.00)")
    bids.add_argument("--maximize-conversions", action="store_true", help="Maximizar conversões")
    p.set_defaults(func=cmd_campaign)

    # 2. ad-group
    p = sub.add_parser("ad-group", allow_abbrev=False, help="Create ad group (PAUSED)")
    add_account(p)
    p.add_argument("--campaign-id", type=object_id, required=True, help="Campaign ID")
    p.add_argument("--name", required=True, help="Ad group name")
    p.add_argument("--type", type=str.upper, default="SEARCH", choices=("SEARCH", "DISPLAY"))
    p.add_argument("--cpc-bid", type=cpc_micros, help="CPC na moeda da conta (ex. 2.50)")
    p.set_defaults(func=cmd_ad_group)

    # 3. keyword
    p = sub.add_parser("keyword", allow_abbrev=False, help="Add keyword to ad group")
    add_account(p)
    p.add_argument("--ad-group-id", type=object_id, required=True, help="Ad group ID")
    p.add_argument("--text", required=True, help="Keyword text")
    p.add_argument("--match-type", type=str.upper, choices=("EXACT", "PHRASE", "BROAD"), default="PHRASE", help="EXACT, PHRASE, BROAD (default: PHRASE)")
    p.add_argument("--bid", type=cpc_micros, help="CPC na moeda da conta (ex. 1.50)")
    p.set_defaults(func=cmd_keyword)

    # 4. rsa
    p = sub.add_parser("rsa", allow_abbrev=False, help="Create Responsive Search Ad (PAUSED)")
    add_account(p)
    p.add_argument("--ad-group-id", type=object_id, required=True, help="Ad group ID")
    p.add_argument("--headlines", required=True, help="Headlines pipe-separated (max 15): 'h1|h2|h3'")
    p.add_argument("--descriptions", required=True, help="Descriptions pipe-separated (max 4): 'd1|d2'")
    p.add_argument("--url", required=True, help="Final URL")
    p.add_argument("--path1", help="Display URL path 1")
    p.add_argument("--path2", help="Display URL path 2")
    p.set_defaults(func=cmd_rsa)

    # 5. sitelink
    p = sub.add_parser("sitelink", allow_abbrev=False, help="Create sitelink extension")
    add_account(p)
    p.add_argument("--campaign-id", type=object_id, required=True, help="Campaign ID")
    p.add_argument("--text", required=True, help="Sitelink text")
    p.add_argument("--url", required=True, help="Sitelink URL")
    p.add_argument("--desc1", help="Description line 1")
    p.add_argument("--desc2", help="Description line 2")
    p.set_defaults(func=cmd_sitelink)

    # 6. callout
    p = sub.add_parser("callout", allow_abbrev=False, help="Create callout extension")
    add_account(p)
    p.add_argument("--campaign-id", type=object_id, required=True, help="Campaign ID")
    p.add_argument("--text", required=True, help="Callout text")
    p.set_defaults(func=cmd_callout)

    # 7. negative
    p = sub.add_parser("negative", allow_abbrev=False, help="Add negative keyword")
    add_account(p)
    parent = p.add_mutually_exclusive_group(required=True)
    parent.add_argument("--campaign-id", type=object_id, help="Campaign ID (for campaign-level negative)")
    parent.add_argument("--ad-group-id", type=object_id, help="Ad group ID (for ad group-level negative)")
    p.add_argument("--text", required=True, help="Negative keyword text")
    p.add_argument("--match-type", type=str.upper, choices=("EXACT", "PHRASE", "BROAD"), default="PHRASE", help="EXACT, PHRASE, BROAD (default: PHRASE)")
    p.set_defaults(func=cmd_negative)

    return parser


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    parser = build_parser()
    args = parser.parse_args()
    args.func(args)
