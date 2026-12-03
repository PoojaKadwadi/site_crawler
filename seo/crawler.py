"""Crawl engine: discovers URLs from links, sitemaps and manual lists; produces page records."""
import gzip
import re
import secrets
import zlib
import threading
import time
import urllib.robotparser
import xml.etree.ElementTree as ET
from collections import deque
from concurrent.futures import FIRST_COMPLETED, ThreadPoolExecutor, as_completed, wait
from urllib.parse import urljoin, urlparse

from .extract import extract
from .http import USER_AGENTS, Fetcher, decode_body
from .urls import asset_type, dedup_key, has_skip_extension, normalize_url, site_key

MAX_SITEMAP_FILES = 200
TEXT_STORE_CHARS = 30000

DEFAULT_CONFIG = {
    "max_pages": 5000, "max_depth": 50, "workers": 8, "delay": 0.0, "timeout": 15, "retries": 1,
    "respect_robots": True, "use_sitemaps": True, "include_subdomains": False, "stay_under_path": False,
    "check_external": False, "include_patterns": [], "exclude_patterns": [], "param_mode": "strip_tracking",
    "user_agent": "default", "render_js": False, "render_mode": "html", "security_probes": False,
    "list_mode": False, "custom_rules": [], "check_images": True, "max_image_checks": 500,
    "custom_headers": {}, "cookies": "", "basic_auth_user": "", "basic_auth_password": "", "proxy": "",
    "login": {}, "max_url_length": 2000, "max_links_per_page": 10000, "max_page_mb": 5, "max_redirects": 10,
    "max_folder_depth": 0, "store_html": True, "accept_language": "en;q=0.9,*;q=0.5",
    "run_axe": False, "mobile_checks": False, "custom_js": [], "screenshots": False, "screenshot_dir": "",
    "crawl_pdfs": True, "max_pdfs": 200, "spell_check": False, "detect_tech": True, "tech_pages": 50, "verify_ssl": True, "allow_private": False, "extra_urls": [],
}


PHONE_RE = re.compile(r"(?<![\w/.-])(\+?\d{1,3}[\s.-]?)?(?:\(?\d{2,5}\)?[\s.-]?)?\d{3,5}[\s.-]?\d{4,5}(?![\w/-])(?!\.\d)")
MAPS_RE = re.compile(r"(google\.[a-z.]+/maps|maps\.google\.|maps\.app\.goo\.gl|goo\.gl/maps|g\.page/|business\.site|share\.google)", re.I)
SAB_RE = re.compile(r"\b(serving|service areas?|we cover|areas we serve|across [A-Z][a-z]+|pick[- ]?up and drop|doorstep|we come to you|on-site)\b", re.I)
HOURS_RE = re.compile(r"\b(open(ing)? hours|business hours|24\s*[x×/]\s*7|24 hours|mon(day)?\s*[-–to]+\s*(sat|sun|fri))", re.I)


PRIVATE_PATH_RE = re.compile(r"(admin|wp-admin|login|account|private|internal|staging|backup|dashboard|cpanel|phpmyadmin|config|secret|test)", re.I)
CHALLENGE_RE = re.compile(r"(cf-chl-|challenge-platform|<title>\s*just a moment\.{0,3}\s*</title>|attention required! \| cloudflare|"
                          r"_incapsula_resource|px-captcha|g-recaptcha[^>]*data-sitekey[\s\S]{0,400}verify you are human|verify you are human)", re.I)
# zero-width space / joiner word-joiner, BOM inside text, bidi embeddings/overrides/isolates, Unicode tag characters
INVISIBLE_RE = re.compile("[\u200b\u2060\ufeff\u202a-\u202e\u2066-\u2069\U000e0000-\U000e007f]")


def local_signals(html, text):
    """Phone numbers shown on the page, map / Business Profile links, service-area and opening-hours wording."""
    phones = set()
    for m in PHONE_RE.finditer(text or ""):
        digits = re.sub(r"\D", "", m.group(0))
        if 10 <= len(digits) <= 13:
            phones.add(digits[-10:])
    return {"phones": sorted(phones)[:10], "maps_link": bool(MAPS_RE.search(html or "")), "service_area_text": bool(SAB_RE.search(text or "")),
            "hours_text": bool(HOURS_RE.search(text or "")), "tel_links": len(re.findall(r'href=["\']tel:', html or "", re.I))}


class Crawler:
    def __init__(self, start_url, config=None, on_page=None, on_log=None):
        cfg = dict(DEFAULT_CONFIG)
        cfg.update({k: v for k, v in (config or {}).items() if v is not None})
        self.cfg = cfg
        start_url = (start_url or "").strip()
        self._scheme_guessed = "://" not in start_url
        if self._scheme_guessed:
            start_url = "https://" + start_url
        self.start_url = normalize_url(start_url, param_mode=cfg["param_mode"])
        if not self.start_url:
            raise ValueError(f"Not a valid http(s) URL: {start_url}")
        self._set_root(self.start_url)

        self.max_pages = max(1, int(cfg["max_pages"]))
        self.max_depth = max(0, int(cfg["max_depth"]))
        self.workers = max(1, min(32, int(cfg["workers"])))
        self.delay = max(0.0, float(cfg["delay"]))
        ua = cfg["user_agent"]
        self.user_agent = USER_AGENTS.get(ua, ua or USER_AGENTS["default"])
        self.include_re = [re.compile(p) for p in cfg["include_patterns"] if p]
        self.exclude_re = [re.compile(p) for p in cfg["exclude_patterns"] if p]
        self.fetcher = self._make_fetcher(cfg["timeout"], cfg["retries"])
        self.on_page = on_page
        self.on_log = on_log

        self.robots = None
        self.robots_found = False
        self.robots_txt = ""
        self.sitemap_urls = {}      # url -> lastmod
        self.sitemap_files = []     # [{url, status, error, urls}]
        self.seen = set()
        self.frontier = deque()
        self.external = {}          # url -> first referrer
        self.assets = {}            # url -> {type, referrer}
        self.excluded = 0
        self.images_seen = {}       # image url -> first page using it
        self.pdfs_seen = {}         # in-scope PDF url -> first page linking to it
        self.tech_done = 0          # pages analysed for technologies
        self.sitemap_hreflang = {}  # url -> [{lang, href}] declared in XML sitemaps
        self.pages_done = 0
        self.counts = {"ok": 0, "redirected": 0, "broken": 0, "blocked": 0}
        self.logs = []
        self.lock = threading.Lock()
        self.stop_event = threading.Event()
        self.state = "idle"
        self.started_at = None
        self.finished_at = None
        self.renderer = None
        self.site_checks = {}
        from .custom import validate_rules
        self.custom_rules = validate_rules(self.cfg.get("custom_rules") or [])
        self.list_mode = bool(self.cfg.get("list_mode"))

    @staticmethod
    def parse_headers(v):
        if isinstance(v, dict):
            return {str(k).strip(): str(x).strip() for k, x in v.items() if str(k).strip()}
        out = {}
        for line in str(v or "").splitlines():
            if ":" in line:
                k, x = line.split(":", 1)
                if k.strip():
                    out[k.strip()] = x.strip()
        return out

    def _auth_scope(self, host):
        key = site_key(host or "")
        return key == self.root_key or (self.cfg["include_subdomains"] and key.endswith("." + self.root_key))

    def _make_fetcher(self, timeout, retries):
        c = self.cfg
        return Fetcher(self.user_agent, timeout=timeout, retries=retries, verify_ssl=c["verify_ssl"], allow_private=c["allow_private"],
                       max_redirects=c.get("max_redirects", 10), headers=self.parse_headers(c.get("custom_headers")),
                       cookies=c.get("cookies", ""), basic_auth=(c.get("basic_auth_user"), c.get("basic_auth_password", "")) if c.get("basic_auth_user") else None,
                       auth_scope=lambda h: self._auth_scope(h), proxy=c.get("proxy", ""),
                       body_limit=int(float(c.get("max_page_mb", 5)) * 1024 * 1024), accept_language=c.get("accept_language") or "en;q=0.9,*;q=0.5")

    def _render_auth(self):
        """Headers/cookies/basic auth for the browser, applied only to requests to the crawled site."""
        c = self.cfg
        headers = dict(self.parse_headers(c.get("custom_headers")))
        if c.get("basic_auth_user"):
            import base64
            headers["Authorization"] = "Basic " + base64.b64encode(f"{c['basic_auth_user']}:{c.get('basic_auth_password', '')}".encode()).decode()
        cookies = [{"name": ck.name, "value": ck.value, "domain": ck.domain, "path": ck.path or "/"} for ck in self.fetcher.jar]
        for part in (c.get("cookies") or "").split(";"):
            if "=" in part:
                k, v = part.split("=", 1)
                cookies.append({"name": k.strip(), "value": v.strip(), "url": self.start_url})
        if not headers and not cookies:
            return None
        return {"headers": headers, "cookies": cookies, "root_key": self.root_key, "subdomains": bool(c["include_subdomains"])}

    def _login(self):
        """Form login before crawling: fetch the login page (to pick up hidden fields like CSRF tokens and session
        cookies), post the credentials, keep the session cookies for the crawl. Only for URLs on the crawled site."""
        lg = self.cfg.get("login") or {}
        if not lg.get("url") or not lg.get("password"):
            return
        login_url = normalize_url(lg["url"] if "://" in lg["url"] else urljoin(self.start_url, lg["url"]), param_mode="keep")
        if not login_url or not self.in_scope(login_url):
            self._log("Login skipped: the login page must be on the site being crawled")
            self.site_checks["login"] = {"ok": False, "reason": "login URL not on this site"}
            return
        page = self.fetcher.fetch(login_url, read="any")
        html = decode_body(page["body"], page["content_type"]) if page["body"] else ""
        form = _login_form(html)
        fields = dict(form["hidden"])
        fields[lg.get("username_field") or form["user_field"] or "username"] = lg.get("username", "")
        fields[lg.get("password_field") or form["password_field"] or "password"] = lg["password"]
        for k, v in (lg.get("extra_fields") or {}).items():
            fields[k] = v
        action = urljoin(page.get("final_url") or login_url, form["action"] or "") if form["action"] is not None else login_url
        if not self.in_scope(action):
            self._log("Login skipped: the form posts to a different site")
            self.site_checks["login"] = {"ok": False, "reason": "form action on another site"}
            return
        r = self.fetcher.post_form(action, fields)
        cookies = len(self.fetcher.jar)
        after = self.fetcher.fetch(urljoin(action, r.get("location") or ""), read="any") if r.get("location") else None
        still_form = bool(after and after["body"] and b'type="password"' in after["body"].lower().replace(b"'", b'"'))
        ok = r["status"] and r["status"] < 400 and cookies > 0 and not still_form
        self.site_checks["login"] = {"ok": bool(ok), "status": r["status"], "cookies": cookies}
        self._log(f"Login {'succeeded' if ok else 'may have failed'} (HTTP {r['status']}, {cookies} cookie(s) kept for the crawl)")

    def _set_root(self, url):
        p = urlparse(url)
        self.root_key = site_key(p.hostname)
        self.root_port = p.port
        if self.cfg["stay_under_path"]:
            self.path_prefix = p.path if p.path.endswith("/") else p.path.rsplit("/", 1)[0] + "/"
        else:
            self.path_prefix = "/"

    # ------------------------------------------------------------------ public

    def stop(self):
        self.stop_event.set()
        if self.state == "running":
            self.state = "stopping"

    def stats(self):
        end = self.finished_at or time.time()
        return {
            "state": self.state, "start_url": self.start_url, "crawled": self.pages_done,
            "queued": len(self.frontier), "ok": self.counts["ok"], "redirected": self.counts["redirected"],
            "broken": self.counts["broken"], "blocked_by_robots": self.counts["blocked"],
            "external_links": len(self.external), "assets": len(self.assets), "excluded": self.excluded,
            "sitemap_urls": len(self.sitemap_urls), "robots_found": self.robots_found,
            "elapsed_s": round(end - self.started_at, 1) if self.started_at else 0,
        }

    def run(self):
        self.state = "running"
        self.started_at = time.time()
        try:
            if self._scheme_guessed and self.fetcher.fetch(self.start_url, read=None)["status"] is None:
                http_url = "http://" + self.start_url.split("://", 1)[1]
                if self.fetcher.fetch(http_url, read=None)["status"] is not None:
                    self.start_url = http_url
                    self._set_root(http_url)
            self._log(f"Starting at {self.start_url}")
            if self.cfg.get("render_js") and self.cfg.get("render_mode", "html") == "html":
                self.cfg["render_mode"] = "full"  # backward compatibility with the old checkbox
            if self._browser_extras_wanted() and self.cfg.get("render_mode", "html") != "full":
                self.cfg["render_mode"] = "full"
                self._log("Rendering every page: accessibility, mobile, screenshot or custom JavaScript checks need a browser")
            if self.cfg.get("render_mode") in ("selective", "full"):
                from .render import get_renderer
                self.renderer, why = get_renderer()
                self._log(f"JavaScript rendering: {self.cfg['render_mode']} mode (Playwright)" if self.renderer
                          else f"JavaScript rendering unavailable: {why}")
            sitemaps = self._load_robots()
            self._login()
            if self.list_mode:
                listed = [normalize_url(u if "://" in u else urljoin(self.start_url, u), param_mode="keep")
                          for u in (self.cfg["extra_urls"] or [])]
                listed = [u for u in dict.fromkeys(listed) if u][: self.max_pages]
                for n in listed:
                    self._enqueue(n, 0, "(list mode)")
                self._log(f"List mode: checking {len(listed)} URL(s); links are recorded but not followed")
            else:
                self._enqueue(self.start_url, 0, None)
            for u in ([] if self.list_mode else self.cfg["extra_urls"] or []):
                n = normalize_url(u, param_mode=self.cfg["param_mode"])
                if n and self.in_scope(n):
                    self._enqueue(n, 0, "(manual list)")
            if self.cfg["use_sitemaps"] and not self.stop_event.is_set() and not self.list_mode:
                p = urlparse(self.start_url)
                default = f"{p.scheme}://{p.netloc}/sitemap.xml"
                declared = set(sitemaps)
                if default not in sitemaps:
                    sitemaps.append(default)
                self._collect_sitemaps(sitemaps, declared)
                added = 0
                for u in list(self.sitemap_urls):
                    if self.in_scope(u) and not has_skip_extension(u) and self._enqueue(u, 1, "(sitemap)"):
                        added += 1
                self._log(f"Sitemaps added {added} URLs not yet queued")
            if not self.stop_event.is_set() and not self.list_mode:
                self._site_probes()
            self._crawl_loop()
            if self.cfg.get("check_images") and self.images_seen and not self.stop_event.is_set():
                self._check_images()
            if self.pdfs_seen and not self.stop_event.is_set():
                self._check_pdfs()
            if self.cfg["check_external"] and self.external and not self.stop_event.is_set():
                self._check_externals()
        except Exception as e:
            self._log(f"Crawler error: {type(e).__name__}: {e}")
        finally:
            if self.renderer:
                self.renderer.close()
            self.finished_at = time.time()
            self.state = "stopped" if self.stop_event.is_set() else "done"
            s = self.stats()
            self._log(f"Crawl finished: {s['crawled']} URLs in {s['elapsed_s']}s, {s['broken']} broken, "
                      f"{s['queued']} left in queue")

    # ------------------------------------------------------------------ scope

    def in_scope(self, url):
        p = urlparse(url)
        key = site_key(p.hostname or "")
        if self.cfg["include_subdomains"]:
            same = key == self.root_key or key.endswith("." + self.root_key)
        else:
            same = key == self.root_key
        if not (same and p.port == self.root_port and (p.path or "/").startswith(self.path_prefix)):
            return False
        return True

    def _pattern_allowed(self, url):
        if any(r.search(url) for r in self.exclude_re):
            return False
        if self.include_re and url != self.start_url and not any(r.search(url) for r in self.include_re):
            return False
        return True

    def _enqueue(self, url, depth, referrer):
        key = dedup_key(url)
        if key in self.seen or depth > self.max_depth:
            return False
        if len(url) > int(self.cfg.get("max_url_length") or 2000):
            self.seen.add(key)
            self.excluded += 1
            return False
        mfd = int(self.cfg.get("max_folder_depth") or 0)
        if mfd and len([x for x in urlparse(url).path.split("/") if x]) > mfd:
            self.seen.add(key)
            self.excluded += 1
            return False
        if not self._pattern_allowed(url):
            self.seen.add(key)
            self.excluded += 1
            return False
        self.seen.add(key)
        if self.cfg["respect_robots"] and self.robots and not self.robots.can_fetch(self.user_agent, url):
            self.counts["blocked"] += 1
            self._emit({"url": url, "kind": "blocked", "status": None, "depth": depth, "referrer": referrer or "",
                        "note": "Blocked by robots.txt", "error": ""}, [])
            return False
        self.frontier.append((url, depth, referrer))
        return True

    def _route_link(self, link, depth, referrer):
        url = link["url"]
        if link.get("tag") == "img" and url not in self.images_seen and len(self.images_seen) < int(self.cfg.get("max_image_checks", 500)):
            self.images_seen[url] = referrer
        if self.list_mode:
            return  # list mode: record, don't follow
        if link.get("asset_only"):
            if url not in self.assets:
                self.assets[url] = {"type": asset_type(url) if asset_type(url) != "other" else "image",
                                    "referrer": referrer, "internal": self.in_scope(url)}
            return
        if self.in_scope(url):
            if has_skip_extension(url):
                if url not in self.assets:
                    self.assets[url] = {"type": asset_type(url), "referrer": referrer, "internal": True}
                if (self.cfg.get("crawl_pdfs", True) and urlparse(url).path.lower().endswith(".pdf") and url not in self.pdfs_seen
                        and len(self.pdfs_seen) < int(self.cfg.get("max_pdfs") or 200)):
                    self.pdfs_seen[url] = referrer
            elif not link.get("nofollow_meta"):
                self._enqueue(url, depth, referrer)
        else:
            self.external.setdefault(url, referrer)

    # ------------------------------------------------------------------ site-level probes (from the Crawling guide)
    AI_BOTS = ["GPTBot", "ChatGPT-User", "ClaudeBot", "Google-Extended", "CCBot", "PerplexityBot", "Bytespider", "Applebot-Extended"]
    # From the seo-geo skill (sources: OpenAI, Google, Anthropic, Apple crawler docs). purpose: search = decides citations in an AI
    # search product; training = model training opt-out only; user = fetches when a person asks (robots.txt may not apply).
    AI_CRAWLERS = [
        ("OAI-SearchBot", "OpenAI", "search", "Citations in ChatGPT Search"), ("GPTBot", "OpenAI", "training", "OpenAI model training"),
        ("ChatGPT-User", "OpenAI", "user", "ChatGPT browsing for a user"),
        ("Claude-SearchBot", "Anthropic", "search", "Citations in Claude's search"), ("ClaudeBot", "Anthropic", "training", "Anthropic model training"),
        ("Claude-User", "Anthropic", "user", "Claude browsing for a user"),
        ("PerplexityBot", "Perplexity", "search", "Perplexity search results"), ("Perplexity-User", "Perplexity", "user", "Perplexity fetches for a user"),
        ("Googlebot", "Google", "search", "Google Search, AI Overviews and AI Mode"), ("Google-Extended", "Google", "training", "Gemini/Vertex training and grounding (not Google Search)"),
        ("Applebot", "Apple", "search", "Siri, Spotlight and Safari search"), ("Applebot-Extended", "Apple", "training", "Apple Intelligence training opt-out"),
        ("Bingbot", "Microsoft", "search", "Bing and Copilot (also used by ChatGPT)"),
        ("CCBot", "Common Crawl", "training", "Open training datasets"), ("Bytespider", "ByteDance", "training", "ByteDance AI"),
    ]

    def _site_probes(self):
        real_fetcher = self.fetcher
        # yes/no probes: one attempt, no retry back-off
        self.fetcher = self._make_fetcher(min(10, self.cfg["timeout"]), 0)
        for ck in real_fetcher.jar:  # keep the login session for the probes
            self.fetcher.jar.set_cookie(ck)
        try:
            self._site_probes_inner()
        finally:
            self.fetcher = real_fetcher

    def _site_probes_inner(self):
        p = urlparse(self.start_url)
        origin = f"{p.scheme}://{p.netloc}"
        sc = self.site_checks
        sc["robots_found"] = self.robots_found
        if self.robots_found:
            sc["robots_blocks_root"] = not self.robots.can_fetch("Googlebot", origin + "/")
            sc["robots_has_sitemap_line"] = bool(re.search(r"(?im)^\s*sitemap\s*:", self.robots_txt))
            sc["content_signals"] = sorted({m.strip() for m in re.findall(r"(?im)^\s*content-signal\s*:\s*(.+)$", self.robots_txt or "")})[:10]
            sc["private_disallows"] = sorted({m.strip() for m in re.findall(r"(?im)^\s*disallow\s*:\s*(\S+)", self.robots_txt or "")
                                              if PRIVATE_PATH_RE.search(m)})[:15]
            sc["ai_crawlers"] = [{"bot": b, "owner": o, "purpose": pu, "controls": c, "allowed": bool(self.robots.can_fetch(b, origin + "/"))}
                                 for b, o, pu, c in self.AI_CRAWLERS]
            sc["ai_search_blocked"] = [x["bot"] for x in sc["ai_crawlers"] if x["purpose"] == "search" and not x["allowed"] and x["bot"] != "Googlebot"]
            sc["ai_bots_blocked"] = [b for b in self.AI_BOTS if not self.robots.can_fetch(b, origin + "/")
                                     and self.robots.can_fetch("Googlebot", origin + "/")]
        try:  # llms.txt: reported for completeness only (Google says it neither helps nor hurts)
            lr = self.fetcher.fetch(origin + "/llms.txt", read="html")
            body = (lr.get("body") or b"")[:4000].decode("utf-8", "replace")
            sc["llms_txt"] = {"found": lr.get("status") == 200 and "<html" not in body.lower(), "status": lr.get("status"), "bytes": len(lr.get("body") or b"")}
        except Exception:
            sc["llms_txt"] = {"found": False, "status": None}
        try:  # is different HTML served to Googlebot than to a browser? (dynamic rendering / cloaking review)
            gb = self._make_fetcher(min(10, self.cfg["timeout"]), 0)
            gb.user_agent = "Mozilla/5.0 (Linux; Android 6.0.1; Nexus 5X Build/MMB29P) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/130.0.0.0 Mobile Safari/537.36 (compatible; Googlebot/2.1; +http://www.google.com/bot.html)"
            br = self._make_fetcher(min(10, self.cfg["timeout"]), 0)
            br.user_agent = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/130.0.0.0 Safari/537.36"
            r1, r2 = gb.fetch(self.start_url, read="html"), br.fetch(self.start_url, read="html")
            if r1.get("status") == 200 and r2.get("status") == 200 and r1.get("body") and r2.get("body"):
                t1 = re.search(rb"<title[^>]*>(.*?)</title>", r1["body"], re.S | re.I)
                t2 = re.search(rb"<title[^>]*>(.*?)</title>", r2["body"], re.S | re.I)
                l1, l2 = len(r1["body"]), len(r2["body"])
                sc["ua_variation"] = {"googlebot_bytes": l1, "browser_bytes": l2, "title_differs": (t1 and t1.group(1).strip()) != (t2 and t2.group(1).strip()),
                                      "size_ratio": round(max(l1, l2) / max(1, min(l1, l2)), 2)}
        except Exception:
            pass
        # a made-up address must not return 200 (custom 404 pages often do)
        probe = f"{origin}/sitecrawler-missing-page-check-{secrets.token_hex(4)}"
        allowed = lambda u: not (self.cfg["respect_robots"] and self.robots and not self.robots.can_fetch(self.user_agent, u))
        if allowed(probe):
            r = self.fetcher.fetch(probe, read=None)
            sc["missing_page_probe"] = {"url": probe, "status": r["status"], "final_url": r["final_url"],
                                        "redirected": bool(r["redirect_chain"])}
        else:
            sc["missing_page_probe"] = {"url": probe, "status": None, "skipped": "disallowed by robots.txt"}
        # other versions of the site should redirect to the one being crawled
        host = p.hostname or ""
        variants = []
        if p.scheme == "https":
            variants.append(f"http://{p.netloc}/")
        if not re.match(r"^\d+\.\d+\.\d+\.\d+$", host) and host != "localhost":
            alt = host[4:] if host.startswith("www.") else "www." + host
            variants.append(f"{p.scheme}://{alt}{':' + str(p.port) if p.port else ''}/")
        out = []
        for v in variants:
            if not allowed(v):
                continue
            r = self.fetcher.fetch(v, read=None)
            if r["status"] is None:
                continue  # that version doesn't exist (e.g. no DNS for www): nothing to fix
            first = r["redirect_chain"][0]["status"] if r["redirect_chain"] else None
            final_host = site_key(urlparse(r["final_url"]).hostname or "")
            out.append({"url": v, "status": r["status"], "first_redirect": first, "final_url": r["final_url"],
                        "reaches_main_site": final_host == self.root_key and urlparse(r["final_url"]).scheme == p.scheme})
        sc["host_variants"] = out
        if p.scheme == "http" and allowed(f"https://{p.netloc}/"):
            r = self.fetcher.fetch(f"https://{p.netloc}/", read=None)
            sc["https_probe"] = {"status": r["status"], "error": r["error"][:200]}
        if p.scheme == "https":
            sc["tls"] = self._tls_certificate(host, p.port or 443)
        if self.cfg.get("security_probes"):
            sc["exposed_files"] = self._exposed_file_probes(origin)
        self._log(f"Site checks: missing-page probe returned {sc['missing_page_probe'].get('status') or sc['missing_page_probe'].get('skipped')}; "
                  f"{len(out)} site version(s) tested")

    def _tls_certificate(self, host, port):
        """Certificate validity and days until expiry (validated against the system trust store)."""
        import socket
        import ssl as _ssl
        from datetime import datetime, timezone
        from .http import host_is_public
        if not self.cfg["allow_private"] and not host_is_public(host)[0]:
            return {"skipped": "private address"}
        try:
            ctx = _ssl.create_default_context()
            with socket.create_connection((host, port), timeout=10) as sock:
                with ctx.wrap_socket(sock, server_hostname=host) as tls:
                    cert = tls.getpeercert()
                    version = tls.version()
            expires = datetime.fromtimestamp(_ssl.cert_time_to_seconds(cert["notAfter"]), timezone.utc)
            return {"valid": True, "expires": expires.strftime("%Y-%m-%d"),
                    "days_left": (expires - datetime.now(timezone.utc)).days, "protocol": version,
                    "issuer": dict(x[0] for x in cert.get("issuer", ())).get("organizationName", "")}
        except _ssl.SSLCertVerificationError as e:
            return {"valid": False, "error": f"{e.verify_message or e.reason}"[:200]}
        except (_ssl.SSLError, OSError) as e:
            return {"valid": None, "error": f"{type(e).__name__}: {e}"[:200]}

    # Well-known files that should never be public. Matched by content signature (not just a 200 status),
    # and their contents are never stored: only the fact that the signature matched.
    EXPOSED_FILES = [
        ("/.git/HEAD", r"^ref: refs/", "Git repository metadata (source code and history may be downloadable)"),
        ("/.env", r"(?m)^[A-Z][A-Z0-9_]{2,}=\S", "Environment file (often contains passwords and API keys)"),
        ("/wp-config.php.bak", r"DB_PASSWORD|DB_NAME", "Backup of the WordPress configuration (database credentials)"),
        ("/.DS_Store", r"Bud1", "macOS folder index (lists file names in the folder)"),
        ("/phpinfo.php", r"PHP Version.*phpinfo|phpinfo\(\)", "phpinfo() page (server configuration details)"),
        ("/server-status", r"Apache Server Status", "Apache server-status page (live request details)"),
    ]

    def _exposed_file_probes(self, origin):
        found = []
        for path, sig, what in self.EXPOSED_FILES:
            r = self.fetcher.fetch(origin + path, read="any")
            if r["status"] != 200 or r["redirect_chain"] or not r["body"]:
                continue
            head = r["body"][:4096].decode("utf-8", "replace")
            if "<html" in head.lower() and path not in ("/phpinfo.php", "/server-status"):
                continue  # a normal HTML page served for every path, not the file
            if re.search(sig, head, re.S):
                found.append({"path": path, "what": what})
        self._log(f"Security probes (opt-in): {len(found)} exposed file(s) found")
        return found

    # ------------------------------------------------------------------ robots & sitemaps

    def _load_robots(self):
        p = urlparse(self.start_url)
        res = self.fetcher.fetch(f"{p.scheme}://{p.netloc}/robots.txt", read="any")
        self.robots = urllib.robotparser.RobotFileParser()
        sitemaps = []
        if res["status"] == 200 and res["body"]:
            text = decode_body(res["body"], res["content_type"])
            self.robots_found = True
            self.robots_txt = text[:20000]
            lines = text.splitlines()
            self.robots.parse(lines)
            sitemaps = [ln.split(":", 1)[1].strip() for ln in lines if ln.strip().lower().startswith("sitemap:")]
            sitemaps = [u for u in sitemaps if normalize_url(u, param_mode="keep")]  # only real http(s) addresses
            self._log(f"robots.txt found ({len(sitemaps)} sitemap entries)")
            delay = self.robots.crawl_delay(self.user_agent)
            if self.cfg["respect_robots"] and delay and float(delay) > self.delay:
                self.delay = min(float(delay), 30.0)
                self._log(f"robots.txt Crawl-delay: waiting {self.delay}s between requests per worker")
        else:
            self.robots.parse([])
            self._log(f"No robots.txt (HTTP {res['status'] or res['error']}); all paths allowed")
        if not self.cfg["respect_robots"]:
            self._log("Ignoring robots.txt rules (setting)")
        return sitemaps

    def _collect_sitemaps(self, urls, declared=()):
        queue, visited, declared = deque(urls), set(), set(declared)
        while queue and len(visited) < MAX_SITEMAP_FILES and len(self.sitemap_urls) < self.max_pages * 3:
            if self.stop_event.is_set():
                break
            sm = queue.popleft()
            if sm in visited:
                continue
            visited.add(sm)
            res = self.fetcher.fetch(sm, read="any")
            entry = {"url": sm, "status": res["status"], "error": res["error"], "urls": 0, "type": ""}
            data = res["body"]
            if res["status"] == 200 and data:
                if data[:2] == b"\x1f\x8b":
                    try:
                        data = zlib.decompressobj(16 + zlib.MAX_WBITS).decompress(data, 50 * 1024 * 1024)  # sitemap max size
                    except Exception:
                        entry["error"] = "Could not decompress gzip sitemap"
                        data = b""
                try:
                    root = ET.fromstring(data) if data else None
                except ET.ParseError as e:
                    root = None
                    entry["error"] = f"Invalid XML: {e}"
                if root is not None:
                    tag = root.tag.split("}")[-1].lower()
                    entry["type"] = tag
                    if tag == "sitemapindex":
                        locs = [el.text.strip() for el in root.iter() if el.tag.endswith("loc") and el.text]
                        locs = [u for u in locs if normalize_url(u, param_mode="keep")]
                        queue.extend(locs)
                        declared.update(locs)
                        entry["urls"] = len(locs)
                    elif tag == "urlset":
                        lastmods, obsolete, img_dep, news = [], set(), set(), 0
                        today = time.strftime("%Y-%m-%d", time.gmtime(time.time() + 86400))
                        for el in root.iter():
                            ns, _, t = el.tag.rpartition("}")
                            t = t.lower()
                            if t in ("changefreq", "priority"):
                                obsolete.add(t)
                            elif t == "lastmod" and el.text:
                                lastmods.append(el.text.strip()[:10])
                            elif "sitemap-image" in ns and t in ("caption", "title", "geo_location", "license"):
                                img_dep.add(f"image:{t}")
                            elif "sitemap-news" in ns and t == "news":
                                news += 1
                        entry["bytes"] = len(data)
                        entry["deprecated_image_tags"] = sorted(img_dep)
                        entry["news_entries"] = news
                        entry["future_lastmod"] = sum(1 for lm in lastmods if re.match(r"\d{4}-\d{2}-\d{2}$", lm) and lm > today)
                        entry["http_urls"] = sum(1 for el in root.iter() if el.tag.split("}")[-1] == "loc" and (el.text or "").strip().startswith("http://"))
                        entry["obsolete_tags"] = sorted(obsolete)
                        entry["lastmod_count"] = len(lastmods)
                        entry["lastmod_distinct"] = len(set(lastmods))
                        for url_el in root:
                            loc = lastmod = None
                            alts = []
                            for child in url_el:
                                t = child.tag.split("}")[-1].lower()
                                if t == "loc" and child.text:
                                    loc = child.text.strip()
                                elif t == "lastmod" and child.text:
                                    lastmod = child.text.strip()
                                elif t == "link" and child.get("rel") == "alternate" and child.get("hreflang"):
                                    alts.append({"lang": child.get("hreflang"), "href": child.get("href") or ""})
                            n = normalize_url(loc, param_mode=self.cfg["param_mode"]) if loc else None
                            if n:
                                self.sitemap_urls[n] = lastmod
                                if alts:
                                    self.sitemap_hreflang[n] = [{"lang": a["lang"], "href": normalize_url(a["href"], param_mode=self.cfg["param_mode"]) or a["href"]}
                                                                for a in alts][:50]
                                    for a in self.sitemap_hreflang[n]:
                                        if a["href"].startswith(("http://", "https://")) and self.in_scope(a["href"]):
                                            self._enqueue(a["href"], 1, "(sitemap hreflang)")
                                entry["urls"] += 1
                    else:
                        entry["error"] = f"Unexpected root element <{tag}>"
            elif res["status"] == 200:
                entry["error"] = "Empty sitemap"
            # only remember the default /sitemap.xml probe if it actually existed
            if res["status"] != 404 or sm in declared:
                self.sitemap_files.append(entry)
        if self.sitemap_files:
            self._log(f"Read {len(self.sitemap_files)} sitemap file(s), {len(self.sitemap_urls)} URLs listed")
        else:
            self._log("No XML sitemap found")

    # ------------------------------------------------------------------ crawling

    def _crawl_loop(self):
        with ThreadPoolExecutor(max_workers=self.workers) as pool:
            running = {}
            while not self.stop_event.is_set():
                while (self.frontier and len(running) < self.workers
                       and self.pages_done + len(running) < self.max_pages):
                    url, depth, ref = self.frontier.popleft()
                    running[pool.submit(self._process, url, depth, ref)] = url
                if not running:
                    break
                done, _ = wait(running, timeout=0.5, return_when=FIRST_COMPLETED)
                for fut in done:
                    running.pop(fut)
                    try:
                        record, links = fut.result()
                    except Exception as e:
                        self._log(f"Worker error: {e}")
                        continue
                    # a redirect's destination is queued through the redirect's own link (and fetched once,
                    # via the normal duplicate check), so it is crawled even when the redirect is processed first
                    self._emit(record, links)
                    for link in links:
                        self._route_link(link, record["depth"] + 1, record["url"])
            for fut in running:
                fut.cancel()
        if self.pages_done >= self.max_pages and self.frontier:
            self._log(f"Reached the {self.max_pages}-URL limit with {len(self.frontier)} still queued")

    def _emit(self, record, links):
        if record.get("kind", "page") == "page":
            self.pages_done += 1
            st = record.get("status")
            if record.get("redirect_chain"):
                self.counts["redirected"] += 1
            if st is None or st >= 400:
                self.counts["broken"] += 1
            else:
                self.counts["ok"] += 1
        if self.on_page:
            self.on_page(record, links)

    def _process(self, url, depth, referrer):
        if self.delay:
            time.sleep(self.delay)
        res = self.fetcher.fetch(url, read="html", stop_event=self.stop_event)
        final = normalize_url(res["final_url"], param_mode=self.cfg["param_mode"]) or url
        ctype = res["content_type"].split(";")[0].strip().lower()
        record = {
            "url": url, "kind": "page", "status": res["status"], "final_url": final if final != url else "",
            "redirect_chain": res["redirect_chain"], "redirect_loop": res.get("redirect_loop", False),
            "headers": res["headers"], "content_type": ctype, "response_ms": res["elapsed_ms"],
            "size": res["size"], "depth": depth, "referrer": referrer or "", "error": res["error"],
            "note": "", "attempts": res.get("attempts", 1), "truncated": res.get("truncated", False),
        }
        links = []
        body = res["body"]
        is_html = "html" in ctype or (not ctype and b"<html" in body[:2048].lower())
        ok = res["status"] and 200 <= res["status"] < 300
        if body and res["status"] in (403, 429, 503) and CHALLENGE_RE.search(body[:20000].decode("utf-8", "replace")):
            record["bot_challenge"] = True  # firewall/CDN challenge page instead of content
            record["note"] = "Bot check / CAPTCHA page"
        if not (body and ok and is_html):
            if ok and not is_html:
                record["note"] = "Not HTML"
            return record, links
        if not self.in_scope(final):
            record["note"] = "Redirects off-site"
            return record, links
        if final != url:
            # the destination is crawled as its own URL; don't credit its links to the redirecting address
            record["note"] = "Redirects; destination crawled separately"
            return record, [{"url": final, "anchor": "(redirect target)", "nofollow": False, "internal": True, "tag": "redirect"}]

        html = decode_body(body, res["content_type"])
        raw_html_for_store = html
        data = extract(html)
        raw_extract = data  # Discovery checks use the raw HTML, before any JavaScript runs
        if self.renderer and self._should_render(data, html):
            data, html = self._render_compare(final, data, html, record)
        base = urljoin(final, data["base_href"]) if data["base_href"] else final
        pm = self.cfg["param_mode"]
        nofollow_page = self.cfg["respect_robots"] and any("nofollow" in r or "none" in r for r in data["meta_robots"])
        if nofollow_page:
            record["note"] = "Meta robots nofollow: links recorded but not followed"
        seen_here = set()
        raw_links_for_hygiene = list(raw_extract["links_raw"])
        for raw in data.pop("links_raw"):
            href = (raw["href"] or "").strip()
            if not href or href.lower().startswith(("javascript:", "mailto:", "tel:", "data:", "#", "sms:")):
                continue
            n = normalize_url(href, base, param_mode=pm)
            if not n or (n, raw["anchor"]) in seen_here:
                continue
            seen_here.add((n, raw["anchor"]))
            links.append({"url": n, "anchor": raw["anchor"], "nofollow": "nofollow" in raw["rel"],
                          "internal": self.in_scope(n), "tag": raw["tag"], "nofollow_meta": nofollow_page,
                          "position": raw.get("position", "content")})
            if len(links) >= int(self.cfg.get("max_links_per_page") or 10000):
                record["note"] = (record.get("note") + "; " if record.get("note") else "") + "Link limit per page reached"
                break
        images = []
        for img in data.pop("images_raw"):
            src = normalize_url(img["src"], base, param_mode="keep") if img["src"] else None
            images.append(dict(img, src=src or img["src"]))
        record["images"] = images
        record["canonicals_as_written"] = list(data["canonicals_raw"])[:5]
        record["canonicals"] = [normalize_url(c, base, param_mode=pm) or c for c in data.pop("canonicals_raw")]
        record["hreflang"] = [{"lang": h["lang"], "href": normalize_url(h["href"], base, param_mode=pm) or h["href"]}
                              for h in data.pop("hreflang")]
        text = data.pop("text")
        record["text"] = text[:TEXT_STORE_CHARS]
        record.update(data)
        record["title"] = data["titles"][0] if data["titles"] else ""
        # image assets
        for img in images:
            if img["src"] and img["src"].startswith("http"):
                links.append({"url": img["src"], "anchor": img["alt"] or "", "nofollow": False,
                              "internal": self.in_scope(img["src"]), "tag": "img", "asset_only": True})
        record["links_out"] = len([l for l in links if l["tag"] != "img"])
        record["link_hygiene"] = self._link_hygiene(raw_extract, raw_links_for_hygiene, base, links)
        record["raw_app_shell"] = raw_extract.get("app_shell", False)
        record["contact_signals"] = {
            "tel_link": any((l["href"] or "").lower().startswith("tel:") for l in raw_links_for_hygiene),
            "mailto_link": any((l["href"] or "").lower().startswith("mailto:") for l in raw_links_for_hygiene),
            "phone_text": bool(re.search(r"(\+?\d[\d\s().-]{8,}\d)", text)),
            "email_text": bool(re.search(r"[\w.+-]+@[\w-]+\.[\w.]{2,}", text)),
        }
        record["term_density"] = self._term_density(text)
        if "itemscope" in html or "typeof=" in html:
            from .structured_extra import as_jsonld_blocks
            try:
                blocks = as_jsonld_blocks(html)
                record["microdata_json"], record["rdfa_json"] = blocks["microdata"], blocks["rdfa"]
            except Exception:
                pass
        for hl in (record.get("hreflang") or [])[:50]:  # Google crawls hreflang alternates, so we do too
            hn = hl.get("href")
            if hn and hn != final and hn.startswith(("http://", "https://")):
                links.append({"url": hn, "anchor": f"(hreflang {hl.get('lang', '')})", "nofollow": False, "internal": self.in_scope(hn),
                              "tag": "hreflang", "position": "head"})
        amp = raw_extract.get("amphtml")
        if amp:
            an = normalize_url(amp, base, param_mode=pm)
            if an and an != final:
                record["amphtml"] = an
                links.append({"url": an, "anchor": "(AMP version)", "nofollow": False, "internal": self.in_scope(an), "tag": "amphtml", "position": "head"})
        ogi = (data.get("og") or {}).get("image")
        if ogi:
            on = normalize_url(ogi, base, param_mode="keep")
            record["og_image_resolved"] = on
            if on and on not in self.images_seen and len(self.images_seen) < int(self.cfg.get("max_image_checks", 500)):
                self.images_seen[on] = url
        if self.cfg.get("detect_tech", True) and self.tech_done < int(self.cfg.get("tech_pages") or 50):
            from .techdetect import detect as tech_detect
            self.tech_done += 1
            record["tech"] = [{k: t[k] for k in ("name", "category", "version", "confidence", "evidence") if k in t} | ({"ids": t["ids"]} if t.get("ids") else {})
                              for t in tech_detect(raw_html_for_store, res.get("headers") or {}, (res.get("headers") or {}).get("set-cookie") or [],
                                                   raw_extract.get("scripts", []), raw_extract.get("stylesheets", []), raw_extract.get("meta") or {},
                                                   (record.get("render") or {}).get("js_tech"))]
        record["local_signals"] = local_signals(html, text)
        if CHALLENGE_RE.search((html or "")[:20000]):
            record["bot_challenge"] = True
        inv = INVISIBLE_RE.findall(text or "")
        tagc = sum(1 for ch in inv if 0xE0000 <= ord(ch) <= 0xE007F)
        if inv:
            record["invisible_chars"] = {"count": len(inv), "tag_chars": tagc,
                                         "kinds": sorted({f"U+{ord(ch):04X}" for ch in inv})[:8]}
        hj = [blk for blk in re.findall(r"<script\b(?![^>]*\bsrc=)[^>]*>(.*?)</script>", html or "", re.S | re.I)
              if re.search(r"history\.(push|replace)State", blk) and re.search(r"popstate", blk)]
        if hj:
            record["back_button_script"] = hj[0][:300]
        from .language import check_text  # grammar suspects are cheap; spelling needs the dictionary
        record["language_checks"] = check_text(text, data.get("lang") or "", spelling=bool(self.cfg.get("spell_check")))
        mr = raw_extract.get("meta_refresh")
        if mr:
            tgt = normalize_url(mr["url"], base, param_mode=pm) if mr.get("url") else None
            record["meta_refresh"] = {"delay": mr["delay"], "url": tgt or mr.get("url") or ""}
            if tgt and tgt != final:
                links.append({"url": tgt, "anchor": "(meta refresh)", "nofollow": False, "internal": self.in_scope(tgt), "tag": "meta_refresh",
                              "position": "head"})
        jr = [normalize_url(u, base, param_mode=pm) for u in raw_extract.get("js_redirects", [])]
        record["js_redirects"] = [u for u in jr if u and u != final][:5]
        if self.cfg.get("store_html", True):
            record["__html"] = raw_html_for_store[:2_000_000]
            if record.get("render") and not record["render"].get("error"):
                record["__rendered_html"] = html[:2_000_000]
        if self.custom_rules:
            from .custom import run_rules
            record["custom"] = run_rules(self.custom_rules, html, text)
        if record.get("custom_js_results"):
            record.setdefault("custom", {}).update(record.pop("custom_js_results"))
        res = [normalize_url(u, base, param_mode="keep") for u in data.get("scripts", []) + data.get("stylesheets", [])]
        record["resources"] = [u for u in res if u][:80]
        if self.robots_found:
            record["blocked_resources"] = [u for u in record["resources"] if self.in_scope(u)
                                           and not self.robots.can_fetch("Googlebot", u)][:20]
        return record, links

    @staticmethod
    def _term_density(text):
        """Most repeated content word and two-word phrase, as a share of all words (for the stuffing check)."""
        from collections import Counter
        from .extract import words as _words
        from .keywords import STOPWORDS
        ws = _words(text)
        if len(ws) < 150:
            return {"words": len(ws)}
        content = [w for w in ws if w not in STOPWORDS and len(w) > 2 and not w.isdigit()]
        uni = Counter(content).most_common(1)
        bi = Counter(f"{a} {b}" for a, b in zip(ws, ws[1:]) if a not in STOPWORDS and b not in STOPWORDS
                     and len(a) > 2 and len(b) > 2).most_common(1)
        out = {"words": len(ws)}
        if uni:
            out.update(top_word=uni[0][0], word_count=uni[0][1], word_pct=round(100 * uni[0][1] / len(ws), 1))
        if bi:
            out.update(top_phrase=bi[0][0], phrase_count=bi[0][1], phrase_pct=round(100 * bi[0][1] * 2 / len(ws), 1))
        out["near_me"] = len(re.findall(r"\bnear me\b", text, re.I))
        return out

    GENERIC_ANCHORS = {"click here", "here", "read more", "more", "learn more", "click", "this", "link", "this page",
                       "go", "details", "view", "see more", "continue"}

    def _link_hygiene(self, data, raw_links, base, links):
        """Discovery-guide link checks done on the raw HTML (before JavaScript)."""
        p0 = urlparse(self.start_url)
        h = {"non_crawlable": [dict(x) for x in data.get("js_links", [])][:15], "hash_routes": [], "generic_anchors": [],
             "relative_no_slash": [], "mixed_format": [], "load_more": False, "has_pagination": False}
        for raw in raw_links:
            href = (raw["href"] or "").strip()
            low = href.lower()
            if raw["tag"] != "a":
                continue
            if low in ("#", "") or low.startswith("javascript:"):
                h["non_crawlable"].append({"tag": "a", "code": f'<a href="{href[:60]}">{raw["anchor"][:40]}</a>'})
                continue
            if low.startswith(("#/", "#!", "/#/", "/#!")) or "/#/" in low or "#!/" in low:
                h["hash_routes"].append(href[:120])
            anchor = re.sub(r"[^a-z ]", "", (raw["anchor"] or "").lower()).strip()
            if anchor in self.GENERIC_ANCHORS:
                h["generic_anchors"].append({"anchor": raw["anchor"], "href": href[:120]})
            if not re.match(r"^([a-z][a-z0-9+.-]*:|/|#|\?|\.)", low):
                h["relative_no_slash"].append(href[:120])
            if low.startswith(("http://", "https://")):
                pu = urlparse(href)
                hk = site_key(pu.hostname or "")
                if hk == self.root_key:
                    probs = []
                    if pu.scheme != p0.scheme:
                        probs.append(pu.scheme)
                    if (pu.hostname or "").lower().startswith("www.") != (p0.hostname or "").lower().startswith("www."):
                        probs.append("www" if (pu.hostname or "").lower().startswith("www.") else "no-www")
                    if re.search(r"[A-Z]", pu.path):
                        probs.append("capitals")
                    if probs:
                        h["mixed_format"].append({"href": href[:120], "problem": ", ".join(probs)})
            elif re.search(r"[A-Z]", href.split("?")[0]) and not low.startswith(("mailto:", "tel:")):
                h["mixed_format"].append({"href": href[:120], "problem": "capitals"})
            if re.search(r"[?&](page|p|pg)=\d+|/page/\d+", low):
                h["has_pagination"] = True
        h["load_more"] = any(re.search(r"\b(load|show|view)\s+more\b", b, re.I) for b in data.get("buttons", []))
        for k in ("hash_routes", "generic_anchors", "relative_no_slash", "mixed_format", "non_crawlable"):
            h[k] = h[k][:15]
        return h

    def _browser_extras_wanted(self):
        c = self.cfg
        return bool(c.get("run_axe") or c.get("mobile_checks") or c.get("custom_js") or c.get("screenshots"))

    _axe_cache = {}

    def _render_extras(self, url):
        import hashlib
        import os as _os
        c = self.cfg
        from .techdetect import js_probe_script
        ex = {"mobile_checks": bool(c.get("mobile_checks")), "tech_js": js_probe_script() if c.get("detect_tech", True) else None,
              "custom_js": [s for s in (c.get("custom_js") or []) if s.get("name") and s.get("code")][:10]}
        if c.get("run_axe"):
            from .lighthouse import axe_path
            p = axe_path()
            if p:
                if p not in self._axe_cache:
                    with open(p, encoding="utf-8") as fh:
                        self._axe_cache[p] = fh.read()
                ex["axe_js"] = self._axe_cache[p]
        if c.get("screenshots") and c.get("screenshot_dir"):
            ex["screenshot_path"] = _os.path.join(c["screenshot_dir"], hashlib.sha1(url.encode()).hexdigest()[:20] + ".jpg")
        return ex

    def _should_render(self, data, html):
        """full: every HTML page. selective: only pages that look JavaScript-dependent."""
        if self.cfg.get("render_mode") == "full":
            return True
        if data["word_count"] < 150 or len(data["links_raw"]) < 3:
            return True
        return bool(re.search(r'id=["\'](root|app|__next|__nuxt|svelte)["\']', html[:20000])) and data["word_count"] < 400

    def _render_compare(self, url, raw_data, raw_html, record):
        from .render import metadata_diff
        try:
            diag = self.renderer.render(url, mobile=self.cfg["user_agent"] == "chrome_mobile" or bool(self.cfg.get("mobile_checks")),
                                        timeout=self.cfg["timeout"], auth=self._render_auth(), extras=self._render_extras(url))
        except Exception as e:
            record["render"] = {"error": f"{type(e).__name__}: {e}"[:400]}
            return raw_data, raw_html
        rendered_html = diag["html"]
        rd = extract(rendered_html)
        raw_hrefs = {l["href"] for l in raw_data["links_raw"]}
        rend_hrefs = {l["href"] for l in rd["links_raw"]}
        record["render"] = {
            "raw_words": raw_data["word_count"], "rendered_words": rd["word_count"],
            "raw_links": len(raw_hrefs), "rendered_links": len(rend_hrefs),
            "links_only_after_render": sorted(rend_hrefs - raw_hrefs)[:50],
            "raw_title": raw_data["titles"][:1], "rendered_title": rd["titles"][:1],
            "js_dependent": rd["word_count"] > raw_data["word_count"] * 1.5 + 50 or len(rend_hrefs - raw_hrefs) > 3,
            "raw_headings": len(raw_data["headings"]), "rendered_headings": len(rd["headings"]),
            "metadata_differences": metadata_diff(raw_data, rd),
            "console_errors": diag.get("console_errors", []), "page_errors": diag.get("page_errors", []),
            "failed_requests": diag.get("failed_requests", []), "rendered_status": diag.get("status"),
            "rendered_url": diag.get("final_url"),
        }
        for k in ("axe", "axe_error", "mobile", "screenshot", "screenshot_error", "js_tech"):
            if k in diag:
                record["render"][k] = diag[k]
        if diag.get("custom_js"):
            record["custom_js_results"] = diag["custom_js"]
        return rd, rendered_html

    def _check_images(self):
        """HEAD each image once for status, size and type (falls back to a ranged GET when HEAD isn't allowed)."""
        urls = list(self.images_seen)
        self._log(f"Checking {len(urls)} image(s) for status and file size")

        def check(u):
            if self.in_scope(u) and self.cfg["respect_robots"] and self.robots and not self.robots.can_fetch(self.user_agent, u):
                return u, {"status": None, "error": "Blocked by robots.txt", "headers": {}, "redirect_chain": [], "elapsed_ms": 0, "final_url": u}
            r = self.fetcher.fetch(u, method="HEAD", read=None)
            if r["status"] in (403, 405, 501) or r["status"] is None:
                r = self.fetcher.fetch(u, method="GET", read=None)
            return u, r

        with ThreadPoolExecutor(max_workers=self.workers) as pool:
            for fut in as_completed([pool.submit(check, u) for u in urls]):
                if self.stop_event.is_set():
                    break
                u, r = fut.result()
                size = (r.get("headers") or {}).get("content-length", "")
                self._emit({"url": u, "kind": "image", "status": r["status"], "error": r.get("error", ""),
                            "bytes": int(size) if str(size).isdigit() else None,
                            "content_type": (r.get("headers") or {}).get("content-type", "").split(";")[0],
                            "vary": (r.get("headers") or {}).get("vary", ""),
                            "referrer": self.images_seen[u], "response_ms": r.get("elapsed_ms"), "depth": None,
                            "final_url": r["final_url"] if r.get("final_url") != u else "", "redirect_chain": r.get("redirect_chain", [])}, [])

    def _check_pdfs(self):
        from .pdfinfo import read_pdf
        urls = list(self.pdfs_seen)
        self._log(f"Checking {len(urls)} PDF file(s)")
        big = self._make_fetcher(self.cfg["timeout"], self.cfg["retries"])
        big.body_limit = 25 * 1024 * 1024

        def check(u):
            if self.cfg["respect_robots"] and self.robots and not self.robots.can_fetch(self.user_agent, u):
                return u, {"status": None, "error": "Blocked by robots.txt"}, None
            r = big.fetch(u, read="any")
            info = read_pdf(r["body"]) if r["status"] == 200 and r.get("body") else None
            return u, r, info

        with ThreadPoolExecutor(max_workers=min(4, self.workers)) as pool:
            for fut in as_completed([pool.submit(check, u) for u in urls]):
                if self.stop_event.is_set():
                    break
                u, r, info = fut.result()
                rec = {"url": u, "kind": "pdf", "status": r.get("status"), "error": r.get("error", ""), "referrer": self.pdfs_seen[u],
                       "bytes": len(r.get("body") or b"") or None, "truncated": r.get("truncated", False), "depth": None,
                       "final_url": r.get("final_url") if r.get("final_url") not in (None, u) else "", "pdf": info}
                if info:
                    rec["title"], rec["word_count"] = info.get("title") or "", info.get("words") or 0
                links = []
                for lk in (info or {}).get("links", [])[:200]:
                    n = normalize_url(lk, u, param_mode=self.cfg["param_mode"])
                    if n:
                        links.append({"url": n, "anchor": "(link in PDF)", "nofollow": False, "internal": self.in_scope(n), "tag": "pdf", "position": "content"})
                self._emit(rec, links)

    def _check_externals(self):
        urls = list(self.external)
        self._log(f"Checking {len(urls)} external links")

        def check(u):
            r = self.fetcher.fetch(u, method="HEAD", read=None)
            if r["status"] is None or r["status"] in (400, 403, 405, 406, 429, 501):
                r = self.fetcher.fetch(u, method="GET", read=None)
            return u, r

        with ThreadPoolExecutor(max_workers=self.workers) as pool:
            futures = [pool.submit(check, u) for u in urls]
            for fut in as_completed(futures):
                if self.stop_event.is_set():
                    for f in futures:
                        f.cancel()
                    break
                u, r = fut.result()
                self._emit({"url": u, "kind": "external", "status": r["status"], "error": r["error"],
                            "response_ms": r["elapsed_ms"], "referrer": self.external[u], "depth": None,
                            "redirect_chain": r["redirect_chain"],
                            "final_url": r["final_url"] if r["final_url"] != u else ""}, [])

    def _log(self, msg):
        line = f"[{time.strftime('%H:%M:%S')}] {msg}"
        with self.lock:
            self.logs.append(line)
        if self.on_log:
            self.on_log(line)



def _login_form(html):
    """Find the form with a password field: its action, hidden inputs and likely username/password field names."""
    from html.parser import HTMLParser

    class P(HTMLParser):
        def __init__(self):
            super().__init__(convert_charrefs=True)
            self.forms, self.cur = [], None

        def handle_starttag(self, tag, attrs):
            a = {k.lower(): (v or "") for k, v in attrs}
            if tag == "form":
                self.cur = {"action": a.get("action"), "hidden": {}, "user_field": None, "password_field": None}
                self.forms.append(self.cur)
            elif tag == "input" and self.cur is not None:
                t, n = a.get("type", "text").lower(), a.get("name", "")
                if not n:
                    return
                if t == "hidden":
                    self.cur["hidden"][n] = a.get("value", "")
                elif t == "password" and not self.cur["password_field"]:
                    self.cur["password_field"] = n
                elif t in ("text", "email") and not self.cur["user_field"]:
                    self.cur["user_field"] = n

        def handle_endtag(self, tag):
            if tag == "form":
                self.cur = None
    p = P()
    try:
        p.feed(html or "")
    except Exception:
        pass
    form = next((f for f in p.forms if f["password_field"]), None)
    return form or {"action": None, "hidden": {}, "user_field": None, "password_field": None}
