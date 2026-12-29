"""Arquivos locais do GUIA. Execute sem argumentos para criar os que faltam."""
import os
import re
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ENV_PATH = ROOT / ".env"
ACCOUNTS = ROOT / "contas.md"
GOOGLE = ("GOOGLE_ADS_CLIENT_ID", "GOOGLE_ADS_CLIENT_SECRET", "GOOGLE_ADS_REFRESH_TOKEN",
          "GOOGLE_ADS_DEVELOPER_TOKEN", "GOOGLE_ADS_LOGIN_CUSTOMER_ID", "GOOGLE_ADS_CUSTOMER_ID")
META = ("META_ADS_TOKEN", "META_APP_ID", "META_AD_ACCOUNT_ID")
VIDEO = ("META_TOKEN", "META_INSIGHTS_TOKEN")
TRACKING = ("GOOGLE_ADS_CLIENT_ID", "GOOGLE_ADS_CLIENT_SECRET", "GA4_REFRESH_TOKEN", "GTM_REFRESH_TOKEN")
TOKEN_KEYS = {"META_TOKEN", "GOOGLE_ADS_REFRESH_TOKEN", "GA4_REFRESH_TOKEN", "GTM_REFRESH_TOKEN"}
WRITE_KEYS = {"meta": "GUIA_META_WRITE_ACCOUNT_ID", "google": "GUIA_GOOGLE_WRITE_CUSTOMER_ID"}
LINE = re.compile(r"^\s*(?:export\s+)?([A-Za-z_]\w*)\s*=\s*(.*)$")


def _arquivo_local(path):
    if path.is_symlink() or (path.exists() and (not path.is_file() or path.stat().st_nlink != 1)):
        raise SystemExit(f"Use um arquivo local regular em {path.name}, sem links.")


def initialize():
    for path, model in ((ENV_PATH, ".env.example"), (ACCOUNTS, "contas.example.md")):
        _arquivo_local(path)
        if path.exists():
            if os.name == "posix":
                path.chmod(0o600)
            continue
        data = (ROOT / model).read_bytes()
        try:
            fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        except FileExistsError:
            continue
        with os.fdopen(fd, "wb") as out:
            out.write(data)


def _entradas(keys):
    _arquivo_local(ENV_PATH)
    if ENV_PATH.is_file():
        for line in ENV_PATH.read_text(encoding="utf-8-sig").splitlines():
            match = LINE.match(line)
            if match and match[1] in keys:
                value = match[2].strip()
                if value[:1] in ('"', "'") and value[-1:] == value[:1]:
                    value = value[1:-1]
                yield match[1], value


def values(keys):
    """Só expõe as chaves da integração. Variáveis explícitas têm prioridade."""
    result = {k: v for k, v in _entradas(keys) if v}
    result.update({key: os.environ[key] for key in keys if os.environ.get(key)})
    return result


def require_write(platform, account_id):
    """Confere o ID explícito e uma restrição opcional do dono a uma conta específica."""
    key = WRITE_KEYS[platform]
    # Apenas o arquivo local pode definir o limite. Variáveis do shell não o substituem.
    grants = [v for _, v in _entradas({key})]
    pattern = r"(?:act_)?([1-9][0-9]*)" if platform == "meta" else r"([0-9]{10})"
    target = re.fullmatch(pattern, str(account_id))
    if not target:
        raise SystemExit("Informe explicitamente um ID válido de conta para esta operação.")
    if not grants or grants == [""]:
        return
    grant = re.fullmatch(pattern, grants[0]) if len(grants) == 1 else None
    if not grant or grant[1] != target[1]:
        raise SystemExit(
            f"A conta não corresponde à restrição de escrita ou há valores inválidos. "
            f"Peça ao dono que confira {key} no editor."
        )


def load(keys):
    os.environ.update(values(keys))
    return str(ENV_PATH) if ENV_PATH.is_file() else None


def save_token(key, value):
    """Atualiza só a chave autorizada e substitui o arquivo de forma atômica."""
    if key not in TOKEN_KEYS or not value or any(c in value for c in '\r\n"'):
        raise ValueError("Chave ou token inválido")
    initialize()
    lines = ENV_PATH.read_text(encoding="utf-8").splitlines(keepends=True)
    entry = f'{key}="{value}"\n'
    found = False
    for i, line in enumerate(lines):
        match = LINE.match(line)
        if match and match[1] == key:
            lines[i] = entry
            found = True
    if not found:
        if lines and not lines[-1].endswith("\n"):
            lines.append("\n")
        lines.append(entry)
    fd, name = tempfile.mkstemp(dir=ROOT, prefix=".guia-", suffix=".env")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as out:
            out.writelines(lines)
        os.replace(name, ENV_PATH)
    finally:
        Path(name).unlink(missing_ok=True)


if __name__ == "__main__":
    initialize()
    print("Arquivos locais prontos na raiz do GUIA. Arquivos existentes preservados.")
