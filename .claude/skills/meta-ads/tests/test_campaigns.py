"""Exercita a CLI e a serialização do SDK v27 sem rede nem credenciais."""
import io
import json
import sys
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest.mock import patch

from requests import Response

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import advanced
import create
import insights
import lib
import read


class CampaignFlows(unittest.TestCase):
    def setUp(self):
        self.responses = []
        for item in (
            patch.object(lib.config, "require_write"),
            patch.object(lib, "_load_env_file", return_value=None),
            patch.object(lib, "_api_initialized", False),
            patch.dict("os.environ", META_ADS_TOKEN="offline"),
            patch.object(advanced, "safe_delay"),
            patch.object(create, "safe_delay"),
            patch("requests.Session.request", side_effect=self.respond),
        ):
            self.http = item.start()
            self.addCleanup(item.stop)

    def respond(self, method, url, **kwargs):
        self.assertIn("/v27.0/", url)
        response = Response()
        if method == "GET" and url.rstrip("/").endswith("/act_123") and kwargs["params"].get("fields") == "id,name,currency":
            body = {"id": "act_123", "name": "Teste", "currency": "BRL"}
        else:
            body = self.responses.pop(0)
        response.status_code = 400 if "error" in body else 200
        response._content = json.dumps(body).encode()
        return response

    def cli(self, module, *args):
        output = io.StringIO()
        with patch.object(sys, "argv", [module.__name__, *args]), redirect_stdout(output), redirect_stderr(io.StringIO()):
            module.main()
        return json.loads(output.getvalue())

    def submit(self, cmd, *args):
        argv = [cmd, "--name", "Teste", "--account", "123", *args]
        result = self.cli(create, *argv)
        if "--validate-only" in argv:
            return result
        return self.cli(create, *argv, *result["apply"].split())

    def test_campaign_abo(self):
        self.responses.append({"id": "001"})
        result = self.submit("campaign", "--objective", "OUTCOME_LEADS")
        self.assertEqual(result["id"], "001")
        self.assertTrue(self.http.call_args.args[1].endswith("/act_123/campaigns"))
        body = self.http.call_args.kwargs["data"]
        self.assertEqual(body["status"], "PAUSED")
        self.assertEqual(json.loads(body["special_ad_categories"]), [])
        self.assertFalse(json.loads(body["is_adset_budget_sharing_enabled"]))
        self.assertNotIn("bid_strategy", body)

    def test_campaign_cbo(self):
        self.responses.append({"id": "002"})
        self.submit("campaign", "--objective", "OUTCOME_SALES", "--daily-budget", "5000",
                    "--special-ad-categories", "HOUSING", "--special-ad-category-country", "BR,US")
        body = self.http.call_args.kwargs["data"]
        self.assertEqual(int(body["daily_budget"]), 5000)
        self.assertEqual(body["bid_strategy"], "LOWEST_COST_WITHOUT_CAP")
        self.assertEqual(json.loads(body["special_ad_categories"]), ["HOUSING"])
        self.assertEqual(json.loads(body["special_ad_category_country"]), ["BR", "US"])
        self.assertNotIn("is_adset_budget_sharing_enabled", body)

    def test_validation_only(self):
        for cmd, args in (
            ("campaign", ["--objective", "OUTCOME_TRAFFIC"]),
            ("adset", ["--campaign", "001", "--optimization-goal", "LINK_CLICKS",
                       "--targeting", '{"geo_locations":{"countries":["BR"]}}']),
            ("creative", ["--object-story-id", "123_456"]),
            ("ad", ["--adset", "003", "--creative", '{"creative_id":"004"}']),
        ):
            with self.subTest(cmd=cmd):
                self.responses.append({"success": True})
                result = self.submit(cmd, "--validate-only", *args)
                self.assertEqual(result, {"validated": True, "object": cmd})
                body = self.http.call_args.kwargs["data"]
                self.assertEqual(json.loads(body["execution_options"]), ["validate_only"])
                if cmd != "creative":
                    self.assertEqual(body["status"], "PAUSED")

    def test_validation_failure_never_retries(self):
        self.responses.append({"error": {"message": "Invalid", "type": "OAuthException", "code": 100}})
        with self.assertRaises(SystemExit):
            self.submit("campaign", "--objective", "OUTCOME_LEADS", "--validate-only")
        self.http.assert_called_once()

    def test_invalid_campaign(self):
        for args in (["--status", "ACTIVE"], ["--daily-budget", "0"],
                     ["--special-ad-categories", "NONE,HOUSING"],
                     ["--daily-budget", "100", "--lifetime-budget", "800"]):
            with self.subTest(args=args), self.assertRaises(SystemExit):
                self.submit("campaign", "--objective", "OUTCOME_LEADS", *args)
        self.http.assert_not_called()

    def test_video_cta(self):
        self.responses.append({"id": "003"})
        self.submit("creative", "--video-id", "55", "--call-to-action-type", "SIGN_UP",
                    "--object-story-spec", '{"page_id":"1","video_data":{"call_to_action":{"value":{"link":"https://example.org"}}}}')
        body = self.http.call_args.kwargs["data"]
        video = json.loads(body["object_story_spec"])["video_data"]
        self.assertEqual(video["video_id"], "55")
        self.assertEqual(video["call_to_action"]["type"], "SIGN_UP")
        self.assertIn("value", video["call_to_action"])
        self.assertNotIn("video_id", body)
        self.assertNotIn("call_to_action_type", body)

    def test_upload(self):
        self.responses.append({"images": {"file": {"hash": "xyz"}}})
        with patch("requests.Session.get") as get, patch(
            "socket.getaddrinfo", return_value=[(None, None, None, None, ("8.8.8.8", 443))]
        ):
            get.return_value.status_code = 200
            get.return_value.iter_content.return_value = [b"fake image"]
            result = self.submit("image", "--url", "https://example.org/file.jpg")
        self.assertEqual(result["hash"], "xyz")
        self.assertTrue(self.http.call_args.kwargs["files"])

    def test_campaign_list_stops_at_limit(self):
        self.responses.append({"data": [{"id": "2", "daily_budget": "2000"}],
                               "paging": {"next": "page", "cursors": {"after": "abc"}}})
        result = self.cli(read, "campaigns", "--account", "123", "--status", "ACTIVE", "--limit", "1")
        self.http.assert_called_once()
        self.assertEqual(result[0]["daily_budget"], "20.00")
        params = self.http.call_args.kwargs["params"]
        self.assertEqual(json.loads(params["effective_status"]), ["ACTIVE"])
        self.assertIn("effective_status", params["fields"])

    def test_campaign_details(self):
        self.responses.append({"id": "88", "name": "Campanha", "effective_status": "PAUSED"})
        result = self.cli(read, "campaign", "--id", "88")
        self.assertEqual(result["effective_status"], "PAUSED")
        self.assertTrue(self.http.call_args.args[1].rstrip("/").endswith("/88"))

    def test_campaign_insights(self):
        actions = [{"action_type": "offsite_conversion.fb_pixel_purchase", "value": "1"},
                   {"action_type": "omni_purchase", "value": "2"}]
        self.responses.append({"data": [{"campaign_id": "4", "actions": actions}], "summary": {"spend": "3.80"}})
        result = self.cli(insights, "campaign", "--id", "4", "--since", "2026-12-01", "--until",
                          "2026-12-07", "--use-account-attribution", "--default-summary")
        self.assertEqual(result["summary"]["spend"], "3.80")
        self.assertEqual(result["data"][0]["actions"], actions)
        self.assertTrue(self.http.call_args.args[1].endswith("/4/insights"))
        params = self.http.call_args.kwargs["params"]
        self.assertIn("campaign_name", params["fields"])
        self.assertIn("campaign_id", params["fields"])
        self.assertNotIn("use_unified_attribution_setting", params)
        self.assertNotIn("date_preset", params)
        self.assertEqual(json.loads(params["time_range"])["since"], "2026-12-01")

    def test_async_reports(self):
        self.responses.extend([{"report_run_id": "90"}, {"id": "90", "async_status": "Job Completed"},
                               {"data": [{"campaign_id": "2"}]}])
        result = self.cli(insights, "async", "--id", "123", "--level", "campaign", "--limit", "7")
        self.assertEqual(result[0]["campaign_id"], "2")
        self.assertTrue(self.http.call_args.args[1].endswith("/90/insights"))
        self.assertEqual(int(self.http.call_args.kwargs["params"]["limit"]), 7)

    def test_account_by_campaign(self):
        self.responses.extend([{"data": [{"campaign_id": "1"}], "paging": {"next": "page", "cursors": {"after": "abc"}}},
                               {"data": [{"campaign_id": "2"}]}])
        result = self.cli(insights, "account", "--id", "123", "--level", "campaign",
                          "--action-attribution-windows", "7d_click,1d_view", "--date-preset", "last_year")
        self.assertEqual(len(result), 2)
        params = self.http.call_args.kwargs["params"]
        self.assertEqual(params["level"], "campaign")
        self.assertIn("campaign_name", params["fields"])
        self.assertEqual(params["after"], "abc")
        self.assertNotIn("use_unified_attribution_setting", params)

    def test_duplicate_campaign(self):
        source = {"id": "11", "account_id": "123", "objective": "OUTCOME_LEADS",
                  "daily_budget": "0", "is_adset_budget_sharing_enabled": True}
        self.responses.extend([source, source, {"id": "12"}])
        args = ["duplicate-campaign", "--id", "11", "--account", "123"]
        result = self.cli(advanced, *args)
        self.cli(advanced, *args, *result["apply"].split())
        body = self.http.call_args.kwargs["data"]
        self.assertNotIn("daily_budget", body)
        self.assertEqual(body["status"], "PAUSED")
        self.assertTrue(json.loads(body["is_adset_budget_sharing_enabled"]))
