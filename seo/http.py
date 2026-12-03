"""Network layer: safe fetching with SSRF protection, redirect chains, retries and backoff."""
import ipaddress
import re
import socket
import ssl
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
import zlib
from urllib.parse import urljoin, urlparse

MAX_BODY_BYTES = 5 * 1024 * 1024
REDIRECT_CODES = (301, 302, 303, 307, 308)
RETRY_CODES = (429, 502, 503, 504)

USER_AGENTS = {
    "default": "SiteCrawler/2.0 (+self-hosted SEO audit)",
    "chrome_desktop": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) "
                      "Chrome/124.0 Safari/537.36 SiteCrawler/2.0",
    "chrome_mobile": "Mozilla/5.0 (Linux; Android 14; Pixel 8) AppleWebKit/537.36 (KHTML, like Gecko) "
                     "Chrome/124.0 Mobile Safari/537.36 SiteCrawler/2.0",
}

_dns_cache = {}
_dns_lock = threading.Lock()


def host_is_public(host):
    """(ok, reason). Blocks loopback, private, link-local, reserved and multicast addresses."""
    host = (host or "").strip("[]").lower()
    with _dns_lock:
        if host in _dns_cache:
            return _dns_cache[host]
    if host in ("localhost",) or host.endswith(".localhost") or host.endswith(".local") or host.endswith(".internal"):
        result = (False, f"{host} is a local hostname")
    else:
        try:
            addrs = {info[4][0] for info in socket.getaddrinfo(host, None)}
            bad = [a for a in addrs if not ipaddress.ip_address(a.split("%")[0]).is_global]
            result = (False, f"{host} resolves to non-public address {bad[0]}") if bad else (True, "")
        except socket.gaierror:
            result = (True, "")  # let the request itself report the DNS failure
        except ValueError:
            result = (False, f"{host} is not a valid address")
    with _dns_lock:
        _dns_cache[host] = result
    return result


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None  # we follow redirects ourselves so every hop is checked and recorded


def decompress(data, encoding, limit=MAX_BODY_BYTES):
    """Decompress at most `limit` bytes of output, so a small 'gzip bomb' can't exhaust memory."""
    encoding = (encoding or "").lower()
    try:
        if "gzip" in encoding:
            return zlib.decompressobj(16 + zlib.MAX_WBITS).decompress(data, limit)
        if "deflate" in encoding:
            try:
                return zlib.decompressobj().decompress(data, limit)
            except zlib.error:
                return zlib.decompressobj(-zlib.MAX_WBITS).decompress(data, limit)
    except zlib.error:
        pass
    return data[:limit]


def decode_body(body, content_type):
    charset = None
    for part in (content_type or "").split(";"):
        part = part.strip()
        if part.lower().startswith("charset="):
            charset = part.split("=", 1)[1].strip("\"' ")
    if not charset:
        m = re.search(rb"<meta[^>]+charset=[\"']?([\w-]+)", body[:4096], re.I)
        if m:
            charset = m.group(1).decode("ascii", "ignore")
    try:
        return body.decode(charset or "utf-8", errors="replace")
    except LookupError:
        return body.decode("utf-8", errors="replace")


KEEP_HEADERS = ("content-type", "content-length", "content-encoding", "vary", "x-robots-tag", "location", "last-modified",
                "cache-control", "retry-after", "server", "link", "strict-transport-security", "etag",
                "content-security-policy", "x-content-type-options", "x-frame-options", "referrer-policy", "permissions-policy",
                "x-powered-by")


class Fetcher:
    def __init__(self, user_agent=USER_AGENTS["default"], timeout=15, retries=1, verify_ssl=True,
                 allow_private=False, max_redirects=10, headers=None, cookies="", basic_auth=None,
                 auth_scope=None, proxy="", body_limit=MAX_BODY_BYTES, accept_language="en;q=0.9,*;q=0.5"):
        """headers/cookies/basic_auth are sent only to hosts for which auth_scope(host) is True (the crawled site),
        so credentials never leak to external sites the crawl touches."""
        import http.cookiejar
        self.user_agent = user_agent
        self.timeout = float(timeout)
        self.retries = max(0, int(retries))
        self.allow_private = allow_private
        self.max_redirects = max(0, int(max_redirects))
        self.body_limit = max(64 * 1024, int(body_limit))
        self.extra_headers = {k: v for k, v in (headers or {}).items() if k and k.lower() not in ("host", "content-length")}
        self.cookie_header = (cookies or "").strip()
        self.basic_auth = basic_auth  # (user, password)
        self.auth_scope = auth_scope or (lambda host: False)
        self.accept_language = accept_language
        self.jar = http.cookiejar.CookieJar()
        ctx = ssl.create_default_context()
        if not verify_ssl:
            ctx.check_hostname = False
            ctx.verify_mode = ssl.CERT_NONE
        fetcher = self

        class _MergingCookies(urllib.request.HTTPCookieProcessor):
            """Session cookies from the jar plus the user's manual cookies, merged into one header (site only)."""
            def http_request(self, request):
                request = super().http_request(request)
                host = (urlparse(request.full_url).hostname or "").lower()
                if fetcher.cookie_header and fetcher.auth_scope(host):
                    have = request.get_header("Cookie") or request.unredirected_hdrs.get("Cookie")
                    merged = f"{have}; {fetcher.cookie_header}" if have else fetcher.cookie_header
                    request.add_unredirected_header("Cookie", merged)
                return request
            https_request = http_request

        handlers = [_NoRedirect, urllib.request.HTTPSHandler(context=ctx), _MergingCookies(self.jar)]
        if proxy:
            handlers.append(urllib.request.ProxyHandler({"http": proxy, "https": proxy}))
        else:
            handlers.append(urllib.request.ProxyHandler({}))  # ignore system proxy env unless configured
        self.opener = urllib.request.build_opener(*handlers)

    def _request_headers(self, url):
        h = {"User-Agent": self.user_agent, "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
             "Accept-Encoding": "gzip, deflate", "Accept-Language": self.accept_language}
        host = (urlparse(url).hostname or "").lower()
        if self.auth_scope(host):
            h.update(self.extra_headers)  # manual cookies are merged with session cookies by _MergingCookies
            if self.basic_auth and self.basic_auth[0]:
                import base64
                token = base64.b64encode(f"{self.basic_auth[0]}:{self.basic_auth[1]}".encode()).decode()
                h["Authorization"] = f"Basic {token}"
        return h

    def post_form(self, url, fields):
        """POST a form (used for crawl login). Cookies the server sets are kept in the jar for the crawl."""
        p = urlparse(url)
        if p.scheme not in ("http", "https"):
            raise ValueError("Login URL must be http(s)")
        if not self.allow_private and not host_is_public(p.hostname)[0]:
            raise ValueError("Blocked for safety: login URL is on a private network")
        data = urllib.parse.urlencode(fields).encode()
        h = self._request_headers(url)
        h["Content-Type"] = "application/x-www-form-urlencoded"
        req = urllib.request.Request(url, data=data, method="POST", headers=h)
        try:
            with self.opener.open(req, timeout=self.timeout) as r:
                return {"status": r.status, "location": r.headers.get("Location", ""), "final_url": r.geturl()}
        except urllib.error.HTTPError as e:
            return {"status": e.code, "location": e.headers.get("Location", "") if e.headers else "", "final_url": url}

    def fetch(self, url, method="GET", read="html", stop_event=None):
        """read: 'html' (body only for HTML), 'any', or None.

        Returns dict: status, final_url, redirect_chain[{url,status}], headers, content_type, body,
        size, error, elapsed_ms, blocked, redirect_loop.
        """
        t0 = time.time()
        chain, current = [], url
        res = None
        for _ in range(self.max_redirects + 1):
            res = self._fetch_with_retries(current, method, read, stop_event)
            if res["status"] in REDIRECT_CODES and res["headers"].get("location"):
                nxt = urljoin(current, res["headers"]["location"])
                chain.append({"url": current, "status": res["status"]})
                if nxt == current or nxt in (c["url"] for c in chain):
                    res.update(status=res["status"], error="Redirect loop", redirect_loop=True)
                    current = nxt
                    break
                if res["status"] == 303:
                    method = "GET"
                current = nxt
                continue
            break
        else:
            res = dict(res or {}, error=f"More than {self.max_redirects} redirects")
        res["redirect_chain"] = chain
        res["final_url"] = current
        res["elapsed_ms"] = int((time.time() - t0) * 1000)
        return res

    def _fetch_with_retries(self, url, method, read, stop_event):
        p = urlparse(url)
        if p.scheme not in ("http", "https"):
            return self._empty(error=f"Unsupported scheme {p.scheme}", blocked=True)
        if not self.allow_private:
            ok, why = host_is_public(p.hostname)
            if not ok:
                return self._empty(error=f"Blocked for safety: {why}", blocked=True)
        attempt = 0
        while True:
            r = self._attempt(url, method, read)
            retryable = (r["status"] is None) or (r["status"] in RETRY_CODES)
            if not retryable or attempt >= self.retries or (stop_event and stop_event.is_set()):
                r["attempts"] = attempt + 1
                return r
            wait = min(30.0, 1.5 * (2 ** attempt))
            ra = r["headers"].get("retry-after", "")
            if ra.strip().isdigit():
                wait = min(30.0, float(ra))
            time.sleep(wait)
            attempt += 1

    @staticmethod
    def _empty(**kw):
        out = {"status": None, "headers": {}, "content_type": "", "body": b"", "size": 0, "error": "",
               "blocked": False, "redirect_loop": False, "truncated": False}
        out.update(kw)
        return out

    def _attempt(self, url, method, read):
        req = urllib.request.Request(url, method=method, headers=self._request_headers(url))
        out = self._empty()
        try:
            with self.opener.open(req, timeout=self.timeout) as r:
                self._fill(out, r.status, r.headers)
                ctype = out["content_type"].lower()
                if read == "any" or (read == "html" and ("html" in ctype or not ctype)):
                    raw = r.read(self.body_limit + 1)
                    out["truncated"] = len(raw) > self.body_limit
                    raw = raw[:self.body_limit]
                    out["size"] = len(raw)
                    out["body"] = decompress(raw, out["headers"].get("content-encoding", ""), self.body_limit)
                    if len(out["body"]) >= self.body_limit:
                        out["truncated"] = True
        except urllib.error.HTTPError as e:
            self._fill(out, e.code, e.headers)
            if e.code >= 400:
                out["error"] = f"HTTP {e.code} {e.reason}"
            if read and e.code in (403, 429, 503) and "html" in (out["content_type"] or "").lower():
                try:  # small read so firewall/CDN challenge pages can be recognised
                    raw = e.read(65536)
                    out["body"] = decompress(raw, out["headers"].get("content-encoding", ""), 65536)
                except Exception:
                    pass
            try:
                e.close()
            except Exception:
                pass
        except urllib.error.URLError as e:
            out["error"] = f"Connection failed: {e.reason}"
        except (socket.timeout, TimeoutError):
            out["error"] = "Timed out"
        except Exception as e:
            out["error"] = f"{type(e).__name__}: {e}"
        return out

    @staticmethod
    def _fill(out, status, headers):
        out["status"] = status
        if headers:
            out["headers"] = {k: headers.get(k, "") for k in KEEP_HEADERS if headers.get(k)}
            try:
                cookies = headers.get_all("Set-Cookie") or []
            except AttributeError:
                cookies = []
            if cookies:  # keep only names and attributes, never cookie values
                out["headers"]["set-cookie"] = [";".join([c.split(";")[0].split("=")[0].strip()] + c.split(";")[1:])[:300] for c in cookies[:20]]
        out["content_type"] = out["headers"].get("content-type", "")
        if not out["size"] and out["headers"].get("content-length", "").isdigit():
            out["size"] = int(out["headers"]["content-length"])
