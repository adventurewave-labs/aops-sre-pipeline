"""Exercise the Vercel handler without starting a server."""

import io
import json
import unittest
from unittest.mock import Mock, patch

from api import sandbox


class SandboxHTTPTests(unittest.TestCase):
    def request(self):
        request = Mock()
        request.wfile = io.BytesIO()
        return request

    def test_post_runs_the_fixture_pipeline(self):
        request = self.request()

        sandbox.handler.do_POST(request)

        request.send_response.assert_called_once_with(200)
        request.send_header.assert_any_call("Content-Type", "application/json")
        request.send_header.assert_any_call("Cache-Control", "no-store")
        response = json.loads(request.wfile.getvalue())
        self.assertFalse(response["cached"])
        self.assertEqual(response["summary"]["data_source"], "fixtures")
        self.assertEqual(len(response["stages"]), 6)
        self.assertTrue(all(stage["status"] == "success" for stage in response["stages"]))
        self.assertTrue(response["stages"][4]["output"]["dry_run"])
        self.assertIsNotNone(response["slack_card"])

    def test_options_has_no_body(self):
        request = self.request()

        sandbox.handler.do_OPTIONS(request)

        request.send_response.assert_called_once_with(204)
        request.send_header.assert_any_call("Access-Control-Allow-Methods", "POST, GET, OPTIONS")
        self.assertEqual(request.wfile.getvalue(), b"")

    def test_failure_returns_the_existing_fallback(self):
        request = self.request()
        with patch.object(sandbox, "run_pipeline", side_effect=RuntimeError("test failure")):
            sandbox.handler.do_POST(request)

        request.send_response.assert_called_once_with(200)
        self.assertTrue(json.loads(request.wfile.getvalue())["cached"])


if __name__ == "__main__":
    unittest.main()
