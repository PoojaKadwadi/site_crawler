"""Batch 2: segments, site structure data, Excel export, extended change detection, staging-vs-live mapping,
redirect suggestions."""
import io
import os
import sys
import tempfile
import time
import unittest
import xml.etree.ElementTree as ET
import zipfile

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from seo import redirects, segments, xlsx
from seo.db import DB
from seo.service import Service
from tests import fixture_site


def wait(svc, cid):
    while cid in svc.running:
        time.sleep(0.1)
    return svc.crawl(cid)


class TestBatch2(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        fixture_site.state["fixed"] = False
        cls.srv, cls.base = fixture_site.start()
        cls.svc = Service(DB(os.path.join(tempfile.mkdtemp(), "b2.db")))
        cls.svc.db.set_setting("allow_private_networks", True)
        cls.p = cls.svc.create_project({"url": cls.base, "crawl_config": {"timeout": 4, "retries": 0}})
        cls.c1 = cls.svc.start_crawl(cls.p["id"]); wait(cls.svc, cls.c1)
        fixture_site.state["fixed"] = True
        cls.c2 = cls.svc.start_crawl(cls.p["id"]); wait(cls.svc, cls.c2)
        fixture_site.state["fixed"] = False

    @classmethod
    def tearDownClass(cls):
        cls.srv.shutdown()

    def test_segments(self):
        with self.assertRaises(ValueError):
            segments.validate([{"name": "Bad", "rules": [{"field": "path", "op": "regex", "value": "(unclosed"}]}])
        with self.assertRaises(ValueError):
            segments.validate([{"name": "Other", "rules": [{"field": "path", "op": "contains", "value": "x"}]}])
        segs = self.svc.save_segments(self.p["id"], [
            {"name": "Blog", "rules": [{"field": "path", "op": "starts_with", "value": "/blog/"}]},
            {"name": "Products", "rules": [{"field": "path", "op": "starts_with", "value": "/products"}]},
            {"name": "Thin", "rules": [{"field": "word_count", "op": "lt", "value": "50"}, {"field": "indexable", "op": "equals", "value": "yes"}]}])
        self.assertEqual(len(segs), 3)
        pages = self.svc.list_pages(self.c2, {"segment": "Blog", "limit": 100})["pages"]
        self.assertTrue(pages and all("/blog/" in p["url"].lower() for p in pages))  # rules are case-insensitive (/Blog/ too)
        summary = {r["segment"]: r for r in self.svc.segment_summary(self.p["id"], self.c2)}
        self.assertIn("Blog", summary); self.assertIn("Other", summary)
        iss = self.svc.list_issues(self.p["id"], {"segment": "Blog", "status": "all", "limit": 500})["issues"]
        self.assertTrue(iss and all("/blog/" in i["url"].lower() for i in iss))
        wb = zipfile.ZipFile(io.BytesIO(self.svc.export_xlsx(self.c2)))
        self.assertIn("Segments", wb.read("xl/workbook.xml").decode())

    def test_structure(self):
        from seo import structure
        t = structure.crawl_tree(self.svc, self.c2)
        roots = [n for n in t["nodes"] if not n["parent"]]
        self.assertEqual(len(roots), 1)
        self.assertTrue(roots[0]["url"].rstrip("/") == self.base.rstrip("/"))
        self.assertTrue(any(n["via"] == "sitemap" for n in t["nodes"]))  # sitemap-only pages attached, marked
        d = structure.directory_tree(self.svc, self.c2)
        self.assertEqual(d["pages"], d["ok"] + d["redirect"] + d["error"])
        self.assertTrue(any(c["name"] == "blog" for c in d["children"]))
        g = structure.link_graph(self.svc, self.c2)
        self.assertTrue(g["edges"])

    def test_excel_workbook(self):
        data = self.svc.export_xlsx(self.c2)
        z = zipfile.ZipFile(io.BytesIO(data))
        names = ET.fromstring(z.read("xl/workbook.xml"))
        sheets = [e.get("name") for e in names.iter("{http://schemas.openxmlformats.org/spreadsheetml/2006/main}sheet")]
        for want in ("Overview", "Pages", "Issues", "Links"):
            self.assertIn(want, sheets)
        for n in z.namelist():
            if n.endswith(".xml"):
                ET.fromstring(z.read(n))  # every part is well-formed XML
        try:
            import openpyxl
        except ImportError:
            return
        wb = openpyxl.load_workbook(io.BytesIO(data), read_only=True)
        self.assertEqual(wb["Pages"]["A1"].value, "url")
        # formula injection is neutralised and numbers stay numbers
        tiny = openpyxl.load_workbook(io.BytesIO(xlsx.workbook([("T", [["a", "b"], ["=HYPERLINK(1)", 42]])])))
        self.assertEqual(tiny["T"]["A2"].value, "'=HYPERLINK(1)")
        self.assertEqual(tiny["T"]["B2"].value, 42)

    def test_extended_change_detection(self):
        d = self.svc.compare(self.c1, self.c2)
        for key in ("h1_changes", "canonical_changes", "indexability_changes", "word_count_changes", "content_changed",
                    "inlink_changes", "structured_data_changes", "custom_extraction_changes"):
            self.assertIn(key, d)
        self.assertTrue(d["title_changes"] or d["fixed_broken"] or d["content_changed"])

    def test_staging_vs_live_by_path(self):
        fixture_site.state["fixed"] = False
        srv2, base2 = fixture_site.start()  # same site on another port = "staging"
        self.addCleanup(srv2.shutdown)
        p2 = self.svc.create_project({"url": base2, "name": "staging", "crawl_config": {"timeout": 4, "retries": 0}})
        c3 = self.svc.start_crawl(p2["id"]); wait(self.svc, c3)
        by_url = self.svc.compare(c3, self.c1)
        by_path = self.svc.compare(c3, self.c1, "path")
        self.assertGreater(len(by_url["removed_urls"]), 10)    # different host: everything looks removed
        self.assertLessEqual(len(by_path["removed_urls"]), 2)  # matched by path: same site
        self.assertEqual(by_path["map_mode"], "path")

    def test_redirect_suggestions(self):
        new = [{"url": "https://n.com/blog/growing-tomatoes", "title": "How to grow tomatoes on a balcony", "data": {"headings": []},
                "text": "Tomatoes need six hours of sun, deep pots and regular watering on a balcony."},
               {"url": "https://n.com/cakes/eggless-truffle", "title": "Eggless truffle cake", "data": {"headings": []}, "text": "Chocolate truffle cake without eggs."},
               {"url": "https://n.com/contact", "title": "Contact us", "data": {"headings": []}, "text": "Phone and address."}]
        old = [{"url": "https://o.com/contact", "title": "Contact", "data": {}, "text": ""},
               {"url": "https://o.com/old/eggless-truffle", "title": "x", "data": {}, "text": ""},
               {"url": "https://o.com/p?id=7", "title": "Growing tomatoes in balcony pots", "data": {"headings": []}, "text": "Sun, deep pots, watering tomatoes."},
               {"url": "https://o.com/zzz", "title": "Quantum widgets", "data": {}, "text": "Unrelated entirely."}]
        r = {x["old_url"]: x for x in redirects.suggest(old, new)}
        self.assertEqual((r["https://o.com/contact"]["method"], r["https://o.com/contact"]["suggested_url"]), ("same path", "https://n.com/contact"))
        self.assertEqual(r["https://o.com/old/eggless-truffle"]["method"], "same slug")
        self.assertEqual(r["https://o.com/p?id=7"]["suggested_url"], "https://n.com/blog/growing-tomatoes")
        self.assertIsNone(r["https://o.com/zzz"]["suggested_url"])
        res = self.svc.redirect_suggestions(self.c1, self.c2)
        self.assertIn("suggestions", res)


if __name__ == "__main__":
    unittest.main()
