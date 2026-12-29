"""Valida a configuração ou executa o MCP local com ADC temporário e privado."""
import argparse
import json
import os
from pathlib import Path
import signal
import subprocess
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[4] / ".kit"))
import guia_config as config

OBRIGATORIAS = ("GOOGLE_ADS_CLIENT_ID", "GOOGLE_ADS_CLIENT_SECRET", "GOOGLE_ADS_REFRESH_TOKEN")
MCC = "GOOGLE_ADS_LOGIN_CUSTOMER_ID"
PROJETO = "GOOGLE_CLOUD_PROJECT"
SERVIDOR = Path.home() / ".local" / "bin" / "google-ads-mcp"


def credenciais():
    env = config.values((*OBRIGATORIAS, MCC, PROJETO))
    faltando = [k for k in OBRIGATORIAS if not env.get(k)]
    if faltando:
        raise SystemExit("Configure no editor ou pelo OAuth do Google Ads: " + ", ".join(faltando))
    return env


def iniciar(env, args):
    if not SERVIDOR.is_file():
        raise SystemExit("Verifique a instalação local do servidor MCP do Google Ads.")
    # O processo não recebe outras variáveis de integrações ou segredos do shell.
    sistema = ("PATH", "HOME", "LANG", "LC_ALL", "TMPDIR", "TMP", "TEMP", "SystemRoot",
               "USERPROFILE", "APPDATA", "LOCALAPPDATA", "SSL_CERT_FILE", "SSL_CERT_DIR")
    contexto = {k: os.environ[k] for k in sistema if k in os.environ}
    for chave in (MCC, PROJETO):
        if env.get(chave):
            contexto[chave] = env[chave]
    with tempfile.TemporaryDirectory(prefix="guia-google-") as pasta:
        path = Path(pasta) / "adc.json"
        adc = dict(zip(("client_id", "client_secret", "refresh_token"), (env[k] for k in OBRIGATORIAS)))
        adc["type"] = "authorized_user"
        fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        with os.fdopen(fd, "w", encoding="utf-8") as destino:
            json.dump(adc, destino)
        contexto["GOOGLE_APPLICATION_CREDENTIALS"] = str(path)
        # Encaminha encerramento sem perder a limpeza do diretório temporário.
        processo = subprocess.Popen([str(SERVIDOR), *args], cwd=pasta, env=contexto)
        anterior = signal.signal(signal.SIGTERM, lambda *_: processo.terminate())
        try:
            return processo.wait()
        finally:
            signal.signal(signal.SIGTERM, anterior)
            if processo.poll() is None:
                processo.terminate()
                try:
                    processo.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    processo.kill()
                    processo.wait()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--servidor", action="store_true", help="Iniciar o servidor local por stdio")
    args = parser.parse_args()
    env = credenciais()
    if args.servidor:
        return iniciar(env, [])
    print("Campos de autenticação presentes. Nenhuma conexão ou cópia criada.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
