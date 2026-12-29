"""Prévia e aplicação de alterações na conta escolhida."""
import hashlib
import json
import re
from decimal import Decimal
from functools import wraps

from . import _row_to_dict, config, handle_google_error_decorator, init_client, print_json


def customer_id(value):
    if not re.fullmatch(r"[0-9]{10}|[0-9]{3}-[0-9]{3}-[0-9]{4}", value):
        raise ValueError("Use o ID da conta Google Ads com dez dígitos.")
    return value.replace("-", "")


def object_id(value):
    if not re.fullmatch(r"[1-9][0-9]{0,18}", value) or int(value) > 2**63 - 1:
        raise ValueError("Use um ID numérico positivo.")
    return value


def cpc_micros(value):
    if not re.fullmatch(r"[0-9]{1,13}(?:\.[0-9]{1,6})?", value):
        raise ValueError("CPC inválido.")
    amount = int(Decimal(value) * 1_000_000)
    if not 0 < amount < 2**63:
        raise ValueError("CPC fora da faixa aceita.")
    return amount


def add_account(parser):
    parser.add_argument("--customer-id", type=customer_id, required=True,
                        help="ID explícito da conta de anúncios, com dez dígitos")
    parser.add_argument("--apply", "--aplicar", metavar="CODIGO", help="Aplicar o plano da prévia aprovada")


def add_change(parser, *, remove):
    add_account(parser)
    if not remove:
        parser.add_argument("--status", type=str.upper, choices=["ENABLED", "PAUSED"])
    parser.set_defaults(remove=remove, func=execute)


def _target(service, args):
    cid = args.customer_id
    if args.command == "campaign":
        return "campaign", service.campaign_path(cid, args.campaign_id)
    if args.command == "ad-group":
        return "ad_group", service.ad_group_path(cid, args.ad_group_id)
    if args.command == "ad":
        return "ad_group_ad", service.ad_group_ad_path(cid, args.ad_group_id, args.ad_id)
    if args.command == "keyword":
        return "ad_group_criterion", service.ad_group_criterion_path(cid, args.ad_group_id, args.keyword_id)
    if args.level == "campaign":
        return "campaign_criterion", service.campaign_criterion_path(cid, args.parent_id, args.criterion_id)
    return "ad_group_criterion", service.ad_group_criterion_path(cid, args.parent_id, args.criterion_id)


def _requested(args):
    if args.remove:
        return {"status": "REMOVED"}
    values = {}
    if args.status:
        values["status"] = args.status
    if getattr(args, "name", None) is not None:
        if not args.name.strip():
            raise ValueError("O nome não pode estar vazio.")
        values["name"] = args.name.strip()
    if getattr(args, "cpc_bid_micros", None) is not None:
        values["cpc_bid_micros"] = args.cpc_bid_micros
    if getattr(args, "budget", None) is not None:
        amount = args.budget * 10_000
        if not 0 < amount < 2**63:
            raise ValueError("Orçamento fora da faixa aceita.")
        values["amount_micros"] = amount
    if not values:
        raise ValueError("Indique pelo menos uma alteração.")
    return values


def _query(service, cid, query):
    return [_row_to_dict(row) for row in service.search(customer_id=cid, query=query)]


def _snapshot(service, args, kind, resource):
    fields = ["customer.id", "customer.descriptive_name", "customer.currency_code",
              f"{kind}.resource_name", f"{kind}.status"]
    if kind in ("campaign", "ad_group"):
        fields.append(f"{kind}.name")
    if kind in ("ad_group", "ad_group_criterion"):
        fields.append(f"{kind}.cpc_bid_micros")
    if kind.endswith("_criterion"):
        fields.extend([f"{kind}.type", f"{kind}.negative"])
    if kind == "campaign":
        fields.extend(["campaign.campaign_budget", "campaign_budget.resource_name",
                       "campaign_budget.amount_micros", "campaign_budget.period",
                       "campaign_budget.total_amount_micros", "campaign_budget.explicitly_shared",
                       "campaign_budget.reference_count"])
    rows = _query(service, args.customer_id,
                  f"SELECT {', '.join(fields)} FROM {kind} WHERE {kind}.resource_name = '{resource}'")
    if len(rows) != 1:
        raise ValueError("Recurso ausente ou ambíguo. Verifique o ID e a conta.")
    row = rows[0]
    account = row.get("customer", {})
    target = row.get(kind, {})
    if account.get("id") != args.customer_id or target.get("resource_name") != resource:
        raise ValueError("A conta ou o recurso retornado diverge do pedido.")
    if not account.get("currency_code") or target.get("status") not in ("PAUSED", "ENABLED"):
        raise ValueError("Moeda ou status não confirmado. Confira a conta no painel.")
    if kind.endswith("_criterion") and (
        target.get("type_") != "KEYWORD" or target.get("negative") is not (args.command == "negative")
    ):
        raise ValueError("O tipo de palavra-chave ou negativa diverge do pedido.")
    return row


def _budget_impact(service, args, row):
    budget = row.get("campaign_budget", {})
    name = row["campaign"].get("campaign_budget", "")
    if (not re.fullmatch(rf"customers/{args.customer_id}/campaignBudgets/[1-9][0-9]*", name)
            or budget.get("resource_name") != name or budget.get("amount_micros") is None):
        raise ValueError("Orçamento ausente ou inválido para a campanha. Nenhuma alteração enviada.")
    if budget.get("period") != "DAILY" or int(budget.get("total_amount_micros", 0)):
        raise ValueError("A edição aceita apenas orçamento diário. Confira o período no painel.")
    rows = _query(service, args.customer_id,
                  "SELECT campaign.id, campaign.name, campaign.status FROM campaign "
                  f"WHERE campaign.campaign_budget = '{name}' AND campaign.status != 'REMOVED' "
                  "ORDER BY campaign.id")
    campaigns = [r["campaign"] for r in rows]
    if (budget.get("explicitly_shared") is not False or int(budget.get("reference_count", 0)) != 1
            or [c.get("id") for c in campaigns] != [args.campaign_id]):
        print_json({"status": "blocked", "account": row["customer"], "budget": budget,
                    "affected_campaigns": campaigns})
        raise ValueError("Orçamento compartilhado ou exclusividade não confirmada. "
                         "Confira as campanhas e ajuste pelo painel do Google Ads.")
    return campaigns


def _operation(client, kind, resource, fields, remove=False):
    op = client.get_type("MutateOperation")
    change = getattr(op, kind + "_operation")
    if remove:
        change.remove = resource
    else:
        change.update.resource_name = resource
        for key, value in fields.items():
            setattr(change.update, key, value)
            change.update_mask.paths.append(key)
    return op


def _submit(client, service, args, kind, resource, current, changes):
    request = client.get_type("MutateGoogleAdsRequest")
    request.customer_id = args.customer_id
    request.partial_failure = False
    expected = []
    fields = dict(changes)
    if "amount_micros" in fields:
        name = current["campaign"]["campaign_budget"]
        amount = {"amount_micros": fields.pop("amount_micros")}
        request.mutate_operations.append(_operation(client, "campaign_budget", name, amount))
        expected.append(("campaign_budget", name))
    if fields:
        request.mutate_operations.append(_operation(client, kind, resource, fields, args.remove))
        expected.append((kind, resource))

    config.require_write("google", args.customer_id)
    response = service.mutate(request=request, retry=None)
    results = response.mutate_operation_responses
    if len(results) != len(expected) or any(
        getattr(result, k + "_result").resource_name != name
        for result, (k, name) in zip(results, expected)
    ):
        raise ValueError("Resposta de gravação incompleta ou divergente.")

    if not args.remove:
        after = _snapshot(service, args, kind, resource)
        if "amount_micros" in changes:
            if after["campaign"].get("campaign_budget") != current["campaign"]["campaign_budget"]:
                raise ValueError("O vínculo do orçamento mudou.")
            _budget_impact(service, args, after)
        for key, value in changes.items():
            entity = "campaign_budget" if key == "amount_micros" else kind
            if str(after[entity].get(key)) != str(value):
                raise ValueError("A releitura não confirmou o novo valor.")


@handle_google_error_decorator
def execute(args):
    changes = _requested(args)
    client = init_client()
    service = client.get_service("GoogleAdsService")
    kind, resource = _target(service, args)
    current = _snapshot(service, args, kind, resource)
    plan = {"action": "remove" if args.remove else "update", "target": args.command,
            "customer_id": args.customer_id, "resource_name": resource,
            "current": current, "requested": changes}
    if args.remove and kind in ("campaign", "ad_group"):
        plan["impact"] = "Remoção definitiva. A entrega dos anúncios vinculados será interrompida."
    if "amount_micros" in changes:
        plan["affected_campaigns"] = _budget_impact(service, args, current)
    if all(str(current["campaign_budget" if k == "amount_micros" else kind].get(k)) == str(v)
           for k, v in changes.items()):
        raise ValueError("O recurso já tem os valores solicitados. Nada a gravar.")
    if not confirmed(args, plan):
        return
    try:
        _submit(client, service, args, kind, resource, current, changes)
    except Exception:
        raise RuntimeError("Gravação não confirmada. Pode ter sido aplicada. "
                           "Confira o recurso no painel antes de tentar novamente.") from None
    result = {"status": "removed" if args.remove else "updated", "resource_name": resource,
              "customer_id": args.customer_id}
    if "amount_micros" in changes:
        result["budget_updated"] = True
    print_json(result)


def confirmed(args, plan, *, details=None):
    # Inclua no cálculo os parâmetros omitidos da exibição, como texto e URL do anúncio.
    data = json.dumps([plan, details], sort_keys=True, separators=(",", ":"))
    digest = hashlib.sha256(data.encode()).hexdigest()[:16]
    if args.apply is None:
        print_json({"status": "preview", "plan": plan, "apply_code": digest})
        return False
    if args.apply != digest:
        raise ValueError("Código inválido ou plano alterado. Gere uma nova prévia e confirme novamente.")
    return True


def preview_creation(func):
    """Mostra a conta e o efeito da criação antes de autorizar a primeira escrita."""
    @wraps(func)
    def wrapped(args):
        if getattr(args, "validate_only", False):
            if args.apply is not None:
                raise ValueError("Use --validate-only sozinho, sem código de aplicação.")
            return func(args)

        client = init_client()
        rows = _query(client.get_service("GoogleAdsService"), args.customer_id,
                      "SELECT customer.id, customer.descriptive_name, customer.currency_code FROM customer")
        account = rows[0].get("customer", {}) if len(rows) == 1 else {}
        if account.get("id") != args.customer_id or not account.get("currency_code"):
            raise ValueError("Conta ou moeda não confirmada. Verifique a conta no painel.")
        params = {k: v for k, v in vars(args).items() if k not in ("func", "apply") and v is not None}
        # Impede expor URLs com parâmetros sensíveis, textos e termos em logs.
        visible = {k: v for k, v in params.items() if k not in (
            "url", "text", "headlines", "descriptions", "desc1", "desc2", "path1", "path2")}
        if "budget" in visible:
            visible["amount_micros"] = visible.pop("budget") * 10_000
        for key in ("cpc_bid", "bid"):
            if key in visible:
                visible["cpc_bid_micros"] = visible.pop(key)
        impact = "PAUSED" if args.command in ("campaign", "ad-group", "keyword", "rsa") else "IMMEDIATE"
        plan = {"action": "create", "target": args.command, "account": account,
                "requested": visible, "impact": impact}
        if confirmed(args, plan, details=params):
            return func(args)
    return wrapped
