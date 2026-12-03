import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from seo import keywords as kw
from seo.analyzer import analyze
from seo.extract import extract, hamming, jaccard, shingles, simhash, words
from seo.http import Fetcher, host_is_public
from seo.schema import validate_jsonld
from seo.urls import dedup_key, normalize_url, url_structure_problems


class TestUrls(unittest.TestCase):
    def test_normalize(self):
        self.assertEqual(normalize_url("HTTPS://Example.COM:443/a#x"), "https://example.com/a")
        self.assertEqual(normalize_url("http://example.com:80"), "http://example.com/")
        self.assertEqual(normalize_url("/b?z=1&a=2&utm_source=x&fbclid=1", "https://e.com/a/"), "https://e.com/b?a=2&z=1")
        self.assertEqual(normalize_url("https://e.com/p?id=1", param_mode="strip_all"), "https://e.com/p")
        self.assertEqual(normalize_url("https://e.com/p?utm_source=x", param_mode="keep"), "https://e.com/p?utm_source=x")
        self.assertEqual(normalize_url("https://e.com/a b"), "https://e.com/a%20b")
        self.assertEqual(normalize_url("https://e.com/x;jsessionid=ABC"), "https://e.com/x")
        self.assertEqual(normalize_url("https://e.com/p?PHPSESSID=1&q=2"), "https://e.com/p?q=2")
        self.assertIsNone(normalize_url("mailto:a@b.c"))
        self.assertIsNone(normalize_url("javascript:void(0)"))
        self.assertIsNone(normalize_url("http://[bad"))

    def test_valid_host(self):
        from seo.urls import valid_host
        for h in ("example.com", "sub.example.co.in", "127.0.0.1", "::1", "localhost", "bücher.de"):
            self.assertTrue(valid_host(h), h)
        for h in ("not a url", "", "-bad.com", "a..b"):
            self.assertFalse(valid_host(h), h)

    def test_dedup_key_ignores_scheme_and_www(self):
        self.assertEqual(dedup_key("http://www.e.com/a"), dedup_key("https://e.com/a"))

    def test_url_structure(self):
        self.assertTrue(any("uppercase" in p for p in url_structure_problems("https://e.com/About_Us")))
        self.assertEqual(url_structure_problems("https://e.com/about-us"), [])


class TestExtract(unittest.TestCase):
    HTML = """<html lang="en"><head><title> My  Page </title><meta name="description" content="Desc here">
    <meta name="robots" content="noindex, follow"><meta name="viewport" content="width=device-width">
    <link rel="canonical" href="/canon"><link rel="next" href="/p2">
    <script type="application/ld+json">{"@type":"Thing"}</script><script>var hidden = "do not count";</script></head>
    <body><h1>Main heading</h1><h2></h2><p>Hello world text.</p><a href="/x" rel="nofollow">Link <b>X</b></a>
    <a href="/img-link"><img src="/i.png" alt="Pic alt"></a><img src="/no-alt.png"><img src="/empty.png" alt="">
    <label for="e">Email</label><input id="e"><input name="unlabelled"></body></html>"""

    def test_extract_fields(self):
        d = extract(self.HTML)
        self.assertEqual(d["titles"], ["My Page"])
        self.assertEqual(d["meta_descriptions"], ["Desc here"])
        self.assertIn("noindex", d["meta_robots"][0])
        self.assertEqual(d["lang"], "en")
        self.assertEqual(d["canonicals_raw"], ["/canon"])
        self.assertEqual([h["level"] for h in d["headings"]], [1, 2])
        self.assertEqual(d["headings"][1]["text"], "")
        anchors = {l["href"]: l for l in d["links_raw"]}
        self.assertEqual(anchors["/x"]["anchor"], "Link X")
        self.assertIn("nofollow", anchors["/x"]["rel"])
        self.assertEqual(anchors["/img-link"]["anchor"], "Pic alt")
        self.assertEqual(anchors["/p2"]["anchor"], "(rel=next)")
        alts = {i["src"]: i["alt"] for i in d["images_raw"]}
        self.assertIsNone(alts["/no-alt.png"])
        self.assertEqual(alts["/empty.png"], "")
        self.assertEqual(len(d["jsonld_raw"]), 1)
        self.assertNotIn("hidden", d["text"])
        self.assertNotIn("My Page", d["text"])
        self.assertEqual(d["inputs_without_label"], 1)

    def test_malformed_html(self):
        # unclosed <p> and a second <a> opened before the first closes (an unclosed <title> would,
        # as in browsers, swallow the rest of the document, so it is not used here)
        d = extract("<title>T</title><p>Unclosed<p><a href='/a'>one<a href='/b'>two")
        self.assertEqual(len([l for l in d["links_raw"] if l["tag"] == "a"]), 2)


class TestSimilarity(unittest.TestCase):
    def test_simhash_and_jaccard(self):
        base = "the quick brown fox jumps over the lazy dog near the quiet river bank every single morning " * 3
        a = words(base + "with joy")
        b = words(base + "with glee")
        c = words("completely different content about tax law filing deadlines penalties and refunds in detail " * 3)
        self.assertLess(hamming(simhash(a), simhash(b)), hamming(simhash(a), simhash(c)))
        self.assertGreater(jaccard(shingles(a), shingles(b)), 0.8)
        self.assertLess(jaccard(shingles(a), shingles(c)), 0.1)


class TestSchema(unittest.TestCase):
    def test_validation(self):
        blocks = ['{"@context":"https://schema.org","@type":"Product","offers":{"@type":"Offer","price":"$10","priceCurrency":"rupees"}}',
                  "{bad json",
                  '{"@context":"https://schema.org","@type":"BlogPosting","headline":"Totally unrelated words","datePublished":"March 1"}',
                  '{"@context":"https://schema.org","@type":"Organization","name":"A"}',
                  '{"@context":"https://schema.org","@type":"Organization","name":"B"}']
        res = validate_jsonld(blocks, page_title="How to grow tomatoes", page_h1="Tomatoes")
        codes = [(p["code"], p["property"]) for p in res["problems"]]
        self.assertIn(("schema_missing_required", "name"), codes)
        self.assertIn(("schema_invalid_value", "price"), codes)
        self.assertIn(("schema_invalid_value", "priceCurrency"), codes)
        self.assertIn(("schema_invalid_value", "datePublished"), codes)
        self.assertTrue(any(c == "schema_invalid_json" for c, _ in codes))
        self.assertTrue(any(c == "schema_mismatch" for c, _ in codes))
        self.assertTrue(any(c == "schema_duplicate" for c, _ in codes))

    def test_graph_and_valid(self):
        block = '{"@context":"https://schema.org","@graph":[{"@type":"WebSite","name":"S","url":"https://s.com"}]}'
        res = validate_jsonld([block])
        self.assertEqual(res["items"][0]["type"], "WebSite")
        self.assertFalse([p for p in res["problems"] if p["severity"] == "warning"])


class TestKeywords(unittest.TestCase):
    def test_intent(self):
        self.assertEqual(kw.classify_intent("buy running shoes")["intent"], "transactional")
        self.assertEqual(kw.classify_intent("best running shoes 2026")["intent"], "commercial investigation")
        self.assertEqual(kw.classify_intent("how to clean running shoes")["intent"], "informational")
        self.assertEqual(kw.classify_intent("acme login", ["acme"])["intent"], "navigational")
        r = kw.classify_intent("running shoes")
        self.assertEqual(r["confidence"], "low")
        self.assertIn("defaulted", r["reason"])

    def test_expand_never_invents_volume(self):
        rows = kw.expand_seeds(["balcony garden"], city="Bengaluru")
        self.assertTrue(rows)
        self.assertTrue(all(r["search_volume"] is None and r["volume_status"] == kw.VOLUME_UNAVAILABLE for r in rows))
        self.assertTrue(any("local" in r["types"] for r in rows))
        self.assertTrue(all(r["source"] for r in rows))
        self.assertTrue(any(r["source"].startswith("template") for r in rows))

    def test_clustering(self):
        rows = [{"keyword": k, "intent": kw.classify_intent(k)["intent"], "source": "x"} for k in
                ["tomato plant care", "tomato plants care tips", "caring for tomato plant", "tax filing deadline"]]
        clusters = kw.cluster_keywords(rows)
        big = max(clusters, key=lambda c: c["size"])
        self.assertGreaterEqual(big["size"], 2)
        self.assertNotIn("tax filing deadline", big["keywords"])

    def test_cannibalization(self):
        page = lambda t: {"title": t, "headings": [{"level": 1, "text": t}], "meta_descriptions": [], "word_count": 500}
        pages = [("https://e.com/a", page("How to grow tomatoes on a balcony"), "grow tomatoes balcony " * 20),
                 ("https://e.com/b", page("How to grow tomatoes on your balcony"), "grow tomatoes balcony " * 20),
                 ("https://e.com/c", page("Tax filing guide"), "tax " * 20)]
        groups = kw.cannibalization(pages, {"https://e.com/a": 5})
        self.assertEqual(len(groups), 1)
        self.assertEqual(groups[0]["recommended_primary"], "https://e.com/a")


class TestSafety(unittest.TestCase):
    def test_private_hosts_blocked(self):
        for h in ("127.0.0.1", "localhost", "10.0.0.5", "192.168.1.1", "169.254.169.254", "::1"):
            self.assertFalse(host_is_public(h)[0], h)

    def test_fetcher_refuses_private(self):
        r = Fetcher(allow_private=False).fetch("http://127.0.0.1:9/")
        self.assertTrue(r["blocked"])
        self.assertIn("Blocked", r["error"])
        self.assertTrue(Fetcher().fetch("file:///etc/passwd")["blocked"])


class TestAnalyzerScoring(unittest.TestCase):
    def test_missing_title_scored(self):
        good = {"url": "https://e.com/", "kind": "page", "status": 200, "content_type": "text/html", "titles": ["A good descriptive page title here"],
                "meta_descriptions": ["A meta description that is long enough to pass the minimum length check easily."],
                "headings": [{"level": 1, "text": "Hi"}], "viewport": "width=device-width", "lang": "en", "images": [],
                "canonicals": ["https://e.com/"], "word_count": 400, "meta_robots": [], "headers": {}, "depth": 0,
                "charset": "utf-8", "og": {"title": "T", "image": "https://e.com/i.jpg"}, "twitter": {"card": "summary_large_image"},
                "title": "A good descriptive page title here", "final_url": ""}
        bad = dict(good, url="https://e.com/b", titles=[], title="", canonicals=["https://e.com/b"], depth=1,
                   meta_descriptions=["A different meta description for the second page that is also long enough."])
        links = [{"source": "https://e.com/", "target": "https://e.com/b", "anchor": "b", "nofollow": 0, "internal": 1, "tag": "a"},
                 {"source": "https://e.com/b", "target": "https://e.com/", "anchor": "home", "nofollow": 0, "internal": 1, "tag": "a"}]
        res = analyze({"start_url": "https://e.com/", "pages": [good, bad], "links": links, "sitemap_urls": {},
                       "sitemap_files": [{"url": "x", "status": 200}], "robots_found": True})
        codes = {(i["code"], i["url"]) for i in res["issues"]}
        self.assertIn(("title_missing", "https://e.com/b"), codes)
        self.assertNotIn(("title_missing", "https://e.com/"), codes)
        self.assertEqual(res["page_scores"]["https://e.com/b"]["onpage"], 75)
        self.assertEqual(res["page_scores"]["https://e.com/"]["onpage"], 100)
        self.assertEqual(res["site_scores"]["onpage"], 88)
        for i in res["issues"]:
            self.assertTrue(i["evidence"] is not None and i["fix"] and i["description"])


if __name__ == "__main__":
    unittest.main()


class TestPageSpeedParser(unittest.TestCase):
    """Parser test with a payload shaped like the PageSpeed Insights v5 response (structure per Google's API docs)."""
    def test_parse_lab_field_separation(self):
        from seo.pagespeed import parse_result
        raw = {"lighthouseResult": {"finalUrl": "https://e.com/", "lighthouseVersion": "12.0.0",
                                    "categories": {"performance": {"score": 0.52}, "seo": {"score": 0.9}},
                                    "audits": {"largest-contentful-paint": {"displayValue": "4.1 s", "numericValue": 4100, "score": 0.2},
                                               "render-blocking-resources": {"title": "Eliminate render-blocking resources", "score": 0.3,
                                                                             "details": {"type": "opportunity", "overallSavingsMs": 820,
                                                                                         "items": [{"url": "https://e.com/a.css", "wastedMs": 400}]}}}},
               "loadingExperience": {"overall_category": "SLOW", "metrics": {"CUMULATIVE_LAYOUT_SHIFT_SCORE": {"percentile": 12, "category": "AVERAGE"},
                                                                            "INTERACTION_TO_NEXT_PAINT": {"percentile": 310, "category": "AVERAGE"}}}}
        r = parse_result(raw, "https://e.com/", "mobile")
        self.assertEqual(r["category_scores"]["performance"], 52)
        self.assertEqual(r["lab"]["largest-contentful-paint"]["display"], "4.1 s")
        self.assertEqual(r["field_url"]["metrics"]["CLS"]["p75"], 0.12)
        self.assertEqual(r["field_url"]["metrics"]["INP"]["p75"], 310)
        self.assertIsNone(r["field_origin"])
        self.assertEqual(r["opportunities"][0]["items"][0]["resource"], "https://e.com/a.css")


class TestRenderOptional(unittest.TestCase):
    def test_reports_missing_playwright_gracefully(self):
        from seo.render import playwright_status, render_check
        ok, msg = playwright_status()
        if not ok:
            r = render_check("https://example.com/")
            self.assertFalse(r["available"])
            self.assertIn("pip install playwright", r["error"])
