import base64
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from urllib.error import HTTPError
from io import BytesIO

from own_model.phase6_license_audit import collect_licences


class _Response:
    def __init__(self, payload):
        self.payload = json.dumps(payload).encode()
    def __enter__(self): return self
    def __exit__(self, *args): return False
    def read(self): return self.payload


class Phase6LicenceAuditTests(unittest.TestCase):
    def test_resumes_and_does_not_repeat_completed_lookups(self):
        body = "SPDX-License-Identifier: CC0-1.0"
        payload = {
            "license": {"spdx_id": "CC0-1.0", "name": "CC0"},
            "content": base64.b64encode(body.encode()).decode(),
            "html_url": "https://github.com/a/b/blob/HEAD/LICENSE",
        }
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            calls = []
            def fetch(request, timeout):
                calls.append(request.full_url)
                return _Response(payload)
            with patch("own_model.phase6_license_audit.urllib.request.urlopen", side_effect=fetch):
                first = collect_licences(["a/b"], root, "token", request_delay_seconds=0)
            self.assertEqual(first[0]["status"], "LICENSE_FOUND")
            self.assertEqual(len(calls), 1)
            with patch("own_model.phase6_license_audit.urllib.request.urlopen", side_effect=AssertionError("must reuse cache")):
                second = collect_licences(["a/b"], root, "token", request_delay_seconds=0)
            self.assertEqual(second[0]["status"], "LICENSE_FOUND")

    def test_rate_limited_repository_is_pending_and_retried_next_run(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            headers = {"X-RateLimit-Remaining": "0", "X-RateLimit-Reset": "2000000000"}
            error = HTTPError("https://api.github.com/repos/a/b/license", 403, "rate limited", headers, BytesIO(b""))
            with patch("own_model.phase6_license_audit.urllib.request.urlopen", side_effect=error):
                first = collect_licences(["a/b", "c/d"], root, "token", request_delay_seconds=0)
            self.assertTrue(all(row["status"] == "PENDING_RATE_LIMIT" for row in first))
            body = "SPDX-License-Identifier: CC0-1.0"
            payload = {
                "license": {"spdx_id": "CC0-1.0", "name": "CC0"},
                "content": base64.b64encode(body.encode()).decode(),
                "html_url": "https://github.com/a/b/blob/HEAD/LICENSE",
            }
            with patch("own_model.phase6_license_audit.urllib.request.urlopen", side_effect=lambda *a, **k: _Response(payload)) as fetch:
                second = collect_licences(["a/b", "c/d"], root, "token", request_delay_seconds=0)
            self.assertTrue(all(row["status"] == "LICENSE_FOUND" for row in second))
            self.assertEqual(fetch.call_count, 2)

    def test_waits_for_rate_limit_reset_within_budget(self):
        import time
        with tempfile.TemporaryDirectory() as tmp:
            headers = {"X-RateLimit-Remaining": "0", "X-RateLimit-Reset": str(int(time.time()) + 1)}
            error = HTTPError("https://api.github.com/repos/a/b/license", 403, "rate limited", headers, BytesIO(b""))
            body = "SPDX-License-Identifier: CC0-1.0"
            payload = {
                "license": {"spdx_id": "CC0-1.0", "name": "CC0"},
                "content": base64.b64encode(body.encode()).decode(),
                "html_url": "https://github.com/a/b/blob/HEAD/LICENSE",
            }
            with patch("own_model.phase6_license_audit.urllib.request.urlopen", side_effect=[error, _Response(payload)]) as fetch:
                with patch("own_model.phase6_license_audit.time.sleep"):
                    rows = collect_licences(
                        ["a/b"], Path(tmp), "token", request_delay_seconds=0,
                        max_total_rate_limit_wait_seconds=10,
                    )
            self.assertEqual(rows[0]["status"], "LICENSE_FOUND")
            self.assertEqual(fetch.call_count, 2)

    def test_missing_license_is_terminal_not_approved(self):
        with tempfile.TemporaryDirectory() as tmp:
            error = HTTPError("https://api.github.com/repos/a/b/license", 404, "missing", {}, BytesIO(b""))
            with patch("own_model.phase6_license_audit.urllib.request.urlopen", side_effect=error) as fetch:
                rows = collect_licences(["a/b"], Path(tmp), "token", request_delay_seconds=0)
                again = collect_licences(["a/b"], Path(tmp), "token", request_delay_seconds=0)
            self.assertEqual(rows[0]["status"], "NO_LICENSE_FOUND")
            self.assertEqual(again[0]["status"], "NO_LICENSE_FOUND")
            self.assertEqual(fetch.call_count, 1)

    def test_transient_http_error_is_retried_and_recovers(self):
        body = "SPDX-License-Identifier: CC0-1.0"
        payload = {
            "license": {"spdx_id": "CC0-1.0", "name": "CC0"},
            "content": base64.b64encode(body.encode()).decode(),
            "html_url": "https://github.com/a/b/blob/HEAD/LICENSE",
        }
        transient = HTTPError("https://api.github.com/repos/a/b/license", 500, "server error", {}, BytesIO(b""))
        with tempfile.TemporaryDirectory() as tmp:
            with patch(
                "own_model.phase6_license_audit.urllib.request.urlopen",
                side_effect=[transient, _Response(payload)],
            ) as fetch, patch("own_model.phase6_license_audit.time.sleep"):
                rows = collect_licences(["a/b"], Path(tmp), "token", request_delay_seconds=0)
            self.assertEqual(rows[0]["status"], "LICENSE_FOUND")
            self.assertEqual(fetch.call_count, 2)
            self.assertEqual(rows[0]["transient_attempts"], 1)

    def test_transient_failures_stop_after_three_attempts_and_remain_retryable(self):
        transient = HTTPError("https://api.github.com/repos/a/b/license", 500, "server error", {}, BytesIO(b""))
        with tempfile.TemporaryDirectory() as tmp:
            with patch(
                "own_model.phase6_license_audit.urllib.request.urlopen",
                side_effect=[transient, transient, transient],
            ) as fetch, patch("own_model.phase6_license_audit.time.sleep"):
                rows = collect_licences(["a/b"], Path(tmp), "token", request_delay_seconds=0)
            self.assertEqual(rows[0]["status"], "HTTP_ERROR")
            self.assertEqual(rows[0]["transient_attempts"], 3)
            self.assertEqual(fetch.call_count, 3)


if __name__ == "__main__":
    unittest.main()
