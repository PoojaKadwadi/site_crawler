"""Skill gap review part 3: seo-sitemap, seo-hreflang, seo-agentic, seo-sxo, seo-drift."""
import os
import sys
import tempfile
import threading
import time
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from seo.analyzer import hreflang_problem
from seo.db import DB
from seo.service import Service

STATE = {"v": 1}
B = {}


def page(title, body, head=""):
    return f'<!doctype html><html lang="en"><head><meta charset="utf-8"><title>{title}</title>{head}</head><body><main>{body}</main></body></html>'


def routes():
    b = B["b"]
    hl = (f'<link rel="alternate" hreflang="en" href="{b}/intl/en"><link rel="alternate" hreflang="kn" href="{b.replace("http://", "https://")}/intl/kn">'
          f'<link rel="alternate" hreflang="x-default" href="{b}/intl/en"><link rel="alternate" hreflang="x-default" href="{b}/">')
    r = {
        "/": page("Cab service home page", "<h1>Home</h1>" + "".join(f'<a href="{u}">{u}</a> ' for u in
               ("/a", "/b", "/c", "/d", "/e", "/f", "/intl/en", "/challenge", "/blog/bengaluru-to-mysore-cab", "/blog/how-to-pack", "/watched"))),
        "/intl/en": page("English page", "<h1>EN</h1><p>English.</p>", hl),
        "/challenge": page("Just a moment...", '<div id="cf-chl-widget">Checking your browser</div>'),
        "/blog/bengaluru-to-mysore-cab": page("Bengaluru to Mysore Cab | Blog", "<h1>Bengaluru to Mysore cab</h1><p>" + "Our trip notes. " * 40 + "</p>",
                                             '<meta property="og:type" content="article">'),
        "/blog/how-to-pack": page("How to pack for a road trip | Blog", "<h1>How to pack</h1><p>" + "Packing notes. " * 40 + "</p>", '<meta property="og:type" content="article">'),
        "/watched": page("Watched page", "<h1>Watched heading</h1><p>Content.</p>") if STATE["v"] == 1 else
                    page("Watched page", "<p>Content.</p>", '<meta name="robots" content="noindex">'),
    }
    for x in "abcdef":
        r[f"/{x}"] = page(f"Page {x}", f"<h1>Page {x}</h1><p>Text {x}.</p>")
    return r


class Site(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def _send(self, code, body, ctype):
        d = body.encode()
        self.send_response(code); self.send_header("Content-Type", ctype); self.send_header("Content-Length", str(len(d))); self.end_headers(); self.wfile.write(d)

    def do_GET(self):
        b = B["b"]
        if self.path == "/robots.txt":
            return self._send(200, f"User-agent: *\nDisallow: /secret-admin/\nContent-Signal: search=yes, ai-train=no\nSitemap: {b}/sitemap.xml\nSitemap: {b}/news.xml\n", "text/plain")
        if self.path == "/sitemap.xml":
            return self._send(200, '<?xml version="1.0"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" xmlns:image="http://www.google.com/schemas/sitemap-image/1.1">'
                              f'<url><loc>{b}/</loc><lastmod>2031-01-01</lastmod><image:image><image:loc>{b}/i.jpg</image:loc><image:caption>Cab</image:caption></image:image></url>'
                              f'<url><loc>{b}/a</loc></url></urlset>', "application/xml")
        if self.path == "/news.xml":
            items = "".join(f'<url><loc>{b}/a</loc><news:news><news:title>t{i}</news:title></news:news></url>' for i in range(1001))
            return self._send(200, '<?xml version="1.0"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" xmlns:news="http://www.google.com/schemas/sitemap-news/0.9">'
                              + items + "</urlset>", "application/xml")
        rt = routes()
        if self.path == "/challenge":
            return self._send(403, rt["/challenge"], "text/html")
        if self.path in rt:
            return self._send(200, rt[self.path], "text/html; charset=utf-8")
        return self._send(404, "nope", "text/plain")


def wait(svc, cid):
    while cid in svc.running:
        time.sleep(0.1)


class TestGap3(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.srv = ThreadingHTTPServer(("127.0.0.1", 0), Site); threading.Thread(target=cls.srv.serve_forever, daemon=True).start()
        B["b"] = cls.base = f"http://127.0.0.1:{cls.srv.server_address[1]}"
        cls.svc = Service(DB(os.path.join(tempfile.mkdtemp(), "g3.db")))
        cls.svc.db.set_setting("allow_private_networks", True)
        cls.p = cls.svc.create_project({"url": cls.base, "crawl_config": {"timeout": 4, "retries": 0}})
        STATE["v"] = 1
        cls.c1 = cls.svc.start_crawl(cls.p["id"]); wait(cls.svc, cls.c1)
        STATE["v"] = 2
        cls.c2 = cls.svc.start_crawl(cls.p["id"]); wait(cls.svc, cls.c2)
        STATE["v"] = 1
        iss = cls.svc.list_issues(cls.p["id"], {"status": "all", "limit": 3000})["issues"]
        cls.found = {}
        for i in iss:
            cls.found.setdefault(i["code"], []).append(i)

    @classmethod
    def tearDownClass(cls):
        cls.srv.shutdown()

    def one(self, code, url_end=None):
        for i in self.found.get(code, []):
            if url_end is None or i["url"].endswith(url_end):
                return i
        return None

    def test_hreflang_iso_validation(self):
        for good in ("en", "en-GB", "zh-Hant", "zh-Hans-US", "kn-IN", "x-default", "be"):
            self.assertIsNone(hreflang_problem(good), good)
        for bad in ("en-uk", "eng", "jp", "en-EU", "es-419", "in", "de-DE-x"):
            self.assertIsNotNone(hreflang_problem(bad), bad)

    def test_hreflang_set_checks(self):
        self.assertTrue(self.one("hreflang_mixed_protocol", "/intl/en"))
        self.assertTrue(self.one("hreflang_multiple_x_default", "/intl/en"))

    def test_sitemap_checks(self):
        self.assertTrue(self.one("sitemap_future_lastmod", "/sitemap.xml"))
        self.assertIn("image:caption", self.one("sitemap_deprecated_image_tags", "/sitemap.xml")["evidence"]["tags"])
        self.assertTrue(self.one("sitemap_too_large", "/news.xml"))                        # 1,001 news entries
        miss = self.one("indexable_not_in_sitemap")
        self.assertTrue(miss and miss["evidence"]["count"] >= 5)

    def test_agent_access(self):
        self.assertTrue(self.one("bot_challenge_page", "/challenge"))
        self.assertIn("/secret-admin/", self.one("robots_lists_private_paths")["evidence"]["paths"])
        rep = self.svc.geo_local_report(self.c2)
        self.assertEqual(rep["ai"]["content_signals"], ["search=yes, ai-train=no"])

    def test_intent_mismatch(self):
        m = self.one("intent_page_type_mismatch", "/blog/bengaluru-to-mysore-cab")
        self.assertTrue(m and m["evidence"]["intent"] == "transactional")
        self.assertIsNone(self.one("intent_page_type_mismatch", "/blog/how-to-pack"))     # informational article is fine

    def test_drift_severity_and_alerts(self):
        d = self.svc.compare(self.c1, self.c2)["drift"]
        changes = {(i["change"], i["url"].replace(self.base, "")) for i in d["items"]}
        self.assertIn(("Page became not indexable", "/watched"), changes)
        self.assertIn(("H1 removed", "/watched"), changes)
        self.assertGreaterEqual(d["counts"]["critical"], 1)
        self.assertEqual(d["items"][0]["severity"], "critical")                            # sorted by severity
        alerts = {a["type"] for a in self.svc.db.query("SELECT type FROM alerts WHERE project_id=?", (self.p["id"],))}
        self.assertIn("became_noindex", alerts)
        self.assertIn("seo_elements_lost", alerts)


if __name__ == "__main__":
    unittest.main()
