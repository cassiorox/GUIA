"""Inventários locais com dados fictícios, sem APIs."""
import os
import tempfile
import unittest
from pathlib import Path
import sys
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import contas
import guia_config as cfg


class Listagens(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        raiz = Path(temp.name)
        self.arquivo = raiz / "contas.md"
        (raiz / ".env.example").write_text("")
        (raiz / "contas.example.md").write_text("# Contas\n")
        locais = patch.multiple(cfg, ROOT=raiz, ENV_PATH=raiz / ".env", ACCOUNTS=self.arquivo)
        locais.start()
        self.addCleanup(locais.stop)
        self.meta = {"account_id": "11", "name": "Teste", "account_status": 1, "currency": "BRL"}
        self.google = {"id": "1234567890", "manager": True, "descriptive_name": "Agência",
                       "status": "ENABLED"}

    def test_raiz_e_repeticao(self):
        pasta = self.arquivo.parent / "subpasta"
        pasta.mkdir()
        self.addCleanup(os.chdir, Path.cwd())
        os.chdir(pasta)
        contas.salvar_meta([self.meta, self.meta])
        contas.salvar_google([self.google])
        original = self.arquivo.read_text()
        self.assertTrue(original.startswith("# Contas\n"))
        self.assertEqual(original.count("act_11"), 1)
        self.assertIn("1234567890 | MCC | Ativa", original)
        contas.salvar_meta([self.meta])
        self.assertEqual(self.arquivo.read_text(), original)
        self.assertFalse(list(pasta.iterdir()))
        if os.name == "posix":
            self.assertEqual(self.arquivo.stat().st_mode & 0o777, 0o600)

    def test_preserva_outros_blocos_e_notas(self):
        self.arquivo.write_bytes(b"## Cliente\r\nNotas\r\n")
        contas.salvar_google([self.google])
        inicial = self.arquivo.read_bytes()
        contas.salvar_meta([self.meta])
        with self.arquivo.open("ab") as f:
            f.write(b"\r\n## Outro cliente\r\n")
        contas.salvar_meta([dict(self.meta, name="Novo | nome\n<!-- GUIA:fim:Meta Ads -->")])
        final = self.arquivo.read_bytes()
        self.assertTrue(final.startswith(inicial))
        self.assertTrue(final.endswith(b"## Outro cliente\r\n"))
        self.assertNotIn(b"Teste", final)
        self.assertIn(b"Novo &#124; nome", final)
        self.assertEqual(final.count(b"<!-- GUIA:fim:Meta Ads -->"), 1)

    def test_erro_nao_apaga_listas(self):
        contas.salvar_meta([self.meta])
        anterior = self.arquivo.read_bytes()
        for dados in ([], [{"id": "errado"}]):
            with self.assertRaises(SystemExit):
                contas.salvar_meta(dados)
            self.assertEqual(self.arquivo.read_bytes(), anterior)
        corrompido = anterior + b"<!-- GUIA:inicio:Meta Ads -->"
        self.arquivo.write_bytes(corrompido)
        with self.assertRaises(SystemExit):
            contas.salvar_meta([self.meta])
        self.assertEqual(self.arquivo.read_bytes(), corrompido)
        self.assertFalse(list(self.arquivo.parent.glob("contas.md.*")))

    @unittest.skipUnless(os.name == "posix", "links POSIX")
    def test_recusa_link(self):
        modelo = self.arquivo.parent / "contas.example.md"
        self.arquivo.symlink_to(modelo)
        with self.assertRaises(SystemExit):
            contas.salvar_google([self.google])
        self.assertEqual(modelo.read_text(), "# Contas\n")
