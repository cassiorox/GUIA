"""Testes sem rede. Todas as cópias de atualização são temporárias."""
import io
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tarfile
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import atualizar as kit


def gravar(base, rel, dados):
    arquivo = base / rel
    arquivo.parent.mkdir(parents=True, exist_ok=True)
    arquivo.write_bytes(dados)
    return arquivo


def manifesto(base, itens, versao="inicial"):
    dados = {"atual": sorted(itens), "versao": versao,
             "arquivos": {n: [kit.blob_sha(d)] for n, d in itens.items()}}
    return gravar(base, kit.MANIFESTO, json.dumps(dados).encode())


def pacote(*nomes, tipo=tarfile.REGTYPE):
    bruto = io.BytesIO()
    with tarfile.open(fileobj=bruto, mode="w:gz") as t:
        for nome in nomes:
            entrada = tarfile.TarInfo("GUIA-123/" + nome)
            entrada.type = tipo
            entrada.size = 1
            t.addfile(entrada, io.BytesIO(b"x"))
    return bruto.getvalue()


class Atualizador(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.raiz = Path(temp.name) / "instalado"
        self.fonte = Path(temp.name) / "distribuicao"
        self.fonte.mkdir()
        self.script = self.raiz / ".kit" / "atualizar.py"
        self.script.parent.mkdir(parents=True)
        shutil.copyfile(kit.__file__, self.script)
        self.original = gravar(self.raiz, "exemplo.md", b"primeira")
        manifesto(self.raiz, {"exemplo.md": b"primeira"})
        self.futuro = gravar(self.fonte, "exemplo.md", b"segunda")

    def cli(self, *extras, recusar=False):
        args = [sys.executable, self.script, "--json", "--fonte", self.fonte, *extras]
        resultado = subprocess.run(args, capture_output=True, text=True)
        if recusar:
            self.assertNotEqual(resultado.returncode, 0)
            self.assertNotIn("Traceback", resultado.stderr)
            return resultado.stderr
        self.assertEqual(resultado.returncode, 0, resultado.stderr)
        return json.loads(resultado.stdout)

    def aplicar(self, simulacao, recusar=False):
        return self.cli("--aplicar", "--confirmar", simulacao["confirmacao"], recusar=recusar)

    def test_aplicar_exige_previa_e_confirma_o_pacote(self):
        self.cli("--aplicar", recusar=True)
        previa = self.cli()
        self.assertEqual(previa["plano"]["atualizar"], ["exemplo.md"])
        self.assertEqual(self.original.read_bytes(), b"primeira")
        self.assertFalse((self.raiz / kit.REGISTRO).exists())
        self.futuro.write_bytes(b"outra")
        self.assertIn("mudou", self.aplicar(previa, recusar=True))
        self.assertEqual(self.original.read_bytes(), b"primeira")
        resultado = self.aplicar(self.cli())
        self.assertEqual(self.original.read_bytes(), b"outra")
        self.assertEqual((self.raiz / resultado["backup"] / "exemplo.md").read_bytes(), b"primeira")

    def test_estado_local_muda_mesmo_quando_plano_tem_mesma_categoria(self):
        self.original.write_bytes(b"personalizado 1")
        previa = self.cli()
        self.original.write_bytes(b"personalizado 2")
        self.assertEqual(previa["plano"], self.cli()["plano"])
        self.aplicar(previa, recusar=True)
        self.assertEqual(self.original.read_bytes(), b"personalizado 2")

    def test_protecoes_locais_e_remotas(self):
        local = gravar(self.raiz, kit.CONFIG, b'{"protegidos":["extra/**"],"excecoes":[]}')
        gravar(self.fonte, kit.CONFIG, b'{"protegidos":[],"excecoes":["**"]}')
        regras = gravar(self.raiz, kit.PROTECOES, b"anotacao.md\n")
        gravar(self.fonte, kit.PROTECOES, b"")
        caminhos = ["extra/a", "anotacao.md", "_contexto/a", "CLIENTES/a", "dados/a",
                    "marca/a", "propostas/a", "relatorios/a", ".env.local", "contas.md",
                    ".env~", "contas.md.bak", "backup.bundle", "historico.md", "historico.md.bak",
                    ".kit/base/x", ".kit/revisar/x", ".git/config", ".agents/skills/x",
                    ".claude/settings.json", "mcp/adc.json"]
        for nome in caminhos:
            gravar(self.raiz, nome, b"teste")
            gravar(self.fonte, nome, b"pacote")
        self.aplicar(self.cli())
        self.assertEqual(regras.read_bytes(), b"anotacao.md\n")
        self.assertIn(b"extra", local.read_bytes())
        for nome in caminhos:
            self.assertEqual((self.raiz / nome).read_bytes(), b"teste", nome)

    def test_revisoes_acumulam_por_lote_e_base_e_preservada(self):
        anterior = gravar(self.raiz, ".kit/revisar/exemplo.md", b"anterior")
        self.original.write_bytes(b"meu")
        a = self.aplicar(self.cli())
        self.futuro.write_bytes(b"terceira")
        b = self.aplicar(self.cli())
        self.assertEqual(anterior.read_bytes(), b"anterior")
        self.assertNotEqual(a["revisar_em"], b["revisar_em"])
        for lote, dados in ((a,b"segunda"), (b,b"terceira")):
            self.assertEqual((self.raiz / lote["revisar_em"] / "exemplo.md").read_bytes(), dados)
        self.assertEqual(self.original.read_bytes(), b"meu")
        gravar(self.raiz, ".kit/base/exemplo.md", b"terceira")
        self.assertEqual(self.cli()["plano"]["personalizado"], ["exemplo.md"])

    def test_manifesto_novo_nao_autoriza_sobrescrever_customizacao(self):
        self.original.write_bytes(b"meu")
        caminho = manifesto(self.fonte, {"exemplo.md": b"segunda"})
        dados = json.loads(caminho.read_text())
        dados["arquivos"]["exemplo.md"].append(kit.blob_sha(b"meu"))
        caminho.write_text(json.dumps(dados))
        self.assertEqual(self.aplicar(self.cli())["plano"]["revisar"], ["exemplo.md"])
        self.assertEqual(self.cli()["plano"]["revisar"], ["exemplo.md"])
        self.futuro.write_bytes(b"mudou")
        self.assertIn("manifesto", self.cli(recusar=True))

    def test_arquivos_apagados_e_removidos(self):
        manifesto(self.raiz, {"exemplo.md": b"primeira", "apagado.md": b"antigo"})
        self.futuro.rename(self.fonte / "apagado.md")
        novo = gravar(self.fonte, "novo.md", b"novo")
        resultado = self.aplicar(self.cli())
        self.assertEqual(resultado["plano"]["removido"], ["exemplo.md"])
        self.assertEqual(resultado["plano"]["apagado"], ["apagado.md"])
        self.assertEqual(self.original.read_bytes(), b"primeira")
        self.assertFalse((self.raiz / "apagado.md").exists())
        self.assertEqual((self.raiz / novo.name).read_bytes(), b"novo")

    @unittest.skipIf(os.name == "nt", "A criação de links no Windows pode exigir privilégio")
    def test_rejeita_links_na_origem_destino_backup_revisao_e_registro(self):
        fora = self.raiz.parent / "fora"
        fora.mkdir()
        for rel in (".kit/backup", ".kit/revisar", kit.REGISTRO, "pasta", kit.PROTECOES):
            with self.subTest(rel=rel):
                self.original.write_bytes(b"meu" if rel == ".kit/revisar" else b"primeira")
                gravar(self.fonte, "pasta/arquivo.md", b"pacote")
                antes = self.cli()
                local = self.raiz / rel
                local.symlink_to(fora)
                self.aplicar(antes, recusar=True)
                self.assertEqual(list(fora.iterdir()), [])
                self.assertFalse((self.raiz / "pasta/arquivo.md").exists())
                local.unlink()
        (self.fonte / "link").symlink_to(self.original)
        self.cli(recusar=True)

    def test_recusa_atalhos_e_caminhos_nao_portaveis(self):
        for nome in ("../fora", "/fora", "C:/fora", "a\\b", "COM1", "a.", ".git/config", ".env.local"):
            with self.subTest(nome=nome), self.assertRaises(ValueError):
                kit.ler_tar(pacote(nome))
        for tipo in (tarfile.SYMTYPE, tarfile.LNKTYPE, tarfile.FIFOTYPE):
            with self.subTest(tipo=tipo), self.assertRaises(ValueError):
                kit.ler_tar(pacote("link", tipo=tipo))
        for arquivos in ({"A": b"1", "a": b"2"}, {"A": b"1", "a/b": b"2"}):
            with self.assertRaises(ValueError):
                kit.conferir_pacote(arquivos, False)

    def test_baixa_revisao_fixa_e_exige_manifesto_remoto(self):
        sha = "b" * 40
        retornos = [io.BytesIO(sha.encode()), io.BytesIO(pacote("exemplo.md"))]
        with patch.object(kit.urllib.request, "urlopen", side_effect=retornos) as abrir:
            novos, origem = kit.baixar("exemplo/GUIA", "main")
        self.assertTrue(abrir.call_args.args[0].endswith("/" + sha))
        self.assertTrue(origem.endswith("/" + sha))
        with self.assertRaises(ValueError):
            kit.conferir_pacote(novos, True)


if __name__ == "__main__":
    unittest.main()
