"""Testes de prévias e proteção das contas com transporte local simulado."""
import io
import json
import sys
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest.mock import patch

from facebook_business.api import FacebookAdsApi
from facebook_business.crashreporter import CrashReporter
from requests import Response

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import advanced
import create
import dataset
import delete
import lib
import read
import update


class Safety(unittest.TestCase):
    def setUp(self):
        self.data = {
            "act_1": {"id": "act_1", "name": "Teste", "currency": "BRL"},
            "10": {"id": "10", "account_id": "1", "status": "PAUSED", "daily_budget": "5000"},
            "11": {"id": "11", "account_id": "2"},
            "12": {"id": "12", "account_id": "1", "adset_id": "11", "creative": {"id": "10"}},
            "13": {"id": "13", "owner_ad_account": {"id": "act_1"}},
            "14": {"id": "14", "account_id": "1", "name": "Lista"},
        }
        self.writes = []
        self.deny = False
        self.echo = False
        for item in (patch.object(lib, "_load_env_file", return_value=None),
                     patch.object(lib, "_api_initialized", False),
                     patch.dict("os.environ", META_ADS_TOKEN="offline-test-secret"),
                     patch.object(update, "safe_delay"), patch.object(dataset, "safe_delay"),
                     patch.object(create, "safe_delay"), patch.object(advanced, "safe_delay"),
                     patch("requests.Session.request", side_effect=self.respond)):
            self.http = item.start()
            self.addCleanup(item.stop)
        grant = patch.object(lib.config, "require_write")
        self.grant = grant.start()
        self.addCleanup(grant.stop)

    def respond(self, method, url, **kwargs):
        path = url.split("/v27.0/")[1].rstrip("/")
        if method == "GET":
            body = {"data": []} if path.endswith("shared_accounts") else self.data[path]
        else:
            self.writes.append((method, path, kwargs))
            if self.deny:
                body = {"error": {"code": 100, "message": "privado@example.org offline-test-secret"}}
            elif path.endswith("/users"):
                body = {"num_received": 1, "invalid_entry_samples": ["privado@example.org"]}
            elif method == "POST" and path == "10" and not self.echo:
                self.data[path].update(kwargs["data"])
                body = {"success": True}
            elif path.endswith("/campaigns"):
                body = {"id": "70"}
            else:
                body = {"success": True}
        res = Response()
        res.status_code = 400 if "error" in body else 200
        res._content = json.dumps(body).encode()
        return res

    def run_cli(self, script, *args, raw="", account=True):
        argv = [script.__name__, *args]
        if account:
            argv += ["--account", "act_1"]
        self.out = io.StringIO()
        self.err = io.StringIO()
        with patch.object(sys, "argv", argv), patch.object(sys, "stdin", io.StringIO(raw)), \
                redirect_stdout(self.out), redirect_stderr(self.err):
            script.main()
        return json.loads(self.out.getvalue())

    def test_account_required(self):
        for script, args in ((create, ["campaign", "--objective", "OUTCOME_LEADS", "--name", "Campanha"]),
                             (delete, ["audience", "--id", "14"]),
                             (update, ["campaign", "--id", "10", "--status", "ACTIVE"]),
                             (advanced, ["duplicate-campaign", "--id", "10"]),
                             (dataset, ["create", "--name", "Pixel"])):
            with self.subTest(script=script), self.assertRaises(SystemExit):
                self.run_cli(script, *args, account=False)
        self.http.assert_not_called()

    def test_wrong_account_and_missing_owner(self):
        for script, args in ((update, ["campaign", "--id", "11", "--status", "ACTIVE"]),
                             (update, ["ad", "--id", "12", "--creative", '{"creative_id":"11"}']),
                             (delete, ["object", "--kind", "ad", "--id", "11"]),
                             (advanced, ["duplicate-ad", "--id", "12"]),
                             (advanced, ["duplicate-adset", "--id", "10", "--campaign", "11"]),
                             (create, ["adset", "--campaign", "11", "--name", "Teste",
                                       "--optimization-goal", "LINK_CLICKS", "--targeting", '{"age_min":18}']),
                             (dataset, ["share", "--id", "11", "--target", "2"])):
            with self.subTest(script=script), self.assertRaises(SystemExit):
                self.run_cli(script, *args, "--aplicar", "incorrect")
        self.assertFalse(self.writes)
        self.grant.assert_not_called()

    def test_update_review_and_confirmation(self):
        args = ("campaign", "--id", "10", "--daily-budget", "7500")
        result = self.run_cli(update, *args)
        self.assertFalse(self.writes)
        self.assertEqual(result["preview"]["before"]["daily_budget"], "5000")
        self.assertEqual(result["preview"]["change"]["daily_budget"], 7500)
        self.assertEqual(result["preview"]["account"]["currency"], "BRL")
        confirmed = self.run_cli(update, *args, *result["apply"].split())
        self.grant.assert_called_once_with("meta", "act_1")
        self.assertEqual(int(confirmed["after"]["daily_budget"]), 7500)
        self.assertEqual(len(self.writes), 1)

    def test_wrong_operation_or_new_status(self):
        args = ("campaign", "--id", "10", "--status", "ACTIVE")
        apply_args = self.run_cli(update, *args)["apply"].split()
        with self.assertRaisesRegex(SystemExit, "plano mudou"):
            self.run_cli(delete, "object", "--kind", "campaign", "--id", "10", *apply_args)
        self.data["10"]["daily_budget"] = "9999"
        with self.assertRaisesRegex(SystemExit, "plano mudou"):
            self.run_cli(update, *args, *apply_args)
        self.assertFalse(self.writes)

    def test_confirmed_update_must_match(self):
        self.echo = True
        args = ("campaign", "--id", "10", "--daily-budget", "7000")
        apply_args = self.run_cli(update, *args)["apply"].split()
        with self.assertRaisesRegex(SystemExit, "confirmar daily_budget"):
            self.run_cli(update, *args, *apply_args)
        self.assertEqual(len(self.writes), 1)

    def test_create_and_account_restriction(self):
        args = ("campaign", "--objective", "OUTCOME_LEADS", "--name", "Novo")
        apply_args = self.run_cli(create, *args)["apply"].split()
        self.assertFalse(self.writes)
        self.grant.side_effect = SystemExit("Conta bloqueada")
        with self.assertRaisesRegex(SystemExit, "bloqueada"):
            self.run_cli(create, *args, *apply_args)
        self.assertFalse(self.writes)
        self.grant.side_effect = None
        self.run_cli(create, *args, *apply_args)
        self.assertEqual(self.writes[0][1], "act_1/campaigns")

    def test_no_retry_or_remote_message(self):
        self.deny = True
        args = ("object", "--kind", "campaign", "--id", "10")
        apply_args = self.run_cli(delete, *args)["apply"].split()
        with self.assertRaises(SystemExit):
            self.run_cli(delete, *args, *apply_args)
        self.assertEqual([x[0] for x in self.writes], ["DELETE"])
        self.assertNotIn("privado", self.out.getvalue() + self.err.getvalue())
        self.assertNotIn("offline-test-secret", self.out.getvalue() + self.err.getvalue())

    def test_contacts_private_and_bound_to_code(self):
        args = ("audience-users", "--id", "14", "--schema", "EMAIL", "--stdin")
        payload = '[["privado@example.org"]]'
        preview = self.run_cli(update, *args, raw=payload)
        self.assertNotIn("privado", self.out.getvalue() + self.err.getvalue())
        with self.assertRaisesRegex(SystemExit, "plano mudou"):
            self.run_cli(update, *args, *preview["apply"].split(), raw='[["b@example.org"]]')
        self.run_cli(update, *args, *preview["apply"].split(), raw=payload)
        self.assertNotIn("privado", self.out.getvalue() + self.err.getvalue() + str(self.writes))
        self.assertEqual(len(self.writes), 1)
        sent = json.loads(self.writes[0][2]["data"]["payload"])
        self.assertEqual(len(sent["data"][0][0]), 64)

    def test_reject_argv_contacts_and_url(self):
        with self.assertRaises(SystemExit):
            self.run_cli(update, "audience-users", "--data", "privado")
        self.assertNotIn("privado", self.err.getvalue())
        with self.assertRaises(SystemExit):
            self.run_cli(read, "paginate", "--url", "privado")
        self.assertNotIn("privado", self.err.getvalue())
        self.http.assert_not_called()

    def test_session(self):
        with patch.object(CrashReporter, "enable") as enable:
            lib.init_api()
            session = FacebookAdsApi.get_default_api()._session.requests
            self.assertNotIn("access_token", session.params)
            self.assertEqual(session.headers["Authorization"], "Bearer offline-test-secret")
            enable.assert_not_called()

    def test_pixel_owner_and_target(self):
        args = ("share", "--id", "13", "--target", "act_2")
        code = self.run_cli(dataset, *args)["apply"].split()
        with self.assertRaisesRegex(SystemExit, "plano mudou"):
            self.run_cli(dataset, *args[:-1], "act_3", *code)
        self.assertFalse(self.writes)
        self.run_cli(dataset, *args, *code)
        self.assertEqual(self.writes[0][1], "13/shared_accounts")
        self.assertEqual(self.writes[0][2]["data"]["account_id"], "2")
