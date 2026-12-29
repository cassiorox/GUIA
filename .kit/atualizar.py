#!/usr/bin/env python3
"""Simule com --json. Aplique com --aplicar --confirmar CODIGO --json.

Só o conteúdo da simulação aprovada pode ser gravado. Suporta --fonte PASTA
para pacotes locais. Usa a biblioteca padrão do Python, sem dependência de Git.
"""
import argparse
import fnmatch
import gzip
import hashlib
import io
import json
import os
from pathlib import Path, PureWindowsPath
import re
import stat
import sys
import tarfile
import tempfile
from datetime import datetime
import unicodedata
from http.client import HTTPException
import urllib.request

KIT = Path(__file__).absolute().parent
RAIZ = KIT.parent
MANIFESTO = ".kit/manifesto.json"
CONFIG = ".kit/config.json"
PROTECOES = ".kit/protegidos-locais.txt"
REGISTRO = ".kit/ultima-atualizacao.json"
PADRAO = {
    "repositorio": "cassiorox/GUIA",
    "branch": "main",
    "protegidos": ["_contexto/**", "marca/**", "clientes/**", "dados/**",
                   "propostas/**", "relatorios/**"],
    "excecoes": ["clientes/_template/**", "clientes/README.md", "dados/README.md"],
}
PRIVADOS = {".env", ".env~", "contas.md", "contas.yaml", "adc.json", "google-ads.yaml"}
RESERVADOS = {".git", ".agents", ".codex", ".venv", "venv", "__pycache__", ".vscode",
              ".idea", ".github", ".ssh", ".aws", "node_modules"}
MAX_PACOTE = 64 * 1024 * 1024
MAX_ARQUIVO = 8 * 1024 * 1024
MAX_ITENS = 5000


def validar(caminho):
    """Aceita apenas caminhos relativos portáveis. Não normalize '..' antes de validar."""
    if not isinstance(caminho, str) or len(caminho) > 1024:
        raise ValueError("Caminho inválido no pacote.")
    for parte in caminho.split("/"):
        if (not parte or parte.endswith((" ", ".")) or re.search(r'[\\:*?"<>|\x00-\x1f\x7f]', parte)
                or re.fullmatch(r"(?i)(con|prn|aux|nul|com[0-9]|lpt[0-9])(?:\..*)?", parte)
                or PureWindowsPath(parte).drive):
            raise ValueError(f"Caminho inválido no pacote: {caminho!r}")
    return unicodedata.normalize("NFC", caminho).casefold()


def privado(caminho):
    partes = validar(caminho).split("/")
    for parte in partes:
        if (parte in PRIVADOS or parte in RESERVADOS or parte.endswith((".env", ".bundle"))
                or parte == "historico.md" or parte.startswith(("contas.md.", "historico.md."))
                or (parte.startswith(".env.") and caminho != ".env.example")):
            return True
    if partes[0] == ".kit":
        return len(partes) < 2 or partes[1] in {
            "backup", "revisar", "base", "ultima-atualizacao.json", "protegidos-locais.txt",
        }
    if partes[0] == ".claude":
        return len(partes) < 2 or partes[1] != "skills"
    return partes[0].startswith(".") and caminho not in (".gitignore", ".env.example")


def caminho_seguro(raiz, caminho, pasta=False):
    """Recusa links, junções, arquivos especiais e componentes intermediários inválidos."""
    validar(caminho)
    atual = raiz
    partes = caminho.split("/")
    for i, parte in enumerate(partes):
        atual = atual / parte
        try:
            info = atual.lstat()
        except FileNotFoundError:
            continue
        diretorio = pasta or i < len(partes) - 1
        if (stat.S_ISLNK(info.st_mode)
                or getattr(info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT
                or (diretorio and not stat.S_ISDIR(info.st_mode))
                or (not diretorio and (not stat.S_ISREG(info.st_mode) or info.st_nlink > 1))):
            raise ValueError(f"Link ou tipo de arquivo inesperado em {atual}.")
    return atual


def ler_local(caminho):
    arquivo = caminho_seguro(RAIZ, caminho)
    try:
        return arquivo.read_bytes()
    except FileNotFoundError:
        return None


def objeto(dados):
    if dados is None:
        return {}
    valor = json.loads(dados)
    if not isinstance(valor, dict):
        raise ValueError("Formato de configuração ou manifesto inválido.")
    return valor


def blob_sha(dados):
    # Compatibilidade com os identificadores de arquivos usados pelo Git no manifesto.
    return hashlib.sha1(b"blob %d\0" % len(dados) + dados).hexdigest()


def hashes_locais(dados):
    return {blob_sha(dados), blob_sha(dados.replace(b"\r\n", b"\n"))}


def casa(caminho, padroes):
    nome = caminho.rsplit("/", 1)[-1]
    for padrao in padroes:
        p = unicodedata.normalize("NFC", padrao).casefold()
        if p.endswith("/**"):
            if caminho == p[:-3] or caminho.startswith(p[:-2]):
                return True
        elif fnmatch.fnmatchcase(caminho if "/" in p else nome, p):
            return True
    return False


def protegido(caminho, cfg):
    c = validar(caminho)
    # Cada camada só pode ampliar a proteção. Nenhuma regra do pacote altera a política local.
    return (privado(caminho) or c == CONFIG
            or (casa(c, PADRAO["protegidos"]) and not casa(c, PADRAO["excecoes"]))
            or (casa(c, cfg["protegidos"]) and not casa(c, cfg["excecoes"]))
            or casa(c, cfg["locais"]))


def ler_pasta(pasta, cfg):
    """Lê um pacote local. Exclui credenciais, áreas privadas e estado do atualizador."""
    pasta = Path(pasta).absolute()
    if (pasta.is_symlink() or not pasta.is_dir()
            or getattr(pasta.lstat(), "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT):
        raise ValueError("Use uma pasta local de distribuição sem link simbólico.")
    arquivos = {}
    total = 0

    def falha(erro):
        raise erro

    for base, pastas, nomes in os.walk(pasta, onerror=falha):
        for nome in list(pastas):
            rel = (Path(base) / nome).relative_to(pasta).as_posix()
            if rel not in {".kit", ".claude"} and privado(rel):
                pastas.remove(nome)
            else:
                caminho_seguro(pasta, rel, pasta=True)
        for nome in nomes:
            rel = (Path(base) / nome).relative_to(pasta).as_posix()
            if privado(rel):
                continue
            arq = caminho_seguro(pasta, rel)
            if rel != MANIFESTO and protegido(rel, cfg):
                arquivos[rel] = None
                continue
            tamanho = arq.stat().st_size
            total += tamanho
            if tamanho > MAX_ARQUIVO or total > MAX_PACOTE or len(arquivos) >= MAX_ITENS:
                raise ValueError("Pasta de origem grande demais.")
            arquivos[rel] = arq.read_bytes()
    return arquivos


def ler_tar(dados):
    """Não extrai o tar no disco. Aceita apenas arquivos regulares de uma única raiz."""
    with gzip.GzipFile(fileobj=io.BytesIO(dados)) as gz:
        bruto = gz.read(MAX_PACOTE + 1)
    if len(bruto) > MAX_PACOTE:
        raise ValueError("Pacote descompactado muito grande.")
    arquivos = {}
    raiz = None
    with tarfile.open(fileobj=io.BytesIO(bruto), mode="r:") as tar:
        for n, m in enumerate(tar):
            validar(m.name)
            prefixo, _, caminho = m.name.partition("/")
            raiz = raiz or prefixo
            if n >= MAX_ITENS or prefixo != raiz:
                raise ValueError("Estrutura de pacote inválida.")
            if m.isdir():
                continue
            if (not m.isreg() or m.sparse is not None or not 0 <= m.size <= MAX_ARQUIVO
                    or not caminho or caminho in arquivos or privado(caminho)):
                raise ValueError(f"Entrada não permitida no pacote: {m.name!r}")
            arquivos[caminho] = tar.extractfile(m).read()
    return arquivos


def baixar(repo, branch):
    if not re.fullmatch(r"[\w-]+/[\w.-]+", repo) or not re.fullmatch(r"[\w.-]+", branch):
        raise ValueError("Repositório ou branch inválidos.")
    req = urllib.request.Request(f"https://api.github.com/repos/{repo}/commits/{branch}",
                                 headers={"Accept": "application/vnd.github.sha"})
    with urllib.request.urlopen(req, timeout=30) as r:
        revisao = r.read(128).decode("ascii").strip()
    if not re.fullmatch("[0-9a-f]{40}", revisao):
        raise ValueError("O GitHub não retornou uma revisão válida.")
    with urllib.request.urlopen(f"https://codeload.github.com/{repo}/tar.gz/{revisao}", timeout=60) as r:
        dados = r.read(MAX_PACOTE + 1)
    if len(dados) > MAX_PACOTE:
        raise ValueError("Download muito grande.")
    return ler_tar(dados), f"https://github.com/{repo}/tree/{revisao}"


def conferir_pacote(novos, exigir_manifesto):
    if not novos or len(set(map(validar, novos))) != len(novos):
        raise ValueError("Pacote vazio ou nomes de arquivos conflitantes.")
    arquivos = set(map(validar, novos))
    for c in arquivos:
        partes = c.split("/")
        if any("/".join(partes[:i]) in arquivos for i in range(1, len(partes))):
            raise ValueError("Nomes de arquivos e pastas conflitantes.")
    if not exigir_manifesto and MANIFESTO not in novos:
        return {}
    manifesto = objeto(novos.get(MANIFESTO))
    if set(manifesto.get("atual", [])) != set(novos) - {MANIFESTO}:
        raise ValueError("O manifesto não corresponde aos arquivos do pacote.")
    for nome in manifesto["atual"]:
        if novos[nome] is not None and not hashes_locais(novos[nome]).intersection(
                manifesto["arquivos"].get(nome, [])):
            raise ValueError(f"Conteúdo diferente do manifesto em {nome}.")
    return manifesto


def assinatura(dados):
    return hashlib.sha256(dados).hexdigest() if dados is not None else None


def resumo(obj):
    return assinatura(json.dumps(obj, sort_keys=True, separators=(",", ":")).encode())


def planejar(novos, cfg, manifesto_local, registro):
    # A primeira execução usa o manifesto instalado. A partir daí só vale o
    # conteúdo visto na atualização anterior, sem incorporar históricos remotos.
    oficiais = registro.get("oficiais")
    if oficiais is None:
        oficiais = manifesto_local.get("arquivos", {})
    atuais = set(manifesto_local.get("atual", []))
    plano = {k: [] for k in ("novo", "atualizar", "revisar", "personalizado",
                              "protegido", "apagado", "removido", "igual")}
    estado = {}
    for nome, dados in sorted(novos.items()):
        if protegido(nome, cfg):
            plano["protegido"].append(nome)
            continue
        local = ler_local(nome)
        estado[nome] = assinatura(local)
        if local is None:
            acao = "apagado" if nome in atuais else "novo"
        elif blob_sha(dados) in hashes_locais(local):
            acao = "igual"
        elif nome == MANIFESTO or hashes_locais(local).intersection(oficiais.get(nome, [])):
            acao = "atualizar"
        elif ler_local(".kit/base/" + nome) == dados:
            acao = "personalizado"
        else:
            acao = "revisar"
        plano[acao].append(nome)
    for nome in sorted(atuais - set(novos)):
        if not protegido(nome, cfg) and caminho_seguro(RAIZ, nome).exists():
            plano["removido"].append(nome)
    return plano, estado


def gravar(nome, dados, anterior=None):
    """Troca atômica por arquivo. Recusa mudanças locais posteriores à prévia."""
    destino = caminho_seguro(RAIZ, nome)
    destino.parent.mkdir(parents=True, mode=0o700, exist_ok=True)
    caminho_seguro(RAIZ, nome)
    fd, tmp = tempfile.mkstemp(dir=destino.parent, prefix=".guia-")
    try:
        with os.fdopen(fd, "wb") as arquivo:
            arquivo.write(dados)
        if assinatura(ler_local(nome)) != anterior:
            raise ValueError(f"{nome} mudou durante a atualização. Confira a pasta e simule novamente.")
        if anterior is not None:
            os.chmod(tmp, destino.stat().st_mode & 0o777)
        os.replace(tmp, destino)
    finally:
        Path(tmp).unlink(missing_ok=True)


def aplicar(resultado, novos, estado):
    plano = resultado["plano"]
    lote = datetime.now().strftime("%Y-%m-%d_%H%M%S_%f")
    backup = ".kit/backup/" + lote
    revisar = ".kit/revisar/" + lote
    registro = assinatura(ler_local(REGISTRO))
    for pasta, acao in ((backup, "atualizar"), (revisar, "revisar")):
        if plano[acao] and caminho_seguro(RAIZ, pasta, pasta=True).exists():
            raise ValueError("Pasta de backup ou revisão já existe.")
    resultado["backup"] = backup if plano["atualizar"] else None
    resultado["revisar_em"] = revisar if plano["revisar"] else None
    for nome in plano["atualizar"]:
        atual = ler_local(nome)
        if assinatura(atual) != estado[nome]:
            raise ValueError("Arquivo local alterado. Simule de novo.")
        gravar(f"{backup}/{nome}", atual)
    for nome in plano["revisar"]:
        gravar(f"{revisar}/{nome}", novos[nome])
    for nome in sorted(plano["novo"] + plano["atualizar"], key=lambda n: n == MANIFESTO):
        gravar(nome, novos[nome], estado[nome])
    historico = dict(resultado, oficiais={nome: [blob_sha(novos[nome])] for nome in estado})
    gravar(REGISTRO, json.dumps(historico, ensure_ascii=False, indent=1).encode(), registro)


def atualizar(a):
    cfg = {**PADRAO, **objeto(ler_local(CONFIG))}
    locais = (ler_local(PROTECOES) or b"").decode("utf-8-sig").splitlines()
    cfg["locais"] = [l.strip() for l in locais if l.strip() and not l.strip().startswith("#")]
    manifesto_local = objeto(ler_local(MANIFESTO))
    registro = objeto(ler_local(REGISTRO))
    if a.fonte:
        novos, origem = ler_pasta(a.fonte, cfg), str(Path(a.fonte).absolute())
    else:
        novos, origem = baixar(cfg["repositorio"], cfg["branch"])
    manifesto = conferir_pacote(novos, not a.fonte)
    plano, estado = planejar(novos, cfg, manifesto_local, registro)
    pacote = resumo({nome: assinatura(dados) for nome, dados in novos.items()})
    codigo = resumo([origem, pacote, plano, estado, cfg])
    resultado = {
        "versao_local": manifesto_local.get("versao"),
        "versao_nova": manifesto.get("versao"),
        "origem": origem,
        "pacote_sha256": pacote,
        "confirmacao": codigo,
        "aplicado": a.aplicar,
        "plano": {k: v for k, v in plano.items() if k != "igual"},
        "sem_mudanca": len(plano["igual"]) + len(plano["personalizado"]),
    }
    if a.aplicar:
        if a.confirmar != codigo:
            raise ValueError("A origem, o pacote ou o plano mudou. Faça nova simulação antes de aplicar.")
        aplicar(resultado, novos, estado)
    return resultado


def main():
    ap = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    ap.add_argument("--aplicar", action="store_true")
    ap.add_argument("--confirmar", help="código de confirmação informado na simulação")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--fonte", help="pasta de distribuição local em vez do GitHub")
    a = ap.parse_args()
    if a.aplicar != (a.confirmar is not None):
        ap.error("Use --aplicar e --confirmar CODIGO juntos, depois de simular.")
    try:
        resultado = atualizar(a)
    except (OSError, ValueError, TypeError, KeyError, AttributeError, tarfile.TarError, EOFError, HTTPException) as exc:
        sys.exit(f"Atualização interrompida. {exc}")
    if a.json:
        print(json.dumps(resultado, ensure_ascii=False, indent=1))
        return
    print(f"Origem: {resultado['origem']}")
    print(f"Versão: {resultado['versao_local']} -> {resultado['versao_nova']}")
    print(f"Pacote SHA-256: {resultado['pacote_sha256']}")
    for acao, nomes in resultado["plano"].items():
        if nomes:
            print(f"\n{acao} ({len(nomes)})")
            for nome in nomes:
                print("  " + nome)
    print(f"Sem mudança: {resultado['sem_mudanca']}")
    if not a.aplicar:
        print(f"Simulação. Após revisão, repita com --aplicar --confirmar {resultado['confirmacao']}")
    else:
        print(f"Backup: {resultado['backup']}\nRevisar em: {resultado['revisar_em']}")


if __name__ == "__main__":
    main()
