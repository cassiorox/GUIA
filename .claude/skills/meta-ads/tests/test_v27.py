"""Testes offline com o SDK real e transporte HTTP simulado."""
import json
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

from facebook_business.api import FacebookAdsApi
from requests import Response

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import advanced
import create
import lib
import read
import setup

FEATURES = {"creative_features_spec": {"product_extensions": {
    "enroll_status": "OPT_OUT", "action_metadata": {"type": "MANUAL"}
}}}


class MarketingAPI(unittest.TestCase):
    def setUp(self):
        for item in (
            patch.object(lib.config, "require_write"),
            patch.object(lib, "_load_env_file", return_value=None),
            patch.object(lib, "_api_initialized", False),
            patch.dict("os.environ", META_ADS_TOKEN="offline"),
            patch.object(create, "safe_delay"),
            patch.object(create, "print_json"),
        ):
            item.start()
            self.addCleanup(item.stop)
        transport = patch("requests.Session.request", side_effect=self.respond)
        self.http = transport.start()
        self.addCleanup(transport.stop)

    def respond(self, method, url, **kwargs):
        self.assertIn("/v27.0/", url)
        response = Response()
        response.status_code = 200
        response.headers["facebook-api-version"] = "v27.0"
        data = {"id": "123"}
        if method == "GET" and url.rstrip("/").endswith("/me/adaccounts"):
            data = {"data": [
                {"account_id": "123", "name": "Teste A", "currency": "BRL", "account_status": 1},
                {"account_id": "456", "name": "Teste B", "currency": "USD", "account_status": 2},
            ]}
        if method == "GET" and url.rstrip("/").endswith("/456"):
            data = {"id": "456", "account_id": "123", "degrees_of_freedom_spec": FEATURES}
        if method == "GET" and url.rstrip("/").endswith("/act_123"):
            data = {"id": "act_123", "currency": "BRL", "name": "Teste"}
        response._content = json.dumps(data).encode()
        return response

    def run_create(self, cmd, *args):
        with patch.object(sys, "argv", ["create.py", cmd, "--account", "act_123",
                                        "--name", "Teste", *args]):
            with patch("lib.writes.print_json") as logged:
                create.main()
                sys.argv.extend(logged.call_args.args[0]["apply"].split())
                create.main()

    def test_accounts_saves_complete_inventory(self):
        args = read.build_parser().parse_args(["accounts"])
        with patch.object(read, "salvar_meta") as save, patch.object(read, "print_json") as output, \
                patch.object(sys, "stderr"):
            args.func(args)
        save.assert_called_once_with([
            {"account_id": "123", "name": "Teste A", "currency": "BRL", "account_status": 1},
            {"account_id": "456", "name": "Teste B", "currency": "USD", "account_status": 2},
        ])
        output.assert_called_once_with(save.call_args.args[0])

    def test_accounts_partial_output_does_not_replace_inventory(self):
        for options, count in [(["--limit", "1"], 1), (["--fields", "name"], 2), (["--sem-salvar"], 2)]:
            args = read.build_parser().parse_args(["accounts", *options])
            with self.subTest(options=options), patch.object(read, "salvar_meta") as save, \
                    patch.object(read, "print_json") as output:
                args.func(args)
                save.assert_not_called()
                self.assertEqual(len(output.call_args.args[0]), count)

    def test_setup(self):
        self.assertTrue(setup.check_api_connection())
        with patch.object(FacebookAdsApi, "API_VERSION", "v26.0"):
            self.assertFalse(setup.check_sdk())
            with self.assertRaises(SystemExit):
                lib.init_api()

    def test_creative(self):
        self.run_create("creative", "--degrees-of-freedom-spec", json.dumps(FEATURES))
        self.assertTrue(self.http.call_args.args[1].endswith("/adcreatives"))
        self.assertEqual(json.loads(self.http.call_args.kwargs["data"]["degrees_of_freedom_spec"]), FEATURES)

    def test_url_tags(self):
        lib.init_api()
        data, _ = advanced.creative_copy("act_123", "456", "utm_source=teste")
        self.assertIn("degrees_of_freedom_spec", self.http.call_args.kwargs["params"]["fields"])
        self.assertEqual(data["degrees_of_freedom_spec"], FEATURES)
        self.assertEqual(data["url_tags"], "utm_source=teste")

    def test_lookalike(self):
        self.run_create("lookalike", "--source", "456", "--spec",
                        '{"country":"BR","location_spec":{},"ratio":0.01}')
        data = self.http.call_args.kwargs["data"]
        self.assertEqual(json.loads(data["lookalike_spec"]), {"ratio": 0.01})

    def test_invalid_input(self):
        with self.assertRaises(SystemExit):
            self.run_create("lookalike", "--source", "456", "--spec", '{"country":"BR"}')
        with self.assertRaises(SystemExit):
            self.run_create("creative", "--degrees-of-freedom-spec", "[]")
        self.http.assert_not_called()
