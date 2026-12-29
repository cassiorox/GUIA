#!/usr/bin/env python3
"""
Meta Ads GUIA - Criar objetos (campaigns, adsets, ads, creatives, audiences)
Campanhas, conjuntos e anúncios são criados com status PAUSED.
"""
import os, sys, json, argparse
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lib import (init_api, print_json, handle_fb_error,
                 print_error, parse_json_arg, safe_delay)
from lib.writes import approved, check_creative, owned, write_args, positive_amount

from facebook_business.adobjects.adaccount import AdAccount
from facebook_business.adobjects.campaign import Campaign


def _add_budget(parser):
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--daily-budget", type=positive_amount, help="Orçamento diário (5000 = R$50)")
    group.add_argument("--lifetime-budget", type=positive_amount, help="Orçamento total (5000 = R$50)")


def _add_validation(parser):
    parser.add_argument("--validate-only", action="store_true",
                        help="Valida na API da Meta sem gravar o objeto")


def _submit(args, method, params):
    if args.validate_only:
        params["execution_options"] = ["validate_only"]
    elif not approved(args, "create-" + args.command, {}, params):
        return
    result = method(params=params)
    # O SDK lança uma exceção em caso de falha e remove a chave success no parse.
    if args.validate_only:
        if result.get("id"):
            sys.exit(f"A Meta devolveu o ID {result['id']} na validação. Confira antes de repetir.")
        print_json({"validated": True, "object": args.command})
        return
    safe_delay(1)
    print(f"{args.command} criado com ID {result['id']}", file=sys.stderr)
    print_json(result)


def _enum_list(value, enum, name):
    items = [item.strip().upper() for item in value.split(",")]
    choices = {v for k, v in vars(enum).items() if not k.startswith("_")}
    if not all(item in choices for item in items):
        sys.exit(f"Valor inválido em {name}. Consulte as opções da API v27.")
    return items


# ---------------------------------------------------------------------------
# Subcommands
# ---------------------------------------------------------------------------

@handle_fb_error
def cmd_campaign(args):
    """⚠️ WRITE — Cria campanha (status PAUSED por padrao).

    Objetivos: OUTCOME_SALES, OUTCOME_LEADS, OUTCOME_ENGAGEMENT,
    OUTCOME_AWARENESS, OUTCOME_TRAFFIC, OUTCOME_APP_PROMOTION
    Orcamento em centavos: 5000 = R$50,00
    """
    init_api()
    account_id = args.account

    categories = _enum_list(args.special_ad_categories, Campaign.SpecialAdCategories,
                            "--special-ad-categories")
    if "NONE" in categories and len(categories) > 1:
        sys.exit("NONE não pode ser combinado com categorias especiais.")
    params = {
        'name': args.name,
        'objective': args.objective,
        'status': 'PAUSED',
        'special_ad_categories': [] if categories == ['NONE'] else categories,
        'buying_type': args.buying_type or 'AUCTION',
    }
    if args.special_ad_category_country:
        if not params["special_ad_categories"]:
            sys.exit("Informe a categoria especial antes dos países.")
        params["special_ad_category_country"] = _enum_list(
            args.special_ad_category_country, Campaign.SpecialAdCategoryCountry,
            "--special-ad-category-country")
    if args.promoted_object:
        params["promoted_object"] = parse_json_arg(args.promoted_object, "--promoted-object")
    if args.daily_budget or args.lifetime_budget:
        if args.share_adset_budget:
            sys.exit("O compartilhamento entre conjuntos exige orçamento no conjunto.")
        if args.buying_type == "AUCTION" or args.bid_strategy:
            params["bid_strategy"] = args.bid_strategy or "LOWEST_COST_WITHOUT_CAP"
    else:
        if args.bid_strategy:
            sys.exit("Sem orçamento de campanha, use --bid-strategy no conjunto.")
        params["is_adset_budget_sharing_enabled"] = args.share_adset_budget
    if args.daily_budget:
        params['daily_budget'] = args.daily_budget
    if args.lifetime_budget:
        params['lifetime_budget'] = args.lifetime_budget
    if args.start_time:
        params['start_time'] = args.start_time
    if args.stop_time:
        params['stop_time'] = args.stop_time
    if args.spend_cap:
        params['spend_cap'] = args.spend_cap

    _submit(args, AdAccount(account_id).create_campaign, params)


@handle_fb_error
def cmd_adset(args):
    """⚠️ WRITE — Cria ad set (status PAUSED por padrao).

    Requer: campaign_id, optimization_goal, targeting (JSON), billing_event.
    Orcamento em centavos: daily_budget 5000 = R$50,00/dia
    """
    init_api()
    account_id = args.account

    targeting = parse_json_arg(args.targeting, '--targeting')
    if not isinstance(targeting, dict) or not targeting:
        print_error("--targeting e obrigatorio (JSON string)")
        sys.exit(1)

    params = {
        'name': args.name,
        'campaign_id': args.campaign,
        'optimization_goal': args.optimization_goal,
        'billing_event': args.billing_event or 'IMPRESSIONS',
        'targeting': targeting,
        'status': 'PAUSED',
    }
    if args.daily_budget:
        params['daily_budget'] = args.daily_budget
    if args.lifetime_budget:
        params['lifetime_budget'] = args.lifetime_budget
    if args.bid_amount:
        params['bid_amount'] = args.bid_amount
    if args.bid_strategy:
        params['bid_strategy'] = args.bid_strategy
    if args.start_time:
        params['start_time'] = args.start_time
    if args.end_time:
        params['end_time'] = args.end_time
    if args.promoted_object:
        params['promoted_object'] = parse_json_arg(args.promoted_object, '--promoted-object')
    if args.destination_type:
        params['destination_type'] = args.destination_type

    if not args.validate_only:
        owned(account_id, args.campaign)
    _submit(args, AdAccount(account_id).create_ad_set, params)


@handle_fb_error
def cmd_ad(args):
    """⚠️ WRITE — Cria ad (status PAUSED por padrao).

    Requer: adset_id, creative (JSON: {"creative_id":"123"}).
    """
    init_api()
    account_id = args.account

    creative = parse_json_arg(args.creative, '--creative')
    if not isinstance(creative, dict) or not creative:
        print_error("--creative e obrigatorio (JSON string, ex: '{\"creative_id\":\"123\"}')")
        sys.exit(1)

    params = {
        'name': args.name,
        'adset_id': args.adset,
        'creative': creative,
        'status': 'PAUSED',
    }
    if args.tracking_specs:
        params['tracking_specs'] = parse_json_arg(args.tracking_specs, '--tracking-specs')
    if args.conversion_domain:
        params['conversion_domain'] = args.conversion_domain
    if not args.validate_only:
        owned(account_id, args.adset)
        check_creative(account_id, creative)
    _submit(args, AdAccount(account_id).create_ad, params)


@handle_fb_error
def cmd_creative(args):
    """⚠️ WRITE — Cria criativo. Criativos sao IMUTAVEIS apos criacao.

    Para trocar url_tags de um criativo existente, use advanced.py swap-url-tags.
    """
    init_api()
    account_id = args.account

    params = {'name': args.name}

    if args.degrees_of_freedom_spec is not None:
        features = parse_json_arg(args.degrees_of_freedom_spec, '--degrees-of-freedom-spec')
        if not isinstance(features, dict) or not features:
            sys.exit("--degrees-of-freedom-spec exige um objeto JSON não vazio")
        params['degrees_of_freedom_spec'] = features
    if args.instagram_user_id:
        params['instagram_user_id'] = args.instagram_user_id
    if args.object_story_spec:
        params['object_story_spec'] = parse_json_arg(args.object_story_spec, '--object-story-spec')
    if args.object_story_id:
        params['object_story_id'] = args.object_story_id
    if args.asset_feed_spec:
        params['asset_feed_spec'] = parse_json_arg(args.asset_feed_spec, '--asset-feed-spec')
    if args.url_tags:
        params['url_tags'] = args.url_tags
    if args.image_hash:
        params['image_hash'] = args.image_hash
    if args.image_url:
        params['image_url'] = args.image_url
    story = params.get("object_story_spec", {})
    if not isinstance(story, dict):
        sys.exit("--object-story-spec exige um objeto JSON.")
    if args.video_id:
        if not story.get("page_id") or "link_data" in story:
            sys.exit("--video-id exige --object-story-spec com page_id e sem link_data.")
        video = story.setdefault("video_data", {})
        if video.get("video_id", args.video_id) != args.video_id:
            sys.exit("O ID do vídeo difere do especificado em video_data.")
        video["video_id"] = args.video_id
    if args.call_to_action_type:
        container = next((story[k] for k in ("link_data", "video_data") if k in story), params)
        cta = container.setdefault("call_to_action", {})
        if cta.get("type", args.call_to_action_type) != args.call_to_action_type:
            sys.exit("O CTA difere do especificado no criativo.")
        cta["type"] = args.call_to_action_type
    if args.link_url:
        params['link_url'] = args.link_url
    if args.title:
        params['title'] = args.title
    if args.body:
        params['body'] = args.body

    _submit(args, AdAccount(account_id).create_ad_creative, params)


@handle_fb_error
def cmd_image(args):
    init_api()
    import requests
    import tempfile

    account_id = args.account

    # A mídia será transferida para a Meta. Só aceitar uma origem pública
    # e nunca reutilizar a sessão de anúncios nem credenciais do .netrc.
    import ipaddress
    import socket
    from urllib.parse import urlsplit
    url = urlsplit(args.url)
    if (url.scheme != "https" or not url.hostname or url.username is not None
            or url.password is not None or url.port not in (None, 443)):
        sys.exit("Informe uma URL HTTPS pública sem credenciais.")
    if not approved(args, "upload-image", {}, {"url": args.url, "name": args.name}):
        return
    hosts = socket.getaddrinfo(url.hostname, 443, type=socket.SOCK_STREAM)
    if not hosts or any(not ipaddress.ip_address(host[4][0]).is_global for host in hosts):
        sys.exit("Endereço de imagem não público.")

    print("Baixando imagem...", file=sys.stderr)
    with requests.Session() as session:
        session.trust_env = False
        response = session.get(args.url, stream=True, timeout=30, allow_redirects=False)
        if response.status_code != 200:
            response.close()
            sys.exit("Use o endereço HTTPS direto da imagem, sem redirecionamento.")

    # Determine extension from URL or content-type
    ext = '.jpg'
    content_type = response.headers.get('content-type', '')
    if 'png' in content_type or args.url.lower().endswith('.png'):
        ext = '.png'
    elif 'webp' in content_type or args.url.lower().endswith('.webp'):
        ext = '.webp'

    with response, tempfile.TemporaryDirectory() as directory:
        filename = os.path.basename(args.name or "imagem")
        if not filename.lower().endswith(ext):
            filename += ext
        path = os.path.join(directory, filename)
        with open(path, "wb") as tmp:
            for chunk in response.iter_content(chunk_size=8192):
                tmp.write(chunk)
        request = AdAccount(account_id).create_ad_image(pending=True)
        result = request.add_file(path).execute()
        safe_delay(1)

        print(f"Imagem enviada com sucesso", file=sys.stderr)
        print_json(result)


@handle_fb_error
def cmd_video(args):
    init_api()
    account_id = args.account

    params = {'file_url': args.url}
    if args.name:
        params['name'] = args.name
    if args.title:
        params['title'] = args.title
    if args.description:
        params['description'] = args.description

    if not approved(args, "create-" + args.command, {}, params):
        return
    account = AdAccount(account_id)
    result = account.create_ad_video(params=params)
    safe_delay(1)

    print(f"Video enviado com ID: {result['id']}", file=sys.stderr)
    print_json(result)


@handle_fb_error
def cmd_custom_audience(args):
    init_api()
    account_id = args.account

    params = {
        'name': args.name,
        'subtype': args.subtype or 'CUSTOM',
    }
    if args.description:
        params['description'] = args.description
    if args.customer_file_source:
        params['customer_file_source'] = args.customer_file_source

    if not approved(args, "create-" + args.command, {}, params):
        return
    account = AdAccount(account_id)
    result = account.create_custom_audience(params=params)
    safe_delay(1)

    print(f"Criado custom audience com ID: {result['id']}", file=sys.stderr)
    print_json(result)


@handle_fb_error
def cmd_lookalike(args):
    init_api()
    account_id = args.account

    spec = parse_json_arg(args.spec, '--spec')
    if not isinstance(spec, dict) or not spec:
        print_error("--spec e obrigatorio (JSON string, ex: '{\"ratio\":0.01}')")
        sys.exit(1)

    # API v27.0+: country e location_spec nao sao mais aceitos no lookalike_spec.
    # O lookalike entrega nos locais definidos no publico do conjunto de anuncios.
    removidos = [k for k in ('country', 'location_spec') if k in spec]
    for k in removidos:
        spec.pop(k)
    if removidos:
        print(f"Aviso: {', '.join(removidos)} removido(s) do --spec. Desde a API v27.0 a Meta "
              "nao aceita local no lookalike; o pais vem do targeting do conjunto.", file=sys.stderr)

    if not spec:
        sys.exit("Informe um --spec válido após remover os campos de localização, ex. {\"ratio\":0.01}")

    params = {
        'name': args.name,
        'subtype': 'LOOKALIKE',
        'origin_audience_id': args.source,
        'lookalike_spec': json.dumps(spec),
    }

    owned(account_id, args.source)
    if not approved(args, "create-" + args.command, {}, params):
        return
    account = AdAccount(account_id)
    result = account.create_custom_audience(params=params)
    safe_delay(1)

    print(f"Criado lookalike audience com ID: {result['id']}", file=sys.stderr)
    print_json(result)


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(description="Meta Ads - Criar objetos")
    sub = parser.add_subparsers(dest="command", required=True)

    # --- campaign ---
    p = sub.add_parser("campaign", help="Criar campanha")
    write_args(p)
    p.add_argument("--name", required=True, help="Nome da campanha")
    p.add_argument("--objective", required=True, choices=[
        value for key, value in vars(Campaign.Objective).items() if key.startswith("outcome_")])
    p.add_argument("--status", default="PAUSED", choices=["PAUSED"])
    _add_validation(p)
    p.add_argument("--special-ad-categories", default="NONE",
                   help="Categorias separadas por vírgula, ex. EMPLOYMENT,HOUSING ou NONE")
    p.add_argument("--special-ad-category-country", help="Países da categoria especial, ex. BR,US")
    p.add_argument("--promoted-object", help="Objeto promovido em JSON, por exemplo para apps iOS")
    p.add_argument("--share-adset-budget", action="store_true",
                   help="Permitir a redistribuição de verba entre conjuntos elegíveis")
    _add_budget(p)
    p.add_argument("--bid-strategy",
                   help="Estrategia de lance (LOWEST_COST_WITHOUT_CAP, LOWEST_COST_WITH_BID_CAP, COST_CAP)")
    p.add_argument("--buying-type", default="AUCTION", help="Tipo de compra (default: AUCTION)")
    p.add_argument("--start-time", help="Data/hora de inicio (ISO 8601)")
    p.add_argument("--stop-time", help="Data/hora de fim (ISO 8601)")
    p.add_argument("--spend-cap", type=positive_amount, help="Limite de gasto em centavos")

    # --- adset ---
    p = sub.add_parser("adset", help="Criar ad set")
    write_args(p)
    p.add_argument("--name", required=True, help="Nome do ad set")
    p.add_argument("--campaign", required=True, help="ID da campanha")
    p.add_argument("--optimization-goal", required=True,
                   help="Goal (LINK_CLICKS, IMPRESSIONS, REACH, LEAD_GENERATION, OFFSITE_CONVERSIONS, LANDING_PAGE_VIEWS)")
    p.add_argument("--billing-event", default="IMPRESSIONS", help="Evento de cobranca (default: IMPRESSIONS)")
    p.add_argument("--targeting", required=True, help="Targeting como JSON string")
    p.add_argument("--status", default="PAUSED", choices=["PAUSED"])
    _add_validation(p)
    _add_budget(p)
    p.add_argument("--bid-amount", type=positive_amount, help="Valor do lance em centavos")
    p.add_argument("--bid-strategy", help="Estrategia de lance")
    p.add_argument("--start-time", help="Data/hora de inicio (ISO 8601)")
    p.add_argument("--end-time", help="Data/hora de fim (ISO 8601)")
    p.add_argument("--promoted-object", help="Objeto promovido como JSON string")
    p.add_argument("--destination-type", help="Tipo de destino")

    # --- ad ---
    p = sub.add_parser("ad", help="Criar anuncio")
    write_args(p)
    p.add_argument("--name", required=True, help="Nome do anuncio")
    p.add_argument("--adset", required=True, help="ID do ad set")
    p.add_argument("--creative", required=True, help='Creative como JSON (ex: \'{"creative_id":"123"}\')')
    p.add_argument("--status", default="PAUSED", choices=["PAUSED"])
    _add_validation(p)
    p.add_argument("--tracking-specs", help="Tracking specs como JSON string")
    p.add_argument("--conversion-domain", help="Dominio de conversao")

    # --- creative ---
    p = sub.add_parser("creative", help="Criar creative")
    write_args(p)
    p.add_argument("--name", required=True, help="Nome do creative")
    p.add_argument("--instagram-user-id", help="ID da conta Instagram (obrigatorio para ads no Instagram)")
    _add_validation(p)
    source = p.add_mutually_exclusive_group()
    source.add_argument("--object-story-spec", help="Object story spec como JSON string")
    source.add_argument("--object-story-id", help="Post existente no formato PAGE_ID_POST_ID")
    p.add_argument("--degrees-of-freedom-spec", help="Configuração JSON do criativo, inclusive product_extensions")
    p.add_argument("--asset-feed-spec", help="Asset feed spec como JSON string")
    p.add_argument("--url-tags", help="URL tags para tracking")
    p.add_argument("--call-to-action-type",
                   help="CTA (LEARN_MORE, SHOP_NOW, SIGN_UP, DOWNLOAD, GET_OFFER, SUBSCRIBE)")
    p.add_argument("--image-hash", help="Hash da imagem")
    p.add_argument("--image-url", help="URL da imagem")
    p.add_argument("--video-id", help="ID do video")
    p.add_argument("--link-url", help="URL do link")
    p.add_argument("--title", help="Titulo do creative")
    p.add_argument("--body", help="Texto do corpo")

    # --- image ---
    p = sub.add_parser("image", help="Upload de imagem")
    write_args(p)
    p.add_argument("--url", required=True, help="URL da imagem para upload")
    p.add_argument("--name", help="Nome da imagem")

    # --- video ---
    p = sub.add_parser("video", help="Upload de video")
    write_args(p)
    p.add_argument("--url", required=True, help="URL do video para upload")
    p.add_argument("--name", help="Nome do video")
    p.add_argument("--title", help="Titulo do video")
    p.add_argument("--description", help="Descricao do video")

    # --- custom-audience ---
    p = sub.add_parser("custom-audience", help="Criar custom audience")
    write_args(p)
    p.add_argument("--name", required=True, help="Nome da audiencia")
    p.add_argument("--subtype", default="CUSTOM", help="Subtipo (default: CUSTOM)")
    p.add_argument("--description", help="Descricao da audiencia")
    p.add_argument("--customer-file-source",
                   help="Fonte (USER_PROVIDED_ONLY, PARTNER_PROVIDED_ONLY, BOTH_USER_AND_PARTNER_PROVIDED)")

    # --- lookalike ---
    p = sub.add_parser("lookalike", help="Criar lookalike audience")
    write_args(p)
    p.add_argument("--name", required=True, help="Nome da audiencia")
    p.add_argument("--source", required=True, help="ID da audiencia de origem")
    p.add_argument("--spec", required=True, help='Spec como JSON (ex: \'{"ratio":0.01}\'). Sem country/location_spec desde a v27.0')

    args = parser.parse_args()
    if getattr(args, "validate_only", False) and args.aplicar is not None:
        parser.error("Use --validate-only separadamente de --aplicar.")

    commands = {
        'campaign': cmd_campaign,
        'adset': cmd_adset,
        'ad': cmd_ad,
        'creative': cmd_creative,
        'image': cmd_image,
        'video': cmd_video,
        'custom-audience': cmd_custom_audience,
        'lookalike': cmd_lookalike,
    }

    fn = commands.get(args.command)
    if fn:
        fn(args)
    else:
        parser.print_help()
        sys.exit(1)


if __name__ == "__main__":
    main()
