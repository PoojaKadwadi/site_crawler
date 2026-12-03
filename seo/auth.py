"""Server mode: what SiteCrawler needs when it runs on a server instead of your own computer.

Turned on by setting SITECRAWLER_PUBLIC_URL (for example https://seo.example.com). Then:
- a password is required (SITECRAWLER_PASSWORD, at least 12 characters, or SITECRAWLER_PASSWORD_HASH from --hash-password);
  SiteCrawler refuses to start without one;
- every API call needs a login session (HttpOnly, SameSite=Lax cookie; Secure over https); sessions last 7 days;
- failed logins are rate-limited per client address (5 tries per 15 minutes) and slowed down;
- only the public hostname (plus localhost for health checks) is accepted in the Host header;
- crawling private/internal network addresses stays blocked unless SITECRAWLER_ALLOW_PRIVATE=1;
- Google sign-in uses a "Web application" OAuth client with redirect <public url>/api/gsc/callback.
Without SITECRAWLER_PUBLIC_URL nothing changes: local mode, no login, 127.0.0.1 only."""
import base64
import hashlib
import hmac
import os
import secrets
import threading
import time
from urllib.parse import urlparse

SESSION_DAYS = 7
MAX_FAILS, FAIL_WINDOW = 5, 15 * 60
COOKIE = "sc_session"


def hash_password(pw, salt=None, n=2 ** 14):
    salt = salt or secrets.token_bytes(16)
    dk = hashlib.scrypt(pw.encode("utf-8"), salt=salt, n=n, r=8, p=1, dklen=32)
    # ":" separators (not "$"), so the hash survives Docker Compose .env files, which treat $ as a variable
    return "scrypt:%d:%s:%s" % (n, base64.b64encode(salt).decode(), base64.b64encode(dk).decode())


def check_password(pw, stored):
    try:
        _, n, salt, dk = stored.replace("$", ":").split(":")
        got = hashlib.scrypt(pw.encode("utf-8"), salt=base64.b64decode(salt), n=int(n), r=8, p=1, dklen=32)
        return hmac.compare_digest(got, base64.b64decode(dk))
    except (ValueError, TypeError):
        return False


class ServerMode:
    def __init__(self, env=None):
        env = os.environ if env is None else env
        self.public_url = (env.get("SITECRAWLER_PUBLIC_URL") or "").strip().rstrip("/")
        self.enabled = bool(self.public_url)
        self.trust_proxy = env.get("SITECRAWLER_TRUST_PROXY", "1" if self.enabled else "0") == "1"
        self.allow_private = env.get("SITECRAWLER_ALLOW_PRIVATE") == "1"
        self._sessions = {}   # sha256(token) -> expiry
        self._fails = {}      # client -> [timestamps]
        self._lock = threading.Lock()
        self.host = None
        self.secure = False
        self.pw_hash = None
        if not self.enabled:
            return
        u = urlparse(self.public_url)
        if u.scheme not in ("http", "https") or not u.hostname:
            raise SystemExit("SITECRAWLER_PUBLIC_URL must look like https://seo.example.com")
        self.host = u.hostname.lower()
        self.secure = u.scheme == "https"
        if env.get("SITECRAWLER_PASSWORD_HASH"):
            self.pw_hash = env["SITECRAWLER_PASSWORD_HASH"].strip()
        elif env.get("SITECRAWLER_PASSWORD"):
            pw = env["SITECRAWLER_PASSWORD"]
            if len(pw) < 12:
                raise SystemExit("SITECRAWLER_PASSWORD must be at least 12 characters.")
            self.pw_hash = hash_password(pw)
        else:
            raise SystemExit("Server mode needs a password: set SITECRAWLER_PASSWORD (12+ characters) or SITECRAWLER_PASSWORD_HASH.")

    # ---- request checks
    def host_ok(self, host):
        h = (host or "").split(":")[0].strip("[]").lower()
        if h in ("127.0.0.1", "localhost", "::1"):
            return True
        return self.enabled and h == self.host

    def client_id(self, handler):
        if self.trust_proxy:
            ip = handler.headers.get("X-Real-IP") or (handler.headers.get("X-Forwarded-For") or "").split(",")[-1].strip()
            if ip:
                return ip
        return handler.client_address[0]

    def _token(self, handler):
        for part in (handler.headers.get("Cookie") or "").split(";"):
            k, _, v = part.strip().partition("=")
            if k == COOKIE and v:
                return v
        return None

    def logged_in(self, handler):
        if not self.enabled:
            return True
        t = self._token(handler)
        if not t:
            return False
        key = hashlib.sha256(t.encode()).hexdigest()
        with self._lock:
            exp = self._sessions.get(key)
            if exp and exp > time.time():
                return True
            self._sessions.pop(key, None)
        return False

    # ---- login / logout
    def login(self, handler, password):
        cid = self.client_id(handler)
        now = time.time()
        with self._lock:
            fails = [t for t in self._fails.get(cid, []) if now - t < FAIL_WINDOW]
            self._fails[cid] = fails
            if len(fails) >= MAX_FAILS:
                wait = int(FAIL_WINDOW - (now - fails[0])) + 1
                return None, f"Too many failed attempts. Try again in {max(1, wait // 60)} minute(s)."
        if not check_password(password or "", self.pw_hash):
            with self._lock:
                self._fails.setdefault(cid, []).append(now)
            time.sleep(0.8)  # slow down guessing
            return None, "Wrong password."
        token = secrets.token_urlsafe(32)
        with self._lock:
            self._fails.pop(cid, None)
            self._sessions = {k: v for k, v in self._sessions.items() if v > now}
            self._sessions[hashlib.sha256(token.encode()).hexdigest()] = now + SESSION_DAYS * 86400
        return self.cookie(token, SESSION_DAYS * 86400), None

    def logout(self, handler):
        t = self._token(handler)
        if t:
            with self._lock:
                self._sessions.pop(hashlib.sha256(t.encode()).hexdigest(), None)
        return self.cookie("", 0)

    def cookie(self, value, max_age):
        return (f"{COOKIE}={value}; Path=/; HttpOnly; SameSite=Lax; Max-Age={max_age}" + ("; Secure" if self.secure else ""))
