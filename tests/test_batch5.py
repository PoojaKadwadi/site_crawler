"""Batch 5: social tags, image extras, AMP, hreflang extras (incl. sitemap alternates), Microdata/RDFa validation,
spelling & grammar, PDFs, N-grams and image sitemaps."""
import io
import os
import sys
import tempfile
import threading
import time
import unittest
import xml.etree.ElementTree as ET
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from seo.db import DB
from seo.language import dictionary
from seo.service import Service


def make_pdf(title, link=None, text=True):
    from pypdf import PdfWriter
    w = PdfWriter()
    w.add_blank_page(612, 792)
    if title:
        w.add_metadata({"/Title": title})
    if link:
        w.add_uri(0, link, [50, 50, 200, 80])
    b = io.BytesIO(); w.write(b)
    return b.getvalue()


def page(title, body, head="", html_attr='lang="en"'):
    return (f'<!doctype html><html {html_attr}><head><meta charset="utf-8"><meta name="viewport" content="width=device-width">'
            f'<title>{title}</title>{head}</head><body><main>{body}</main></body></html>')


BASE = {}
LONG_ALT = "A " + "very " * 40 + "long description of a chocolate truffle cake"
ROUTES = {
    "/": lambda: page("Batch five home page for the test site", "<p>Welcome.</p>" + "".join(f'<a href="{u}">{u}</a> ' for u in (
        "/social", "/og-broken", "/img-extras", "/amp-page", "/amp-broken", "/hl/en", "/hl/kn", "/hl/no-self", "/md-product", "/rdfa-shop",
        "/typos", "/docs/menu.pdf", "/docs/scan.pdf", "/blog/one", "/blog/two"))),
    "/social": lambda: page("Social preview test page", "<p>Share me.</p>", '<meta property="og:title" content="Cakes"><meta property="og:image" content="/img/cake.jpg">'),
    "/og-broken": lambda: page("Broken OG image page", "<p>x</p>", f'<meta property="og:title" content="X"><meta property="og:image" content="{BASE["b"]}/img/missing.jpg">'
                                                                       '<meta name="twitter:card" content="summary_large_image">'),
    "/img-extras": lambda: page("Image extras test page", f'<img src="/img/cake.jpg" alt="{LONG_ALT}" width="10" height="10">'
                                                          '<img src="/img/b.jpg" srcset="/img/b-400.jpg 400px, /img/b-800.jpg 800w" alt="b" width="10" height="10">'),
    "/amp-page": lambda: page("Page with an AMP version", "<p>Main.</p>", '<link rel="amphtml" href="/amp/page">'),
    "/amp/page": lambda: page("AMP version", '<p>AMP</p><script src="/js/custom.js"></script>', html_attr="amp lang=\"en\""),
    "/amp-broken": lambda: page("Broken AMP link page", "<p>x</p>", '<link rel="amphtml" href="/amp/missing">'),
    "/hl/en": lambda: page("English page", "<p>EN</p>", '<link rel="alternate" hreflang="en" href="/hl/en"><link rel="alternate" hreflang="kn" href="/hl/kn">'
                                                         '<link rel="alternate" hreflang="fr" href="/hl/fr-old">'),
    "/hl/kn": lambda: page("Kannada page", "<p>KN</p>", '<link rel="alternate" hreflang="en" href="/hl/en"><link rel="alternate" hreflang="kn" href="/hl/kn">'
                                                        '<link rel="alternate" hreflang="x-default" href="/hl/en">'),
    "/hl/no-self": lambda: page("No self page", "<p>NS</p>", '<link rel="alternate" hreflang="en" href="/hl/en"><link rel="alternate" hreflang="kn" href="/hl/kn">'),
    "/hl/sitemap-only": lambda: page("Sitemap hreflang page", "<p>SM</p>"),
    "/md-product": lambda: page("Microdata product page", '<div itemscope itemtype="https://schema.org/Product"><span itemprop="description">Tasty</span>'
                                                          '<div itemprop="offers" itemscope itemtype="https://schema.org/Offer"><span itemprop="price">599</span></div></div>'),
    "/rdfa-shop": lambda: page("RDFa shop page", '<div vocab="https://schema.org/" typeof="LocalBusiness"><span property="telephone">080</span></div>'),
    "/typos": lambda: page("Typos page", "<p>Our cakes are delicous and freshly baked. We recieved great reviews from customers in Bengaluru. "
                                         "Order a apple pie today. It is is lovely and the frosting is smooth.</p>"),
    "/blog/one": lambda: page("Blog one", "<p>chocolate truffle cake recipe with chocolate truffle cake tips and more chocolate truffle cake ideas</p>"),
    "/blog/two": lambda: page("Blog two", "<p>eggless chocolate truffle cake for birthdays, a chocolate truffle cake everyone loves</p>"),
}
REDIRECTS = {"/hl/fr-old": "/"}


class Site(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def _send(self, code, body, ctype):
        d = body if isinstance(body, bytes) else body.encode()
        self.send_response(code); self.send_header("Content-Type", ctype); self.send_header("Content-Length", str(len(d)))
        self.end_headers(); self.wfile.write(d)

    def do_GET(self):
        p = self.path
        b = BASE["b"]
        if p == "/robots.txt":
            return self._send(200, f"User-agent: *\nDisallow:\nSitemap: {b}/sitemap.xml\n", "text/plain")
        if p == "/sitemap.xml":
            return self._send(200, '<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" '
                              'xmlns:xhtml="http://www.w3.org/1999/xhtml">'
                              f'<url><loc>{b}/</loc></url><url><loc>{b}/hl/sitemap-only</loc>'
                              f'<xhtml:link rel="alternate" hreflang="en" href="{b}/hl/sitemap-only"/>'
                              f'<xhtml:link rel="alternate" hreflang="de" href="{b}/hl/missing-de"/></url></urlset>', "application/xml")
        if p in REDIRECTS:
            self.send_response(301); self.send_header("Location", REDIRECTS[p]); self.send_header("Content-Length", "0"); self.end_headers(); return
        if p == "/docs/menu.pdf":
            return self._send(200, make_pdf("Eggless Cake Menu 2026", b + "/blog/one"), "application/pdf")
        if p == "/docs/scan.pdf":
            return self._send(200, make_pdf(None), "application/pdf")
        if p in ("/img/cake.jpg", "/img/b.jpg"):
            return self._send(200, b"img", "image/jpeg")
        if p in ROUTES:
            return self._send(200, ROUTES[p](), "text/html; charset=utf-8")
        return self._send(404, "nope", "text/plain")


@unittest.skipUnless(dictionary(), "English word list not installed in tools/")
class TestBatch5(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.srv = ThreadingHTTPServer(("127.0.0.1", 0), Site)
        threading.Thread(target=cls.srv.serve_forever, daemon=True).start()
        BASE["b"] = cls.base = f"http://127.0.0.1:{cls.srv.server_address[1]}"
        cls.svc = Service(DB(os.path.join(tempfile.mkdtemp(), "b5.db")))
        cls.svc.db.set_setting("allow_private_networks", True)
        cls.svc.update_settings({"spell_ignore": "frosting"})
        cls.p = cls.svc.create_project({"url": cls.base, "crawl_config": {"timeout": 4, "retries": 0, "spell_check": True}})
        cls.cid = cls.svc.start_crawl(cls.p["id"])
        while cls.cid in cls.svc.running:
            time.sleep(0.1)
        cls.issues = cls.svc.list_issues(cls.p["id"], {"status": "all", "limit": 2000})["issues"]
        cls.found = {(i["code"], i["url"].replace(cls.base, "")) for i in cls.issues}

    @classmethod
    def tearDownClass(cls):
        cls.srv.shutdown()

    def ev(self, code, path):
        return next(i["evidence"] for i in self.issues if i["code"] == code and i["url"].replace(self.base, "") == path)

    def test_social(self):
        self.assertIn(("twitter_card_missing", "/social"), self.found)
        self.assertEqual(self.ev("og_image_problem", "/social")["problem"], "relative URL")
        self.assertIn(("og_image_problem", "/og-broken"), self.found)
        self.assertNotIn(("twitter_card_missing", "/og-broken"), self.found)

    def test_image_extras_and_image_sitemap(self):
        self.assertIn(("img_alt_too_long", "/img-extras"), self.found)
        self.assertTrue(any("400px" in c for c in self.ev("img_srcset_invalid", "/img-extras")["candidates"]))
        xml = self.svc.sitemap_xml(self.cid, index_base=self.base, images=True)
        root = ET.fromstring(xml)
        imgs = [e.text for e in root.iter("{http://www.google.com/schemas/sitemap-image/1.1}loc")]
        self.assertIn(self.base + "/img/cake.jpg", imgs)

    def test_amp(self):
        self.assertTrue(any("runtime" in x for x in self.ev("amp_invalid", "/amp/page")["problems"]))
        self.assertTrue(any("custom script" in x for x in self.ev("amp_invalid", "/amp/page")["problems"]))
        self.assertIn(("amp_link_broken", "/amp-broken"), self.found)

    def test_hreflang_extras(self):
        self.assertIn(("hreflang_no_x_default", "/hl/en"), self.found)
        self.assertNotIn(("hreflang_no_x_default", "/hl/kn"), self.found)
        self.assertIn(("hreflang_no_self", "/hl/no-self"), self.found)
        self.assertTrue(any("fr" in t and "redirects" in t for t in self.ev("hreflang_target_problem", "/hl/en")["targets"]))
        sm = self.ev("hreflang_target_problem", "/hl/sitemap-only")   # alternates declared only in the XML sitemap
        self.assertEqual(sm["declared_in"], "sitemap")
        self.assertTrue(any("missing-de" in t for t in sm["targets"]))

    def test_microdata_and_rdfa_validated(self):
        md = [i for i in self.issues if i["url"].endswith("/md-product") and i["code"].startswith("schema_")]
        self.assertTrue(any("[Microdata]" in i["description"] for i in md), [i["description"] for i in md])
        rd = [i for i in self.issues if i["url"].endswith("/rdfa-shop") and i["code"].startswith("schema_")]
        self.assertTrue(any("[RDFa]" in i["description"] for i in rd))

    def test_spelling_and_grammar(self):
        words = self.ev("spelling_suspects", "/typos")["words"]
        self.assertTrue({"delicous", "recieved"} <= set(words))
        self.assertNotIn("frosting", words)  # on the ignore list (and a real word)
        g = self.ev("grammar_suspects", "/typos")
        self.assertIn("a apple", g["articles"]); self.assertIn("is is", g["repeated_words"])

    def test_pdfs(self):
        pdfs = {r["url"].replace(self.base, ""): r for r in self.svc.db.query("SELECT url, status, title, data FROM pages WHERE crawl_id=? AND kind='pdf'", (self.cid,))}
        self.assertEqual(pdfs["/docs/menu.pdf"]["title"], "Eggless Cake Menu 2026")
        self.assertEqual((pdfs["/docs/menu.pdf"]["data"]["pdf"] or {}).get("pages"), 1)
        self.assertIn(("pdf_no_title", "/docs/scan.pdf"), self.found)
        self.assertIn(("pdf_no_text", "/docs/scan.pdf"), self.found)
        links = self.svc.db.query("SELECT target FROM links WHERE crawl_id=? AND tag='pdf'", (self.cid,))
        self.assertIn(self.base + "/blog/one", [l["target"] for l in links])

    def test_ngrams(self):
        d = self.svc.ngrams(self.cid, 3)
        top = {r["gram"]: r for r in d["rows"]}
        self.assertIn("chocolate truffle cake", top)
        self.assertEqual(top["chocolate truffle cake"]["pages"], 2)
        self.assertEqual(self.svc.ngrams(self.cid, 3, url=self.base + "/blog/one")["rows"][0]["gram"], "chocolate truffle cake")


if __name__ == "__main__":
    unittest.main()
