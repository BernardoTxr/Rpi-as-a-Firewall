"""Bounded hook checks without Pi hardware, mitmproxy, or a live network."""

import importlib.util
from pathlib import Path
import re
import sys
from types import ModuleType, SimpleNamespace
import unittest
from unittest.mock import Mock, patch


ROOT = Path(__file__).resolve().parents[1]


class DetectorTests(unittest.TestCase):
    def setUp(self):
        self.db = ModuleType("db")
        for name in ("start_writer", "log_event", "stop_writer"):
            setattr(self.db, name, Mock())
        http = ModuleType("mitmproxy.http")
        http.HTTPFlow = object
        http.Response = SimpleNamespace(
            make=lambda status, body, headers: SimpleNamespace(
                status_code=status, content=body, headers=headers
            )
        )
        mitmproxy = ModuleType("mitmproxy")
        mitmproxy.http = http
        modules = {"db": self.db, "mitmproxy": mitmproxy, "mitmproxy.http": http}
        with patch.dict(sys.modules, modules):
            spec = importlib.util.spec_from_file_location(
                "guardian_detector_under_test", ROOT / "guardian" / "detector.py"
            )
            self.detector = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(self.detector)
        self.detector.BLACKLIST = {"blocked.demo"}
        self.detector.SIGNATURE_RE = re.compile("mining.subscribe", re.IGNORECASE)
        self.db.log_event.reset_mock()

    def flow(self, host="target.demo", body="", status=200, source="192.168.4.2"):
        return SimpleNamespace(
            request=SimpleNamespace(
                pretty_host=host,
                pretty_url=f"http://{host}/",
                headers={},
                method="GET",
                get_text=lambda strict=False: body,
            ),
            client_conn=SimpleNamespace(peername=(source, 12345)),
            response=None,
            metadata={},
            upstream_status=status,
        )

    def receive_upstream(self, flow):
        flow.response = SimpleNamespace(status_code=flow.upstream_status)
        self.detector.response(flow)

    def test_normal_request_is_not_rejected_and_is_logged(self):
        flow = self.flow()
        self.detector.request(flow)
        self.assertIsNone(flow.response)
        self.receive_upstream(flow)
        self.assertEqual(flow.response.status_code, 200)
        self.assertEqual(self.db.log_event.call_args.kwargs["action"], "allowed")

    def test_blacklist_rejects_before_upstream_without_double_logging(self):
        flow = self.flow(host="BLOCKED.demo")
        self.detector.request(flow)
        self.assertEqual(flow.response.status_code, 403)
        self.detector.response(flow)
        self.db.log_event.assert_called_once()
        self.assertEqual(self.db.log_event.call_args.kwargs["category"], "blacklist")

    def test_signature_rejects_before_upstream(self):
        flow = self.flow(body="MINING.SUBSCRIBE")
        self.detector.request(flow)
        self.assertEqual(flow.response.status_code, 403)
        self.assertEqual(self.db.log_event.call_args.kwargs["category"], "signature")

    def test_frequency_replaces_the_eleventh_upstream_response(self):
        for index in range(self.detector.MAX_REQUESTS + 1):
            flow = self.flow()
            with patch.object(self.detector.time, "monotonic", return_value=100):
                self.detector.request(flow)
            self.assertIsNone(flow.response)  # Frequency does not preempt forwarding.
            self.receive_upstream(flow)
            self.assertEqual(flow.response.status_code, 200 if index < 10 else 403)
        self.assertEqual(self.db.log_event.call_args.kwargs["category"], "beaconing")

    def test_frequency_window_expires_and_sources_are_separate(self):
        with patch.object(self.detector.time, "monotonic", return_value=100):
            for _ in range(self.detector.MAX_REQUESTS + 1):
                self.detector.request(self.flow())
        other = self.flow(source="192.168.4.3")
        self.detector.request(other)
        self.receive_upstream(other)
        self.assertEqual(other.response.status_code, 200)
        later = self.flow()
        with patch.object(self.detector.time, "monotonic", return_value=131):
            self.detector.request(later)
        self.receive_upstream(later)
        self.assertEqual(later.response.status_code, 200)

    def test_upstream_403_is_logged_instead_of_mistaken_for_our_block(self):
        flow = self.flow(status=403)
        self.detector.request(flow)
        self.receive_upstream(flow)
        self.db.log_event.assert_called_once()
        self.assertEqual(self.db.log_event.call_args.kwargs["action"], "allowed")
        self.assertFalse(flow.metadata.get("guardian_blocked", False))

    def test_load_accepts_the_mitmproxy_loader_argument(self):
        self.detector.load(SimpleNamespace())
        self.assertIn("blocked.demo", self.detector.BLACKLIST)

    def test_shutdown_flushes_the_writer(self):
        self.detector.done()
        self.db.stop_writer.assert_called_once()


if __name__ == "__main__":
    unittest.main()
