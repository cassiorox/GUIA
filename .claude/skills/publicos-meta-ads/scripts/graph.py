"""Acesso à Marketing API. Nunca registra cabeçalhos nem segue URLs de paginação."""
import json
import sys
from http.client import HTTPException
from pathlib import Path
from urllib.error import HTTPError
from urllib.parse import urlencode
from urllib.request import HTTPRedirectHandler, Request, build_opener

sys.path.insert(0, str(Path(__file__).resolve().parents[4] / ".kit"))
import guia_config

BASE = "https://graph.facebook.com/v27.0/"


class Erro(RuntimeError):
    pass


class SemRedirecionamento(HTTPRedirectHandler):
    def redirect_request(self, *args):
        return None


class Graph:
    def __init__(self, token):
        self._token = token
        self._http = build_opener(SemRedirecionamento)

    def request(self, caminho, dados=None, **params):
        url = BASE + caminho + ("?" + urlencode(params) if params else "")
        body = urlencode(dados).encode() if dados is not None else None
        req = Request(url, data=body, headers={"Authorization": "Bearer " + self._token})
        try:
            with self._http.open(req, timeout=45) as resposta:
                obj = json.load(resposta)
        except HTTPError as exc:
            try:
                with exc:
                    erro = json.load(exc).get("error", {})
                codigo = int(erro.get("code", exc.code))
                detalhe = int(erro.get("error_subcode", 0))
            except (ValueError, AttributeError, TypeError, OSError, HTTPException):
                codigo, detalhe = exc.code, 0
            raise Erro(f"Meta recusou {caminho} (HTTP {exc.code}, código {codigo}/{detalhe}).") from None
        except (OSError, HTTPException, ValueError):
            raise Erro(f"Falha de conexão ou resposta inválida em {caminho}.") from None
        if not isinstance(obj, dict) or "error" in obj:
            raise Erro(f"Resposta inesperada em {caminho}.")
        return obj

    def listar(self, caminho, fields, **params):
        vistos = set()
        while True:
            pag = self.request(caminho, fields=fields, limit=50, **params)
            if not isinstance(pag.get("data"), list):
                raise Erro(f"Listagem incompleta em {caminho}.")
            yield from pag["data"]
            info = pag.get("paging", {})
            if not info.get("next"):
                break
            cursor = info.get("cursors", {}).get("after")
            if not cursor or cursor in vistos:
                raise Erro(f"Paginação interrompida em {caminho}.")
            vistos.add(cursor)
            params["after"] = cursor


def clientes(organico=False):
    chaves = ["META_ADS_TOKEN", "META_TOKEN"]
    if organico:
        chaves.append("META_INSIGHTS_TOKEN")
    valores = guia_config.values(chaves)
    token = valores.get("META_ADS_TOKEN") or valores.get("META_TOKEN")
    if not token:
        raise Erro("Configure META_ADS_TOKEN no .env da raiz do GUIA pelo editor.")
    ads = Graph(token)
    return ads, Graph(valores["META_INSIGHTS_TOKEN"]) if valores.get("META_INSIGHTS_TOKEN") else ads
