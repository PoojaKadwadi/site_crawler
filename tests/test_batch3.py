"""Batch 3: carbon estimate, XPath extraction, bulk speed tests (scoped issues), and real-browser extras
(axe-core accessibility, mobile usability, screenshots, custom JavaScript)."""
import os
import sys
import tempfile
import time
import unittest
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from seo import carbon, lighthouse
from seo.custom import parse, validate_rules, xpath_values
from seo.db import DB
from seo.service import Service
from tests import fixture_site


def wait(svc, cid):
    while cid in svc.running:
        time.sleep(0.1)
    return svc.crawl(cid)


class TestCarbonAndXPath(unittest.TestCase):
    def test_carbon_matches_official_rating_boundaries(self):
        # Sustainable Web Design Digital Carbon Ratings (SWDM v4): transfer size (KB) at each boundary
        for kb, want in [(272.5, "A+"), (531.15, "A"), (975.85, "B"), (1410.39, "C"), (1875.01, "D"), (2419.56, "E"), (2500, "F")]:
            self.assertEqual(carbon.estimate(kb * 1000)["rating"], want, kb)
        self.assertAlmostEqual(carbon.KWH_PER_GB, 0.300, places=3)
        self.assertIsNone(carbon.estimate(0))

    def test_xpath(self):
        r = parse('<html><head><meta name="author" content="Asha"></head><body><ul><li><a href="/a">A</a></li><li><a href="/b">B</a></li></ul>'
                  '<ul><li><a href="/c">C</a></li></ul><p>Hi <b>there</b></p></body></html>')
        self.assertEqual(xpath_values(r, "//meta[@name='author']/@content"), ["Asha"])
        self.assertEqual(xpath_values(r, "//ul/li[1]/a"), ["A", "C"])        # positional predicate per parent
        self.assertEqual(xpath_values(r, "//li[last()]/a/@href"), ["/b", "/c"])
        self.assertEqual(xpath_values(r, "//p/text()"), ["Hi"])
        with self.assertRaises(ValueError):
            validate_rules([{"name": "X", "type": "xpath", "pattern": "//a[position()<3]"}])
        self.assertEqual(validate_rules([{"name": "X", "type": "xpath", "pattern": "//title", "where": "text"}])[0]["where"], "html")


class TestBulkSpeed(unittest.TestCase):
    def test_bulk_speed_creates_scoped_issues(self):
        fixture_site.state["fixed"] = False
        srv, base = fixture_site.start()
        self.addCleanup(srv.shutdown)
        svc = Service(DB(os.path.join(tempfile.mkdtemp(), "bs.db")))
        svc.db.set_setting("allow_private_networks", True)
        p = svc.create_project({"url": base, "crawl_config": {"timeout": 4, "retries": 0}})
        cid = svc.start_crawl(p["id"]); wait(svc, cid)
        before = {i["fingerprint"]: i["status"] for i in svc.list_issues(p["id"], {"status": "all", "limit": 2000})["issues"]}
        ready = {"ready": True, "node": "v22", "lighthouse": "12", "axe": "4", "chrome": "/x", "problems": [], "install": {}}

        def fake_run(url, strategy="mobile", timeout=240):
            slow = url.rstrip("/") == base.rstrip("/")
            return {"url": url, "strategy": strategy, "engine": "local", "error": None,
                    "category_scores": {"performance": 35 if slow else 95, "accessibility": 90},
                    "lab": {"largest-contentful-paint": {"value": 5200 if slow else 1200, "display": "5.2 s" if slow else "1.2 s"},
                            "cumulative-layout-shift": {"value": 0.31 if slow else 0.01, "display": "0.31" if slow else "0.01"},
                            "total-blocking-time": {"value": 900 if slow else 20, "display": "900 ms"}},
                    "page_weight_bytes": 3_000_000 if slow else 400_000, "carbon": carbon.estimate(3_000_000 if slow else 400_000),
                    "opportunities": [], "diagnostics": [], "field_url": None, "field_origin": None}
        with mock.patch.object(lighthouse, "status", return_value=ready), mock.patch.object(lighthouse, "run_local", side_effect=fake_run):
            svc.start_bulk_speed(p["id"], "mobile", 5)
            for _ in range(100):
                if svc.speed_jobs[p["id"]]["state"] != "running":
                    break
                time.sleep(0.1)
        st = svc.bulk_speed_status(p["id"])
        self.assertEqual(st["job"]["state"], "done")
        self.assertEqual(len(st["results"]), 5)
        self.assertTrue(st["carbon_average"])
        codes = {(i["code"], i["url"]) for i in svc.list_issues(p["id"], {"status": "all", "limit": 2000})["issues"]}
        for c in ("lab_lcp_poor", "lab_cls_poor", "lab_tbt_poor", "lab_perf_poor", "carbon_rating_poor"):
            self.assertIn((c, st["results"][[r["url"].rstrip("/") for r in st["results"]].index(base.rstrip("/"))]["url"]), codes, c)
        after = {i["fingerprint"]: i["status"] for i in svc.list_issues(p["id"], {"status": "all", "limit": 2000})["issues"]}
        changed = [fp for fp, stt in before.items() if after.get(fp) != stt]
        self.assertEqual(changed, [], "a partial speed run must not change unrelated issues")


@unittest.skipUnless(lighthouse.axe_path(), "axe-core not installed in tools/")
class TestBrowserExtras(unittest.TestCase):
    def test_axe_mobile_screenshot_and_custom_js(self):
        from seo.render import get_renderer
        r, why = get_renderer()
        if not r:
            self.skipTest(f"Playwright unavailable: {why}")
        r.close()
        fixture_site.state["fixed"] = False
        srv, base = fixture_site.start()
        self.addCleanup(srv.shutdown)
        svc = Service(DB(os.path.join(tempfile.mkdtemp(), "bx.db")))
        svc.db.set_setting("allow_private_networks", True)
        p = svc.create_project({"url": base, "crawl_config": {"timeout": 10, "retries": 0, "max_pages": 8, "use_sitemaps": False,
                                "run_axe": True, "mobile_checks": True, "screenshots": True,
                                "custom_js": [{"name": "Link count", "code": "return document.querySelectorAll('a').length;"},
                                              {"name": "Broken snippet", "code": "throw new Error('oops');"}]}})
        cid = svc.start_crawl(p["id"]); wait(svc, cid)
        rows = svc.db.query("SELECT url, data FROM pages WHERE crawl_id=? AND kind='page' AND status=200", (cid,))
        renders = [(r["url"], (r["data"] or {}).get("render") or {}) for r in rows]
        self.assertTrue(any("axe" in rd for _, rd in renders), "axe-core should run on rendered pages")
        self.assertTrue(any(rd.get("mobile", {}).get("viewport") == 390 for _, rd in renders))
        shot_url = next(u for u, rd in renders if rd.get("screenshot"))
        img = svc.screenshot(cid, shot_url)
        self.assertEqual(img[:2], b"\xff\xd8")  # JPEG
        custom = {r["url"]: (r["data"] or {}).get("custom") or {} for r in rows}
        home = custom[next(u for u in custom if u.rstrip("/") == base.rstrip("/"))]
        self.assertGreater(int(home["Link count"]["values"][0]), 5)
        self.assertFalse(home["Broken snippet"]["match"])                 # errors are contained, the crawl continues
        self.assertIn("oops", home["Broken snippet"].get("error", ""))
        found = {i["code"] for i in svc.list_issues(p["id"], {"status": "all", "limit": 2000})["issues"]}
        self.assertTrue({"axe_violations", "mobile_small_targets", "mobile_small_text", "mobile_horizontal_scroll"} & found)


if __name__ == "__main__":
    unittest.main()
