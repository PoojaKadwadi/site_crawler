"""Batch 1: login crawling, auth headers/cookies scoped to the site, limits, meta refresh & JS redirects,
pixel widths, link positions, stored source, anchor report, retention and CI exit codes."""
import base64
import os
import subprocess
import sys
import tempfile
import threading
import time
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from seo.db import DB
from seo.service import Service

LEAKED = []  # headers seen by the "external" site
EXT = {}


class External(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def do_GET(self):
        LEAKED.append({k.lower(): v for k, v in self.headers.items()})
        d = b"<html><title>External</title></html>"
        self.send_response(200); self.send_header("Content-Type", "text/html"); self.send_header("Content-Length", str(len(d)))
        self.end_headers(); self.wfile.write(d)
    do_HEAD = do_GET


def page(title, body, head=""):
    return (f'<!doctype html><html lang="en"><head><meta charset="utf-8"><title>{title}</title>{head}</head><body>'
            f'<nav><a href="/">Home</a> <a href="/nav-only">Nav only</a></nav><main>{body}</main>'
            f'<footer><a href="/about">About</a></footer></body></html>')


class Site(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def _send(self, code, body="", ctype="text/html", headers=()):
        d = body.encode()
        self.send_response(code)
        self.send_header("Content-Type", ctype + "; charset=utf-8")
        for k, v in headers:
            self.send_header(k, v)
        self.send_header("Content-Length", str(len(d)))
        self.end_headers()
        self.wfile.write(d)

    def do_GET(self):
        p = self.path
        cookie = self.headers.get("Cookie", "")
        if p == "/robots.txt":
            return self._send(200, "User-agent: *\nDisallow:\n", "text/plain")
        if p == "/":
            ext = f"http://localhost:{EXT['port']}/leak-check"
            return self._send(200, page("Home page of the batch one test site", "<p>Welcome to the test site with plenty of words here.</p>"
                              f'<a href="/members/">Members</a> <a href="/basic/secret">Basic</a> <a href="/needs-header">Header</a>'
                              f'<a href="/meta">Meta</a> <a href="/jsr">JS</a> <a href="/long-title">Long</a> <a href="{ext}">Partner</a>'
                              f'<a href="/{"x" * 300}">Too long URL</a> <a href="/a/b/c/d/e/deep">Deep folder</a>'))
        if p == "/login":
            return self._send(200, page("Login page for members", '<form action="/do-login" method="post"><input type="hidden" name="csrf" value="tok123">'
                              '<input type="text" name="email"><input type="password" name="pw"><button>Log in</button></form>'),
                              headers=[("Set-Cookie", "pre=1; Path=/")])
        if p.startswith("/members"):
            if "session=abc" not in cookie:
                return self._send(302, "", headers=[("Location", "/login")])
            return self._send(200, page("Members area home page title", '<p>Secret member content for logged in users.</p><a href="/members/page2">Next</a>'))
        if p == "/basic/secret":
            if self.headers.get("Authorization") != "Basic " + base64.b64encode(b"staff:pw").decode():
                return self._send(401, "auth required", headers=[("WWW-Authenticate", 'Basic realm="x"')])
            return self._send(200, page("Basic auth protected staging page", "<p>Staging content.</p>"))
        if p == "/needs-header":
            if self.headers.get("X-Token") != "t1":
                return self._send(403, "forbidden")
            return self._send(200, page("Header protected page for testing", "<p>Header content.</p>"))
        if p == "/meta":
            return self._send(200, page("Meta refresh page", "<p>Moving.</p>", '<meta http-equiv="refresh" content="0; url=/about">'))
        if p == "/jsr":
            return self._send(200, page("JavaScript redirect page", '<p>Moving.</p><script>window.location.href = "/about";</script>'))
        if p == "/long-title":
            return self._send(200, page("This Is An Extremely Long Page Title With Many Wide Capital Words That Will Be Truncated", "<p>Text.</p>"))
        if p in ("/about", "/nav-only", "/a/b/c/d/e/deep"):
            return self._send(200, page(f"Page {p} on the test site", "<p>Content for this page.</p>"))
        return self._send(404, "nope")

    def do_POST(self):
        n = int(self.headers.get("Content-Length") or 0)
        f = {k: v[0] for k, v in parse_qs(self.rfile.read(n).decode()).items()}
        if self.path == "/do-login" and f.get("csrf") == "tok123" and f.get("email") == "me@x.com" and f.get("pw") == "secret" \
                and "pre=1" in self.headers.get("Cookie", ""):
            return self._send(302, "", headers=[("Set-Cookie", "session=abc; Path=/; HttpOnly"), ("Location", "/members/")])
        return self._send(200, page("Login page for members", '<p>Wrong password</p><input type="password" name="pw">'))


def serve(handler, host="127.0.0.1"):
    s = ThreadingHTTPServer((host, 0), handler)
    threading.Thread(target=s.serve_forever, daemon=True).start()
    return s


class TestBatch1(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.ext = serve(External)
        EXT["port"] = cls.ext.server_address[1]
        cls.site = serve(Site)
        cls.base = f"http://127.0.0.1:{cls.site.server_address[1]}"
        cls.svc = Service(DB(os.path.join(tempfile.mkdtemp(), "b1.db")))
        cls.svc.db.set_setting("allow_private_networks", True)
        cls.p = cls.svc.create_project({"url": cls.base, "crawl_config": {
            "login": {"url": "/login", "username": "me@x.com", "password": "secret"},
            "basic_auth_user": "staff", "basic_auth_password": "pw", "custom_headers": "X-Token: t1", "cookies": "pref=lang-en",
            "check_external": True, "max_url_length": 200, "max_folder_depth": 4, "timeout": 5, "retries": 0}})
        cls.cid = cls.svc.start_crawl(cls.p["id"])
        while cls.cid in cls.svc.running:
            time.sleep(0.1)
        cls.pages = {r["url"].replace(cls.base, ""): r for r in cls.svc.db.query(
            "SELECT url, status, kind FROM pages WHERE crawl_id=?", (cls.cid,))}
        cls.found = {(i["code"], i["url"].replace(cls.base, "")) for i in cls.svc.list_issues(cls.p["id"], {"status": "all", "limit": 1000})["issues"]}

    @classmethod
    def tearDownClass(cls):
        cls.site.shutdown(); cls.ext.shutdown()

    def test_form_login_with_csrf_and_session(self):
        self.assertEqual(self.pages["/members/"]["status"], 200)       # reached only with the session cookie
        self.assertEqual(self.pages["/members/page2"]["status"], 200)
        self.assertTrue(self.svc.crawl(self.cid)["meta"]["site_checks"]["login"]["ok"])

    def test_basic_auth_headers_and_cookies(self):
        self.assertEqual(self.pages["/basic/secret"]["status"], 200)
        self.assertEqual(self.pages["/needs-header"]["status"], 200)

    def test_credentials_never_sent_to_other_sites(self):
        self.assertTrue(LEAKED, "external link should have been checked")
        for h in LEAKED:
            self.assertNotIn("authorization", h)
            self.assertNotIn("x-token", h)
            self.assertNotIn("session=abc", h.get("cookie", ""))
            self.assertNotIn("pref=lang-en", h.get("cookie", ""))

    def test_limits(self):
        self.assertFalse(any(u.startswith("/xxxx") for u in self.pages))  # URL over 200 characters skipped
        self.assertNotIn("/a/b/c/d/e/deep", self.pages)                   # deeper than 4 folders skipped

    def test_redirect_detection_and_pixel_width(self):
        self.assertIn(("meta_refresh_redirect", "/meta"), self.found)
        self.assertIn(("js_redirect", "/jsr"), self.found)
        self.assertIn(("title_too_long", "/long-title"), self.found)
        ev = [i for i in self.svc.list_issues(self.p["id"], {"code": "title_too_long", "status": "all"})["issues"]][0]["evidence"]
        self.assertGreater(ev["pixel_width"], 580)

    def test_link_positions_and_anchor_report(self):
        self.assertIn(("no_contextual_inlinks", "/nav-only"), self.found)
        self.assertNotIn(("no_contextual_inlinks", "/meta"), self.found)  # linked from content
        rep = self.svc.anchor_report(self.cid)
        self.assertTrue({"navigation", "content", "footer"} <= set(rep["by_position"]))
        self.assertTrue(any(a["anchor"] == "Nav only" and "navigation" in a["positions"] for a in rep["anchors"]))

    def test_anchor_links_detail(self):
        d = self.svc.anchor_links(self.cid, "nav ONLY")  # case-insensitive, like the aggregated report
        self.assertTrue(d["links"] and all(l["target"].endswith("/nav-only") for l in d["links"]))
        self.assertTrue(d["positions_recorded"])
        self.assertEqual(d["links"][0]["status"], 200)

    def test_stored_source(self):
        src = self.svc.page_source(self.cid, self.base + "/meta")
        self.assertIn('http-equiv="refresh"', src)
        with self.assertRaises(KeyError):
            self.svc.page_source(self.cid, self.base + "/not-crawled")

    def test_retention_keeps_latest(self):
        svc = Service(DB(os.path.join(tempfile.mkdtemp(), "r.db")))
        pid = svc.create_project({"url": "https://example.com"})["id"]
        old = time.time() - 40 * 86400
        ids = [svc.db.execute("INSERT INTO crawls(project_id, kind, state, started_at, finished_at, config, stats, meta, scores) "
                              "VALUES(?, 'site', 'done', ?, ?, '{}', '{}', '{}', '{}')", (pid, old + i, old + i)) for i in range(3)]
        svc.db.set_setting("crawl_retention_days", 30)
        self.assertEqual(svc.apply_retention(), 2)
        self.assertEqual([r["id"] for r in svc.db.query("SELECT id FROM crawls")], [ids[-1]])


class TestCliExitCodes(unittest.TestCase):
    def test_fail_on_critical(self):
        from tests import fixture_site
        srv, base = fixture_site.start()
        self.addCleanup(srv.shutdown)
        root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        out = tempfile.mkdtemp()
        r = subprocess.run([sys.executable, os.path.join(root, "sitecrawler.py"), base, "--allow-private", "--max-pages", "30",
                            "--db", os.path.join(out, "c.db"), "-o", os.path.join(out, "rep"), "--fail-on-critical", "0"],
                           capture_output=True, text=True, timeout=240, env=dict(os.environ, SITECRAWLER_TESTING="1"))
        self.assertEqual(r.returncode, 2, r.stdout[-500:] + r.stderr[-500:])
        self.assertIn("CI CHECK FAILED", r.stdout)


if __name__ == "__main__":
    unittest.main()
