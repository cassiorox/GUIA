#!/usr/bin/env python3
"""
Meta Ads GUIA - Insights & Reporting
Subcommands: account, campaign, adset, ad, async

Parametros de insights disponiveis:
  --date-preset       Periodo relativo (today, yesterday, last_7d, last_30d, etc)
  --time-range        JSON com datas: '{"since":"2026-01-01","until":"2026-01-31"}'
  --time-ranges       JSON com multiplos periodos para comparacao
  --time-increment    Granularidade: 1-90 (dias), monthly, all_days
  --breakdowns        Segmentar por: age, gender, country, region, publisher_platform,
                      platform_position, device_platform, impression_device
  --action-breakdowns Segmentar acoes: action_type, action_device, action_destination
  --action-report-time Quando acoes contam: impression, conversion, mixed
  --action-attribution-windows  Janela de atribuicao: 1d_view, 7d_click, 28d_click, dda
  --filtering         JSON de filtros: '[{"field":"spend","operator":"GREATER_THAN","value":50}]'
  --sort              Ordenar: spend_descending, impressions_ascending, etc
  --level             Nivel de agregacao: account, campaign, adset, ad
  --default-summary   Incluir linha de resumo/totais
  --locale            Idioma dos resultados: pt_BR, en_US, etc
  --since / --until   Paginacao temporal (alternativa a time-range)
  --offset            Paginacao por offset numerico
"""

import argparse
from datetime import date
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lib import (
    init_api,
    resolve_account,
    print_json,
    handle_fb_error,
    print_error,
    parse_fields,
    parse_json_arg,
    add_account_arg,
    add_fields_arg,
)

from facebook_business.adobjects.adaccount import AdAccount
from facebook_business.adobjects.campaign import Campaign
from facebook_business.adobjects.adset import AdSet
from facebook_business.adobjects.ad import Ad
from facebook_business.adobjects.adsinsights import AdsInsights

# ---------------------------------------------------------------------------
# Default fields
# ---------------------------------------------------------------------------

DEFAULT_INSIGHTS_FIELDS = [
    "impressions",
    "clicks",
    "spend",
    "cpc",
    "cpm",
    "ctr",
    "actions",
    "cost_per_action_type",
    "reach",
    "frequency",
]

DATE_PRESET_CHOICES = sorted(
    value for key, value in vars(AdsInsights.DatePreset).items() if not key.startswith("_")
)

# ---------------------------------------------------------------------------
# Shared helpers
# ---------------------------------------------------------------------------


def _add_insights_args(parser):
    """Add all common insight arguments to a subparser."""
    add_fields_arg(parser)

    # --- Time ---
    parser.add_argument(
        "--date-preset",
        default="last_30d",
        choices=DATE_PRESET_CHOICES,
        help="Date preset (default: last_30d)",
    )
    parser.add_argument(
        "--time-range",
        help='JSON: \'{"since":"2026-01-01","until":"2026-01-31"}\'',
    )
    parser.add_argument(
        "--time-ranges",
        help='JSON com multiplos periodos para comparacao: \'[{"since":"2026-01-01","until":"2026-01-31"},{"since":"2026-02-01","until":"2026-02-28"}]\'',
    )
    parser.add_argument(
        "--time-increment",
        default="all_days",
        help="Granularidade: 1-90 (dias), monthly, all_days (default: all_days)",
    )
    parser.add_argument(
        "--since",
        help="Data inicio para paginacao temporal (YYYY-MM-DD)",
    )
    parser.add_argument(
        "--until",
        help="Data fim para paginacao temporal (YYYY-MM-DD)",
    )

    # --- Segmentation ---
    parser.add_argument(
        "--breakdowns",
        help="Segmentar por: age,gender,country,region,publisher_platform,platform_position,device_platform,impression_device",
    )
    parser.add_argument(
        "--level",
        choices=["account", "campaign", "adset", "ad"],
        help="Nivel de agregacao",
    )
    parser.add_argument(
        "--action-breakdowns",
        help="Segmentar acoes: action_type,action_device,action_destination,action_conversion_device",
    )

    # --- Attribution ---
    parser.add_argument(
        "--action-report-time",
        choices=["impression", "conversion", "mixed"],
        help="Quando acoes contam: impression, conversion, mixed",
    )
    attribution = parser.add_mutually_exclusive_group()
    attribution.add_argument(
        "--action-attribution-windows",
        help="Janelas de atribuicao (CSV): 1d_view,7d_click,28d_click,dda,default",
    )
    attribution.add_argument(
        "--use-account-attribution",
        action="store_true",
        help="Usar configuracao de atribuicao da conta",
    )
    attribution.add_argument(
        "--use-unified-attribution",
        action="store_true",
        help="Usar atribuicao unificada (default: true)",
    )

    # --- Filtering & Sorting ---
    parser.add_argument(
        "--filtering",
        help='JSON: \'[{"field":"spend","operator":"GREATER_THAN","value":50}]\'',
    )
    parser.add_argument(
        "--sort",
        help="Ordenar: spend_descending, impressions_ascending, etc",
    )

    # --- Output ---
    parser.add_argument(
        "--default-summary",
        action="store_true",
        help="Incluir linha de resumo/totais nos resultados",
    )
    parser.add_argument(
        "--locale",
        help="Idioma dos resultados: pt_BR, en_US, es_ES, etc",
    )

    # --- Pagination ---
    parser.add_argument(
        "--limit",
        type=int,
        default=25,
        help="Limite de resultados por pagina (default: 25)",
    )
    parser.add_argument(
        "--offset",
        type=int,
        help="Pular N resultados (paginacao por offset)",
    )
    parser.add_argument("--after", help="Cursor de paginacao (proxima pagina)")
    parser.add_argument("--before", help="Cursor de paginacao (pagina anterior)")


def _check_range(period):
    try:
        start = date.fromisoformat(period["since"])
        end = date.fromisoformat(period["until"])
    except (KeyError, TypeError, ValueError):
        sys.exit("Informe since e until no formato YYYY-MM-DD.")
    if start > end:
        sys.exit("A data inicial precisa ser anterior ou igual à final.")
    return {"since": start.isoformat(), "until": end.isoformat()}


def _build_insights_params(args):
    """Build the params dict from parsed arguments.

    Logica de tempo:
      - time_range ou time_ranges tem prioridade sobre date_preset
      - since/until sao usados para paginacao temporal (se nao tiver time_range)
    """
    params = {}

    # --- Time ---
    time_range = getattr(args, "time_range", None)
    time_ranges = getattr(args, "time_ranges", None)
    since = getattr(args, "since", None)
    until_ = getattr(args, "until", None)

    if sum(map(bool, [time_ranges, time_range, since or until_])) > 1:
        sys.exit("Escolha somente um formato de período.")
    if time_ranges:
        ranges = parse_json_arg(time_ranges, "time-ranges")
        if not isinstance(ranges, list) or not ranges:
            sys.exit("--time-ranges exige uma lista de períodos.")
        params["time_ranges"] = [_check_range(item) for item in ranges]
    elif time_range:
        params["time_range"] = _check_range(parse_json_arg(time_range, "time-range"))
    elif since or until_:
        params["time_range"] = _check_range({"since": since, "until": until_})
    elif args.date_preset:
        params["date_preset"] = args.date_preset

    if args.time_increment and not time_ranges:
        params["time_increment"] = args.time_increment

    # --- Segmentation ---
    if args.breakdowns:
        params["breakdowns"] = args.breakdowns.split(",")
    params["level"] = args.level or ("account" if args.command == "async" else args.command)
    if args.action_breakdowns:
        params["action_breakdowns"] = args.action_breakdowns.split(",")

    # --- Attribution ---
    action_report_time = getattr(args, "action_report_time", None)
    if action_report_time:
        params["action_report_time"] = action_report_time

    action_attr_windows = getattr(args, "action_attribution_windows", None)
    if action_attr_windows:
        params["action_attribution_windows"] = action_attr_windows.split(",")

    elif args.use_account_attribution:
        params["use_account_attribution_setting"] = True
    else:
        params["use_unified_attribution_setting"] = True

    # --- Filtering & Sorting ---
    if args.filtering:
        params["filtering"] = parse_json_arg(args.filtering, "filtering")
    if args.sort:
        params["sort"] = [args.sort]

    # --- Output ---
    if getattr(args, "default_summary", False):
        params["default_summary"] = True
    locale = getattr(args, "locale", None)
    if locale:
        params["locale"] = locale

    # --- Pagination ---
    if args.limit:
        params["limit"] = args.limit
    offset = getattr(args, "offset", None)
    if offset is not None:
        params["offset"] = offset
    if getattr(args, "after", None):
        params["after"] = args.after
    if getattr(args, "before", None):
        params["before"] = args.before

    return params


def _resolve_fields(args):
    """Resolve fields from args or return defaults."""
    if args.fields:
        return parse_fields(args.fields)
    fields = ["date_start", "date_stop", "account_currency"]
    level = args.level or ("account" if args.command == "async" else args.command)
    for name in ("account", "campaign", "adset", "ad"):
        fields.extend([f"{name}_id", f"{name}_name"])
        if name == level:
            break
    return fields + DEFAULT_INSIGHTS_FIELDS


# ---------------------------------------------------------------------------
# Post-processing
# ---------------------------------------------------------------------------

def _print_insights(cursor, args):
    # Uma ação do site e uma ação agregada podem representar conjuntos distintos.
    # Preserve todas as categorias e os valores monetários reportados pela API.
    rows = list(cursor)
    if args.default_summary:
        # Em 27.0.2, cursor.summary() retorna texto formatado em vez do objeto.
        print_json({"data": rows, "summary": getattr(cursor, "_summary", None)})
    else:
        print_json(rows)


# ---------------------------------------------------------------------------
# Subcommands
# ---------------------------------------------------------------------------


@handle_fb_error
def cmd_account(args):
    """Account-level insights."""
    init_api()
    account_id = resolve_account(getattr(args, "id", None) or getattr(args, "account", None))
    fields = _resolve_fields(args)
    params = _build_insights_params(args)

    account = AdAccount(account_id)
    cursor = account.get_insights(fields=fields, params=params)
    _print_insights(cursor, args)


@handle_fb_error
def cmd_campaign(args):
    """Campaign-level insights."""
    init_api()
    if not args.id:
        print_error("--id e obrigatorio para insights de campanha.")
        sys.exit(1)

    fields = _resolve_fields(args)
    params = _build_insights_params(args)

    campaign = Campaign(args.id)
    cursor = campaign.get_insights(fields=fields, params=params)
    _print_insights(cursor, args)


@handle_fb_error
def cmd_adset(args):
    """Ad set-level insights."""
    init_api()
    if not args.id:
        print_error("--id e obrigatorio para insights de ad set.")
        sys.exit(1)

    fields = _resolve_fields(args)
    params = _build_insights_params(args)

    adset = AdSet(args.id)
    cursor = adset.get_insights(fields=fields, params=params)
    _print_insights(cursor, args)


@handle_fb_error
def cmd_ad(args):
    """Ad-level insights."""
    init_api()
    if not args.id:
        print_error("--id e obrigatorio para insights de ad.")
        sys.exit(1)

    fields = _resolve_fields(args)
    params = _build_insights_params(args)

    ad = Ad(args.id)
    cursor = ad.get_insights(fields=fields, params=params)
    _print_insights(cursor, args)


@handle_fb_error
def cmd_async(args):
    """Async report for heavy queries."""
    init_api()
    account_id = resolve_account(getattr(args, "id", None) or getattr(args, "account", None))
    fields = _resolve_fields(args)
    params = _build_insights_params(args)
    poll_interval = args.poll_interval

    account = AdAccount(account_id)
    page = {key: params.pop(key) for key in ("limit", "after", "before", "offset") if key in params}
    if args.default_summary:
        page["default_summary"] = True
    report = account.get_insights_async(fields=fields, params=params)

    print(f"Async report criado: {report['id']}", file=sys.stderr)
    print(f"Aguardando conclusao (poll a cada {poll_interval}s)...", file=sys.stderr)

    deadline = time.monotonic() + args.timeout
    while True:
        report = report.api_get(fields=["async_status", "async_percent_completion"])
        status = report.get("async_status", "Unknown")
        pct = report.get("async_percent_completion", 0)

        print(f"  Status: {status} ({pct}%)", file=sys.stderr)

        if status == "Job Completed":
            break
        if status in ("Job Failed", "Job Skipped"):
            print_error(f"Report falhou com status: {status}")
            sys.exit(1)

        if time.monotonic() >= deadline:
            sys.exit(f"Tempo limite excedido. Confira o relatório {report['id']} antes de repetir.")
        time.sleep(poll_interval)

    print("Buscando resultados...", file=sys.stderr)
    cursor = report.get_result(params=page)
    _print_insights(cursor, args)


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------


def main():
    parser = argparse.ArgumentParser(
        description="Meta Ads Insights & Reporting",
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    subparsers = parser.add_subparsers(dest="command", help="Subcomando")

    # account
    p_account = subparsers.add_parser("account", help="Account-level insights")
    p_account.add_argument("--id", help="Account ID (default: META_AD_ACCOUNT_ID)")
    add_account_arg(p_account)
    _add_insights_args(p_account)
    p_account.set_defaults(func=cmd_account)

    # campaign
    p_campaign = subparsers.add_parser("campaign", help="Campaign insights")
    p_campaign.add_argument("--id", required=True, help="Campaign ID")
    _add_insights_args(p_campaign)
    p_campaign.set_defaults(func=cmd_campaign)

    # adset
    p_adset = subparsers.add_parser("adset", help="Ad set insights")
    p_adset.add_argument("--id", required=True, help="Ad set ID")
    _add_insights_args(p_adset)
    p_adset.set_defaults(func=cmd_adset)

    # ad
    p_ad = subparsers.add_parser("ad", help="Ad insights")
    p_ad.add_argument("--id", required=True, help="Ad ID")
    _add_insights_args(p_ad)
    p_ad.set_defaults(func=cmd_ad)

    # async
    p_async = subparsers.add_parser("async", help="Async report (heavy queries)")
    p_async.add_argument("--id", help="Account ID (default: META_AD_ACCOUNT_ID)")
    add_account_arg(p_async)
    _add_insights_args(p_async)
    p_async.add_argument(
        "--poll-interval",
        type=int,
        default=5,
        help="Poll interval in seconds (default: 5)",
    )
    p_async.add_argument("--timeout", type=int, default=900,
                         help="Tempo máximo de espera em segundos (padrão 900)")
    p_async.set_defaults(func=cmd_async)

    args = parser.parse_args()
    if not args.command:
        parser.print_help()
        sys.exit(1)

    if args.command == "async" and (args.poll_interval <= 0 or args.timeout <= 0):
        parser.error("--poll-interval e --timeout precisam ser positivos.")
    args.func(args)


if __name__ == "__main__":
    main()
