"""Acceptance tests for the SEO knowledge library, rules engine, import engine and JavaScript-rendering checks."""
import base64
import http.client
import io
import json
import os
import sys
import tempfile
import threading
import unittest
import zipfile
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from seo import knowledge_seed as seed
from seo.analyzer import CATALOG, analyze
from seo.db import DB
from seo.http import Fetcher
from seo.knowledge import Knowledge, parse_feed
from seo.service import Service

PAGES = {
    "/doc": """<html><head><title>Guide to crawl traps</title></head><body><nav><a href="/">Home</a> Menu text that must be ignored</nav>
      <main><h1>Guide to crawl traps</h1><p>Crawl traps are URL patterns that create unlimited pages, such as calendars and filter combinations.</p>
      <h2>Calendars</h2><p>Endless next-month links generate infinite URLs that waste crawling resources for every site.</p>
      <h3>Fixing calendars</h3><p>Stop linking to far-future months and block the pattern in robots.txt when it has no search value.</p></main>
      <footer>Except as otherwise noted, the content of this page is licensed under the Creative Commons Attribution 4.0 License. Last updated 2026-01-05 UTC.</footer></body></html>""",
    "/feed.xml": None,
}
STATE = {"doc_version": 1}


class H(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def do_GET(self):
        if self.path == "/doc":
            body = PAGES["/doc"]
            if STATE["doc_version"] == 2:
                body = body.replace("waste crawling resources", "waste a large amount of crawling resources")
            return self._send(200, body, "text/html")
        if self.path == "/feed.xml":
            body = ("<?xml version='1.0'?><rss><channel><item><title>Updated canonicalization guidance</title>"
                    "<link>https://developers.google.com/search/docs/crawling-indexing/canonicalization</link>"
                    "<guid>u1</guid><pubDate>Mon, 02 Nov 2026</pubDate><description>We clarified the canonical page.</description></item>"
                    "<item><title>New unrelated page</title><link>https://developers.google.com/search/docs/other</link><guid>u2</guid>"
                    "<description>Nothing stored.</description></item></channel></rss>")
            return self._send(200, body, "application/rss+xml")
        return self._send(404, "nope", "text/plain")

    def _send(self, code, body, ctype):
        d = body.encode()
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(d)))
        self.end_headers()
        self.wfile.write(d)


class TestKnowledge(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.srv = ThreadingHTTPServer(("127.0.0.1", 0), H)
        threading.Thread(target=cls.srv.serve_forever, daemon=True).start()
        cls.base = f"http://127.0.0.1:{cls.srv.server_address[1]}"
        cls.db = DB(os.path.join(tempfile.mkdtemp(), "kb.db"))
        cls.kb = Knowledge(cls.db, CATALOG)
        cls.fetch = Fetcher(timeout=5, retries=0, allow_private=True)

    @classmethod
    def tearDownClass(cls):
        cls.srv.shutdown()

    # ---------------------------------------------------------------- library
    def test_taxonomy_has_24_categories_with_subtopics(self):
        o = self.kb.overview()
        self.assertEqual(len(o["categories"]), 24)
        self.assertTrue(all(c["subs"] >= 9 for c in o["categories"]))
        self.assertTrue(all(c["docs"] >= 1 for c in o["categories"]), "every category has at least one primer document")

    def test_four_primary_google_documents(self):
        urls = {d["url"].rstrip("/"): d for d in self.kb.documents({})}
        for key in ("gsc_how_search_works", "gsc_ranking_systems", "google_hsw_ranking", "gsc_canonicalization"):
            src = next(s for s in seed.SOURCES if s[0] == key)
            d = urls[src[2].rstrip("/")]
            self.assertEqual(d["approval"], "approved")
            self.assertEqual(d["tier"], 1)
            self.assertEqual(d["last_verified"], seed.VERIFIED_ON)
            self.assertTrue(d["license"])
            self.assertGreaterEqual(d["chunks"], 5)

    def test_ranking_system_status(self):
        st = {r["name"]: r["status"] for r in self.kb.ranking_systems()}
        self.assertEqual(st["BERT"], "current")
        self.assertEqual(st["MUM"], "limited use")
        self.assertTrue(st["Panda"].startswith("integrated"))
        self.assertTrue(st["Helpful content system"].startswith("integrated"))
        self.assertEqual(st["Hummingbird"], "historical")

    def test_answers_are_grounded_and_cited(self):
        a = self.kb.ask("How does Google decide which canonical URL to select?")
        self.assertEqual(a["confidence"], "good match")
        self.assertTrue(a["points"] and a["sources"])
        self.assertTrue(any("canonicalization" in s["url"] for s in a["sources"]))
        self.assertTrue(all(p["basis"] for p in a["points"]))
        a2 = self.kb.ask("What are good Core Web Vitals thresholds?")
        self.assertTrue(any("2.5" in p["text"] for p in a2["points"]))
        self.assertTrue(self.kb.ask("what is E-E-A-T")["points"])  # acronyms are expanded
        none = self.kb.ask("zzzz qqqq")
        self.assertFalse(none["points"])
        self.assertIn("Import", none["message"])

    def test_google_guidance_distinguished_from_heuristics(self):
        rules = {r["code"]: r for r in self.kb.rules()}
        self.assertEqual(rules["title_too_long"]["basis"], "heuristic")
        self.assertEqual(rules["canonical_target_problem"]["basis"], "official_explanation")
        self.assertEqual(rules["h1_multiple"]["severity"], "observation")

    # ---------------------------------------------------------------- rules
    def test_every_check_has_a_complete_rule(self):
        rules = {r["code"]: r for r in self.kb.rules()}
        self.assertEqual(set(rules), set(CATALOG))
        self.assertEqual(len(rules), 192)  # ... + 9 AI search & local + 11 skill review part 2 + 10 part 3
        for code, r in rules.items():
            for f in ("why", "detection", "recommendation", "verify", "basis", "good_example", "classification", "version"):
                self.assertTrue(r.get(f), f"{code} missing {f}")
            self.assertIn(r["basis"], seed.BASIS, code)
            self.assertTrue(all(u.startswith("https://") for u in r["refs"]), code)
        self.assertTrue(rules["title_missing"]["framework_fixes"].get("Next.js"))
        self.assertTrue(self.kb.rule("http_4xx")["related_knowledge"])

    # ---------------------------------------------------------------- import engine
    def test_url_import_versions_and_review(self):
        STATE["doc_version"] = 1
        r = self.kb.import_url(self.base + "/doc", self.fetch)
        self.assertEqual(r["outcome"], "created")
        d = self.kb.document(r["document_id"])
        self.assertEqual(d["approval"], "pending")
        self.assertEqual(d["license"], "CC BY 4.0")
        self.assertEqual(d["last_updated"], "2026-01-05")
        heads = [(c["heading"], c["parent_heading"]) for c in d["chunks"]]
        self.assertIn(("Fixing calendars", "Calendars"), heads)  # hierarchy preserved
        self.assertFalse(any("Menu text" in c["content"] for c in d["chunks"]))  # navigation excluded
        # unreviewed knowledge is not used unless asked for
        self.assertFalse(any(s["title"] == d["title"] for s in self.kb.ask("crawl traps calendars")["sources"]))
        self.assertTrue(any(s["title"] == d["title"] for s in self.kb.ask("crawl traps calendars", include_unreviewed=True)["sources"]))
        self.assertEqual(self.kb.import_url(self.base + "/doc", self.fetch)["outcome"], "unchanged")
        # approve, then change the source: the approved version stays active until the revision is approved
        self.kb.review(r["document_id"], "approve")
        STATE["doc_version"] = 2
        r2 = self.kb.import_url(self.base + "/doc", self.fetch)
        self.assertEqual(r2["outcome"], "pending_revision")
        d2 = self.kb.document(r["document_id"])
        self.assertTrue(d2["pending_revision"])
        self.assertFalse(any("large amount" in c["content"] for c in d2["chunks"]))
        self.kb.review(r["document_id"], "approve")
        d3 = self.kb.document(r["document_id"])
        self.assertTrue(any("large amount" in c["content"] for c in d3["chunks"]))
        self.assertEqual(d3["version"], 2)
        self.assertGreaterEqual(len(d3["versions"]), 2)  # previous version preserved
        STATE["doc_version"] = 1

    def test_failed_imports_are_recorded_not_accepted(self):
        with self.assertRaises(ValueError):
            self.kb.import_url(self.base + "/missing", self.fetch)
        job = self.kb.import_jobs()[0]
        self.assertEqual(job["status"], "failed")
        self.assertIn("404", job["message"])
        with self.assertRaises(ValueError):
            self.kb.import_file("empty.txt", b"   ")
        with self.assertRaises(ValueError):
            self.kb.import_file("bad.xyz", b"data")

    def test_file_formats_and_duplicates(self):
        md = b"# Hreflang notes\n## Return links\nEvery hreflang version must list all other versions and itself, or annotations may be ignored.\n"
        r1 = self.kb.import_file("notes.md", md)
        self.assertEqual(self.kb.document(r1["document_id"])["chunks"][0]["heading"], "Return links")
        js = json.dumps({"title": "JSON doc", "sections": [{"heading": "A", "content": "Every hreflang version must list all other versions and itself, or annotations may be ignored."}]})
        r2 = self.kb.import_file("k.json", js.encode())
        self.assertIsNotNone(self.kb.document(r2["document_id"])["chunks"][0]["duplicate_of"])  # duplicate detected
        r3 = self.kb.import_file("k.csv", b"heading,content\nLazy loading,Load below-the-fold images when they approach the viewport using loading=lazy.\n")
        self.assertEqual(r3["sections"], 1)
        buf = io.BytesIO()
        with zipfile.ZipFile(buf, "w") as z:
            z.writestr("word/document.xml", '<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"><w:body>'
                       '<w:p><w:pPr><w:pStyle w:val="Heading1"/></w:pPr><w:r><w:t>Docx guide</w:t></w:r></w:p>'
                       '<w:p><w:pPr><w:pStyle w:val="Heading2"/></w:pPr><w:r><w:t>Breadcrumbs</w:t></w:r></w:p>'
                       '<w:p><w:r><w:t>Breadcrumb navigation shows the page position in the site hierarchy for users.</w:t></w:r></w:p></w:body></w:document>')
        r4 = self.kb.import_file("guide.docx", buf.getvalue())
        d4 = self.kb.document(r4["document_id"])
        self.assertEqual(d4["title"], "Docx guide")
        self.assertEqual(d4["chunks"][0]["parent_heading"], "Docx guide")
        try:
            import pypdf  # noqa: F401
        except ImportError:
            with self.assertRaises(ValueError) as ctx:
                self.kb.import_file("x.pdf", b"%PDF-1.4")
            self.assertIn("pypdf", str(ctx.exception))

    def test_manual_entry(self):
        d = self.kb.add_manual({"title": "Team note on review pages", "content": "## Review pages\nShow who tested the product and how.", "basis": "expert_opinion"})
        self.assertEqual(d["approval"], "pending")
        self.assertEqual(d["chunks"][0]["basis"], "expert_opinion")
        with self.assertRaises(ValueError):
            self.kb.add_manual({"title": "", "content": "x"})

    def test_update_feed_flags_documents(self):
        r = self.kb.check_updates(self.fetch, self.base + "/feed.xml")
        self.assertEqual(r["new"], 2)
        self.assertEqual(r["matched"], 1)
        flagged = [d for d in self.kb.documents({"needs_review": "1"}) if "canonicalization" in d["url"]]
        self.assertTrue(flagged)
        self.assertEqual(self.kb.check_updates(self.fetch, self.base + "/feed.xml")["new"], 0)  # no duplicates
        self.assertEqual(len(parse_feed(b"<feed xmlns='http://www.w3.org/2005/Atom'><entry><title>T</title><id>x</id><link href='https://e.com/a'/></entry></feed>")), 1)


class TestJavaScriptChecks(unittest.TestCase):
    def _page(self, render):
        return {"url": "https://e.com/", "kind": "page", "status": 200, "content_type": "text/html", "titles": ["Home page title for tests here"],
                "title": "Home page title for tests here", "meta_descriptions": ["A description long enough to pass the minimum length checks fine."],
                "headings": [{"level": 1, "text": "Home"}], "viewport": "width=device-width", "lang": "en", "images": [], "canonicals": ["https://e.com/"],
                "word_count": 20, "meta_robots": [], "headers": {}, "depth": 0, "final_url": "", "render": render}

    def _codes(self, render):
        res = analyze({"start_url": "https://e.com/", "pages": [self._page(render)], "links": [], "sitemap_urls": {},
                       "sitemap_files": [{"url": "x", "status": 200}], "robots_found": True})
        return {i["code"]: i for i in res["issues"]}

    def test_js_rules_fire_on_render_evidence(self):
        codes = self._codes({"raw_words": 20, "rendered_words": 600, "raw_links": 1, "rendered_links": 30, "js_dependent": True,
                             "links_only_after_render": ["/a"], "metadata_differences": {"title": {"raw": "App", "rendered": "Real title"}},
                             "console_errors": ["TypeError: x is undefined"], "page_errors": [], "failed_requests": ["GET /api/x (net::ERR_FAILED)"]})
        for c in ("js_content_dependent", "js_metadata_changed", "js_console_errors", "js_failed_requests"):
            self.assertIn(c, codes)
        self.assertEqual(codes["js_content_dependent"]["evidence"]["rendered_words"], 600)
        self.assertIn("js_render_failed", self._codes({"error": "TimeoutError: navigation timeout"}))
        self.assertFalse({c for c in self._codes(None) if c.startswith("js_")})  # no rendering -> no JS claims

    def test_selective_rendering_and_comparison_with_stub_browser(self):
        from seo.crawler import Crawler
        from seo.extract import extract
        c = Crawler("https://e.com/", {"render_mode": "selective"})

        class Stub:
            def render(self, url, mobile=False, timeout=15, auth=None, extras=None):
                return {"html": "<html><head><title>Rendered</title></head><body><h1>Big</h1>" + "<p>word </p>" * 300 +
                                "".join(f'<a href="/p{i}">p</a>' for i in range(10)) + "</body></html>",
                        "status": 200, "console_errors": ["boom"], "page_errors": [], "failed_requests": []}
        c.renderer = Stub()
        raw_html = '<html><head><title>Shell</title></head><body><div id="root"></div></body></html>'
        raw = extract(raw_html)
        self.assertTrue(c._should_render(raw, raw_html))
        rich = extract("<html><body>" + "<p>text words here</p>" * 200 + "".join(f'<a href="/x{i}">x</a>' for i in range(10)) + "</body></html>")
        self.assertFalse(c._should_render(rich, "<html></html>"))
        rec = {}
        data, _ = c._render_compare("https://e.com/", raw, raw_html, rec)
        self.assertTrue(rec["render"]["js_dependent"])
        self.assertEqual(rec["render"]["metadata_differences"]["title"], {"raw": "Shell", "rendered": "Rendered"})
        self.assertEqual(rec["render"]["console_errors"], ["boom"])
        self.assertGreater(data["word_count"], 200)


class TestKnowledgeApi(unittest.TestCase):
    def test_endpoints(self):
        from seo.server import serve
        svc = Service(DB(os.path.join(tempfile.mkdtemp(), "api.db")))
        srv = serve(svc, 0)
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        port = srv.server_address[1]

        def req(method, path, body=None):
            c = http.client.HTTPConnection("127.0.0.1", port, timeout=10)
            c.request(method, path, json.dumps(body) if body is not None else None,
                      {"Content-Type": "application/json", "X-Requested-With": "SiteCrawler"})
            r = c.getresponse()
            return r.status, json.loads(r.read() or b"null")
        try:
            st, a = req("GET", "/api/knowledge/ask?q=what%20is%20crawl%20budget")
            self.assertEqual(st, 200)
            self.assertTrue(a["points"])
            st, rule = req("GET", "/api/knowledge/rules/canonical_missing")
            self.assertEqual(rule["basis"], "best_practice")
            st, r = req("POST", "/api/knowledge/import/file", {"filename": "n.md", "data_base64": base64.b64encode(b"# T\n## S\nSome useful knowledge text here.").decode()})
            self.assertEqual(st, 200)
            st, d = req("POST", f"/api/knowledge/documents/{r['document_id']}/review", {"action": "approve"})
            self.assertEqual(d["approval"], "approved")
            st, _ = req("POST", "/api/knowledge/documents/1/review", {"action": "bogus"})
            self.assertEqual(st, 400)
            st, cat = req("GET", "/api/knowledge/categories/javascript")
            self.assertIn("Hydration", cat["subcategories"])
        finally:
            srv.shutdown()


if __name__ == "__main__":
    unittest.main()
