"""Batch 4: Google permissions, GA4 joined with the crawl, orphan pages from Google data, Google Sheets export
(RAW values), and SMTP email reports."""
import base64
import email
import hashlib
import json
import os
import socketserver
import sys
import tempfile
import threading
import time
import unittest
import urllib.parse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from seo import mailer
from seo.db import DB
from seo.gsc import FEATURE_SCOPES
from seo.service import Service
from tests import fixture_site

G = {"auth": None, "site": "", "sheets": [], "values": []}


class MockGoogle(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def _json(self, code, obj):
        d = json.dumps(obj).encode()
        self.send_response(code); self.send_header("Content-Type", "application/json"); self.send_header("Content-Length", str(len(d)))
        self.end_headers(); self.wfile.write(d)

    def do_GET(self):
        if self.headers.get("Authorization") != "Bearer AT":
            return self._json(401, {"error": {"message": "bad token"}})
        if self.path.startswith("/admin/accountSummaries"):
            return self._json(200, {"accountSummaries": [{"displayName": "Bakery", "propertySummaries": [{"property": "properties/111", "displayName": "SweetCrumb"}]}]})
        self._json(404, {})

    def do_POST(self):
        body = self.rfile.read(int(self.headers.get("Content-Length") or 0)).decode()
        if self.path == "/token":
            f = dict(urllib.parse.parse_qsl(body))
            if f.get("grant_type") == "authorization_code":
                ok = base64.urlsafe_b64encode(hashlib.sha256(f["code_verifier"].encode()).digest()).rstrip(b"=").decode() == G["auth"]["code_challenge"]
                if not ok:
                    return self._json(400, {"error": "invalid_grant"})
                return self._json(200, {"access_token": "AT", "expires_in": 3600, "refresh_token": "RT", "scope": G["auth"]["scope"]})
            return self._json(200, {"access_token": "AT", "expires_in": 3600})
        if self.headers.get("Authorization") != "Bearer AT":
            return self._json(401, {"error": {"message": "bad token"}})
        req = json.loads(body or "{}")
        if self.path.endswith(":runReport"):
            data = [("/", 900, 400), ("/missing-page", 50, 30), ("/noindexed", 20, 10), ("/not-linked-anywhere", 75, 60), ("/about", 300, 120)]
            return self._json(200, {"rowCount": len(data), "rows": [{"dimensionValues": [{"value": p}],
                                    "metricValues": [{"value": str(v)}, {"value": str(s)}, {"value": str(s)}, {"value": "0.61"}, {"value": "2"}]} for p, v, s in data]})
        if self.path.endswith("/searchAnalytics/query"):
            return self._json(200, {"rows": [{"keys": [G["site"] + "/old-landing-page"], "clicks": 4, "impressions": 250, "ctr": 0.016, "position": 9.1},
                                             {"keys": [G["site"] + "/about"], "clicks": 30, "impressions": 900, "ctr": 0.03, "position": 3.2},
                                             {"keys": ["https://other-site.example/x"], "clicks": 1, "impressions": 10, "ctr": 0.1, "position": 5}]})
        if self.path == "/sheets/spreadsheets":
            G["sheets"].append(req)
            return self._json(200, {"spreadsheetId": "SHEET1", "spreadsheetUrl": "https://docs.google.com/spreadsheets/d/SHEET1/edit"})
        if self.path.endswith("/values:batchUpdate"):
            G["values"].append(req)
            return self._json(200, {})
        self._json(404, {})


class SMTPCapture(socketserver.StreamRequestHandler):
    messages = []

    def handle(self):
        w = lambda s: self.wfile.write((s + "\r\n").encode())
        w("220 localhost test SMTP")
        rcpts, sender = [], None
        while True:
            line = self.rfile.readline().decode(errors="replace").strip()
            if not line:
                return
            cmd = line.upper()
            if cmd.startswith("EHLO"):
                w("250-localhost"); w("250 SIZE 10000000")
            elif cmd.startswith("HELO"):
                w("250 localhost")
            elif cmd.startswith("MAIL FROM"):
                sender = line; w("250 OK")
            elif cmd.startswith("RCPT TO"):
                rcpts.append(line); w("250 OK")
            elif cmd == "DATA":
                w("354 End data with <CR><LF>.<CR><LF>")
                buf = []
                while True:
                    l = self.rfile.readline()
                    if l in (b".\r\n", b".\n"):
                        break
                    buf.append(l)
                SMTPCapture.messages.append({"from": sender, "rcpts": rcpts, "data": b"".join(buf)})
                w("250 OK queued")
            elif cmd == "QUIT":
                w("221 bye"); return
            else:
                w("250 OK")


def wait(svc, cid):
    while cid in svc.running:
        time.sleep(0.1)


class TestBatch4(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        fixture_site.state["fixed"] = False
        cls.srv, cls.base = fixture_site.start()
        G["site"] = cls.base
        cls.g = ThreadingHTTPServer(("127.0.0.1", 0), MockGoogle)
        threading.Thread(target=cls.g.serve_forever, daemon=True).start()
        cls.smtp = socketserver.ThreadingTCPServer(("127.0.0.1", 0), SMTPCapture)
        threading.Thread(target=cls.smtp.serve_forever, daemon=True).start()
        gb = f"http://127.0.0.1:{cls.g.server_address[1]}"
        cls.svc = Service(DB(os.path.join(tempfile.mkdtemp(), "b4.db")))
        cls.svc.db.set_setting("allow_private_networks", True)
        cls.svc.db.set_setting("gsc_endpoints", {"auth_url": gb + "/auth", "token_url": gb + "/token", "revoke_url": gb + "/revoke",
                                                 "api_base": gb + "/wm", "inspect_url": gb + "/inspect", "ga_admin": gb + "/admin",
                                                 "ga_data": gb + "/data", "sheets_api": gb + "/sheets"})
        cls.svc.gsc.save_client(json.dumps({"installed": {"client_id": "1-a.apps.googleusercontent.com", "client_secret": "s"}}))
        url = cls.svc.gsc.auth_start("http://127.0.0.1:8765/api/gsc/callback", ["search_console", "analytics", "sheets"])["auth_url"]
        G["auth"] = dict(urllib.parse.parse_qsl(urllib.parse.urlparse(url).query))
        cls.svc.gsc.auth_callback("CODE", G["auth"]["state"])
        cls.p = cls.svc.create_project({"url": cls.base, "crawl_config": {"timeout": 4, "retries": 0}})
        cls.svc.db.set_setting(f"gsc_property_{cls.p['id']}", "sc-domain:example.test")
        cls.svc.db.set_setting(f"ga4_property_{cls.p['id']}", "properties/111")
        cls.svc.save_email_settings({"host": "127.0.0.1", "port": cls.smtp.server_address[1], "security": "none",
                                     "from_addr": "audits@sweetcrumb.in", "default_to": "owner@sweetcrumb.in"})
        cls.svc.update_project(cls.p["id"], {"alert_config": {"email_mode": "all", "email_to": "seo@sweetcrumb.in, dev@sweetcrumb.in"}})
        SMTPCapture.messages.clear()
        cls.cid = cls.svc.start_crawl(cls.p["id"]); wait(cls.svc, cls.cid)

    @classmethod
    def tearDownClass(cls):
        cls.srv.shutdown(); cls.g.shutdown(); cls.smtp.shutdown()

    def test_permissions(self):
        st = self.svc.gsc.status()
        self.assertEqual(st["features"], {"search_console": True, "analytics": True, "sheets": True})
        self.assertIn(FEATURE_SCOPES["analytics"], G["auth"]["scope"])
        old = self.svc.db.get_setting("gsc_token")
        self.svc.db.set_setting("gsc_token", {k: v for k, v in old.items() if k != "scopes"})  # a connection from before permissions existed
        try:
            self.assertEqual(self.svc.gsc.status()["features"]["analytics"], False)
            with self.assertRaises(ValueError):
                self.svc.gsc.ga_properties()
        finally:
            self.svc.db.set_setting("gsc_token", old)

    def test_analytics_joined_with_crawl(self):
        self.assertEqual(self.svc.gsc.ga_properties()[0]["property"], "properties/111")
        d = self.svc.analytics_report(self.p["id"])
        problems = {r["path"]: r["problem"] for r in d["traffic_on_problem_pages"]}
        self.assertEqual(problems.get("/missing-page"), "broken")
        self.assertEqual(problems.get("/noindexed"), "noindex")
        self.assertIn("/not-linked-anywhere", [r["path"] for r in d["not_in_crawl"]])
        self.assertTrue(any(u.endswith("/contact") for u in d["healthy_no_traffic"]))
        about = next(r for r in d["rows"] if r["path"] == "/about")
        self.assertEqual((about["views"], about["engagement_rate"]), (300, 61.0))

    def test_orphans_from_google_become_issues(self):
        rep = self.svc.orphan_report(self.p["id"])
        urls = {o["url"].replace(self.base, ""): o for o in rep["orphans"]}
        self.assertIn("/old-landing-page", urls)                 # Search Console only
        self.assertIn("/not-linked-anywhere", urls)              # Analytics only
        self.assertNotIn("/about", urls)                         # crawled, so not an orphan
        self.assertFalse(any("other-site" in u for u in urls))   # other hosts ignored
        found = {i["url"].replace(self.base, "") for i in self.svc.list_issues(self.p["id"], {"code": "orphan_known_to_google", "status": "all"})["issues"]}
        self.assertTrue({"/old-landing-page", "/not-linked-anywhere"} <= found)  # created automatically after the crawl

    def test_google_sheets_export_uses_raw_values(self):
        G["sheets"].clear(); G["values"].clear()
        res = self.svc.export_google_sheets(self.cid)
        self.assertEqual(res["url"], "https://docs.google.com/spreadsheets/d/SHEET1/edit")
        self.assertIn("Pages", [s["properties"]["title"] for s in G["sheets"][0]["sheets"]])
        self.assertTrue(G["values"] and all(v["valueInputOption"] == "RAW" for v in G["values"]))

    def test_email_report_sent_after_crawl(self):
        self.assertTrue(SMTPCapture.messages, "the crawl should have emailed a report")
        m = SMTPCapture.messages[-1]
        msg = email.message_from_bytes(m["data"])
        self.assertIn("SiteCrawler:", msg["Subject"])
        self.assertEqual(len(m["rcpts"]), 2)
        names = [part.get_filename() for part in msg.walk() if part.get_filename()]
        self.assertTrue(any(n.startswith("issues-crawl-") and n.endswith(".csv") for n in names))
        self.assertTrue(any(part.get_content_type() == "text/html" for part in msg.walk()))

    def test_email_safety(self):
        with self.assertRaises(ValueError):
            mailer.validate_settings({"host": "smtp.gmail.com", "security": "none", "from_addr": "a@b.com"})  # no plain SMTP to remote hosts
        with self.assertRaises(ValueError):
            mailer.parse_addresses("a@b.com\nBcc: victim@x.com")
        with self.assertRaises(ValueError):
            self.svc.update_project(self.p["id"], {"alert_config": {"email_mode": "all", "email_to": "not-an-email"}})
        self.assertNotIn("password", self.svc.email_settings())
        r = self.svc.send_test_email("check@sweetcrumb.in")
        self.assertEqual(r["to"], ["check@sweetcrumb.in"])


if __name__ == "__main__":
    unittest.main()
