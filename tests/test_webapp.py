import http.client
import json
import threading
import unittest
from contextlib import closing
from unittest.mock import patch

from jdmatch.webapp import create_server


class AnalyseConsentTests(unittest.TestCase):
    def setUp(self):
        self.server = create_server("127.0.0.1", 0)
        self.thread = threading.Thread(
            target=self.server.serve_forever, kwargs={"poll_interval": 0.01}
        )
        self.thread.start()
        self.addCleanup(self.server.server_close)
        self.addCleanup(self.thread.join)
        self.addCleanup(self.server.shutdown)

    def analyse(self, payload):
        host, port = self.server.server_address
        with closing(http.client.HTTPConnection(host, port, timeout=3)) as conn:
            conn.request(
                "POST", "/api/analyze", json.dumps(payload),
                {"Content-Type": "application/json"},
            )
            response = conn.getresponse()
            return response.status, json.loads(response.read())

    @patch("jdmatch.webapp.DeepSeekClient.from_environment")
    def test_omitted_or_false_is_local(self, provider):
        for flag in ({}, {"use_ai": False}):
            with self.subTest(flag=flag):
                status, body = self.analyse(
                    {"jd_text": "Python backend", "resume_text": "Python", **flag}
                )
                self.assertEqual(status, 200)
                self.assertIn("rule_result", body)
                self.assertIsNone(body["ai_analysis"])
        provider.assert_not_called()

    @patch("jdmatch.webapp.DeepSeekClient.from_environment")
    def test_malformed_flags_are_rejected_before_provider_call(self, provider):
        for value in ("false", "true", 0, 1, None, []):
            with self.subTest(value=value):
                status, _ = self.analyse(
                    {"jd_text": "Python", "resume_text": "Python", "use_ai": value}
                )
                self.assertEqual(status, 400)
        self.assertEqual(self.analyse(["Python"])[0], 400)
        provider.assert_not_called()

    @patch("jdmatch.webapp.DeepSeekClient.from_environment")
    def test_explicit_true_preserves_ai_path(self, provider):
        provider.return_value.model = "mock-model"
        provider.return_value.analyse.return_value = {"summary": "mock response"}
        status, body = self.analyse(
            {"jd_text": "Python backend", "resume_text": "Python", "use_ai": True}
        )
        self.assertEqual(status, 200)
        self.assertEqual(body["ai_analysis"], {"summary": "mock response"})
        provider.assert_called_once()
        provider.return_value.analyse.assert_called_once()
