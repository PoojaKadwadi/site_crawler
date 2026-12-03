"""Speed test engines: local Lighthouse (no key) and Google PageSpeed with a quota pause."""
import os
import sys
import tempfile
import time
import unittest
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from seo import lighthouse, pagespeed
from seo.db import DB
from seo.service import Service

READY = {"ready": True, "node": "v22", "lighthouse": "12.8.2", "chrome": "/x/chrome", "problems": [], "install": {}}
NOT_READY = {"ready": False, "node": None, "lighthouse": None, "chrome": None, "problems": ["Node.js isn't installed."], "install": {}}


class TestSpeedEngines(unittest.TestCase):
    def setUp(self):
        self.svc = Service(DB(os.path.join(tempfile.mkdtemp(), "s.db")))
        self.pid = self.svc.create_project({"url": "https://example.com"})["id"]

    def test_parser_handles_lighthouse12_object_items(self):
        lhr = {"categories": {"performance": {"score": 0.9}}, "audits": {
            "dom-size": {"title": "Avoid an excessive DOM size", "score": 0.5, "details": {"type": "table", "items": {"0": {"x": 1}}}},
            "unused-css-rules": {"title": "Reduce unused CSS", "score": 0.4, "details": {"type": "opportunity", "overallSavingsMs": 300,
                                                                                        "items": [{"url": "https://e.com/a.css", "wastedBytes": 2048}]}}}}
        r = pagespeed.parse_result({"lighthouseResult": lhr}, "https://e.com/", "mobile")
        self.assertEqual(r["opportunities"][0]["items"][0]["resource"], "https://e.com/a.css")
        self.assertEqual(r["diagnostics"][0]["items"], [])

    def test_auto_prefers_local_when_installed(self):
        with mock.patch.object(lighthouse, "status", return_value=READY):
            self.assertEqual(self.svc.speed_engine(), "local")
        with mock.patch.object(lighthouse, "status", return_value=NOT_READY):
            self.assertEqual(self.svc.speed_engine(), "google")
        self.svc.update_settings({"speed_engine": "google"})
        with mock.patch.object(lighthouse, "status", return_value=READY):
            self.assertEqual(self.svc.speed_engine(), "google")
        with self.assertRaises(ValueError):
            self.svc.update_settings({"speed_engine": "bogus"})

    def test_quota_pause_after_429(self):
        calls = []

        def fake(url, strategy, key):
            calls.append(url)
            return {"error": "PageSpeed API returned HTTP 429. Quota exceeded for quota metric 'Queries'", "url": url, "strategy": strategy}
        with mock.patch.object(lighthouse, "status", return_value=NOT_READY), mock.patch.object(pagespeed, "run_pagespeed", side_effect=fake):
            r1 = self.svc.run_pagespeed(self.pid, "https://example.com/", "mobile")
            self.assertIn("shared quota", r1["error"])
            self.assertIn("local speed test", r1["error"])
            self.assertGreater(self.svc.psi_paused_until(), time.time())
            r2 = self.svc.run_pagespeed(self.pid, "https://example.com/", "mobile")
            self.assertIn("used up for today", r2["error"])
            self.assertEqual(len(calls), 1)  # Google isn't called again while paused
            self.svc._auto_pagespeed(self.pid, "https://example.com/")
            self.assertEqual(len(calls), 1)  # automatic tests skip while paused
        self.assertFalse(self.svc.list_pagespeed(self.pid))  # failures aren't stored as results

    def test_local_results_are_stored_and_labelled(self):
        res = {"url": "https://example.com/", "strategy": "mobile", "engine": "local", "error": None, "category_scores": {"performance": 97},
               "lab": {}, "field_url": None, "field_origin": None, "opportunities": [], "diagnostics": [], "source": "Lighthouse (local)"}
        with mock.patch.object(lighthouse, "status", return_value=READY), mock.patch.object(lighthouse, "run_local", return_value=res):
            r = self.svc.run_pagespeed(self.pid, "https://example.com/", "mobile")
        self.assertEqual(r["engine"], "local")
        self.assertEqual(self.svc.list_pagespeed(self.pid)[0]["data"]["engine"], "local")

    def test_safety(self):
        with mock.patch.object(lighthouse, "status", return_value=NOT_READY):
            self.assertIn("can't reach", self.svc.run_pagespeed(self.pid, "http://127.0.0.1:8000/", "mobile")["error"])
        with mock.patch.object(lighthouse, "status", return_value=READY):
            self.assertIn("private network", self.svc.run_pagespeed(self.pid, "http://192.168.1.10/", "mobile")["error"])
            r = lighthouse.run_local("javascript:alert(1)", "mobile")
            self.assertIn("http(s)", r["error"])
        with mock.patch.object(lighthouse, "_node", return_value=None):
            st = lighthouse.status()
            self.assertFalse(st["ready"])
            self.assertTrue(any("nodejs.org" in p for p in st["problems"]))


@unittest.skipUnless(lighthouse.installed_version() and lighthouse.chrome_path(), "Lighthouse not installed in tools/")
class TestRealLighthouse(unittest.TestCase):
    def test_real_run_against_fixture(self):
        from tests import fixture_site
        srv, base = fixture_site.start()
        self.addCleanup(srv.shutdown)
        r = lighthouse.run_local(base + "/about", "desktop")
        self.assertIsNone(r.get("error"), r.get("error"))
        self.assertEqual(r["engine"], "local")
        self.assertIn("performance", r["category_scores"])
        self.assertIn("largest-contentful-paint", r["lab"])
        self.assertIsNone(r["field_url"])


if __name__ == "__main__":
    unittest.main()
