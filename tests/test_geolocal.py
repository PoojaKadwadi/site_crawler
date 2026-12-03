"""AI search (seo-geo skill) and local SEO (seo-local skill) checks."""
import json
import os
import sys
import tempfile
import threading
import time
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from seo import geolocal
from seo.db import DB
from seo.service import Service

LB = {"@context": "https://schema.org", "@type": "LocalBusiness", "name": "Abhi Cabs", "telephone": "+91 98450 12345", "areaServed": "Bengaluru",
      "url": "/", "geo": {"@type": "GeoCoordinates", "latitude": 12.97, "longitude": 77.59}}
ORG_OTHER_PHONE = {"@context": "https://schema.org", "@type": "Organization", "name": "Abhi Cabs", "telephone": "+91 99000 11111"}
ROUTE = ("<h1>{a} to {b} cab</h1><p>Book a comfortable {a} to {b} cab with Abhi Cabs. Our drivers are polite and our cars are clean. "
         "We offer sedans and SUVs for every family size, with transparent fares and no hidden charges. Call us any time to book your "
         "{a} to {b} trip and travel in comfort with experienced drivers who know the route well. Free cancellation up to two hours "
         "before pickup, GPS tracking for every trip and a dedicated support line for your safety.</p>" * 2)


def page(title, body, head=""):
    return f'<!doctype html><html lang="en"><head><meta charset="utf-8"><title>{title}</title>{head}</head><body><main>{body}</main></body></html>'


def ld(o):
    return f'<script type="application/ld+json">{json.dumps(o)}</script>'


ROUTES = {
    "/": page("Abhi Cabs | Home", "<h1>Cabs</h1><p>Call +91 98450 12345 for a cab. Serving all of Bengaluru, open 24x7.</p>"
              '<a href="/bengaluru-to-mysore-cab">Mysore</a> <a href="/bengaluru-to-coorg-cab">Coorg</a> <a href="/blog/packing-tips">Tips</a> '
              '<a href="/blog/monsoon-trips">Monsoon</a> <a href="/faq">FAQ</a> <a href="/contact">Contact</a>', ld(LB)),
    "/contact": page("Contact Abhi Cabs", "<h1>Contact</h1><p>Phone: 99000 11111. Office hours 24 hours.</p>", ld(ORG_OTHER_PHONE)),
    "/bengaluru-to-mysore-cab": page("Bengaluru to Mysore Cab | Abhi Cabs", ROUTE.format(a="Bengaluru", b="Mysore")),
    "/bengaluru-to-coorg-cab": page("Bengaluru to Coorg Cab | Abhi Cabs", ROUTE.format(a="Bengaluru", b="Coorg")),
    "/blog/packing-tips": page("Packing tips for a road trip", "<h1>Packing tips for a road trip</h1><p>" + "Pack light and carry water for long drives. " * 30 + "</p>",
                               '<meta property="og:type" content="article">' + ld({"@context": "https://schema.org", "@type": "BlogPosting", "headline": "Packing tips"})),
    "/blog/monsoon-trips": page("Monsoon trip ideas", "<h1>Monsoon trip ideas</h1><time datetime=\"2026-11-01\">1 Nov 2026</time><p>" + "Coorg is lovely in the monsoon. " * 30 + "</p>",
                                '<meta property="og:type" content="article">' + ld({"@context": "https://schema.org", "@type": "BlogPosting", "headline": "Monsoon", "datePublished": "2026-11-01"})),
    "/faq": page("Cab booking FAQ", "<h1>Cab booking FAQ</h1><p>Answers to the questions customers ask most often before booking a cab with us.</p>"
                 "<h2>Is toll included in the fare?</h2><p>Yes, tolls are included in every outstation fare we quote.</p><ul><li>Sedan</li><li>SUV</li></ul>"),
}


class Site(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def do_GET(self):
        if self.path == "/robots.txt":
            body, ct, code = "User-agent: OAI-SearchBot\nDisallow: /\n\nUser-agent: GPTBot\nDisallow: /\n\nUser-agent: *\nDisallow:\n", "text/plain", 200
        elif self.path in ROUTES:
            body, ct, code = ROUTES[self.path], "text/html; charset=utf-8", 200
        else:
            body, ct, code = "not found", "text/plain", 404
        d = body.encode()
        self.send_response(code); self.send_header("Content-Type", ct); self.send_header("Content-Length", str(len(d))); self.end_headers(); self.wfile.write(d)


class TestGeoLocal(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.srv = ThreadingHTTPServer(("127.0.0.1", 0), Site); threading.Thread(target=cls.srv.serve_forever, daemon=True).start()
        cls.base = f"http://127.0.0.1:{cls.srv.server_address[1]}"
        cls.svc = Service(DB(os.path.join(tempfile.mkdtemp(), "g.db")))
        cls.svc.db.set_setting("allow_private_networks", True)
        cls.p = cls.svc.create_project({"url": cls.base, "crawl_config": {"timeout": 4, "retries": 0, "use_sitemaps": False}})
        cls.cid = cls.svc.start_crawl(cls.p["id"])
        while cls.cid in cls.svc.running:
            time.sleep(0.1)
        iss = cls.svc.list_issues(cls.p["id"], {"status": "all", "limit": 2000})["issues"]
        cls.found = {(i["code"], i["url"].replace(cls.base, "") or "/"): i for i in iss}

    @classmethod
    def tearDownClass(cls):
        cls.srv.shutdown()

    def get(self, code, path="/"):
        return self.found.get((code, path)) or self.found.get((code, path.rstrip("/")))

    def test_ai_crawlers_reported_separately(self):
        s = self.get("ai_search_bots_blocked")
        self.assertTrue(s and any("OAI-SearchBot" in b for b in s["evidence"]["blocked"]))
        self.assertFalse(any("GPTBot" in b for b in s["evidence"]["blocked"]))            # training bot is not a search-visibility issue
        t = self.get("ai_bots_blocked")
        self.assertEqual(t["evidence"]["blocked_training_crawlers"], ["GPTBot"])
        r = self.svc.geo_local_report(self.cid)
        bots = {c["bot"]: c for c in r["ai"]["crawlers"]}
        self.assertFalse(bots["OAI-SearchBot"]["allowed"]); self.assertTrue(bots["PerplexityBot"]["allowed"])
        self.assertEqual(bots["GPTBot"]["purpose"], "training")
        self.assertEqual(r["ai"]["llms_txt"]["found"], False)

    def test_local_checks(self):
        r = self.svc.geo_local_report(self.cid)["local"]
        self.assertTrue(r["is_local"])
        self.assertEqual(r["business_type"], "service-area")                                # areaServed, no street address
        self.assertIn("Bengaluru", r["cities"])
        gaps = self.get("localbusiness_schema_incomplete")["evidence"]["missing"]
        self.assertTrue({"openingHours", "image", "geo with 5+ decimal places"} <= set(gaps), gaps)
        self.assertTrue(self.get("phone_not_clickable"))
        self.assertEqual(sorted(self.get("nap_phone_inconsistent")["evidence"]["phones_in_structured_data"]), ["9845012345", "9900011111"])
        self.assertTrue(self.get("local_title_no_city"))                                    # "Abhi Cabs | Home"
        self.assertTrue(self.get("org_sameas_missing"))

    def test_swap_test_doorway_pages(self):
        m = self.get("location_pages_swappable", "/bengaluru-to-mysore-cab")
        self.assertTrue(m, [k for k in self.found if k[0] == "location_pages_swappable"])
        self.assertTrue(m["evidence"]["same_as_page"].endswith("/bengaluru-to-coorg-cab"))
        self.assertIn("mysore", m["evidence"]["words_that_differ"])
        self.assertIsNone(self.get("location_pages_swappable", "/blog/packing-tips"))

    def test_article_dates_and_citability(self):
        self.assertTrue(self.get("article_no_date", "/blog/packing-tips"))
        self.assertIsNone(self.get("article_no_date", "/blog/monsoon-trips"))               # has a date
        faq = geolocal.page_geo({"headings": [{"level": 1, "text": "FAQ"}, {"level": 2, "text": "Is toll included?"}],
                                 "structure": {"lists": 1, "tables": 0, "paragraph_words": [20, 12], "time_values": ["2026-11-01"]}})
        self.assertEqual(faq["readiness"], 100)
        self.assertEqual(geolocal.page_geo({"headings": [], "structure": {"lists": 0, "tables": 0, "paragraph_words": [300]}})["readiness"], 0)

    def test_not_local_site(self):
        prof = geolocal.local_profile([{"url": "https://x.com/", "status": 200, "title": "Blog", "local_signals": {"phones": [], "maps_link": False}}], "https://x.com/")
        self.assertFalse(prof["is_local"])


if __name__ == "__main__":
    unittest.main()
