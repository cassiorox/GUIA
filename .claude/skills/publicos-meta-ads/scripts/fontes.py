"""Resolução de perfis, páginas e vídeos acessíveis à conta escolhida."""
import re
from graph import Erro


def identificador(valor):
    if not re.fullmatch(r"[1-9][0-9]*", str(valor)):
        raise Erro("Informe um ID numérico positivo.")
    return str(valor)


def escolher(itens, busca, tipo):
    if not itens:
        raise Erro(f"Nenhuma fonte disponível para {tipo}. Confira os acessos.")
    if busca is not None:
        termo = busca.strip().lstrip("@").casefold()
        if not termo:
            raise Erro(f"Seleção vazia para {tipo}.")
        if termo.isdecimal():
            itens = {k: v for k, v in itens.items() if termo == k}
        else:
            iguais = {k: v for k, v in itens.items() if termo == v.casefold()}
            itens = iguais or {k: v for k, v in itens.items() if termo in v.casefold()}
    if len(itens) != 1:
        opcoes = ", ".join(f"{k} ({v})" for k, v in sorted(itens.items()))
        raise Erro(f"Selecione por ID para {tipo}. Opções compatíveis: {opcoes or 'nenhuma'}.")
    return next(iter(itens.items()))


def perfil(api, conta, modo, busca):
    if modo == "fb":
        paginas = api.listar(conta + "/promote_pages", "id,name")
        return escolher({identificador(p["id"]): p["name"] for p in paginas}, busca, "Facebook")

    perfis = {}
    erros = []
    for rota, campos in (("instagram_accounts", "id,username"),
                         ("promote_pages", "id,instagram_business_account{id,username}")):
        try:
            itens = list(api.listar(conta + "/" + rota, campos))
        except Erro as e:
            erros.append(str(e))
            continue
        for item in itens:
            ig = item if rota == "instagram_accounts" else item.get("instagram_business_account")
            if ig:
                fid = identificador(ig["id"])
                perfis[fid] = ig.get("username") or perfis.get(fid, "")
    if erros:
        termo = (busca or "").strip().lstrip("@").casefold()
        if not termo or (termo not in perfis and termo not in {n.casefold() for n in perfis.values()}):
            raise Erro(" ".join(erros) + " Descoberta parcial. Informe o ID ou @ exato em --ig.")
    return escolher(perfis, busca, "Instagram")


def ids_criativo(creative):
    spec = creative.get("object_story_spec") or {}
    link = spec.get("link_data") or {}
    feed = creative.get("asset_feed_spec") or {}
    partes = [creative, spec.get("video_data") or {}]
    partes.extend(link.get("child_attachments") or [])
    partes.extend(feed.get("videos") or [])
    return {identificador(p["video_id"]) for p in partes if p.get("video_id")}


def campanha(api, conta, busca):
    campanhas = api.listar(conta + "/campaigns", "id,name")
    cid, nome = escolher({identificador(c["id"]): c["name"] for c in campanhas}, busca, "campanha")
    campos = "id,creative{video_id,asset_feed_spec,object_story_spec,source_instagram_media_id}"
    videos = set()
    sem_video = 0
    for anuncio in api.listar(cid + "/ads", campos):
        criativo = anuncio.get("creative")
        if not criativo:
            raise Erro(f"Não consegui consultar o criativo do anúncio {anuncio['id']}.")
        ids = ids_criativo(criativo)
        if not ids and criativo.get("source_instagram_media_id"):
            mid = identificador(criativo["source_instagram_media_id"])
            if api.request(mid, fields="media_type")["media_type"] == "VIDEO":
                ids.add(mid)
        if not ids:
            sem_video += 1
        videos.update(ids)
    return f"ADS {nome} [{cid}]", videos, sem_video


def organicos(api, ig, anos, minimo):
    grupos = {ano: set() for ano in anos}
    for item in api.listar(ig + "/media", "id,media_type,timestamp"):
        if item["media_type"] != "VIDEO":
            continue
        ano = int(item["timestamp"][:4])
        if ano not in grupos:
            continue
        mid = identificador(item["id"])
        if minimo:
            dados = api.request(mid + "/insights", metric="views")
            views = next((m for m in dados["data"] if m["name"] == "views"), None)
            if not views or not views.get("values") or views["values"][0].get("value") is None:
                raise Erro(f"Views indisponíveis para {mid}. Revise o período ou o acesso aos insights.")
            if int(views["values"][0]["value"]) < minimo:
                continue
        grupos[ano].add(mid)
    return grupos
