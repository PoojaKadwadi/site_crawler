"""Technology detection: fingerprints, implied technologies, outdated versions, crawl summary, issues and quick check."""
import os
import sys
import tempfile
import threading
import time
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from seo.db import DB
from seo.service import Service
from seo.techdetect import BY_NAME, FINGERPRINTS, detect, outdated

WP_PAGE = '''<!doctype html><html lang="en"><head><meta charset="utf-8"><title>{t}</title><meta name="generator" content="WordPress 5.8.2">
<link rel="stylesheet" href="/wp-content/plugins/elementor/assets/css/frontend.min.css">
<!-- This site is optimized with the Yoast SEO plugin v21.1 - https://yoast.com/ -->
<script src="/wp-includes/js/jquery/jquery.min.js?ver=3.4.1"></script>
<script async src="https://www.googletagmanager.com/gtag/js?id=G-AAAA111111"></script>
<script>gtag('config', 'G-AAAA111111'); gtag('config', 'G-BBBB222222'); ga('create', 'UA-1234567-1', 'auto');</script>
</head><body><main><h1>{t}</h1><p>Fresh eggless cakes baked daily in Bengaluru for birthdays and celebrations.</p>
<a href="/about/">About</a> <a href="/cakes/">Cakes</a></main></body></html>'''


class Site(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def version_string(self):  # the Server header (Python's test server otherwise sends its own first)
        return "nginx/1.18.0"

    def do_GET(self):
        if self.path == "/robots.txt":
            body, ct = "User-agent: *\nDisallow:\n", "text/plain"
        elif self.path.startswith("/wp-includes/js/jquery/"):
            body, ct = "window.jQuery = {fn: {jquery: '3.4.1'}};", "application/javascript"
        elif self.path in ("/", "/about/", "/cakes/"):
            body, ct = WP_PAGE.replace("{t}", f"SweetCrumb {self.path.strip('/') or 'home'} page"), "text/html; charset=utf-8"
        else:
            body, ct = "", "text/css"
        d = body.encode()
        self.send_response(200)
        self.send_header("Content-Type", ct)
        self.send_header("X-Powered-By", "PHP/7.4.3")
        self.send_header("Set-Cookie", "PHPSESSID=abc123; Path=/")
        self.send_header("Content-Length", str(len(d)))
        self.end_headers()
        self.wfile.write(d)


class TestFingerprints(unittest.TestCase):
    def test_integrity(self):
        self.assertGreaterEqual(len(FINGERPRINTS), 140)
        names = [f["name"] for f in FINGERPRINTS]
        self.assertEqual(len(names), len(set(names)), "duplicate fingerprint names")
        for f in FINGERPRINTS:
            for imp in f.get("implies") or []:
                self.assertIn(imp, BY_NAME, f"{f['name']} implies unknown {imp}")

    def test_no_false_positives_from_plain_text(self):
        r = detect("<html><body><p>React quickly. Angular shapes. A vue of hills. Shopify your life. wordpress is a word here.</p></body></html>")
        self.assertEqual(r, [])

    def test_stacks(self):
        nx = {t["name"] for t in detect('<script id="__NEXT_DATA__" type="application/json">{}</script>', headers={"x-vercel-id": "bom1::x"})}
        self.assertEqual(nx, {"Next.js", "React", "Vercel"})
        sh = {t["name"] for t in detect("<script>Shopify.theme = {}</script>", scripts=["https://cdn.shopify.com/s/files/x.js"])}
        self.assertIn("Shopify", sh)
        vk = {t["name"] for t in detect('<script id="vike_pageContext" type="application/json">{}</script><div data-v-1a2b3c4d></div>')}
        self.assertEqual(vk, {"Vike", "Vue.js"})

    def test_outdated_rules(self):
        self.assertIsNotNone(outdated({"name": "PHP", "version": "8.1.30"}))
        self.assertIn("31 December 2026", outdated({"name": "PHP", "version": "8.2.1"}))
        self.assertIn("CVE-2026-109618", outdated({"name": "PHP", "version": "8.4.0"}))   # below the Oct 2026 fix
        self.assertIsNone(outdated({"name": "PHP", "version": "8.4.27"}))
        self.assertIsNotNone(outdated({"name": "jQuery", "version": "3.4.1"}))
        self.assertIsNone(outdated({"name": "jQuery", "version": "3.5.0"}))
        self.assertIsNone(outdated({"name": "Bootstrap", "version": "5.3.3"}))
        self.assertIn("CVE-2019-8331", outdated({"name": "Bootstrap", "version": "4.3.0"}))
        self.assertIsNone(outdated({"name": "WordPress", "version": None}))


class TestTechInCrawl(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.srv = ThreadingHTTPServer(("127.0.0.1", 0), Site)
        threading.Thread(target=cls.srv.serve_forever, daemon=True).start()
        cls.base = f"http://127.0.0.1:{cls.srv.server_address[1]}"
        cls.svc = Service(DB(os.path.join(tempfile.mkdtemp(), "t.db")))
        cls.svc.db.set_setting("allow_private_networks", True)
        cls.p = cls.svc.create_project({"url": cls.base, "crawl_config": {"timeout": 4, "retries": 0, "use_sitemaps": False}})
        cls.cid = cls.svc.start_crawl(cls.p["id"])
        while cls.cid in cls.svc.running:
            time.sleep(0.1)

    @classmethod
    def tearDownClass(cls):
        cls.srv.shutdown()

    def test_summary(self):
        d = {t["name"]: t for t in self.svc.technologies(self.cid)["technologies"]}
        for n in ("WordPress", "PHP", "Nginx", "jQuery", "Elementor", "Yoast SEO", "Google Analytics 4", "Universal Analytics (retired)"):
            self.assertIn(n, d, n)
        self.assertEqual((d["PHP"]["version"], d["jQuery"]["version"], d["Nginx"]["version"]), ("7.4.3", "3.4.1", "1.18.0"))
        self.assertEqual(d["WordPress"]["pages"], 3)
        self.assertEqual(d["Google Analytics 4"]["ids"], ["G-AAAA111111", "G-BBBB222222"])
        self.assertTrue(d["PHP"]["warning"] and d["jQuery"]["warning"])

    def test_issues(self):
        iss = self.svc.list_issues(self.p["id"], {"status": "all", "limit": 500})["issues"]
        outdated_techs = {i["evidence"]["technology"] for i in iss if i["code"] == "tech_outdated"}
        self.assertTrue({"PHP", "jQuery", "WordPress", "Universal Analytics (retired)"} <= outdated_techs)
        self.assertEqual(len([i for i in iss if i["code"] == "tech_outdated" and i["evidence"]["technology"] == "PHP"]), 1)  # site-level: once
        self.assertTrue(any(i["code"] == "tech_multiple_ga4" for i in iss))

    def test_quick_check(self):
        r = self.svc.tech_check(self.base + "/about/")
        names = {t["name"]: t for t in r["technologies"]}
        self.assertEqual(r["status"], 200)
        self.assertIn("WordPress", names)
        self.assertTrue(names["PHP"]["warning"])
        with self.assertRaises(ValueError):
            self.svc.tech_check("")

    def test_quick_check_with_rendering_reads_js_versions(self):
        from seo.render import get_renderer
        rnd, why = get_renderer()
        if not rnd:
            self.skipTest(f"Playwright unavailable: {why}")
        rnd.close()
        r = self.svc.tech_check(self.base + "/", render=True)
        self.assertTrue(r["rendered"])
        jq = next(t for t in r["technologies"] if t["name"] == "jQuery")
        self.assertTrue(any(e.startswith("JavaScript:") for e in jq["evidence"]), jq["evidence"])


if __name__ == "__main__":
    unittest.main()
