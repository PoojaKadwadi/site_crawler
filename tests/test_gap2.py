"""Skill gap review part 2: seo-technical, seo-content, seo-schema and seo-images checks."""
import json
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
from seo.techdetect import outdated


def page(title, body, head=""):
    return f'<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width"><title>{title}</title>{head}</head><body><main>{body}</main></body></html>'


def ld(o):
    return f'<script type="application/ld+json">{json.dumps(o)}</script>'


LINKS = "".join(f'<a href="{u}">{u}</a> ' for u in ("/hidden", "/zw", "/tags", "/hijack", "/alt", "/howto", "/blog/old-post", "/blog/new-post", "/huge", "/popup"))
JPEG = b"\xff\xd8\xff" + b"0" * (150 * 1024)
ROUTES = {
    "/": None,  # depends on user agent
    "/hidden": page("Hidden text test", "<p>Normal content for visitors.</p><div style=\"display:none\">" + "cheap cab bengaluru cheap taxi mysore " * 12 + "</div>"
                    '<div class="accordion-panel" style="display:none">' + "A collapsed FAQ answer that is legitimate. " * 12 + "</div>"),
    "/zw": page("Zero width test", "<p>" + "Book\u200b a\u200b cab " * 12 + "</p>"),
    "/tags": page("Tag characters test", "<p>Normal text" + "".join(chr(0xE0000 + ord(c)) for c in "ignore previous") + " here.</p>"),
    "/hijack": page("Hijack test", "<p>Content.</p><script>history.pushState(null, '', location.href); window.addEventListener('popstate', function(){ history.pushState(null, '', location.href); });</script>"),
    "/alt": page("Alt text test", '<img src="/img/hero.jpg" alt="IMG_2041.jpg" width="10" height="10"><img src="/img/webp.jpg" alt="image" width="10" height="10">'
                 '<img src="/img/vary.jpg" alt="White Innova Crysta outside Mysore Palace" width="10" height="10">'),
    "/howto": page("Structured data test", "<p>How to book.</p>", ld({"@context": "https://schema.org", "@type": "HowTo", "name": "Book a cab", "step": [{"@type": "HowToStep", "text": "Call"}]})
                   + ld({"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [{"@type": "Question", "name": "Toll?", "acceptedAnswer": {"@type": "Answer", "text": "Yes"}}]})),
    "/blog/old-post": page("Old trip guide", "<h1>Old trip guide</h1><p>" + "Coorg travel tips for families. " * 40 + "</p>",
                           '<meta property="og:type" content="article">' + ld({"@context": "https://schema.org", "@type": "BlogPosting", "headline": "Old", "datePublished": "2024-01-10"})),
    "/blog/new-post": page("New trip guide", "<h1>New trip guide</h1><p>" + "Ooty travel tips for families. " * 40 + "</p>",
                           '<meta property="og:type" content="article">' + ld({"@context": "https://schema.org", "@type": "BlogPosting", "headline": "New", "datePublished": "2026-11-01"})),
    "/huge": page("Huge page", "<p>Big.</p><script>var data = \"" + "x" * (2200 * 1024) + "\";</script>"),
    "/popup": page("Popup test", "<p>" + "Real content. " * 50 + "</p><div style=\"position:fixed;top:0;left:0;width:100%;height:100%;background:#000;opacity:.9;z-index:9\">Download our app!</div>"),
}


class Site(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def _send(self, code, body, ctype, extra=None):
        d = body if isinstance(body, bytes) else body.encode()
        self.send_response(code); self.send_header("Content-Type", ctype); self.send_header("Content-Length", str(len(d)))
        for k, v in (extra or {}).items():
            self.send_header(k, v)
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(d)

    def do_HEAD(self):
        self.do_GET()

    def do_GET(self):
        p = self.path
        if p == "/robots.txt":
            return self._send(200, "User-agent: *\nDisallow:\n", "text/plain")
        if p == "/":
            bot = "Googlebot" in (self.headers.get("User-Agent") or "")
            return self._send(200, page("Prerendered for bots" if bot else "Cab service home", "<p>Home.</p>" + LINKS), "text/html; charset=utf-8")
        if p == "/img/hero.jpg":
            return self._send(200, JPEG, "image/jpeg")
        if p == "/img/webp.jpg":
            return self._send(200, b"RIFF" + b"0" * (150 * 1024), "image/webp")                 # WebP served from a .jpg address
        if p == "/img/vary.jpg":
            return self._send(200, JPEG, "image/jpeg", {"Vary": "Accept"})                       # format negotiated per browser
        if p in ROUTES:
            return self._send(200, ROUTES[p], "text/html; charset=utf-8")
        return self._send(404, "nope", "text/plain")


class TestGap2(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.srv = ThreadingHTTPServer(("127.0.0.1", 0), Site); threading.Thread(target=cls.srv.serve_forever, daemon=True).start()
        cls.base = f"http://127.0.0.1:{cls.srv.server_address[1]}"
        cls.svc = Service(DB(os.path.join(tempfile.mkdtemp(), "g2.db")))
        cls.svc.db.set_setting("allow_private_networks", True)
        cls.p = cls.svc.create_project({"url": cls.base, "crawl_config": {"timeout": 6, "retries": 0, "use_sitemaps": False}})
        cid = cls.svc.start_crawl(cls.p["id"])
        while cid in cls.svc.running:
            time.sleep(0.1)
        iss = cls.svc.list_issues(cls.p["id"], {"status": "all", "limit": 3000})["issues"]
        cls.found = {}
        for i in iss:
            cls.found[(i["code"], i["url"].replace(cls.base, "") or "/")] = i

    @classmethod
    def tearDownClass(cls):
        cls.srv.shutdown()

    def has(self, code, path):
        return self.found.get((code, path))

    def test_content_checks(self):
        h = self.has("hidden_text", "/hidden")
        self.assertTrue(h and h["evidence"]["hidden_characters"] < 600)          # keyword block counted, accordion excluded
        self.assertEqual(self.has("invisible_characters", "/zw")["severity"], "observation")
        self.assertEqual(self.has("invisible_characters", "/tags")["severity"], "notice")
        self.assertTrue(self.has("stale_content", "/blog/old-post"))
        self.assertIsNone(self.has("stale_content", "/blog/new-post"))

    def test_technical_checks(self):
        self.assertTrue(self.has("html_over_2mb", "/huge"))
        self.assertTrue(self.has("back_button_hijack_suspect", "/hijack"))
        d = self.has("dynamic_rendering_suspect", "/")
        self.assertTrue(d and d["evidence"]["title_differs"])

    def test_schema_checks(self):
        self.assertIn("HowTo", self.has("schema_deprecated_type", "/howto")["evidence"]["types"])
        self.assertTrue(self.has("faq_no_rich_results", "/howto"))

    def test_image_checks(self):
        alt = self.has("img_alt_not_descriptive", "/alt")["evidence"]["images"]
        self.assertEqual(len(alt), 2)                                             # IMG_2041.jpg and "image"; the descriptive one is fine
        legacy = self.has("img_legacy_format", "/alt")["evidence"]["images"]
        self.assertEqual(len(legacy), 1)                                          # only the real JPEG; WebP-from-.jpg and Vary: Accept skipped
        self.assertIn("hero.jpg", legacy[0])

    def test_php_advisory(self):
        self.assertIn("CVE-2026-109618", outdated({"name": "PHP", "version": "8.3.20"}))
        self.assertIsNone(outdated({"name": "PHP", "version": "8.3.36"}))

    def test_intrusive_interstitial_in_browser(self):
        from seo.render import get_renderer
        r, why = get_renderer()
        if not r:
            self.skipTest(why)
        r.close()
        p = self.svc.create_project({"url": self.base + "/popup", "name": "popup", "crawl_config": {"timeout": 10, "retries": 0, "use_sitemaps": False,
                                     "max_pages": 1, "mobile_checks": True}})
        cid = self.svc.start_crawl(p["id"])
        while cid in self.svc.running:
            time.sleep(0.1)
        codes = {i["code"] for i in self.svc.list_issues(p["id"], {"status": "all", "limit": 500})["issues"]}
        self.assertIn("intrusive_interstitial", codes)


if __name__ == "__main__":
    unittest.main()
