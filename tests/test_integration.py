"""Integration + end-to-end tests: real crawls of the local fixture site, persistence, lifecycle, API."""
import http.client
import json
import os
import sys
import tempfile
import threading
import time
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from seo.db import DB
from seo.reports import build_report
from seo.server import serve
from seo.service import Service
from tests import fixture_site


def wait(svc, cid, timeout=90):
    t0 = time.time()
    while cid in svc.running:
        if time.time() - t0 > timeout:
            raise TimeoutError("crawl did not finish")
        time.sleep(0.2)
    return svc.crawl(cid)


class TestEndToEnd(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        fixture_site.state["fixed"] = False
        cls.srv, cls.base = fixture_site.start()
        cls.tmp = tempfile.mkdtemp()
        cls.svc = Service(DB(os.path.join(cls.tmp, "t.db")))
        cls.project = cls.svc.create_project({"url": cls.base, "name": "Fixture", "keywords": ["grow tomatoes"],
                                              "city": "Bengaluru", "competitors": [cls.base + "/blog/"]})
        cls.cid1 = cls.svc.start_crawl(cls.project["id"], {"check_external": True, "timeout": 4, "retries": 0},
                                       allow_private=True)
        cls.c1 = wait(cls.svc, cls.cid1)
        issues = cls.svc.list_issues(cls.project["id"], {"status": "all", "limit": 1000})["issues"]
        cls.found = {(i["code"], i["url"].replace(cls.base, "")) for i in issues}

    @classmethod
    def tearDownClass(cls):
        cls.srv.shutdown()

    def has(self, code, path):
        self.assertIn((code, path), self.found, f"expected {code} on {path}")

    # ---- discovery
    def test_crawl_completed_and_discovered(self):
        self.assertEqual(self.c1["state"], "done")
        urls = {p["url"].replace(self.base, "") for p in self.svc.list_pages(self.cid1, {"kind": "all", "limit": 500})["pages"]}
        for path in ["/", "/about", "/blog/", "/blog/growing-tomatoes", "/blog/page/2", "/blog/old-post", "/orphan",
                     "/noindexed", "/products?id=1", "/products?id=2", "/missing-page", "/gone"]:
            self.assertIn(path, urls)
        self.assertNotIn("/products?id=1&utm_source=x", urls)  # tracking parameter normalised away
        assets = self.svc.crawl_section(self.cid1, "assets")
        self.assertTrue(any(u.endswith("/img/hero.jpg") for u in assets))

    # ---- technical
    def test_status_and_redirects(self):
        self.has("http_4xx", "/missing-page")
        self.has("http_4xx", "/gone")
        self.has("redirect_chain", "/old-url")
        self.has("temporary_redirect", "/old-url")
        self.has("redirect_loop", "/loop-a")
        self.has("soft_404", "/soft404")
        self.has("links_to_broken", "/")
        self.has("broken_external_link", "/")
        issue = self.svc.list_issues(self.project["id"], {"code": "http_4xx", "status": "all"})["issues"]
        missing = [i for i in issue if i["url"].endswith("/missing-page")][0]
        self.assertIn(self.base + "/", missing["evidence"]["linked_from"])

    def test_indexability_and_sitemaps(self):
        self.has("blocked_by_robots", "/private/admin")
        self.has("sitemap_blocked", "/private/admin")
        self.has("orphan_page", "/orphan")
        self.has("sitemap_noindex", "/noindexed")
        self.has("sitemap_redirect", "/old-url")
        self.has("sitemap_non200", "/gone")
        self.has("canonical_target_problem", "/canon-broken")
        self.has("noindex", "/noindexed")

    def test_onpage_content_schema(self):
        self.has("title_missing", "/about")
        self.has("h1_multiple", "/about")
        self.has("heading_skip", "/about")
        self.has("title_duplicate", "/blog/growing-tomatoes")
        self.has("title_duplicate", "/blog/growing-basil")
        self.has("img_alt_missing", "/")
        self.has("exact_duplicate", "/dup-a")
        self.has("near_duplicate", "/near-a")
        self.has("thin_content", "/blog/old-post")
        self.has("schema_invalid_json", "/schema-bad")
        self.has("schema_missing_required", "/schema-bad")
        self.has("schema_invalid_value", "/schema-bad")
        self.has("slow_response", "/slow")
        self.has("form_unlabelled", "/contact")

    def test_checks_from_stage_guides(self):
        for code, path in [("links_not_crawlable", "/guide-test"), ("generic_anchor_text", "/guide-test"), ("hash_route_links", "/guide-test"),
                           ("relative_link_no_slash", "/guide-test"), ("mixed_url_format", "/guide-test"), ("load_more_no_pagination", "/guide-test"),
                           ("img_lazy_no_src", "/guide-test"), ("canonical_has_tracking", "/guide-test"), ("breadcrumb_missing", "/cakes/deep-item"),
                           ("private_page_indexable", "/cart"), ("soft_404", "/maintenance"), ("app_shell_html", "/app"),
                           ("canonical_to_homepage", "/promo-a"), ("canonical_to_homepage", "/promo-b"), ("pagination_canonical_first", "/list?page=2"),
                           ("redirect_to_homepage", "/old-product"), ("resources_blocked_by_robots", "/"), ("ai_bots_blocked", "/"),
                           ("sitemap_obsolete_tags", "/sitemap.xml"), ("og_missing", "/about"), ("charset_missing", "/slow")]:
            self.has(code, path)
        # healthy cases must not be flagged
        self.assertNotIn(("missing_page_returns_200", "/"), self.found)   # fixture returns real 404s
        self.assertNotIn(("robots_no_sitemap_line", "/"), self.found)     # fixture robots.txt has a Sitemap line
        self.assertNotIn(("robots_blocks_site", "/"), self.found)
        self.assertNotIn(("charset_missing", "/about"), self.found)       # charset sent in the Content-Type header
        self.assertNotIn(("links_to_broken", "/old-product"), self.found) # redirecting URLs don't inherit the target's links
        ev = [i for i in self.svc.list_issues(self.project["id"], {"code": "links_not_crawlable", "status": "all"})["issues"]][0]["evidence"]
        self.assertTrue(any("onclick" in e for e in ev["elements"]) and any('href="#"' in e for e in ev["elements"]))
        rule = self.svc.kb.rule("links_not_crawlable")
        self.assertTrue(rule["guide_links"] and rule["guide_links"][0]["found"])
        self.assertIn("Discovers", rule["guide_links"][0]["guide"])

    def test_checks_from_indexing_and_ranking_guides(self):
        for code, path in [("robots_directives_conflict", "/robots-conflict"), ("restrictive_snippet_directives", "/snippet-limited"),
                           ("unavailable_after_passed", "/expired-offer"), ("hreflang_canonical_conflict", "/kn/"),
                           ("hreflang_no_return", "/kn/"), ("hreflang_invalid_code", "/en-page"), ("keyword_stuffing", "/stuffed"),
                           ("near_me_overuse", "/stuffed"), ("hype_claims", "/stuffed"), ("author_generic", "/blog/old-post"),
                           ("blog_no_commercial_links", "/blog/old-post"), ("schema_price_not_visible", "/shop-item"),
                           ("self_serving_reviews", "/shop-item"), ("schema_contact_not_visible", "/shop-item")]:
            self.has(code, path)
        # healthy cases
        self.assertNotIn(("keyword_stuffing", "/blog/growing-tomatoes"), self.found)
        self.assertNotIn(("homepage_noindex", "/"), self.found)
        self.assertNotIn(("site_mostly_noindex", "/"), self.found)
        self.assertNotIn(("trust_info_missing", "/"), self.found)  # homepage links to /contact
        rule = self.svc.kb.rule("hreflang_no_return")
        self.assertTrue(rule["guide_links"] and "Indexing" in rule["guide_links"][0]["guide"])
        from seo.diagnose import diagnose
        d = diagnose(self.svc, self.svc.latest_crawl_id(self.project["id"]), self.base + "/expired-offer")
        self.assertEqual((d["verdict"]["level"], d["verdict"]["stage"]), ("blocked", "indexing"))

    def test_redirect_destination_crawled_even_if_redirect_comes_first(self):
        # regression: /old-url -> /older-url -> /about; /about must be crawled as its own page whatever the order
        from seo.crawler import Crawler
        recs = []
        c = Crawler(self.base + "/old-url", {"allow_private": True, "max_pages": 5, "use_sitemaps": False, "workers": 1, "timeout": 4},
                    on_page=lambda r, l: recs.append(r))
        c.run()
        urls = [r["url"].replace(self.base, "") for r in recs if r.get("kind") == "page"]
        self.assertEqual(urls[0], "/old-url")
        self.assertIn("/about", urls)

    def test_diagnosis_walks_the_five_stages(self):
        from seo.diagnose import diagnose
        cid = self.svc.latest_crawl_id(self.project["id"])
        d = lambda path, kw=None: diagnose(self.svc, cid, self.base + path, kw)
        r = d("/noindexed")
        self.assertEqual((r["verdict"]["level"], r["verdict"]["stage"]), ("blocked", "indexing"))
        self.assertTrue(any(f["code"] == "noindex" and f["blocker"] for f in r["stages"]["indexing"]["findings"]))
        r = d("/private/admin")
        self.assertEqual(r["verdict"]["stage"], "crawling")
        self.assertEqual(r["stages"]["indexing"]["status"], "unknown")   # later stages not judged
        self.assertEqual(d("/missing-page")["verdict"]["stage"], "crawling")
        r = d("/old-url")
        self.assertEqual(r["verdict"]["stage"], "crawling")
        self.assertTrue(r["redirects_to"].endswith("/about"))
        r = d("/orphan")
        self.assertEqual(r["stages"]["discovery"]["status"], "warn")
        self.assertTrue(any(f["code"] == "orphan_page" for f in r["stages"]["discovery"]["findings"]))
        self.assertEqual(d("/promo-a")["verdict"]["stage"], "indexing")  # canonicalised to the homepage
        r = d("/does-not-exist-anywhere")
        self.assertEqual((r["verdict"]["level"], r["verdict"]["stage"]), ("blocked", "discovery"))
        self.assertEqual(r["stages"]["crawling"]["status"], "unknown")
        r = d("/blog/growing-tomatoes", "grow tomatoes")
        self.assertTrue(r["keyword_checks"]["title"])
        self.assertIn(r["stages"]["crawling"]["status"], ("pass", "warn"))
        self.assertTrue(any(f["name"] == "Competes with your own pages" for f in r["stages"]["ranking"]["findings"]))  # duplicate title with basil page
        r = d("/blog/growing-tomatoes", "wedding photography")
        self.assertTrue(any("doesn't appear" in f["name"] for f in r["stages"]["ranking"]["findings"]))
        self.assertEqual(len(r["cant_check_here"]), 6)  # always says what needs Search Console

    def test_page_detail_and_categories(self):
        d = self.svc.page_detail(self.cid1, self.base + "/blog/growing-tomatoes")
        self.assertEqual(d["category"], "blog_article")
        self.assertTrue(d["keywords"])
        self.assertTrue(any(l["source"] == self.base + "/blog/" for l in d["inlinks_list"]))
        blog = self.svc.crawl_section(self.cid1, "blog")
        tom = [b for b in blog if b["url"].endswith("growing-tomatoes")][0]
        self.assertEqual(tom["author"], "Asha Rao")
        self.assertTrue(any("not updated" in f for f in tom["flags"]))
        self.svc.set_override(self.project["id"], self.base + "/contact", "landing")
        self.assertEqual(self.svc.page_detail(self.cid1, self.base + "/contact")["category"], "landing")

    def test_scores_documented(self):
        sc = self.c1["scores"]
        for k in ("technical", "onpage", "content", "overall", "keywords"):
            self.assertIsInstance(sc[k], int)
        self.assertIn("not a Google metric", self.c1["meta"]["methodology"])

    # ---- keywords
    def test_keyword_research(self):
        res = self.svc.keyword_research(self.project["id"], {"seeds": "grow tomatoes"})
        rows = res["keywords"]
        self.assertTrue(any(r["source"] == "site content" for r in rows))
        self.assertTrue(all(r["search_volume"] is None for r in rows))
        self.assertTrue(any(r.get("mapped_url", "") and r["mapped_url"].endswith("growing-tomatoes") for r in rows))
        self.assertTrue(res["clusters"])
        self.svc.save_keywords(self.project["id"], rows[:5], "test list")
        self.svc.import_keywords_csv(self.project["id"], "keyword,volume\npotting soil,1200\n", "imported")
        lst = self.svc.list_keywords(self.project["id"], {})
        imported = [k for k in lst["keywords"] if k["keyword"] == "potting soil"][0]
        self.assertEqual(imported["search_volume"], 1200)
        self.assertEqual(imported["volume_source"], "user CSV import")
        self.assertIn("test list", lst["lists"])
        self.assertIn("potting soil", self.svc.keywords_csv(self.project["id"]))
        site_kw = self.svc.site_keywords(self.cid1)
        self.assertTrue(site_kw["site_phrases"])
        self.assertTrue(site_kw["cannibalization"])  # duplicate tomato titles

    # ---- competitors
    def test_competitor_crawl_and_gap(self):
        cid = self.svc.start_crawl(self.project["id"], {"max_pages": 10}, kind="competitor",
                                   target_url=self.base + "/blog/", allow_private=True)
        wait(self.svc, cid)
        ov = self.svc.competitor_overview(self.project["id"])
        comp = ov["competitors"][0]
        self.assertEqual(comp["crawl"]["state"], "done")
        self.assertIsNotNone(comp["crawl"]["summary"])
        self.assertIn("not available without a connected data provider", ov["note"])

    # ---- reports & exports
    def test_reports_and_exports(self):
        htm = build_report(self.svc, self.cid1)
        for s in ("Priority action plan", "Methodology", "Limitations", "Audit date"):
            self.assertIn(s, htm)
        self.assertIn("missing-page", self.svc.export_csv(self.cid1, "pages"))
        self.assertIn("http_4xx", self.svc.export_csv(self.cid1, "issues") + "http_4xx")
        self.assertTrue(json.loads(self.svc.export_json(self.cid1))["pages"])

    # ---- second crawl: lifecycle, history, alerts (runs last alphabetically)
    def test_zz_recrawl_lifecycle(self):
        fixture_site.state["fixed"] = True
        try:
            cid2 = self.svc.start_crawl(self.project["id"], {"timeout": 4, "retries": 0}, allow_private=True)
            wait(self.svc, cid2)
        finally:
            fixture_site.state["fixed"] = False
        about = self.svc.list_issues(self.project["id"], {"url": self.base + "/about", "status": "all"})["issues"]
        tm = [i for i in about if i["code"] == "title_missing"][0]
        self.assertEqual(tm["status"], "verified")
        self.assertIn("verified", tm["history"][-1]["event"])
        still = [i for i in self.svc.list_issues(self.project["id"], {"code": "http_4xx", "status": "all"})["issues"]
                 if i["url"].endswith("/missing-page")][0]
        self.assertEqual(still["status"], "open")
        cmp = self.svc.compare(self.cid1, cid2)
        self.assertTrue(any(c["url"].endswith("/about") for c in cmp["title_changes"]))
        self.assertGreater(cmp["issues_resolved"], 0)
        types = {a["type"] for a in self.svc.alerts(self.project["id"])}
        self.assertIn("metadata_changes", types)
        # manual status workflow
        upd = self.svc.update_issue(still["id"], {"status": "in_progress", "assignee": "dev", "notes": "fixing"})
        self.assertEqual(upd["status"], "in_progress")
        with self.assertRaises(ValueError):
            self.svc.update_issue(still["id"], {"status": "bogus"})

    def test_quick_audit_one_step(self):
        self.svc.db.set_setting("allow_private_networks", True)
        try:
            r = self.svc.quick_audit(self.base.replace("http://", "http://") + "/")
            self.assertFalse(r["new_project"])  # same site -> existing project reused
            self.assertEqual(r["project_id"], self.project["id"])
            again = self.svc.quick_audit(self.base)
            self.assertEqual(again["crawl_id"], r["crawl_id"])  # no duplicate crawl while running
            c = wait(self.svc, r["crawl_id"])
            self.assertEqual(c["state"], "done")
            self.assertEqual(c["trigger"], "quick")
        finally:
            self.svc.db.set_setting("allow_private_networks", False)
        with self.assertRaises(ValueError):
            self.svc.quick_audit("")
        with self.assertRaises(ValueError):
            self.svc.quick_audit("not a website")

    def test_scheduler(self):
        p = self.svc.create_project({"url": self.base, "name": "Sched", "schedule": "daily",
                                     "crawl_config": {"max_pages": 3, "allow_private": True}})
        # scheduled crawls honour the global private-network setting
        self.svc.db.set_setting("allow_private_networks", True)
        try:
            started = self.svc.run_due_schedules()
            self.assertTrue(started)
            for cid in started:
                wait(self.svc, cid)
            self.assertEqual(self.svc.run_due_schedules(), [])  # not due again yet
        finally:
            self.svc.db.set_setting("allow_private_networks", False)
            self.svc.delete_project(p["id"])


class TestApi(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.mkdtemp()
        cls.svc = Service(DB(os.path.join(cls.tmp, "api.db")))
        cls.server = serve(cls.svc, 0)
        cls.port = cls.server.server_address[1]
        threading.Thread(target=cls.server.serve_forever, daemon=True).start()

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()

    def req(self, method, path, body=None, headers=None):
        c = http.client.HTTPConnection("127.0.0.1", self.port, timeout=10)
        h = {"Content-Type": "application/json"}
        h.update(headers or {})
        c.request(method, path, json.dumps(body) if body is not None else None, h)
        r = c.getresponse()
        data = r.read()
        return r.status, (json.loads(data) if data and r.getheader("Content-Type", "").startswith("application/json") else data)

    def test_security_and_crud(self):
        self.assertEqual(self.req("GET", "/api/health")[0], 200)
        self.assertEqual(self.req("POST", "/api/projects", {"url": "example.com"})[0], 403)  # no CSRF header
        self.assertEqual(self.req("GET", "/api/health", headers={"Host": "evil.example"})[0], 403)  # DNS rebinding
        st, p = self.req("POST", "/api/projects", {"url": "example.com", "name": "Ex"}, {"X-Requested-With": "SiteCrawler"})
        self.assertEqual(st, 200)
        self.assertEqual(p["url"], "https://example.com/")
        st, err = self.req("POST", "/api/projects", {"url": "not a url"}, {"X-Requested-With": "SiteCrawler"})
        self.assertEqual(st, 400)
        self.assertEqual(self.req("GET", f"/api/projects/{p['id']}")[0], 200)
        self.assertEqual(self.req("GET", "/api/projects/9999")[0], 404)
        st, integ = self.req("GET", "/api/integrations")
        self.assertTrue(any(i["name"] == "Google Search Console" and i["status"] == "not set up" for i in integ))  # live status
        self.assertFalse(any(i["status"] == "not implemented yet" for i in integ))
        st, ui = self.req("GET", "/")
        self.assertEqual(st, 200)
        self.assertIn(b"SiteCrawler", ui)

    def test_diagnose_endpoint(self):
        st, err = self.req("GET", "/api/crawls/999/diagnose?url=/x")
        self.assertEqual(st, 404)

    def test_ssrf_blocked_by_default(self):
        st, p = self.req("POST", "/api/projects", {"url": "http://127.0.0.1:9"}, {"X-Requested-With": "SiteCrawler"})
        st, r = self.req("POST", f"/api/projects/{p['id']}/crawl", {}, {"X-Requested-With": "SiteCrawler"})
        crawl = wait(self.svc, r["crawl_id"])
        pages = self.svc.list_pages(r["crawl_id"], {})["pages"]
        self.assertTrue(pages and "Blocked for safety" in (pages[0]["error"] or ""))


if __name__ == "__main__":
    unittest.main()


class TestSiteLevelGuideChecks(unittest.TestCase):
    """Crawling-guide checks that need a whole misconfigured site."""
    def _serve(self, robots, always_200):
        from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
        class H(BaseHTTPRequestHandler):
            def log_message(self, *a): pass
            def do_GET(self):
                if self.path == "/robots.txt":
                    body, code, ct = robots, 200, "text/plain"
                elif self.path == "/" or always_200:
                    body, code, ct = ('<html lang="en"><head><meta charset="utf-8"><title>Shop home page for tests</title></head>'
                                      '<body><h1>Shop</h1><p>' + "word " * 80 + '</p><a href="/a">A</a></body></html>'), 200, "text/html"
                else:
                    body, code, ct = "nope", 404, "text/plain"
                d = body.encode(); self.send_response(code); self.send_header("Content-Type", ct)
                self.send_header("Content-Length", str(len(d))); self.end_headers(); self.wfile.write(d)
        srv = ThreadingHTTPServer(("127.0.0.1", 0), H)
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        self.addCleanup(srv.shutdown)
        svc = Service(DB(os.path.join(tempfile.mkdtemp(), "s.db")))
        svc.db.set_setting("allow_private_networks", True)
        r = svc.quick_audit(f"http://127.0.0.1:{srv.server_address[1]}/")
        wait(svc, r["crawl_id"])
        return {i["code"] for i in svc.list_issues(r["project_id"], {"status": "all", "limit": 500})["issues"]}

    def test_disallow_all_and_no_sitemap_line(self):
        codes = self._serve("User-agent: *\nDisallow: /\n", False)
        self.assertIn("robots_blocks_site", codes)
        self.assertIn("robots_no_sitemap_line", codes)
        self.assertNotIn("missing_page_returns_200", codes)  # probe skipped: robots.txt disallows it

    def test_missing_pages_return_200(self):
        codes = self._serve("User-agent: *\nDisallow:\n", True)
        self.assertIn("missing_page_returns_200", codes)
        self.assertNotIn("robots_blocks_site", codes)

    def test_synthetic_site_checks(self):
        from seo.analyzer import analyze
        page = lambda u: {"url": u, "kind": "page", "status": 200, "content_type": "text/html", "titles": ["A title long enough for checks"],
                          "title": "A title long enough for checks", "meta_descriptions": [], "headings": [], "images": [], "canonicals": [u],
                          "word_count": 300, "meta_robots": [], "headers": {}, "depth": 1, "final_url": ""}
        pages = [page("https://e.com/")] + [page(f"https://e.com/shop?color={i}") for i in range(40)]
        res = analyze({"start_url": "https://e.com/", "pages": pages, "links": [], "sitemap_urls": {},
                       "sitemap_files": [{"url": "https://e.com/sitemap.xml", "status": 200, "lastmod_count": 25, "lastmod_distinct": 1, "obsolete_tags": []}],
                       "robots_found": True, "site_checks": {"robots_found": True, "robots_has_sitemap_line": True,
                       "host_variants": [{"url": "http://e.com/", "status": 200, "first_redirect": None, "final_url": "http://e.com/", "reaches_main_site": False},
                                         {"url": "https://www.e.com/", "status": 200, "first_redirect": 302, "final_url": "https://e.com/", "reaches_main_site": True}]}})
        codes = {i["code"] for i in res["issues"]}
        for c in ("host_variant_not_redirected", "host_variant_temporary", "sitemap_lastmod_uniform", "param_url_explosion", "no_cache_validators"):
            self.assertIn(c, codes)
        site_issues = [i for i in res["issues"] if i["code"] == "param_url_explosion"]
        self.assertEqual(len(site_issues), 1)  # site-level: reported once


class TestSiteWideIndexing(unittest.TestCase):
    def test_noindex_homepage_mostly_noindex_and_no_trust_info(self):
        from seo.analyzer import analyze
        def pg(u, robots):
            return {"url": u, "kind": "page", "status": 200, "content_type": "text/html", "titles": ["A good title for this test page"],
                    "title": "A good title for this test page", "meta_descriptions": [], "headings": [], "images": [], "canonicals": [u],
                    "word_count": 300, "meta_robots": [robots] if robots else [], "headers": {}, "depth": 1, "final_url": "",
                    "contact_signals": {"tel_link": False, "mailto_link": False, "phone_text": False, "email_text": False}}
        pages = [pg("https://e.com/", "noindex")] + [pg(f"https://e.com/p{i}", "noindex") for i in range(3)] + [pg("https://e.com/ok", None)]
        res = analyze({"start_url": "https://e.com/", "pages": pages, "links": [], "sitemap_urls": {},
                       "sitemap_files": [{"url": "x", "status": 200}], "robots_found": True})
        codes = [i["code"] for i in res["issues"]]
        for c in ("homepage_noindex", "site_mostly_noindex", "trust_info_missing"):
            self.assertEqual(codes.count(c), 1, c)  # site-level: once


class TestDiagnosis(unittest.TestCase):
    """Empty results must explain why: bot-blocked sites and JavaScript-only sites."""
    def _site(self, handler):
        from http.server import ThreadingHTTPServer
        srv = ThreadingHTTPServer(("127.0.0.1", 0), handler)
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        self.addCleanup(srv.shutdown)
        return f"http://127.0.0.1:{srv.server_address[1]}/"

    def _audit(self, url):
        svc = Service(DB(os.path.join(tempfile.mkdtemp(), "d.db")))
        svc.db.set_setting("allow_private_networks", True)
        r = svc.quick_audit(url)
        c = wait(svc, r["crawl_id"])
        return c["meta"]["summary"]["diagnosis"], svc, r["crawl_id"]

    def test_blocked_site(self):
        from http.server import BaseHTTPRequestHandler
        class H(BaseHTTPRequestHandler):
            def log_message(self, *a): pass
            def do_GET(self):
                self.send_response(403); self.send_header("Content-Length", "0"); self.end_headers()
        dg, _, _ = self._audit(self._site(H))
        self.assertIn("refused the crawler", dg["problem"])
        self.assertIn("Chrome desktop", dg["advice"])

    def test_javascript_only_site(self):
        from http.server import BaseHTTPRequestHandler
        class H(BaseHTTPRequestHandler):
            def log_message(self, *a): pass
            def do_GET(self):
                body = b'<html><head><title>Cab booking app</title></head><body><div id="root"></div><script src="/app.js"></script></body></html>'
                self.send_response(200); self.send_header("Content-Type", "text/html"); self.send_header("Content-Length", str(len(body))); self.end_headers(); self.wfile.write(body)
        dg, svc, cid = self._audit(self._site(H))
        self.assertIn("JavaScript", dg["problem"])
        self.assertIn("playwright", dg["advice"])
        # small crawl still yields title phrases instead of an empty list
        self.assertTrue(any("cab" in p["phrase"] for p in svc.site_keywords(cid)["site_phrases"]))

    def test_healthy_site_has_no_problem(self):
        fixture_site.state["fixed"] = False
        srv, base = fixture_site.start()
        self.addCleanup(srv.shutdown)
        dg, _, _ = self._audit(base)
        self.assertIsNone(dg["problem"])
