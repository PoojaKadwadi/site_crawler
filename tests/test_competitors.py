"""Competitors: scorecard metrics, content gaps with your closest page, page-vs-page comparison and change watch."""
import json
import os
import sys
import tempfile
import threading
import time
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from seo import server
from seo.db import DB
from seo.service import Service

STATE = {"v": 1}


def page(title, body, head=""):
    return f'<!doctype html><html lang="en"><head><meta charset="utf-8"><title>{title}</title>{head}</head><body><nav><a href="/">Home</a></nav><main>{body}</main></body></html>'


def mine_routes():
    return {
        "/": page("Abhi Cabs Bengaluru taxi service", "<h1>Taxi service in Bengaluru</h1><p>" + "Reliable taxi service across Bengaluru city. " * 20 + '</p><a href="/outstation">Outstation</a> <a href="/airport-taxi">Airport</a>'),
        "/outstation": page("Outstation cabs from Bengaluru", "<h1>Outstation cabs</h1><p>" + "Book outstation cabs from Bengaluru to nearby cities. " * 15 + "</p>"),
        "/airport-taxi": page("Bengaluru airport taxi", "<h1>Airport taxi</h1><p>" + "Airport taxi pickup and drop at Kempegowda airport. " * 15 + "</p>"),
    }


def comp_routes():
    faq = '<script type="application/ld+json">{"@context":"https://schema.org","@type":"FAQPage","mainEntity":[{"@type":"Question","name":"Is toll included?","acceptedAnswer":{"@type":"Answer","text":"Yes"}}]}</script>'
    r = {
        "/": page("Rival Cabs outstation taxi", "<h1>Outstation taxi</h1><p>" + "Outstation taxi with toll included and driver allowance. " * 20 + '</p><a href="/bengaluru-to-mysore-cab">Mysore</a> <a href="/airport">Airport</a>'),
        "/bengaluru-to-mysore-cab": page("Bengaluru to Mysore cab one way drop", "<h1>Bengaluru to Mysore cab</h1><h2>Toll included fares</h2><h2>Innova Crysta for families</h2>"
                                         "<h2>Is toll included?</h2><p>" + "Book a Bengaluru to Mysore cab with one way drop, toll included and driver allowance. " * 20 + "</p>", faq),
        "/airport": page("Airport taxi Bengaluru", "<h1>Airport taxi</h1><p>" + "Airport taxi with meet and greet. " * 15 + "</p>"),
    }
    if STATE["v"] == 2:  # the competitor adds a page and changes a title before the second crawl
        r["/"] = r["/"].replace('</main>', '<a href="/coorg-cab">Coorg</a></main>')
        r["/coorg-cab"] = page("Bengaluru to Coorg cab", "<h1>Coorg cab</h1><p>" + "Coorg trips. " * 30 + "</p>")
        r["/airport"] = page("Airport taxi Bengaluru – 24x7 pickup", "<h1>Airport taxi</h1><p>" + "Airport taxi with meet and greet. " * 15 + "</p>")
    return r


def handler(routes_fn):
    class H(BaseHTTPRequestHandler):
        def log_message(self, *a):
            pass

        def do_GET(self):
            rt = routes_fn()
            body = "User-agent: *\nDisallow:\n" if self.path == "/robots.txt" else rt.get(self.path)
            code = 200 if body is not None else 404
            d = (body or "nope").encode()
            self.send_response(code); self.send_header("Content-Type", "text/plain" if self.path == "/robots.txt" else "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(d))); self.end_headers(); self.wfile.write(d)
    return H


def wait(svc, cid):
    while cid in svc.running:
        time.sleep(0.1)


class TestCompetitors(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.mine = ThreadingHTTPServer(("127.0.0.1", 0), handler(mine_routes)); threading.Thread(target=cls.mine.serve_forever, daemon=True).start()
        cls.rival = ThreadingHTTPServer(("localhost", 0), handler(comp_routes)); threading.Thread(target=cls.rival.serve_forever, daemon=True).start()
        cls.base = f"http://127.0.0.1:{cls.mine.server_address[1]}"
        cls.rbase = f"http://localhost:{cls.rival.server_address[1]}"
        cls.svc = Service(DB(os.path.join(tempfile.mkdtemp(), "c.db")))
        cls.svc.db.set_setting("allow_private_networks", True)
        cls.p = cls.svc.create_project({"url": cls.base, "competitors": [cls.rbase], "crawl_config": {"timeout": 4, "retries": 0, "use_sitemaps": False}})
        wait(cls.svc, cls.svc.start_crawl(cls.p["id"]))
        STATE["v"] = 1
        r = server.r_comp_crawl(cls.svc, {}, {"domain": cls.rbase, "max_pages": 50}, cls.p["id"]); wait(cls.svc, r["crawl_id"])
        STATE["v"] = 2
        r = server.r_comp_crawl(cls.svc, {}, {"domain": cls.rbase, "max_pages": 50}, cls.p["id"]); wait(cls.svc, r["crawl_id"])
        cls.ov = cls.svc.competitor_overview(cls.p["id"])

    @classmethod
    def tearDownClass(cls):
        cls.mine.shutdown(); cls.rival.shutdown()

    def test_scorecard_metrics(self):
        m = self.ov["site"]["metrics"]; c = self.ov["competitors"][0]["crawl"]["metrics"]
        self.assertEqual((m["pages"], c["pages"]), (3, 4))
        for k in ("avg_words", "avg_click_depth", "not_linked", "broken", "links_per_page", "pct_titled", "avg_score"):
            self.assertIn(k, m)

    def test_gaps_have_closest_page_and_suggestion(self):
        gaps = self.ov["gaps"][self.rbase]
        g = next(x for x in gaps if "mysore" in x["phrase"])
        self.assertTrue(g["example_competitor_urls"] and g["competitor_crawl_id"])
        out = next((x for x in gaps if "outstation" in x["phrase"]), None)
        if out:  # a topic you partly cover points to your outstation page
            self.assertTrue(out["closest_page"]["url"].endswith("/outstation") or out["closest_page"]["url"].rstrip("/") == self.base)
        self.assertTrue(all("suggestion" in x for x in gaps[:20]))

    def test_page_vs_page(self):
        comp = self.ov["competitors"][0]["crawl"]["id"]
        r = self.svc.compare_pages(self.ov["site"]["crawl_id"], self.base + "/outstation", comp, self.rbase + "/bengaluru-to-mysore-cab")
        theirs = {x["phrase"] for x in r["only_theirs"]}
        self.assertTrue({"toll included", "driver allowance"} & theirs, theirs)
        self.assertIn("FAQPage", r["schema_missing"])
        self.assertEqual(r["theirs"]["faq_like"], 1)
        self.assertTrue(any("Innova" in h for h in r["h2_topics_missing"]))

    def test_keyword_targeting(self):
        comp = self.ov["competitors"][0]["crawl"]["id"]
        r = server.r_targeting(self.svc, {"crawl": str(comp)}, {}, self.p["id"])
        kw = {k["keyword"]: k for k in r["keywords"]}
        top = [k["keyword"] for k in r["keywords"][:6]]
        self.assertTrue(any("mysore cab" in k for k in top), top)                 # title + H1 + URL: strongest target
        mys = next(k for k in r["keywords"] if "mysore cab" in k["keyword"])
        self.assertTrue(mys["title"] and mys["h1"] and mys["url"])
        self.assertTrue(mys["main_page"]["url"].endswith("/bengaluru-to-mysore-cab"))
        self.assertEqual(mys["you"]["status"], "missing")                          # you don't target it
        self.assertEqual(kw["airport taxi"]["you"]["status"], "targeted")          # you do target this one
        self.assertTrue(kw["airport taxi"]["you"]["main_page"]["url"].endswith("/airport-taxi"))
        own = server.r_targeting(self.svc, {}, {}, self.p["id"])                   # your own site on its own
        self.assertTrue(own["is_own_site"] and any(k["keyword"] == "airport taxi" for k in own["keywords"]))

    def test_brand_phrases_left_out(self):
        from seo import targeting
        rows = [{"url": f"https://b.in/p{i}", "title": f"Cake {w} | SweetCrumb Bakery", "data": {"titles": ["x"], "headings": [{"level": 1, "text": f"Cake {w}"}]}, "text": ""}
                for i, w in enumerate(["truffle", "pineapple", "butterscotch", "red velvet", "black forest"])]
        class FakeDB:
            def query(self, sql, args):
                return rows if "FROM pages" in sql else []
        class FakeSvc:
            db = FakeDB()
        r = targeting.analyse(FakeSvc(), 1)
        self.assertIn("sweetcrumb bakery", r["brand_phrases"])
        self.assertNotIn("sweetcrumb bakery", [k["keyword"] for k in r["keywords"]])
        self.assertIn("cake truffle", [k["keyword"] for k in r["keywords"]])

    def test_targeting_skill_additions(self):
        comp = self.ov["competitors"][0]["crawl"]["id"]
        r = server.r_targeting(self.svc, {"crawl": str(comp)}, {}, self.p["id"])
        kw = {k["keyword"]: k for k in r["keywords"]}
        self.assertTrue(all("intent" in k for k in r["keywords"]))                       # cluster skill: intent
        self.assertEqual(kw["airport taxi"]["you"]["status"], "targeted")
        self.assertEqual(kw["airport taxi"]["priority"], 0.0)
        toll = kw["toll included"]
        self.assertEqual(toll["you"]["status"], "missing")
        self.assertEqual(toll["relevance"], "check you offer this")                       # content-brief: website relevance rule
        self.assertGreater(toll["priority"], 0)
        mys = next(k for k in r["keywords"] if "mysore" in k["keyword"])
        self.assertEqual(mys.get("relevance"), "related words on your site")              # "bengaluru" and "cab" are on your site: a real opportunity
        pages = {p["url"]: p for p in r["page_keywords"]}
        self.assertIn("mysore", pages[self.rbase + "/bengaluru-to-mysore-cab"]["main_keyword"])
        allr = server.r_targeting(self.svc, {"crawl": "all"}, {}, self.p["id"])           # merged view
        self.assertTrue(allr["all_competitors"] and all(k["competitors"] >= 1 for k in allr["keywords"]))
        self.assertTrue(all(k.get("crawl_id") for k in allr["keywords"]))

    def test_change_watch(self):
        ch = self.ov["competitors"][0]["crawl"]["changes"]
        self.assertIn(self.rbase + "/coorg-cab", ch["new_pages"])
        self.assertTrue(any(t["url"] == self.rbase + "/airport" for t in ch["title_changes"]))


if __name__ == "__main__":
    unittest.main()
