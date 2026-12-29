"""Execução offline via python3 -m unittest discover -s .claude/skills/publicos-meta-ads/tests"""
import contextlib
import io
import json
import sys
import unittest
from pathlib import Path
from unittest.mock import Mock, patch
from urllib.error import HTTPError

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import graph
import publicos as p
from fontes import escolher, ids_criativo, organicos, perfil


class Publicos(unittest.TestCase):
    def setUp(self):
        controle = patch.object(graph.guia_config, "require_write")
        self.permitir = controle.start()
        self.addCleanup(controle.stop)
        self.api = Mock()
        self.tabelas = {
            "act_1/customaudiences": [],
            "act_1/promote_pages": [{"id": "2", "name": "Teste",
                                     "instagram_business_account": {"id": "3", "username": "teste"}}],
            "act_1/instagram_accounts": [{"id": "3", "username": "teste"}],
        }
        self.api.listar.side_effect = lambda rota, campos: iter(self.tabelas[rota])

    def rodar(self, *args):
        saida = io.StringIO()
        with contextlib.redirect_stdout(saida):
            p.executar(p.argumentos([args[0], "--conta", "1", *args[1:]]), self.api, self.api)
        return saida.getvalue()

    def test_ig_e_fb(self):
        for modo, tipo, evento in (("ig", "ig_business", "ig_business_profile_all"),
                                   ("fb", "page", "page_engaged")):
            item = p.engajamento(modo, "33", "todos", 30)
            self.assertEqual(item["name"], modo.upper() + " TODOS 30D")
            self.assertNotIn("subtype", item)
            regra = json.loads(item["rule"])["inclusions"]["rules"][0]
            self.assertEqual(regra["event_sources"], [{"type": tipo, "id": "33"}])
            self.assertEqual(regra["retention_seconds"], 2592000)
            self.assertEqual(regra["filter"]["filters"][0]["value"], evento)

    def test_padrao_so_simula(self):
        self.assertIn("Novos: 8", self.rodar("ig", "--ig", "@teste"))
        self.assertIn("Novos: 9", self.rodar("fb"))
        self.api.request.assert_not_called()
        self.permitir.assert_not_called()

    def test_previa_confirmada_nao_libera_conta(self):
        args = ("fb", "--janelas", "7")
        codigo = self.rodar(*args).split()[-1]
        self.permitir.side_effect = SystemExit("Escrita bloqueada")
        with self.assertRaisesRegex(SystemExit, "bloqueada"):
            self.rodar(*args, "--aplicar", codigo)
        self.permitir.assert_called_once_with("meta", "act_1")
        self.api.request.assert_not_called()

    def test_fonte_ambigua(self):
        self.tabelas["act_1/instagram_accounts"].append({"id": "4", "username": "testes"})
        with self.assertRaises(p.Erro):
            self.rodar("ig")
        self.assertEqual(perfil(self.api, "act_1", "ig", "@teste")[0], "3")
        with self.assertRaises(p.Erro):
            escolher({"2": "A", "3": "B"}, "1", "campanha")

    def test_curte_pagina(self):
        self.assertIn("Novos: 1", self.rodar("fb", "--evento", "curtidas"))
        regra = json.loads(p.engajamento("fb", "2", "curtidas", 0)["rule"])
        self.assertEqual(regra["inclusions"]["rules"][0]["retention_seconds"], 0)

    def test_bloqueios(self):
        for args in [["fb", "--evento", "curtidas", "--janelas", "10"],
                     ["ig", "--janelas", "731"], ["ig", "--janelas", ""],
                     ["video", "--videos", "1", "--retencoes", "100"],
                     ["video", "--videos", "1", "--janelas", "0"],
                     ["video", "--organico", "--min-views", "-1"]]:
            with self.subTest(args=args), self.assertRaises(p.Erro):
                self.rodar(*args)
        self.api.request.assert_not_called()

    def test_plano_vinculado_a_conta_e_fonte(self):
        args = ("fb", "--janelas", "7")
        codigo = self.rodar(*args).split()[-1]
        self.tabelas["act_1/promote_pages"][0]["id"] = "9"
        with self.assertRaisesRegex(p.Erro, "plano mudou"):
            self.rodar(*args, "--aplicar", codigo)
        self.api.request.assert_not_called()

    def test_pular_e_criar(self):
        self.tabelas["act_1/customaudiences"] = [{"name": " ig todos 7d "}]
        args = ("ig", "--janelas", "30,30,7")
        codigo = self.rodar(*args).split()[-1]
        self.api.request.return_value = {"id": "100"}
        resultado = self.rodar(*args, "--aplicar", codigo)
        self.assertIn("Criado 100", resultado)
        self.assertIn("Nomes já usados: 1", resultado)
        self.assertEqual(self.api.request.call_count, 2)
        self.api.request.assert_any_call("act_1/customaudiences", dados=p.engajamento("ig", "3", "todos", 30))
        self.api.request.assert_called_with("100", fields="operation_status")

    def test_descoberta_parcial_exige_termo_exato(self):
        self.tabelas["act_1/promote_pages"][0]["instagram_business_account"].pop("username")
        self.assertEqual(perfil(self.api, "act_1", "ig", "@teste"), ("3", "teste"))
        self.api.listar.side_effect = [[{"id": "3", "username": "teste"}], p.Erro("sem acesso")]
        with self.assertRaisesRegex(p.Erro, "Descoberta parcial"):
            perfil(self.api, "act_1", "ig", "@tes")

    def test_bloqueio_interrompe_lote(self):
        args = ("fb", "--janelas", "30,90")
        codigo = self.rodar(*args).split()[-1]
        self.api.request.side_effect = [{"id": "8"}, {"operation_status": {"code": 471}}]
        with self.assertRaisesRegex(p.Erro, "471"):
            self.rodar(*args, "--aplicar", codigo)
        self.assertEqual(self.api.request.call_count, 2)

    def test_formatos_video(self):
        for nivel, evento in zip(("3s", "10s", "15s", "25", "50", "75", "95"),
                                 ("video_watched", "video_view_10s", "video_view_15s",
                                  "video_view_25_percent", "video_view_50_percent",
                                  "video_view_75_percent", "video_completed")):
            item = p.visualizacao("Teste", {"9"}, nivel, 90)
            self.assertEqual(item["subtype"], "ENGAGEMENT")
            self.assertEqual(item["retention_days"], 90)
            self.assertEqual(json.loads(item["rule"]), [{"object_id": "9", "event_name": evento}])

    def test_campanha_com_videos_repetidos(self):
        self.tabelas["act_1/campaigns"] = [{"id": "23", "name": "Campanha teste"}]
        self.tabelas["23/ads"] = [{"creative": {"video_id": "100"}},
                                 {"creative": {"asset_feed_spec": {"videos": [{"video_id": "100"}]}}},
                                 {"creative": {"object_story_spec": {"video_data": {"video_id": "200"}}}}]
        resultado = self.rodar("video", "--campanha", "23", "--retencoes", "ThruPlay,75%,95", "--janelas", "30,7")
        self.assertIn("2 vídeos", resultado)
        self.assertIn("Novos: 6", resultado)
        self.assertEqual(ids_criativo({"object_story_spec": {"link_data": {
            "child_attachments": [{"video_id": "123"}, {"link": "x"}]}}}), {"123"})

    def test_selecao_por_ano_e_views(self):
        self.tabelas["3/media"] = [
            {"id": "5", "media_type": "VIDEO", "timestamp": "2025-10-01"},
            {"id": "6", "media_type": "VIDEO", "timestamp": "2024-10-01"},
            {"id": "7", "media_type": "IMAGE", "timestamp": "2025-10-01"}]
        self.api.request.return_value = {"data": [{"name": "views", "values": [{"value": 20}]}]}
        self.assertEqual(organicos(self.api, "3", [2025], 20), {2025: {"5"}})
        self.api.request.assert_called_once_with("5/insights", metric="views")
        with self.assertRaisesRegex(p.Erro, "Nenhum vídeo"):
            self.rodar("video", "--organico", "--anos", "2025", "--min-views", "21")

    def test_verificar_janela_antes_do_proximo_post(self):
        args = ("video", "--videos", "10,10", "--janelas", "30,90")
        codigo = self.rodar(*args).split()[-1]
        self.api.request.side_effect = [{"id": "8"}, {"retention_days": 7}]
        with self.assertRaisesRegex(p.Erro, "Janela"):
            self.rodar(*args, "--aplicar", codigo)
        self.assertEqual(self.api.request.call_count, 2)

    def test_nao_repetir_post(self):
        args = ("fb", "--janelas", "30,7")
        codigo = self.rodar(*args).split()[-1]
        self.api.request.side_effect = p.Erro("Timeout")
        with self.assertRaisesRegex(p.Erro, "Lote interrompido"):
            self.rodar(*args, "--aplicar", codigo)
        self.api.request.assert_called_once()

    def test_listagem_incompleta(self):
        self.api.listar.side_effect = p.Erro("Falha")
        with self.assertRaises(p.Erro):
            self.rodar("fb", "--aplicar", "errado")
        self.api.request.assert_not_called()

    def test_paginacao_segura(self):
        api = graph.Graph("ficticio")
        pag = {"data": [1], "paging": {"next": "https://example.org", "cursors": {"after": "A"}}}
        with patch.object(api, "request", side_effect=[pag, {"data": [2]}]) as req:
            self.assertEqual(list(api.listar("origem", "id")), [1, 2])
            req.assert_called_with("origem", fields="id", limit=50, after="A")
        with patch.object(api, "request", return_value=pag), self.assertRaises(p.Erro):
            list(api.listar("origem", "id"))

    def test_credencial_fora_da_url_e_do_erro(self):
        api = graph.Graph("ficticio")
        erro = HTTPError("url", 400, "erro", {}, io.BytesIO(b'{"error":{"code":190,"message":"ficticio"}}'))
        with patch.object(api._http, "open", side_effect=erro) as abrir, self.assertRaises(p.Erro) as ctx:
            api.request("origem", fields="id")
        self.assertNotIn("ficticio", str(ctx.exception))
        req = abrir.call_args.args[0]
        self.assertNotIn("ficticio", req.full_url)
        self.assertEqual(req.get_header("Authorization"), "Bearer ficticio")
