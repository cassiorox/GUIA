"""Somente arquivos temporários e credenciais fictícias. Não inicia integrações."""
from contextlib import redirect_stdout
import importlib.util
import io
import json
import os
from pathlib import Path
import stat
import sys
import tempfile
import unittest
from unittest.mock import patch

KIT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(KIT))
import guia_config as cfg

spec = importlib.util.spec_from_file_location(
    "adc", KIT.parent / ".claude" / "skills" / "google-ads" / "mcp" / "criar-adc.py")
adc = importlib.util.module_from_spec(spec)
spec.loader.exec_module(adc)


class ConfigTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.env = self.root / ".env"
        self.contas = self.root / "contas.md"
        locais = patch.multiple(cfg, ROOT=self.root, ENV_PATH=self.env, ACCOUNTS=self.contas)
        locais.start()
        self.addCleanup(locais.stop)
        for nome in (".env.example", "contas.example.md"):
            (self.root / nome).write_text("", encoding="utf8")

    def test_conta_explicita_sem_limite_opcional(self):
        cfg.require_write("meta", "act_42")
        self.env.write_text("GUIA_META_WRITE_ACCOUNT_ID=\nGUIA_GOOGLE_WRITE_CUSTOMER_ID=\n")
        cfg.require_write("google", "1234567890")
        cfg.require_write("meta", "42")
        with self.assertRaises(SystemExit):
            cfg.require_write("meta", None)
        with self.assertRaises(SystemExit):
            cfg.require_write("google", "abc")

    def test_shell_nao_sobrescreve_restricao(self):
        with patch.dict(os.environ, {"GUIA_META_WRITE_ACCOUNT_ID": "act_42"}):
            self.env.write_text("GUIA_META_WRITE_ACCOUNT_ID=act_43\n")
            with self.assertRaises(SystemExit):
                cfg.require_write("meta", "act_42")
            cfg.require_write("meta", "act_43")

    def test_permissao_exata_e_reversivel(self):
        self.env.write_text('GUIA_META_WRITE_ACCOUNT_ID="act_42"\nGUIA_GOOGLE_WRITE_CUSTOMER_ID=1234567890\n')
        for conta in ("42", "act_42"):
            cfg.require_write("meta", conta)
        cfg.require_write("google", "1234567890")
        for nome, conta in [("meta", "act_43"), ("google", "1234567891"), ("meta", "1234567890")]:
            with self.assertRaises(SystemExit):
                cfg.require_write(nome, conta)
        self.env.write_text("GUIA_META_WRITE_ACCOUNT_ID=\n")
        cfg.require_write("meta", "43")

    def test_recusa_permissao_ambigua(self):
        for valor in ("*", "1,2", "1\nGUIA_META_WRITE_ACCOUNT_ID=1", "1\nGUIA_META_WRITE_ACCOUNT_ID="):
            self.env.write_text("GUIA_META_WRITE_ACCOUNT_ID=" + valor)
            with self.assertRaises(SystemExit):
                cfg.require_write("meta", "1")

    @unittest.skipUnless(os.name=="posix", "permissões POSIX")
    def test_recusa_links(self):
        outro = self.root / "outro"
        outro.write_text("GUIA_META_WRITE_ACCOUNT_ID=1")
        for criar in (os.symlink, os.link):
            criar(outro, self.env)
            for func, args in ((cfg.initialize, ()), (cfg.require_write, ("meta", "1"))):
                with self.assertRaises(SystemExit):
                    func(*args)
            self.env.unlink()

    def test_inicializacao_preserva_arquivos_e_permissoes(self):
        self.env.write_text("GUIA_META_WRITE_ACCOUNT_ID=17")
        self.contas.write_text("cliente fictício")
        cfg.initialize()
        cfg.require_write("meta", "17")
        self.assertEqual(self.contas.read_text(), "cliente fictício")
        if os.name == "posix":
            for path in (self.contas, self.env):
                self.assertEqual(stat.S_IMODE(path.stat().st_mode), 0o600)

    def test_adc_temporario(self):
        fake = {k: "ficticio" for k in adc.OBRIGATORIAS}
        fake[adc.MCC] = "1234567890"
        arquivos = []
        def validar(*args, env, cwd):
            path = Path(env["GOOGLE_APPLICATION_CREDENTIALS"])
            arquivos.append(path)
            self.assertEqual(path.parent, Path(cwd))
            self.assertEqual(json.loads(path.read_text())["type"], "authorized_user")
            self.assertNotIn("META_ADS_TOKEN", env)
            self.assertNotIn("GOOGLE_ADS_REFRESH_TOKEN", env)
            self.assertEqual(env[adc.MCC], fake[adc.MCC])
            if os.name == "posix":
                self.assertEqual(stat.S_IMODE(path.stat().st_mode), 0o600)
            raise OSError("início interrompido")
        with patch.object(adc, "SERVIDOR", Path(sys.executable)), patch.dict(
            os.environ, {"META_ADS_TOKEN":"ficticio", **fake}
        ), patch.object(adc.subprocess, "Popen", side_effect=validar):
            with self.assertRaises(OSError):
                adc.iniciar(fake, [])
        self.assertEqual(len(arquivos), 1)
        self.assertFalse(arquivos[0].parent.exists())

    def test_verificacao_adc_nao_grava(self):
        saida = io.StringIO()
        with patch.object(adc, "credenciais", return_value={}), patch.object(
            adc, "iniciar"
        ) as iniciar, patch.object(sys, "argv", ["criar-adc.py"]), redirect_stdout(saida):
            self.assertEqual(adc.main(), 0)
            iniciar.assert_not_called()

    def test_mcp_limpa_temporario_ao_encerrar(self):
        # Um processo local inofensivo representa o servidor e não acessa a rede.
        with patch.object(adc, "SERVIDOR", Path(sys.executable)), patch.object(
            adc.tempfile, "tempdir", str(self.root)
        ), patch.dict(os.environ, {"META_ADS_TOKEN": "ficticio"}):
            fake = {k: "ficticio" for k in adc.OBRIGATORIAS}
            rc = adc.iniciar(fake, ["-I", "-c",
                "import os, pathlib; "
                "assert pathlib.Path(os.environ['GOOGLE_APPLICATION_CREDENTIALS']).is_file(); "
                "assert 'META_ADS_TOKEN' not in os.environ"])
        self.assertEqual(rc, 0)
        self.assertFalse(list(self.root.glob("guia-google-*")))


if __name__ == "__main__":
    unittest.main()
