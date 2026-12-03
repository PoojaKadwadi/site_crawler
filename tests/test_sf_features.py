"""List mode, custom search/extraction, XML sitemap generator, image checks, Link Score and Search Console."""
import base64
import hashlib
import json
import os
import sys
import tempfile
import threading
import time
import unittest
import urllib.parse
import xml.etree.ElementTree as ET
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from seo.analyzer import link_scores
from seo.db import DB
from seo.service import Service
from tests import fixture_site

RULES = [{"name": "Nav links", "type": "css", "pattern": "nav a @href"},
         {"name": "Mentions compost", "type": "contains", "pattern": "compost"},
         {"name": "No compost", "type": "not_contains", "pattern": "compost"},
         {"name": "Rupee price", "type": "regex", "pattern": r"₹\s?(\d+)", "where": "text"}]


def wait(svc, cid):
    for _ in range(600):
        if cid not in svc.running:
            return svc.crawl(cid)
        time.sleep(0.1)
    raise TimeoutError


class TestCrawlerFeatures(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        fixture_site.state["fixed"] = False
        cls.srv, cls.base = fixture_site.start()
        cls.svc = Service(DB(os.path.join(tempfile.mkdtemp(), "f.db")))
        cls.svc.db.set_setting("allow_private_networks", True)
        cls.p = cls.svc.create_project({"url": cls.base, "crawl_config": {"custom_rules": RULES, "timeout": 4, "retries": 0}})
        cls.cid = cls.svc.start_crawl(cls.p["id"])
        wait(cls.svc, cls.cid)

    @classmethod
    def tearDownClass(cls):
        cls.srv.shutdown()

    def test_custom_search_and_extraction(self):
        d = self.svc.custom_results(self.cid)
        self.assertEqual(d["rules"], [r["name"] for r in RULES])
        by = {p["url"].replace(self.base, ""): p["results"] for p in d["pages"]}
        self.assertIn("/about", by["/"]["Nav links"]["values"])
        self.assertTrue(by["/near-a"]["Mentions compost"]["match"])
        self.assertFalse(by["/near-a"]["No compost"]["match"])
        self.assertEqual(by["/shop-item"]["Rupee price"]["values"], ["599"])
        only = self.svc.custom_results(self.cid, "Mentions compost", "match")["pages"]
        self.assertTrue(only and all(p["results"]["Mentions compost"]["match"] for p in only))
        self.assertIn("Rupee price", self.svc.export_csv(self.cid, "custom").splitlines()[0])
        with self.assertRaises(ValueError):
            self.svc.update_project(self.p["id"], {"crawl_config": {"custom_rules": [{"name": "Bad", "type": "css", "pattern": "a:hover"}]}})

    def test_rules_run_instantly_on_stored_html(self):
        rows = self.svc.db.query("SELECT id, data FROM pages WHERE crawl_id=? AND kind='page' AND url=?", (self.cid, self.base + "/"))
        d = rows[0]["data"]; d.setdefault("custom", {})["JS rule"] = {"type": "js", "match": True, "values": ["7"]}
        self.svc.db.execute("UPDATE pages SET data=? WHERE id=?", (__import__("json").dumps(d), rows[0]["id"]))
        self.svc.save_custom_rules(self.p["id"], [{"name": "Has blog link", "type": "contains", "pattern": 'href="/blog/"', "where": "html"},
                                                   {"name": "Title", "type": "xpath", "pattern": "//title"}])
        r = self.svc.run_custom_rules(self.cid)  # no re-crawl
        self.assertGreater(r["pages_updated"], 10)
        res = self.svc.custom_results(self.cid)
        self.assertEqual(set(res["rules"]) - {"JS rule"}, {"Has blog link", "Title"})   # old rules replaced
        home = next(p for p in res["pages"] if p["url"] == self.base + "/")
        self.assertTrue(home["results"]["Has blog link"]["match"])
        self.assertTrue(home["results"]["Title"]["values"])
        self.assertEqual(home["results"]["JS rule"]["values"], ["7"])                      # JavaScript results kept
        self.assertEqual(res["definitions"]["Title"]["type"], "xpath")
        with self.assertRaises(ValueError):
            self.svc.save_custom_rules(self.p["id"], [{"name": "Bad", "type": "css", "pattern": "a:hover"}])
        self.svc.save_custom_rules(self.p["id"], RULES); self.svc.run_custom_rules(self.cid)  # restore for other tests

    def test_list_mode(self):
        urls = [self.base + x for x in ("/old-url", "/missing-page", "/about", "/private/admin")]
        cid = self.svc.start_crawl(self.p["id"], {"extra_urls": urls}, kind="list")
        c = wait(self.svc, cid)
        self.assertEqual(c["kind"], "list")
        rows = {r["url"].replace(self.base, ""): r for r in self.svc.list_results(cid)}
        self.assertEqual(set(rows), {"/old-url", "/missing-page", "/about", "/private/admin"})  # nothing else crawled
        self.assertEqual((rows["/old-url"]["hops"], rows["/old-url"]["final_url"].replace(self.base, "")), (2, "/about"))
        self.assertEqual((rows["/old-url"]["status"], rows["/old-url"]["final_status"]), (301, 200))  # own response, then destination
        self.assertEqual(rows["/missing-page"]["status"], 404)
        self.assertTrue(rows["/private/admin"]["blocked"])
        self.assertIn("->", self.svc.export_csv(cid, "redirects"))
        self.assertNotEqual(self.svc.latest_crawl_id(self.p["id"]), cid)  # doesn't replace the main audit
        self.assertFalse(self.svc.db.query("SELECT id FROM issues WHERE last_crawl_id=?", (cid,)))  # no issue changes

    def test_sitemap_generator(self):
        xml = self.svc.sitemap_xml(self.cid, index_base=self.base)
        root = ET.fromstring(xml)
        locs = [e.text.replace(self.base, "") for e in root.iter("{http://www.sitemaps.org/schemas/sitemap/0.9}loc")]
        self.assertIn("/", locs)
        for excluded in ("/noindexed", "/promo-a", "/old-url", "/missing-page", "/kn/"):  # noindex, canonicalised, redirect, 404
            self.assertNotIn(excluded, locs)
        self.assertIn("/products?id=2", locs)
        self.assertIn("id=2</loc>", xml)
        self.assertNotIn("<changefreq>", xml)

    def test_image_checks(self):
        found = {(i["code"], i["url"].replace(self.base, "")) for i in self.svc.list_issues(self.p["id"], {"status": "all", "limit": 1000})["issues"]}
        self.assertIn(("broken_image", "/shop-item"), found)
        self.assertIn(("image_too_large", "/shop-item"), found)
        self.assertIn("big.jpg", self.svc.export_csv(self.cid, "images"))

    def test_click_paths_and_depth_chart(self):
        from seo.analyzer import link_graph, shortest_clicks
        L = lambda s, t, **k: dict({"source": s, "target": t, "internal": 1, "tag": "a"}, **k)
        adj = link_graph([L("H", "A"), L("H", "B"), L("A", "C"), L("B", "C"), L("C", "D"), L("H", "D", nofollow=1),
                          L("A", "R", tag="redirect"), L("R", "E", tag="redirect")])
        dist, preds, routes = shortest_clicks("H", adj)
        self.assertEqual(dist["D"], 3)          # the nofollow shortcut H->D is ignored
        self.assertEqual(routes["C"], 2)        # via A or via B
        self.assertEqual(dist["E"], 3)          # through a redirect chain
        p = self.svc.link_path(self.cid, self.base + "/blog/growing-tomatoes")
        self.assertTrue(p["reachable"])
        self.assertEqual([s["url"].replace(self.base, "") for s in p["path"]], ["/", "/blog/", "/blog/growing-tomatoes"])
        self.assertEqual(p["clicks"], 2)
        self.assertTrue(p["path"][1]["anchor"])   # link text for each step
        o = self.svc.link_path(self.cid, self.base + "/orphan")
        self.assertEqual((o["reachable"], o["found_via"]), (False, "the XML sitemap"))
        none = [r["url"].replace(self.base, "") for r in self.svc.list_pages(self.cid, {"depth": "none", "limit": 100})["pages"]]
        self.assertIn("/orphan", none)
        one = self.svc.list_pages(self.cid, {"depth": "1", "limit": 500})["pages"]
        self.assertTrue(one and all(r["depth"] == 1 for r in one))
        ch = self.svc.depth_chart(self.cid)
        self.assertEqual(ch["buckets"]["0"], 1)
        self.assertGreaterEqual(ch["not_linked"], 1)

    def test_link_score(self):
        rows = {r["url"].replace(self.base, ""): r["link_score"] for r in
                self.svc.db.query("SELECT url, link_score FROM pages WHERE crawl_id=? AND kind='page' AND link_score IS NOT NULL", (self.cid,))}
        self.assertEqual(rows["/"], max(rows.values()))
        self.assertLess(rows["/orphan"], rows["/about"])
        g = link_scores([{"url": u, "status": 200} for u in "abc"],
                        [{"source": "a", "target": "b", "internal": 1, "tag": "a"}, {"source": "b", "target": "a", "internal": 1, "tag": "a"},
                         {"source": "c", "target": "a", "internal": 1, "tag": "a"}, {"source": "a", "target": "c", "internal": 1, "tag": "a", "nofollow": 1}])
        self.assertEqual(g["a"], 100)
        self.assertEqual(g["c"], 0)  # only reachable through a nofollow link


# ---------------------------------------------------------------- mock Google APIs
GOOGLE = {"tokens_issued": 0, "refreshes": 0, "revoked": False, "last_auth": None}


class MockGoogle(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def _json(self, code, obj):
        d = json.dumps(obj).encode()
        self.send_response(code); self.send_header("Content-Type", "application/json"); self.send_header("Content-Length", str(len(d)))
        self.end_headers(); self.wfile.write(d)

    def _body(self):
        return self.rfile.read(int(self.headers.get("Content-Length") or 0)).decode()

    def do_GET(self):
        if self.headers.get("Authorization") != "Bearer AT-current":
            return self._json(401, {"error": {"message": "bad token"}})
        if self.path == "/wm/sites":
            return self._json(200, {"siteEntry": [{"siteUrl": "sc-domain:example.test", "permissionLevel": "siteOwner"},
                                                  {"siteUrl": "https://other.test/", "permissionLevel": "siteUnverifiedUser"}]})
        self._json(404, {})

    def do_POST(self):
        body = self._body()
        if self.path == "/token":
            f = dict(urllib.parse.parse_qsl(body))
            if f.get("grant_type") == "authorization_code":
                ok = f.get("code") == "CODE123" and f.get("code_verifier") and GOOGLE["last_auth"] and \
                    base64.urlsafe_b64encode(hashlib.sha256(f["code_verifier"].encode()).digest()).rstrip(b"=").decode() == GOOGLE["last_auth"]["code_challenge"]
                if not ok:
                    return self._json(400, {"error": "invalid_grant", "error_description": "PKCE or code mismatch"})
                GOOGLE["tokens_issued"] += 1
                return self._json(200, {"access_token": "AT-expired", "expires_in": 0, "refresh_token": "RT-1"})
            if f.get("grant_type") == "refresh_token" and f.get("refresh_token") == "RT-1":
                GOOGLE["refreshes"] += 1
                return self._json(200, {"access_token": "AT-current", "expires_in": 3600})
            return self._json(400, {"error": "invalid_grant"})
        if self.path == "/revoke":
            GOOGLE["revoked"] = True
            return self._json(200, {})
        if self.headers.get("Authorization") != "Bearer AT-current":
            return self._json(401, {"error": {"message": "bad token"}})
        req = json.loads(body or "{}")
        if self.path.endswith("/searchAnalytics/query"):
            dims = req["dimensions"]
            data = [{"page": "https://example.test/cakes/", "query": "eggless cake bengaluru", "clicks": 12, "impressions": 900, "ctr": 0.013, "position": 4.2},
                    {"page": "https://example.test/cakes/", "query": "eggless cake near malleshwaram", "clicks": 1, "impressions": 300, "ctr": 0.003, "position": 11.5},
                    {"page": "https://example.test/blog/", "query": "how to bake", "clicks": 0, "impressions": 40, "ctr": 0, "position": 35}]
            if req.get("dimensionFilterGroups"):
                pg = req["dimensionFilterGroups"][0]["filters"][0]["expression"]
                data = [d for d in data if d["page"] == pg]
            rows = [{"keys": [d[k] for k in dims], "clicks": d["clicks"], "impressions": d["impressions"], "ctr": d["ctr"], "position": d["position"]} for d in data]
            return self._json(200, {"rows": rows})
        if self.path == "/inspect":
            return self._json(200, {"inspectionResult": {"inspectionResultLink": "https://search.google.com/x",
                "indexStatusResult": {"verdict": "NEUTRAL", "coverageState": "Duplicate, Google chose different canonical than user",
                                      "googleCanonical": "https://example.test/cakes/", "userCanonical": req["inspectionUrl"],
                                      "lastCrawlTime": "2026-11-20T10:00:00Z", "indexingState": "INDEXING_ALLOWED"}}})
        self._json(404, {})


class TestSearchConsole(unittest.TestCase):
    def setUp(self):
        self.g = ThreadingHTTPServer(("127.0.0.1", 0), MockGoogle)
        threading.Thread(target=self.g.serve_forever, daemon=True).start()
        self.addCleanup(self.g.shutdown)
        base = f"http://127.0.0.1:{self.g.server_address[1]}"
        self.svc = Service(DB(os.path.join(tempfile.mkdtemp(), "g.db")))
        self.svc.db.set_setting("gsc_endpoints", {"auth_url": base + "/auth", "token_url": base + "/token", "revoke_url": base + "/revoke",
                                                  "api_base": base + "/wm", "inspect_url": base + "/inspect"})
        self.gsc = self.svc.gsc

    def connect(self):
        self.gsc.save_client(json.dumps({"installed": {"client_id": "123-abc.apps.googleusercontent.com", "client_secret": "s3cret"}}))
        url = self.gsc.auth_start("http://127.0.0.1:8765/api/gsc/callback")["auth_url"]
        q = dict(urllib.parse.parse_qsl(urllib.parse.urlparse(url).query))
        GOOGLE["last_auth"] = q
        return q

    def test_client_validation(self):
        with self.assertRaises(ValueError):
            self.gsc.save_client("not json")
        with self.assertRaises(ValueError):
            self.gsc.save_client(json.dumps({"web": {"client_id": "1.apps.googleusercontent.com", "client_secret": "x"}}))
        with self.assertRaises(ValueError):
            self.gsc.auth_start("http://127.0.0.1/cb")  # no client yet

    def test_oauth_flow_pkce_state_and_refresh(self):
        q = self.connect()
        self.assertEqual((q["scope"], q["code_challenge_method"], q["access_type"]), ("https://www.googleapis.com/auth/webmasters.readonly", "S256", "offline"))
        with self.assertRaises(ValueError):
            self.gsc.auth_callback("CODE123", "wrong-state")
        q = self.connect()  # state is single-use: start again
        st = self.gsc.auth_callback("CODE123", q["state"])
        self.assertTrue(st["connected"])
        with self.assertRaises(ValueError):
            self.gsc.auth_callback("CODE123", q["state"])  # replay rejected
        sites = self.gsc.sites()  # expired access token -> refreshed automatically
        self.assertEqual(sites, [{"site_url": "sc-domain:example.test", "permission": "siteOwner"}])
        self.assertGreaterEqual(GOOGLE["refreshes"], 1)
        self.gsc.disconnect()
        self.assertTrue(GOOGLE["revoked"])
        self.assertFalse(self.gsc.status()["connected"])

    def test_view_any_site_on_demand(self):
        from seo import server
        q = self.connect()
        self.gsc.auth_callback("CODE123", q["state"])
        pid = self.svc.create_project({"url": "https://example.test"})["id"]
        server._SITES_CACHE["at"] = 0
        r = server.r_gsc_perf(self.svc, {"site": "sc-domain:example.test", "dim": "query"}, {}, pid)  # no default saved, still viewable
        self.assertTrue(r["rows"])
        with self.assertRaises(ValueError):
            server.r_gsc_perf(self.svc, {"site": "sc-domain:someone-elses-site.com"}, {}, pid)  # not in your account
        with self.assertRaises(ValueError):
            server.r_gsc_perf(self.svc, {}, {}, pid)  # no site chosen and no default
        self.svc.db.set_setting(f"gsc_property_{pid}", "sc-domain:example.test")
        self.assertTrue(server.r_gsc_perf(self.svc, {}, {}, pid)["rows"])  # falls back to the project default

    def test_data_and_diagnosis(self):
        q = self.connect()
        self.gsc.auth_callback("CODE123", q["state"])
        perf = self.gsc.query("sc-domain:example.test", 28, ("page",))
        self.assertEqual(perf["rows"][0]["ctr"], 1.3)
        opp = self.gsc.opportunities("sc-domain:example.test")
        self.assertEqual([r["query"] for r in opp["striking_distance"]], ["eggless cake near malleshwaram"])
        self.assertEqual([r["query"] for r in opp["low_ctr"]], ["eggless cake bengaluru"])
        ins = self.gsc.inspect("sc-domain:example.test", "https://example.test/cakes-copy/")
        self.assertEqual(ins["google_canonical"], "https://example.test/cakes/")
        self.assertIsNotNone(self.gsc.inspect("sc-domain:example.test", "https://example.test/cakes-copy/").get("_cached_at"))
        # the diagnosis uses Google's answer
        fixture_site.state["fixed"] = False
        srv, base = fixture_site.start()
        self.addCleanup(srv.shutdown)
        self.svc.db.set_setting("allow_private_networks", True)
        p = self.svc.create_project({"url": base})
        self.svc.db.set_setting(f"gsc_property_{p['id']}", "sc-domain:example.test")
        cid = self.svc.start_crawl(p["id"], {"max_pages": 5})
        wait(self.svc, cid)
        from seo.diagnose import diagnose
        d = diagnose(self.svc, cid, base + "/")
        self.assertEqual(d["google"]["inspection"]["coverage"], "Duplicate, Google chose different canonical than user")
        self.assertTrue(any(f["name"] == "Google chose a different canonical" and f["blocker"] for f in d["stages"]["indexing"]["findings"]))
        self.assertNotIn("Is it actually indexed?", [c["question"] for c in d["cant_check_here"]])


if __name__ == "__main__":
    unittest.main()
