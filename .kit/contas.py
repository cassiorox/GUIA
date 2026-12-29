"""Listagens privadas do GUIA. Só os blocos delimitados são gerados pelas APIs."""
import html
import os
import re
import tempfile
from pathlib import Path

import guia_config as cfg


def _celula(valor):
    texto = " ".join(str(valor or "—").split())
    # Os nomes vêm de terceiros. Não permitir HTML, links, tabelas ou marcadores.
    return re.sub(r'[\\|`*\[\]~]', lambda m: f"&#{ord(m[0])};",
                  html.escape(texto, quote=False))


def _gravar(plataforma, colunas, linhas):
    if not linhas:
        raise SystemExit("Listagem vazia. O inventário anterior foi preservado.")
    inicio = f"<!-- GUIA:inicio:{plataforma} -->"
    fim = f"<!-- GUIA:fim:{plataforma} -->"
    tabela = [inicio, f"## Contas encontradas em {plataforma} ({len(linhas)})", "",
              "Lista automática para consulta. Mantenha cadastros e notas fora deste bloco.", "",
              "| " + " | ".join(colunas) + " |", "|" + "---|" * len(colunas)]
    for linha in sorted(linhas, key=lambda item: (str(item[0]).casefold(), item[1])):
        tabela.append("| " + " | ".join(map(_celula, linha)) + " |")
    tabela.extend(["", fim])

    destino = cfg.ACCOUNTS
    trava = destino.with_suffix(".md.lock")
    try:
        trava.touch(exist_ok=False)
    except FileExistsError:
        raise SystemExit("contas.md ocupado. Confira se outra listagem está em andamento.")
    try:
        cfg.initialize()
        original = destino.read_bytes()
        texto = original.decode("utf-8")
        quebra = "\r\n" if "\r\n" in texto else "\n"
        bloco = quebra.join(tabela)
        if inicio not in texto and fim not in texto:
            novo = texto + quebra * 2 + bloco + quebra
        else:
            antes, _, resto = texto.partition(inicio)
            miolo, separador, depois = resto.partition(fim)
            if (texto.count(inicio) != 1 or texto.count(fim) != 1 or not separador
                    or "<!-- GUIA:" in miolo or re.search(r"(?m)^## (?!Contas encontradas em )", miolo)):
                raise SystemExit("Marcadores inválidos em contas.md. Revise o arquivo antes de atualizar.")
            novo = antes + bloco + depois
        if novo == texto:
            return
        fd, nome = tempfile.mkstemp(dir=destino.parent, prefix="contas.md.")
        try:
            with os.fdopen(fd, "wb") as saida:
                saida.write(novo.encode("utf-8"))
            cfg._arquivo_local(destino)
            if destino.read_bytes() != original:
                raise SystemExit("contas.md mudou durante a leitura. Repita a listagem.")
            os.replace(nome, destino)
        finally:
            Path(nome).unlink(missing_ok=True)
    finally:
        trava.unlink()


def salvar_meta(contas):
    status = {1: "Ativa", 2: "Desativada", 3: "Pendência de pagamento"}
    linhas = {}
    for conta in contas:
        numero = str(conta.get("account_id") or conta.get("id", "")).removeprefix("act_")
        if not re.fullmatch("[0-9]+", numero):
            raise SystemExit("ID da Meta inválido. Inventário preservado.")
        codigo = conta.get("account_status")
        linhas[numero] = (conta.get("name"), "act_" + numero, status.get(codigo, codigo),
                          conta.get("currency"))
    _gravar("Meta Ads", ["Nome", "ID", "Status", "Moeda"], linhas.values())


def salvar_google(contas):
    status = {"ENABLED": "Ativa", "CANCELED": "Cancelada", "SUSPENDED": "Suspensa",
              "CUSTOMER_NOT_ENABLED": "Não habilitada ou desativada"}
    linhas = {}
    for conta in contas:
        numero = str(conta.get("id", ""))
        if not re.fullmatch("[0-9]{10}", numero):
            raise SystemExit("ID do Google inválido. Inventário preservado.")
        codigo = conta.get("status")
        tipo = "MCC" if conta.get("manager") else "Anunciante"
        if codigo == "CUSTOMER_NOT_ENABLED":
            tipo = "—"
        linhas[numero] = (conta.get("descriptive_name"), numero, tipo, status.get(codigo, codigo),
                          conta.get("currency_code"))
    _gravar("Google Ads", ["Nome", "ID", "Tipo", "Status", "Moeda"], linhas.values())
