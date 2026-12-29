"""Cria públicos personalizados somente após conferência da simulação."""
import argparse
import hashlib
import json
import sys
import time
from datetime import date

from fontes import campanha, identificador, organicos, perfil
from graph import Erro, clientes, guia_config

JANELAS = {"ig": "365,180,90,60,30,14,7,3", "fb": "365,180,120,90,60,30,14,7,3", "video": "365"}
EVENTOS = {
    "ig": {"todos": "ig_business_profile_all", "interacoes": "ig_business_profile_engaged",
           "visitas": "ig_business_profile_visit", "mensagens": "ig_user_messaged_business",
           "salvos": "ig_business_profile_ad_saved"},
    "fb": {"todos": "page_engaged", "interacoes": "page_post_interaction",
           "visitas": "page_visited", "mensagens": "page_messaged",
           "salvos": "page_or_post_save", "cta": "page_cta_clicked", "curtidas": "page_liked"},
}
VIDEO = {"3s": "video_watched", "10s": "video_view_10s", "15s": "video_view_15s",
         "25": "video_view_25_percent", "50": "video_view_50_percent",
         "75": "video_view_75_percent", "95": "video_completed"}


def argumentos(argv):
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    sub = parser.add_subparsers(dest="modo", required=True)
    for modo in JANELAS:
        p = sub.add_parser(modo, allow_abbrev=False)
        p.add_argument("--conta", required=True)
        p.add_argument("--janelas", help="dias separados por vírgula")
        p.add_argument("--sufixo", default="", help="diferencia fontes na mesma conta")
        acao = p.add_mutually_exclusive_group()
        acao.add_argument("--dry-run", action="store_true", help="simular (padrão)")
        acao.add_argument("--aplicar", metavar="CODIGO", help="código exibido na simulação")
        if modo in EVENTOS:
            p.add_argument("--evento", choices=EVENTOS[modo], default="todos")
            p.add_argument("--ig" if modo == "ig" else "--pagina", dest="fonte")
        else:
            g = p.add_mutually_exclusive_group(required=True)
            g.add_argument("--videos", help="IDs de vídeos separados por vírgula")
            g.add_argument("--campanha", help="nome ou ID de campanha da conta")
            g.add_argument("--organico", action="store_true", help="vídeos do Instagram")
            p.add_argument("--ig")
            p.add_argument("--anos")
            p.add_argument("--min-views", type=int)
            p.add_argument("--retencoes", default="75", help="3s,10s,15s,25,50,75,95")
    a = parser.parse_args(argv)
    a.conta = "act_" + identificador(a.conta.removeprefix("act_"))
    if getattr(a, "evento", "") == "curtidas":
        if a.janelas is not None:
            raise Erro("Curtidas da Página não têm janela. Remova --janelas.")
        a.dias = [0]
    else:
        a.dias = numeros(a.janelas if a.janelas is not None else JANELAS[a.modo],
                         1, 365 if a.modo == "video" else 730)
    if a.modo == "video":
        if not a.organico and any(v is not None for v in (a.anos, a.ig, a.min_views)):
            raise Erro("--anos, --ig e --min-views só valem com --organico.")
        if a.organico:
            ano = date.today().year
            a.anos = numeros(a.anos if a.anos is not None else str(ano), 2010, ano)
            if a.min_views is None:
                a.min_views = 0
            if a.min_views < 0:
                raise Erro("O mínimo de visualizações deve ser positivo ou zero.")
        a.cortes = list(dict.fromkeys(t.strip().lower().removesuffix("%").replace("thruplay", "15s")
                                     for t in a.retencoes.split(",")))
        if any(t not in VIDEO for t in a.cortes):
            raise Erro("Use 3s, 10s, 15s (ThruPlay), 25, 50, 75 ou 95.")
    return a


def numeros(texto, menor, maior):
    valores = list(dict.fromkeys(int(x.strip()) for x in texto.split(",") if x.strip().isdecimal()))
    if (any(not x.strip().isdecimal() for x in texto.split(","))
            or not all(menor <= n <= maior for n in valores)):
        raise Erro(f"Use inteiros de {menor} a {maior} separados por vírgula.")
    return valores


def serializar(obj):
    return json.dumps(obj, separators=(",", ":"), sort_keys=True, ensure_ascii=False)


def engajamento(modo, fonte, evento, dias):
    tipo = "page" if modo == "fb" else "ig_business"
    filtro = {"field": "event", "operator": "eq", "value": EVENTOS[modo][evento]}
    regra = {"event_sources": [{"type": tipo, "id": fonte}],
             "filter": {"operator": "and", "filters": [filtro]},
             "retention_seconds": dias * 86400}
    nome = f"{modo.upper()} {evento.upper()}" + (f" {dias}D" if dias else "")
    return {"name": nome, "prefill": 1, "rule": serializar({"inclusions": {"operator": "or", "rules": [regra]}})}


def visualizacao(rotulo, ids, corte, dias):
    nivel = "ThruPlay" if corte == "15s" else corte if corte.endswith("s") else corte + "%"
    regras = [{"object_id": vid, "event_name": VIDEO[corte]} for vid in sorted(ids)]
    return {"name": f"VIDEOVIEW {nivel} | {rotulo} | {dias}D", "subtype": "ENGAGEMENT",
            "prefill": 1, "retention_days": dias, "rule": serializar(regras)}


def preparar(a, api, insights):
    if a.modo in EVENTOS:
        fid, nome = perfil(api, a.conta, a.modo, a.fonte)
        print(f"Fonte {nome} ({fid})")
        return [engajamento(a.modo, fid, a.evento, dia) for dia in a.dias]
    if a.organico:
        fid, nome = perfil(api, a.conta, "ig", a.ig)
        print(f"Instagram @{nome} ({fid})")
        anos = organicos(insights, fid, a.anos, a.min_views)
        minimo = f" | {a.min_views}+ views" if a.min_views else ""
        grupos = {f"IG @{nome or fid} {ano}{minimo}": ids for ano, ids in anos.items()}
    elif a.campanha is not None:
        rotulo, ids, ignorados = campanha(api, a.conta, a.campanha)
        print(f"Anúncios sem vídeo identificável: {ignorados}")
        grupos = {rotulo: ids}
    else:
        ids = {identificador(x.strip()) for x in a.videos.split(",")}
        ref = hashlib.sha256(serializar(sorted(ids)).encode()).hexdigest()[:10]
        grupos = {"SELEÇÃO " + ref: ids}
    itens = []
    for rotulo, ids in grupos.items():
        print(f"{rotulo} — {len(ids)} vídeos. IDs: {', '.join(sorted(ids))}")
        if not ids:
            raise Erro(f"Nenhum vídeo elegível para {rotulo}. Confira a seleção.")
        itens.extend(visualizacao(rotulo, ids, corte, dias) for corte in a.cortes for dias in a.dias)
    return itens


def executar(a, api, insights):
    rota = a.conta + "/customaudiences"
    print(f"Conta {a.conta}")
    existentes = {p["name"].strip().casefold() for p in api.listar(rota, "id,name")}
    novos = []
    ignorados = 0
    for item in preparar(a, api, insights):
        if a.sufixo.strip():
            item["name"] += " | " + a.sufixo.strip()
        chave = item["name"].strip().casefold()
        if chave in existentes:
            print("Pular e revisar a fonte (mesmo nome, regra não conferida):", item["name"])
            ignorados += 1
        else:
            print("Criar:", item["name"])
            novos.append(item)
            existentes.add(chave)
    print(f"Novos: {len(novos)}. Nomes já usados: {ignorados}.")
    if not novos:
        return
    codigo = hashlib.sha256(serializar([rota, novos]).encode()).hexdigest()[:16]
    if a.aplicar is None:
        print(f"Simulação. Depois da aprovação, execute com --aplicar {codigo}")
        return
    if a.aplicar != codigo:
        raise Erro("O plano mudou ou o código é inválido. Simule novamente.")
    for indice, item in enumerate(novos):
        if indice:
            time.sleep(1)
        try:
            guia_config.require_write("meta", a.conta)
            criado = api.request(rota, dados=item)
            aid = identificador(criado.get("id"))
            print(f"Criado {aid} — {item['name']}", flush=True)
            campos = "retention_days,operation_status" if a.modo == "video" else "operation_status"
            resultado = api.request(aid, fields=campos)
            estado = (resultado.get("operation_status") or {}).get("code")
            if str(estado) in {"470", "471", "500"}:
                raise Erro(f"A Meta indicou restrição ou erro em {aid} (estado {estado}).")
            print(f"Estado: {estado if estado is not None else 'pendente'}")
            if a.modo == "video":
                if str(resultado.get("retention_days")) != str(item["retention_days"]):
                    raise Erro(f"Janela de {aid} não confirmada. Verifique no Gerenciador.")
                print("Janela confirmada.")
        except Erro as exc:
            raise Erro(f"{exc} Lote interrompido no item {indice+1}/{len(novos)}. "
                       "Confira o Gerenciador e simule outra vez antes de retomar.") from None


def main(argv=None):
    try:
        a = argumentos(argv)
        executar(a, *clientes(getattr(a, "organico", False)))
    except Erro as exc:
        print(str(exc), file=sys.stderr)
        return 1
    except (TypeError, ValueError, AttributeError, KeyError, IndexError):
        print("Parâmetro ou resposta inválida. Verifique o plano e a conta antes de retomar.", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
