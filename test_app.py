import json
import threading
import unittest
from http.server import ThreadingHTTPServer
from urllib.error import HTTPError
from urllib.request import Request, urlopen
from unittest.mock import patch

from app import AnalysisSessionStore, Handler, inference_configured
from engine import FIELDS, sample_decisions


class TestLocalApi(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()
        cls.base = f"http://127.0.0.1:{cls.server.server_port}"

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()
        cls.thread.join(timeout=2)

    def request(self, path, payload=None, headers=None):
        body = None if payload is None else json.dumps(payload).encode()
        request_headers = {} if headers is None else dict(headers)
        if payload is not None:
            request_headers.setdefault("Content-Type", "application/json")
        request = Request(self.base + path, data=body, headers=request_headers, method="GET" if payload is None else "POST")
        try:
            with urlopen(request, timeout=3) as response:
                return response.status, response.headers, json.loads(response.read()) if "json" in response.headers.get("Content-Type", "") else response.read()
        except HTTPError as error:
            with error:
                body = error.read()
            return error.code, error.headers, json.loads(body)

    def test_static_assets_use_strict_content_security_policy(self):
        status, headers, page = self.request("/")
        self.assertEqual(status, 200)
        self.assertIn("/app.js", page.decode())
        self.assertNotIn("unsafe-inline", headers["Content-Security-Policy"])
        self.assertEqual(self.request("/app.js")[0], 200)
        self.assertEqual(self.request("/app.css")[0], 200)

    def test_configuration_accepts_either_private_auth_method(self):
        self.assertTrue(inference_configured({"HIRING_BEARER_TOKEN": "private-token", "HIRING_MODEL": "confirmed-model"}))
        self.assertTrue(inference_configured({"HIRING_API_KEY": "private-key", "HIRING_MODEL": "confirmed-model"}))

    def test_configuration_rejects_ambiguous_or_missing_auth(self):
        both = {"HIRING_API_KEY": "private-key", "HIRING_BEARER_TOKEN": "private-token", "HIRING_MODEL": "confirmed-model"}
        missing_model = {"HIRING_BEARER_TOKEN": "private-token"}
        self.assertFalse(inference_configured(both))
        self.assertFalse(inference_configured(missing_model))

    def test_sample_analyze_is_labeled_and_includes_clarifications(self):
        result = self.request("/analyze", {"request": "We need an AI engineer to help us build agent workflows.", "mode": "sample"})
        self.assertEqual(result[0], 200)
        body = result[2]
        self.assertEqual(body["mode"], "sample")
        self.assertIsNone(body["deployment"])
        self.assertIn("no model called", body["model"].lower())
        self.assertTrue(body["review"]["questions"])

    def test_offline_sample_rejects_other_requests(self):
        status, _, body = self.request("/analyze", {"request": "Hire an engineer", "mode": "sample"})
        self.assertEqual(status, 400)
        self.assertIn("only supports", body["error"])

    def test_protected_criteria_are_rejected_before_inference(self):
        with patch("app.infer") as infer:
            status, _, body = self.request("/analyze", {"request": "Need a young female engineer.", "mode": "live"})
        self.assertEqual(status, 400)
        self.assertNotIn("young", body["error"])
        infer.assert_not_called()

    def test_model_fairness_flag_blocks_analysis_safely(self):
        decisions = sample_decisions() | {"irrelevant": 0.95}
        fake_result = {"decisions": decisions, "model": "Test model", "deployment": "test-deployment", "mode": "live"}
        with patch("app.infer", return_value=fake_result):
            status, _, body = self.request("/analyze", {"request": "Need a software engineer.", "mode": "live"})
        self.assertEqual(status, 400)
        self.assertNotIn("personal trait value", body["error"].lower())

    def test_report_requires_unknown_and_issue_acknowledgement(self):
        status, _, body = self.request("/report", {"request": "Anything", "analysis_id": "missing"})
        self.assertEqual(status, 400)
        self.assertIn("analysis", body["error"].lower())

    def analyze_sample(self):
        status, _, result = self.request(
            "/analyze", {"request": "We need an AI engineer to help us build agent workflows.", "mode": "sample"}
        )
        self.assertEqual(status, 200)
        self.assertTrue(result["analysis_id"])
        return result

    def report_payload(self, analysis):
        return {
            "analysis_id": analysis["analysis_id"],
            "request": "We need an AI engineer to help us build agent workflows.",
            "answers": {key: "" for key in FIELDS},
            "track": "ai",
            "custom_role": None,
            "budget": None,
            "acknowledged_unknowns": list(FIELDS),
            "acknowledged_issues": ["role_scope"],
        }

    def test_report_uses_server_authoritative_analysis(self):
        analysis = self.analyze_sample()
        status, _, body = self.request("/report", self.report_payload(analysis))
        self.assertEqual(status, 200)
        self.assertEqual(body["report"]["health"]["model_uncertainty"]["outcome"]["probability"], 0.15)

    def test_report_rejects_client_supplied_decision_tampering(self):
        analysis = self.analyze_sample()
        payload = self.report_payload(analysis) | {"decisions": sample_decisions() | {"irrelevant": 1}}
        status, _, body = self.request("/report", payload)
        self.assertEqual(status, 400)
        self.assertIn("analysis data", body["error"].lower())

    def test_report_rejects_mismatched_request(self):
        analysis = self.analyze_sample()
        payload = self.report_payload(analysis) | {"request": "A different request"}
        status, _, body = self.request("/report", payload)
        self.assertEqual(status, 400)
        self.assertIn("does not match", body["error"].lower())

    def test_expired_analysis_session_is_rejected(self):
        now = [100.0]
        sessions = AnalysisSessionStore(ttl_seconds=5, clock=lambda: now[0])
        session_id = sessions.create("request", {"decisions": sample_decisions()})
        now[0] = 106.0
        with self.assertRaisesRegex(ValueError, "expired"):
            sessions.get(session_id)

    def test_cross_origin_api_post_is_denied(self):
        status, _, body = self.request(
            "/analyze",
            {"request": "Hire an engineer", "mode": "sample"},
            {"Content-Type": "application/json", "Origin": "https://attacker.example"},
        )
        self.assertEqual(status, 403)
        self.assertEqual(body["error"], "Local JSON requests only.")

    def test_wrong_content_type_is_denied(self):
        request = Request(
            self.base + "/analyze",
            data=b'{"request":"Hire engineer","mode":"sample"}',
            headers={"Content-Type": "text/plain"},
            method="POST",
        )
        with self.assertRaises(HTTPError) as caught:
            urlopen(request, timeout=3)
        self.assertEqual(caught.exception.code, 403)
        caught.exception.close()

    def test_unknown_route_does_not_expose_files(self):
        self.assertEqual(self.request("/../../README.md")[0], 404)


if __name__ == "__main__":
    unittest.main()
