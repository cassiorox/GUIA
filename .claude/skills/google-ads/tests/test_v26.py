"""Testes com os tipos reais da API e chamadas de rede simuladas, sem .env."""
import contextlib
import io
import json
import re
import sys
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

from google.ads.googleads.client import GoogleAdsClient
from google.ads.googleads.errors import GoogleAdsException
from google.auth.credentials import AnonymousCredentials

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import create
import insights
import lib
import read


class GoogleAdsTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        lib.ensure_sdk()
        cls.client = GoogleAdsClient(
            credentials=AnonymousCredentials(), version=lib.API_VERSION, use_proto_plus=True
        )
        cls.service = cls.client.get_service("GoogleAdsService")

    def setUp(self):
        guard = patch.object(lib.config, "require_write")
        self.authorize = guard.start()
        self.addCleanup(guard.stop)
        local = patch.object(lib, "_client", self.client)
        local.start()
        self.addCleanup(local.stop)
        offline = patch.object(self.client, "get_service", return_value=self.service)
        offline.start()
        self.addCleanup(offline.stop)

    def campaign(self, *options):
        return create.build_parser().parse_args([
            "campaign", "--customer-id", "1234567890", "--name", "Teste",
            "--budget", "5000", "--eu-political-ads", "no", *options,
        ])

    def request(self, *options):
        args = self.campaign(*options)
        return create.build_campaign_request(self.client, args.customer_id, args)

    def test_search_budget_and_campaign_are_atomic(self):
        request = self.request()
        self.assertFalse(request.partial_failure)
        self.assertFalse(request.validate_only)
        budget_op, campaign_op = request.mutate_operations
        budget = budget_op.campaign_budget_operation.create
        campaign = campaign_op.campaign_operation.create
        self.assertEqual(budget.amount_micros, 50_000_000)
        self.assertIn("explicitly_shared", budget)
        self.assertFalse(budget.explicitly_shared)
        self.assertEqual(campaign.campaign_budget, budget.resource_name)
        self.assertEqual(campaign.status.name, "PAUSED")
        self.assertEqual(campaign.advertising_channel_type.name, "SEARCH")
        self.assertEqual(campaign.contains_eu_political_advertising.name,
                         "DOES_NOT_CONTAIN_EU_POLITICAL_ADVERTISING")
        self.assertIn("manual_cpc", campaign)
        self.assertTrue(campaign.network_settings.target_google_search)
        self.assertTrue(campaign.network_settings.target_search_network)
        self.assertFalse(campaign.network_settings.target_content_network)

    def test_pmax_with_brand_assets_and_target(self):
        request = self.request("--type", "PMAX", "--target-cpa", "12.31",
                               "--business-name-asset-id", "31", "--logo-asset-id", "32")
        _, op, name, logo = request.mutate_operations
        campaign = op.campaign_operation.create
        self.assertTrue(campaign.brand_guidelines_enabled)
        self.assertEqual(campaign.maximize_conversions.target_cpa_micros, 12_310_000)
        for operation, field, asset_id in [(name, "BUSINESS_NAME", 31), (logo, "LOGO", 32)]:
            link = operation.campaign_asset_operation.create
            self.assertEqual(link.campaign, campaign.resource_name)
            self.assertEqual(link.asset, f"customers/1234567890/assets/{asset_id}")
            self.assertEqual(link.field_type.name, field)

    def test_pmax_without_brand_guidelines_no_zero_cpa(self):
        request = self.request("--type", "PERFORMANCE_MAX", "--no-brand-guidelines")
        campaign = request.mutate_operations[1].campaign_operation.create
        self.assertIn("brand_guidelines_enabled", campaign)
        self.assertFalse(campaign.brand_guidelines_enabled)
        self.assertIn("maximize_conversions", campaign)
        self.assertNotIn("target_cpa_micros", campaign.maximize_conversions)

    def test_display_maximize_conversions(self):
        request = self.request("--type", "DISPLAY", "--maximize-conversions")
        campaign = request.mutate_operations[1].campaign_operation.create
        self.assertEqual(campaign.advertising_channel_type.name, "DISPLAY")
        self.assertIn("maximize_conversions", campaign)
        self.assertNotIn("target_cpa_micros", campaign.maximize_conversions)
        self.assertNotIn("network_settings", campaign)

    def test_search_target_cpa_uses_maximize_conversions(self):
        request = self.request("--type", "SEARCH", "--target-cpa", "10.50")
        campaign = request.mutate_operations[1].campaign_operation.create
        self.assertEqual(campaign.maximize_conversions.target_cpa_micros, 10_500_000)
        self.assertNotIn("target_cpa", campaign)

    def test_display_target_cpa_uses_standalone_strategy(self):
        request = self.request("--type", "DISPLAY", "--target-cpa", "10.50")
        campaign = request.mutate_operations[1].campaign_operation.create
        self.assertEqual(campaign.target_cpa.target_cpa_micros, 10_500_000)
        self.assertNotIn("maximize_conversions", campaign)

    def test_invalid_request_fails_before_mutation(self):
        with patch.object(self.service, "mutate") as call:
            for options in [("--type", "PMAX"), ("--target-cpa", "-1"),
                            ("--logo-asset-id", "8"), ("--type", "PMAX", "--no-brand-guidelines",
                                                      "--business-name-asset-id", "99")]:
                with self.subTest(options=options), self.assertRaises(ValueError):
                    self.request(*options)
            call.assert_not_called()

    def test_validate_only_skips_resources(self):
        args = self.campaign("--validate-only")
        out = io.StringIO()
        with patch.object(self.service, "mutate", return_value=None) as call, contextlib.redirect_stdout(out):
            args.func(args)
        call.assert_called_once()
        self.authorize.assert_not_called()
        self.assertTrue(call.call_args.kwargs["request"].validate_only)
        self.assertEqual(json.loads(out.getvalue())["status"], "validated")

    def test_creation_response(self):
        args = self.campaign()
        response = self.client.get_type("MutateGoogleAdsResponse")
        response.mutate_operation_responses.extend([
            {"campaign_budget_result": {"resource_name": "customers/1234567890/campaignBudgets/10"}},
            {"campaign_result": {"resource_name": "customers/1234567890/campaigns/11"}},
        ])
        out = io.StringIO()
        row = self.client.get_type("GoogleAdsRow")
        row.customer.id = 1234567890
        row.customer.currency_code = "BRL"
        with patch.object(self.service, "search", return_value=[row]), patch.object(
            self.service, "mutate", return_value=response
        ) as call, contextlib.redirect_stdout(out):
            args.func(args)
            call.assert_not_called()
            args.apply = json.loads(out.getvalue())["apply_code"]
            out.seek(0)
            out.truncate()
            args.func(args)
        call.assert_called_once()
        self.authorize.assert_called_once_with("google", "1234567890")
        self.assertEqual(json.loads(out.getvalue())["resource_name"], "customers/1234567890/campaigns/11")

    def test_accounts_saves_both_disabled_and_following_enabled_customer(self):
        customers = Mock()
        customers.list_accessible_customers.return_value.resource_names = [
            "customers/1111111111", "customers/2222222222",
        ]
        failure = self.client.get_type("GoogleAdsFailure")
        failure.errors.append({"error_code": {"authorization_error": "CUSTOMER_NOT_ENABLED"}})
        disabled = GoogleAdsException(Mock(), Mock(), failure, "offline")
        row = self.client.get_type("GoogleAdsRow")
        row.customer.id = 2222222222
        row.customer.descriptive_name = "Agência de teste"
        row.customer.status = "ENABLED"
        row.customer.manager = True
        self.client.get_service.side_effect = {
            "CustomerService": customers, "GoogleAdsService": self.service,
        }.__getitem__
        args = read.build_parser().parse_args(["accounts"])
        out = io.StringIO()
        with patch.object(self.service, "search", side_effect=[disabled, [row]]) as search, \
                patch.object(read, "salvar_google") as save, contextlib.redirect_stdout(out), \
                contextlib.redirect_stderr(io.StringIO()):
            args.func(args)
        self.assertEqual([c.kwargs["customer_id"] for c in search.call_args_list],
                         ["1111111111", "2222222222"])
        accounts = json.loads(out.getvalue())
        self.assertEqual(accounts, [
            {"id": "1111111111", "status": "CUSTOMER_NOT_ENABLED"},
            {"id": "2222222222", "descriptive_name": "Agência de teste",
             "status": "ENABLED", "manager": True},
        ])
        save.assert_called_once_with(accounts)
        args = read.build_parser().parse_args(["accounts", "--sem-salvar"])
        with patch.object(self.service, "search", side_effect=[disabled, [row]]), \
                patch.object(read, "salvar_google") as save, contextlib.redirect_stdout(io.StringIO()):
            args.func(args)
        save.assert_not_called()

    def test_campaign_queries_use_existing_v26_fields(self):
        for module, commands in ((read, ["campaigns", "ad-groups", "ads", "keywords", "search-terms"]),
                                 (insights, ["campaign", "daily", "hourly", "device", "ad-group", "keyword"])):
            for command in commands:
                args = module.build_parser().parse_args([
                    command, "--customer-id", "1234567890", "--campaign-id", "42",
                    "--since", "2026-12-03", "--until", "2026-12-08",
                ])
                with self.subTest(command=command), patch.object(
                    self.service, "search", return_value=[]
                ) as call, contextlib.redirect_stdout(io.StringIO()):
                    args.func(args)
                    query = call.call_args.kwargs["query"]
                    self.assertIn("AND campaign.id = 42", query.split("ORDER BY")[0])
                    self.assertIn("segments.date BETWEEN '2026-12-03' AND '2026-12-08'", query)
                    if command in ("campaigns", "campaign"):
                        self.assertNotIn("metrics.cost_micros > 0", query)
                    for path in re.findall(r"\b[a-z_]+(?:\.[a-z_]+)+", query):
                        message = self.client.get_type("GoogleAdsRow")._pb.DESCRIPTOR
                        for field in path.split("."):
                            fields = message.fields_by_name
                            self.assertTrue(field in fields or field + "_" in fields, path)
                            message = fields[field if field in fields else field + "_"].message_type

    def test_campaign_currency_and_raw_micros(self):
        row = self.client.get_type("GoogleAdsRow")
        row.metrics.cost_micros = 9_000_000
        row.metrics.average_cpc = 1_500_000.5
        row.metrics.cost_per_conversion = 4_500_000
        row.campaign_budget.amount_micros = 50_000_000
        row.customer.currency_code = "BRL"
        args = read.build_parser().parse_args(["campaigns", "--customer-id", "1234567890"])
        out = io.StringIO()
        with patch.object(self.service, "search", return_value=[row]), contextlib.redirect_stdout(out):
            args.func(args)
        data = json.loads(out.getvalue())[0]
        self.assertEqual(data["metrics"]["cost_micros"], "9000000")
        self.assertEqual(data["metrics"]["cost"], 9)
        self.assertEqual(data["metrics"]["average_cpc_currency"], 1.5000005)
        self.assertEqual(data["metrics"]["cost_per_conversion_currency"], 4.5)
        self.assertEqual(data["campaign_budget"]["amount"], 50)
        self.assertEqual(data["customer"]["currency_code"], "BRL")

    def test_invalid_arguments(self):
        with contextlib.redirect_stderr(io.StringIO()):
            for options in [("--budget", "0"), ("--type", "INVALID")]:
                with self.assertRaises(SystemExit):
                    self.campaign(*options)
            with self.assertRaises(SystemExit):
                read.build_parser().parse_args(["campaigns", "--campaign-id", "123 OR 1"])
        for options in [("--since", "2026-02-01"), ("--date-range", "LAST_365_DAYS"),
                        ("--since", "2026-02-02", "--until", "2026-02-01")]:
            args = read.build_parser().parse_args(["campaigns", *options])
            with self.assertRaises(ValueError):
                lib.build_date_clause(args)


if __name__ == "__main__":
    unittest.main()
