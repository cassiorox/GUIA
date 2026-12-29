"""Segurança da CLI Google Ads com mensagens reais do SDK, sem rede ou dados locais."""
import contextlib
import io
import json
import sys
import unittest
from pathlib import Path
from unittest.mock import MagicMock, patch

from google.ads.googleads.client import GoogleAdsClient
from google.auth.credentials import AnonymousCredentials

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import create
import delete
import lib
import setup
import update

CID = "1234567890"
CAMPAIGN = f"customers/{CID}/campaigns/42"
BUDGET = f"customers/{CID}/campaignBudgets/81"


class Changes(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.client = GoogleAdsClient(
            credentials=AnonymousCredentials(), version=lib.API_VERSION, use_proto_plus=True)
        cls.service = cls.client.get_service("GoogleAdsService")

    def setUp(self):
        for context in (
            patch.object(lib, "_client", self.client),
            patch.object(self.client, "get_service", return_value=self.service),
            patch.object(lib.config, "values", side_effect=AssertionError("Leitura local proibida")),
        ):
            context.start()
            self.addCleanup(context.stop)
        for target, method in ((lib.config, "require_write"), (self.service, "search"), (self.service, "mutate")):
            context = patch.object(target, method)
            setattr(self, method, context.start())
            self.addCleanup(context.stop)

    def row(self):
        row = self.client.get_type("GoogleAdsRow")
        row.customer.id = int(CID)
        row.customer.descriptive_name = "Conta fictícia"
        row.customer.currency_code = "BRL"
        return row

    def campaign(self, amount=20_000_000, status="PAUSED"):
        row = self.row()
        row.campaign.id = 42
        row.campaign.resource_name = CAMPAIGN
        row.campaign.campaign_budget = BUDGET
        row.campaign.name = "Campanha fictícia"
        row.campaign.status = status
        row.campaign_budget.resource_name = BUDGET
        row.campaign_budget.amount_micros = amount
        row.campaign_budget.period = "DAILY"
        row.campaign_budget.explicitly_shared = False
        row.campaign_budget.reference_count = 1
        return row

    def response(self, *pairs):
        response = self.client.get_type("MutateGoogleAdsResponse")
        response.mutate_operation_responses.extend([
            {k + "_result": {"resource_name": resource}} for k, resource in pairs])
        self.mutate.return_value = response

    def call(self, module, *args):
        parsed = module.build_parser().parse_args([args[0], "--customer-id", CID, *args[1:]])
        self.stdout, self.stderr = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(self.stdout), contextlib.redirect_stderr(self.stderr):
            parsed.func(parsed)
        return json.loads(self.stdout.getvalue())

    def test_preview_apply_budget_and_status(self):
        args = ["campaign", "--campaign-id", "42", "--budget", "5000", "--status", "ENABLED"]
        before = self.campaign()
        after = self.campaign(50_000_000, "ENABLED")
        self.search.side_effect = [[before], [before], [before], [before], [after], [after]]
        preview = self.call(update, *args)
        self.mutate.assert_not_called()
        self.require_write.assert_not_called()
        self.assertEqual(preview["status"], "preview")
        self.assertEqual(preview["plan"]["current"]["customer"]["currency_code"], "BRL")
        self.assertEqual(preview["plan"]["current"]["campaign_budget"]["amount"], 20)
        self.assertEqual(preview["plan"]["requested"]["amount"], 50)
        self.assertEqual(preview["plan"]["affected_campaigns"][0]["id"], "42")
        self.response(("campaign_budget", BUDGET), ("campaign", CAMPAIGN))
        result = self.call(update, *args, "--aplicar", preview["apply_code"])
        self.require_write.assert_called_once_with("google", CID)
        self.mutate.assert_called_once()
        self.assertIsNone(self.mutate.call_args.kwargs["retry"])
        request = self.mutate.call_args.kwargs["request"]
        self.assertFalse(request.partial_failure)
        budget, campaign = request.mutate_operations
        self.assertEqual(budget.campaign_budget_operation.update.amount_micros, 50_000_000)
        self.assertEqual(list(budget.campaign_budget_operation.update_mask.paths), ["amount_micros"])
        self.assertEqual(campaign.campaign_operation.update.status.name, "ENABLED")
        self.assertEqual(list(campaign.campaign_operation.update_mask.paths), ["status"])
        self.assertTrue(result["budget_updated"])
        self.assertEqual(self.search.call_count, 6)

    def test_disallow_incomplete_or_shared_budgets(self):
        args = ["campaign", "--campaign-id", "42", "--budget", "3500"]
        missing = self.campaign()
        del missing.campaign.campaign_budget
        other = self.campaign()
        other.customer.id = 1234567891
        shared = self.campaign()
        shared.campaign_budget.explicitly_shared = True
        multiple = self.campaign()
        multiple.campaign_budget.reference_count = 2
        lifetime = self.campaign()
        lifetime.campaign_budget.period = "CUSTOM_PERIOD"
        another = self.campaign()
        another.campaign.id = 99
        for rows in [[[]], [[missing]], [[other]], [[lifetime]], [[shared], [shared]],
                     [[multiple], [multiple]], [[self.campaign()], [self.campaign(), another]]]:
            with self.subTest(rows=rows), self.assertRaises(SystemExit):
                self.search.side_effect = rows
                self.call(update, *args)
            self.assertNotIn("budget_updated", self.stdout.getvalue())
        self.assertEqual(len(json.loads(self.stdout.getvalue())["affected_campaigns"]), 2)
        self.mutate.assert_not_called()

    def test_readback_required_and_no_retry(self):
        args = ["campaign", "--campaign-id", "42", "--budget", "3500"]
        self.search.return_value = [self.campaign()]
        preview = self.call(update, *args)
        self.response(("campaign_budget", BUDGET))
        with self.assertRaises(SystemExit):
            self.call(update, *args, "--apply", preview["apply_code"])
        self.assertNotIn("budget_updated", self.stdout.getvalue())
        self.assertIn("não confirmada", self.stderr.getvalue())
        self.mutate.assert_called_once()
        self.mutate.reset_mock()
        self.mutate.side_effect = TimeoutError("privado")
        with self.assertRaises(SystemExit):
            self.call(update, *args, "--apply", preview["apply_code"])
        self.assertNotIn("privado", self.stderr.getvalue())
        self.mutate.assert_called_once()

    def test_changed_plan_or_restricted_account(self):
        args = ["campaign", "--campaign-id", "42", "--budget", "3500"]
        self.search.return_value = [self.campaign()]
        code = self.call(update, *args)["apply_code"]
        for row, value in [(self.campaign(22_000_000), "3500"), (self.campaign(), "3600")]:
            self.search.return_value = [row]
            with self.assertRaises(SystemExit):
                self.call(update, *args[:-1], value, "--apply", code)
            self.assertIn("plano alterado", self.stderr.getvalue())
        self.require_write.side_effect = SystemExit("bloqueada")
        with self.assertRaisesRegex(SystemExit, "bloqueada"):
            self.call(update, *args, "--apply", code)
        self.mutate.assert_not_called()

    def test_require_explicit_ids_valid_limits(self):
        for module, args in (
            (update, ["campaign", "--campaign-id", "42", "--budget", "500"]),
            (create, ["ad-group", "--name", "A", "--campaign-id", "42"]),
            (delete, ["keyword", "--ad-group-id", "3", "--keyword-id", "4"]),
            (update, ["ad", "--customer-id", "123", "--ad-group-id", "1", "--ad-id", "3"]),
            (update, ["campaign", "--customer-id", CID, "--campaign-id", "42 OR 1", "--status", "PAUSED"]),
            (update, ["campaign", "--customer-id", CID, "--campaign-id", "42", "--budget", "0"]),
            (update, ["campaign", "--customer-id", CID, "--campaign-id", "42", "--status", "REMOVED"]),
            (delete, ["negative", "--customer-id", CID, "--level", "erro", "--parent-id", "2", "--criterion-id", "3"]),
        ):
            with self.subTest(args=args), contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
                module.build_parser().parse_args(args)
        self.search.assert_not_called()
        self.mutate.assert_not_called()

    def test_remove_campaign_and_group_only_after_dedicated_preview(self):
        group = self.row()
        group.ad_group.resource_name = f"customers/{CID}/adGroups/94"
        group.ad_group.status = "PAUSED"
        for args, row, kind, resource in (
            (["campaign", "--campaign-id", "42"], self.campaign(), "campaign", CAMPAIGN),
            (["ad-group", "--ad-group-id", "94"], group, "ad_group", group.ad_group.resource_name),
        ):
            with self.subTest(kind=kind):
                self.mutate.reset_mock()
                self.search.return_value = [row]
                preview = self.call(delete, *args)
                self.assertIn("impact", preview["plan"])
                self.mutate.assert_not_called()
                self.response((kind, resource))
                self.call(delete, *args, "--aplicar", preview["apply_code"])
                self.mutate.assert_called_once()
                op = self.mutate.call_args.kwargs["request"].mutate_operations[0]
                self.assertEqual(getattr(op, kind + "_operation").remove, resource)

    def test_delete_only_confirmed_negative_keyword(self):
        args = ["negative", "--level", "campaign", "--parent-id", "42", "--criterion-id", "9"]
        row = self.row()
        resource = f"customers/{CID}/campaignCriteria/42~9"
        row.campaign_criterion.resource_name = resource
        row.campaign_criterion.status = "ENABLED"
        row.campaign_criterion.type_ = "KEYWORD"
        row.campaign_criterion.negative = False
        self.search.return_value = [row]
        with self.assertRaises(SystemExit):
            self.call(delete, *args)
        row.campaign_criterion.negative = True
        preview = self.call(delete, *args)
        self.mutate.assert_not_called()
        self.response(("campaign_criterion", resource))
        result = self.call(delete, *args, "--apply", preview["apply_code"])
        self.assertEqual(result["status"], "removed")
        self.require_write.assert_called_once_with("google", CID)
        self.mutate.assert_called_once()
        op = self.mutate.call_args.kwargs["request"].mutate_operations[0]
        self.assertEqual(op.campaign_criterion_operation.remove, resource)

    def test_all_creators_preview_and_block_other_accounts(self):
        self.search.return_value = [self.row()]
        self.require_write.side_effect = SystemExit("bloqueada")
        for args in (
            ["campaign", "--name", "A", "--budget", "500", "--eu-political-ads", "no"],
            ["ad-group", "--name", "A", "--campaign-id", "1"],
            ["rsa", "--ad-group-id", "1", "--headlines", "A|B|C", "--descriptions", "A|B", "--url", "https://example.org/?s=privado"],
            ["keyword", "--ad-group-id", "1", "--text", "privado"],
            ["negative", "--campaign-id", "1", "--text", "privado"],
            ["sitelink", "--campaign-id", "1", "--text", "privado", "--url", "https://example.org/"],
            ["callout", "--campaign-id", "1", "--text", "privado"],
        ):
            with self.subTest(args=args):
                preview = self.call(create, *args)
                self.assertEqual(preview["status"], "preview")
                self.assertNotIn("privado", self.stdout.getvalue())
                with self.assertRaisesRegex(SystemExit, "bloqueada"):
                    self.call(create, *args, "--aplicar", preview["apply_code"])
        self.mutate.assert_not_called()

    def test_group_cpc_is_exact_and_rechecked(self):
        args = ["ad-group", "--ad-group-id", "12", "--cpc-bid", "1.000001"]
        resource = f"customers/{CID}/adGroups/12"
        before, after = self.row(), self.row()
        for row, value in ((before, 500_000), (after, 1_000_001)):
            row.ad_group.resource_name = resource
            row.ad_group.status = "ENABLED"
            row.ad_group.cpc_bid_micros = value
        self.search.side_effect = [[before], [before], [after]]
        self.response(("ad_group", resource))
        preview = self.call(update, *args)
        result = self.call(update, *args, "--apply", preview["apply_code"])
        self.assertEqual(result["status"], "updated")
        op = self.mutate.call_args.kwargs["request"].mutate_operations[0]
        self.assertEqual(op.ad_group_operation.update.cpc_bid_micros, 1_000_001)

    def test_hidden_parameters_also_bind_approval(self):
        self.search.return_value = [self.row()]
        args = ["negative", "--campaign-id", "1", "--text"]
        code = self.call(create, *args, "termo")["apply_code"]
        with self.assertRaises(SystemExit):
            self.call(create, *args, "outro", "--apply", code)
        self.require_write.assert_not_called()


class OAuthTests(unittest.TestCase):
    def test_redacts_errors(self):
        with patch.dict(lib.os.environ, {"GOOGLE_ADS_REFRESH_TOKEN": "ficticio+privado"}):
            msg = lib._safe_message("Falha https://example.org/?code=privado ficticio%2Bprivado ficticio+privado")
            self.assertNotIn("privado", msg)
            self.assertIn("Falha", msg)

    def test_state_and_duplicate_parameters(self):
        for query in ("code=x", "state=no&code=x", "state=ok&state=ok&code=x",
                      "state=ok&code=x&code=y", "state=ok&error=denied"):
            with self.subTest(query=query), self.assertRaises(ValueError):
                setup._callback_code(f"GET /?{query} HTTP/1.1".encode(), "ok")
        self.assertEqual(setup._callback_code(b"GET /?state=ok&code=x%2Fy HTTP/1.1", "ok"), "x/y")

    def test_no_url_in_log_and_timeout(self):
        fake = {"GOOGLE_ADS_CLIENT_ID": "exemplo", "GOOGLE_ADS_CLIENT_SECRET": "ficticio"}
        with patch.object(setup.config, "values", return_value=fake), patch.object(
            setup.socket, "socket"
        ) as socket, patch("google_auth_oauthlib.flow.Flow.from_client_config") as flow, patch.object(
            setup.webbrowser, "open", return_value=True
        ) as browser, patch.object(setup.secrets, "token_urlsafe", return_value="estado"):
            listener = socket.return_value.__enter__.return_value
            listener.getsockname.return_value = ("127.0.0.1", 54321)
            listener.accept.side_effect = TimeoutError("privado")
            flow.return_value.authorization_url.return_value = ("https://example.org/privado", "estado")
            output = io.StringIO()
            with contextlib.redirect_stdout(output), self.assertRaises(SystemExit) as caught:
                setup.run_oauth()
            self.assertTrue(flow.call_args.kwargs["autogenerate_code_verifier"])
            listener.bind.assert_called_once_with(("127.0.0.1", 0))
            listener.settimeout.assert_called_once_with(180)
            browser.assert_called_once()
            self.assertNotIn("privado", output.getvalue() + str(caught.exception))
            flow.return_value.fetch_token.assert_not_called()
            connection = MagicMock()
            listener.accept.side_effect = None
            listener.accept.return_value = (connection, None)
            stream = connection.makefile.return_value.__enter__.return_value
            stream.readline.return_value = b"GET /?state=estado&code=privado HTTP/1.1\r\n"
            flow.return_value.fetch_token.side_effect = RuntimeError("privado")
            with contextlib.redirect_stdout(output), self.assertRaises(SystemExit) as caught:
                setup.run_oauth()
            self.assertNotIn("privado", output.getvalue() + str(caught.exception))
            flow.return_value.fetch_token.assert_called_once_with(code="privado", timeout=30)


if __name__ == "__main__":
    unittest.main()
