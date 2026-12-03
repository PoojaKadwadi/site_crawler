"""Server mode: login required on every API route, rate-limited logins, cookie flags, host check,
private-network lock, Google web-client redirect, and the refusal to start without a password."""
import json
import os
import re
import subprocess
import sys
import tempfile
import threading
import unittest
import urllib.error
import urllib.request
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from seo import auth, server
from seo.db import DB
from seo.service import Service

ENV = {"SITECRAWLER_PUBLIC_URL": "https://seo.example.com", "SITECRAWLER_PASSWORD": "a-very-long-password", "SITECRAWLER_TRUST_PROXY": "1"}
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def req(base, method, path, body=None, cookie=None, host="seo.example.com", ip="203.0.113.7", xrw=True):
    h = {"Host": host, "X-Real-IP": ip, "Content-Type": "application/json"}
    if xrw:
        h["X-Requested-With"] = "SiteCrawler"
    if cookie:
        h["Cookie"] = cookie
    r = urllib.request.Request(base + path, method=method, headers=h, data=None if body is None else json.dumps(body).encode())
    try:
        with urllib.request.urlopen(r, timeout=10) as resp:
            return resp.status, dict(resp.headers), resp.read()
    except urllib.error.HTTPError as e:
        return e.code, dict(e.headers), e.read()


class TestServerMode(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with mock.patch.dict(os.environ, ENV):
            cls.svc = Service(DB(os.path.join(tempfile.mkdtemp(), "srv.db")))
        cls.svc.db.set_setting("allow_private_networks", True)  # a leftover local setting must not apply on a server
        cls.httpd = server.serve(cls.svc, 0, "127.0.0.1")
        threading.Thread(target=cls.httpd.serve_forever, daemon=True).start()
        cls.base = f"http://127.0.0.1:{cls.httpd.server_address[1]}"

    @classmethod
    def tearDownClass(cls):
        cls.httpd.shutdown()

    def login(self, ip="198.51.100.1"):
        code, headers, _ = req(self.base, "POST", "/api/login", {"password": ENV["SITECRAWLER_PASSWORD"]}, ip=ip)
        self.assertEqual(code, 200)
        return headers["Set-Cookie"].split(";")[0]

    def test_every_api_route_needs_login(self):
        open_routes = []
        for method, rx, _ in server.ROUTES:
            path = re.sub(r"\(\\d\+\)", "1", rx.pattern).replace("\\", "").lstrip("^").rstrip("$")
            path = re.sub(r"\([^)]*\)", "x", path)
            code, _, body = req(self.base, method, path, {} if method != "GET" else None)
            if code != 401:
                open_routes.append((method, path, code))
        self.assertEqual(open_routes, [], "routes reachable without login")
        self.assertGreater(len(server.ROUTES), 100)

    def test_login_cookie_and_access(self):
        code, headers, _ = req(self.base, "POST", "/api/login", {"password": ENV["SITECRAWLER_PASSWORD"]}, ip="198.51.100.2")
        self.assertEqual(code, 200)
        c = headers["Set-Cookie"]
        for flag in ("HttpOnly", "SameSite=Lax", "Secure", "Max-Age=604800"):
            self.assertIn(flag, c)
        self.assertIn("Strict-Transport-Security", headers)
        cookie = c.split(";")[0]
        self.assertEqual(req(self.base, "GET", "/api/projects", cookie=cookie)[0], 200)
        self.assertEqual(json.loads(req(self.base, "GET", "/api/session", cookie=cookie)[2]), {"server_mode": True, "logged_in": True})
        req(self.base, "POST", "/api/logout", {}, cookie=cookie)
        self.assertEqual(req(self.base, "GET", "/api/projects", cookie=cookie)[0], 401)       # session gone after logout
        self.assertEqual(req(self.base, "GET", "/api/projects", cookie="sc_session=forged")[0], 401)

    def test_bruteforce_lockout(self):
        ip = "192.0.2.99"
        for _ in range(5):
            self.assertEqual(req(self.base, "POST", "/api/login", {"password": "guess-guess-guess"}, ip=ip)[0], 401)
        code, _, body = req(self.base, "POST", "/api/login", {"password": ENV["SITECRAWLER_PASSWORD"]}, ip=ip)
        self.assertEqual(code, 429)                                                        # locked even with the right password
        self.assertIn(b"Too many", body)
        self.assertEqual(req(self.base, "POST", "/api/login", {"password": ENV["SITECRAWLER_PASSWORD"]}, ip="192.0.2.100")[0], 200)

    def test_host_header_and_csrf(self):
        cookie = self.login(ip="198.51.100.3")
        self.assertEqual(req(self.base, "GET", "/api/projects", cookie=cookie, host="evil.example.net")[0], 403)   # DNS rebinding
        self.assertEqual(req(self.base, "POST", "/api/projects", {"url": "https://x.com"}, cookie=cookie, xrw=False)[0], 403)
        self.assertEqual(req(self.base, "GET", "/", host="seo.example.com")[0], 200)       # the app page itself loads (shows the login)

    def test_private_networks_locked_and_google_redirect(self):
        self.assertFalse(self.svc.private_allowed())
        self.assertEqual(self.svc.gsc_redirect_uri(), "https://seo.example.com/api/gsc/callback")
        with self.assertRaises(ValueError):
            self.svc.gsc.save_client(json.dumps({"installed": {"client_id": "1-a.apps.googleusercontent.com", "client_secret": "s"}}))
        with self.assertRaises(ValueError):  # web client missing this exact redirect URI
            self.svc.gsc.save_client(json.dumps({"web": {"client_id": "1-a.apps.googleusercontent.com", "client_secret": "s", "redirect_uris": ["https://other/cb"]}}))
        st = self.svc.gsc.save_client(json.dumps({"web": {"client_id": "1-a.apps.googleusercontent.com", "client_secret": "s",
                                                          "redirect_uris": ["https://seo.example.com/api/gsc/callback"]}}))
        self.assertTrue(st["client_configured"])
        url = self.svc.gsc.auth_start(self.svc.gsc_redirect_uri())["auth_url"]
        self.assertIn("redirect_uri=https%3A%2F%2Fseo.example.com%2Fapi%2Fgsc%2Fcallback", url)

    def test_startup_refusals(self):
        with self.assertRaises(SystemExit):
            auth.ServerMode({"SITECRAWLER_PUBLIC_URL": "https://seo.example.com"})            # no password
        with self.assertRaises(SystemExit):
            auth.ServerMode({"SITECRAWLER_PUBLIC_URL": "https://seo.example.com", "SITECRAWLER_PASSWORD": "short"})
        self.assertFalse(auth.ServerMode({}).enabled)                                        # local mode unchanged
        env = {k: v for k, v in os.environ.items() if not k.startswith("SITECRAWLER_PUBLIC")}
        r = subprocess.run([sys.executable, os.path.join(ROOT, "sitecrawler.py"), "--host", "0.0.0.0", "--no-browser"], capture_output=True, text=True, timeout=30, env=env)
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("Refusing to listen on a public address", r.stderr)

    def test_restart_marks_unfinished_crawls_interrupted(self):
        path = os.path.join(tempfile.mkdtemp(), "r.db")
        s1 = Service(DB(path))
        pid = s1.create_project({"url": "https://example.com"})["id"]
        s1.db.execute("INSERT INTO crawls(project_id, kind, target_url, started_at, state, config, trigger, log) VALUES(?,?,?,?,?,?,?,?)",
                      (pid, "site", "https://example.com", 1, "running", "{}", "manual", ""))
        s2 = Service(DB(path))   # simulated restart
        self.assertEqual(s2.db.scalar("SELECT state FROM crawls"), "interrupted")
        self.assertEqual(s2.port, 8765)

    def test_password_hash_env(self):
        h = auth.hash_password("another-long-password")
        m = auth.ServerMode({"SITECRAWLER_PUBLIC_URL": "https://seo.example.com", "SITECRAWLER_PASSWORD_HASH": h})
        self.assertTrue(auth.check_password("another-long-password", m.pw_hash))


if __name__ == "__main__":
    unittest.main()
