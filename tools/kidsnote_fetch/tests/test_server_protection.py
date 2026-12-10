"""Guards for the Kidsnote server-protection logic (request pacing).

These tests fail if the 1 s API / 2 s media floor is lowered, if the client
stops routing traffic through PacedSession, or if the pacer is bypassed.
Do not delete or weaken them; see AGENTS.md.
"""
import ast
import sys
import time
import unittest
from pathlib import Path
from unittest.mock import patch

import requests

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import pacing  # noqa: E402
import fetch  # noqa: E402

APP = Path(pacing.__file__).resolve().parent


class ServerProtectionTest(unittest.TestCase):
    def test_floor_constants(self):
        self.assertGreaterEqual(pacing.MIN_API_INTERVAL, 1.0)
        self.assertGreaterEqual(pacing.MIN_MEDIA_INTERVAL, 2.0)
        self.assertGreaterEqual(pacing.API_INTERVAL, pacing.MIN_API_INTERVAL)
        self.assertGreaterEqual(pacing.MEDIA_INTERVAL, pacing.MIN_MEDIA_INTERVAL)
        self.assertGreaterEqual(pacing.COOLDOWN_SECONDS, 3600)

    def test_intervals_cannot_go_below_floor(self):
        for value in (0, -1, 0.1, float("nan"), float("-inf"), None, "fast"):
            with self.subTest(value=value):
                pacer = pacing.RequestPacer(api_interval=value, media_interval=value)
                self.assertGreaterEqual(pacer.api_interval, 1.0)
                self.assertGreaterEqual(pacer.media_interval, 2.0)
                pacer.api_interval = value
                pacer.media_interval = value
                self.assertGreaterEqual(pacer.api_interval, 1.0)
                self.assertGreaterEqual(pacer.media_interval, 2.0)

    def test_consecutive_requests_are_spaced(self):
        pacer = pacing.RequestPacer()
        with patch("pacing.random.uniform", return_value=0):
            pacer.wait()
            start = time.monotonic()
            pacer.wait()
        self.assertGreaterEqual(time.monotonic() - start, 0.95)

    def test_paced_session_waits_before_every_request(self):
        calls = []
        pacer = pacing.RequestPacer()
        session = pacing.PacedSession(pacer)
        with patch.object(pacer, "wait", side_effect=lambda media=False: calls.append(media)), \
                patch.object(requests.Session, "request", return_value="ok"):
            self.assertEqual(session.get("https://example.invalid/a"), "ok")
            self.assertEqual(session.get("https://example.invalid/b", stream=True), "ok")
        self.assertEqual(calls, [False, True])

    def test_paced_session_requires_pacer(self):
        with self.assertRaises(TypeError):
            pacing.PacedSession(None)

    def test_fetch_uses_paced_session(self):
        sess = fetch._baseline_session()
        self.addCleanup(sess.close)
        self.assertIsInstance(sess, pacing.PacedSession)
        source = (APP / "fetch.py").read_text(encoding="utf-8")
        tree = ast.parse(source)
        for node in ast.walk(tree):
            if (isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute)
                    and node.func.attr == "Session" and getattr(node.func.value, "id", "") == "requests"):
                self.fail("fetch.py must not create a plain requests.Session")

    def test_kidsnote_requests_only_through_pacer(self):
        banned = ("requests.get(", "requests.post(", "requests.request(", "httpx.", "aiohttp.ClientSession(")
        for name in ("fetch.py", "pacing.py"):
            text = (APP / name).read_text(encoding="utf-8")
            for token in banned:
                self.assertNotIn(token, text, f"{name} sends traffic outside the pacer: {token}")

    def test_provenance_marker(self):
        self.assertEqual(pacing.PROVENANCE, "rk-1e65fd3e-redchupa")


if __name__ == "__main__":
    unittest.main()
