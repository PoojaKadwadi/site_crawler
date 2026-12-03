"""REST API + static UI server (stdlib). Binds to 127.0.0.1 unless server mode is configured (see seo/auth.py).

Security for a local tool:
  - Host header must be localhost/127.0.0.1 (blocks DNS-rebinding attacks from web pages)
  - State-changing requests must send X-Requested-With: SiteCrawler (blocks cross-site form posts)
  - Request bodies are capped; JSON only
"""
import json
import os
import re
import time
import traceback
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

from .analyzer import CATALOG, METHODOLOGY
from .reports import build_report

STATIC_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "static")
MAX_BODY = 10 * 1024 * 1024
ROUTES = []


def route(method, pattern):
    def deco(fn):
        ROUTES.append((method, re.compile("^" + pattern + "$"), fn))
        return fn
    return deco


class ApiError(Exception):
    def __init__(self, code, msg):
        super().__init__(msg)
        self.code = code


def _google_rows(svc):
    st = svc.gsc.status()
    f = st.get("features") or {}
    base = "not set up" if not st["client_configured"] else "not connected"

    def status(feature):
        if not st["connected"]:
            return base
        return "connected" if f.get(feature) else "connected, permission not granted"
    return [
        {"name": "Google Search Console", "status": status("search_console"), "type": "free official API (sign-in, no key)",
         "detail": "Queries, clicks, impressions, CTR, position, URL Inspection, orphan pages. Set up: Settings → Google."},
        {"name": "Google Analytics 4", "status": status("analytics"), "type": "free official API (sign-in, no key)",
         "detail": "Views, sessions, engagement per page. Set up: Settings → Google (tick Analytics)."},
        {"name": "Google Sheets export", "status": status("sheets"), "type": "free official API (sign-in, no key)",
         "detail": "Creates new spreadsheets only. Set up: Settings → Google (tick Sheets)."},
    ]


def integrations(svc):
    from .render import playwright_status
    pw_ok, pw_msg = playwright_status()
    key = bool(svc.db.get_setting("pagespeed_api_key"))
    return [
        {"name": "Website crawler", "status": "active", "type": "built-in", "detail": "HTML, headers, robots.txt, XML sitemaps"},
        {"name": "SEO analysis engine", "status": "active", "type": "built-in", "detail": f"{len(CATALOG)} checks with evidence"},
        {"name": "Structured data validator", "status": "active", "type": "built-in", "detail": "JSON-LD against Schema.org property rules"},
        {"name": "Keyword research (first-party)", "status": "active", "type": "built-in",
         "detail": "Site/competitor content phrases, templates, intent, clustering, cannibalization, mapping"},
        {"name": "JavaScript rendering (Playwright)", "status": "active" if pw_ok else "not installed", "type": "optional, free",
         "detail": pw_msg},
        {"name": "Local speed test (Lighthouse)", "status": "active" if __import__("seo.lighthouse", fromlist=["status"]).status()["ready"] else "not installed",
         "type": "free, runs on this computer, no key", "detail": "Lighthouse lab data; set up on the PageSpeed screen"},
        {"name": "Google PageSpeed Insights API", "status": "active (API key set)" if key else "active (no key, shared quota)",
         "type": "free official API", "detail": "Lighthouse lab data + Chrome UX Report field data"},
        *_google_rows(svc),
        {"name": "Google Ads Keyword Planner", "status": "not connected (manual CSV import planned)", "type": "free in Google Ads; API needs a developer token",
         "detail": "Real search volume. Export from Keyword Planner and import; automatic only via the Google Ads API (Basic access)."},
        {"name": "Google Trends", "status": "not used", "type": "official API in closed alpha",
         "detail": "Relative interest only (not volumes); the API is limited to approved testers"},
        {"name": "Backlink data provider", "status": "not used", "type": "third-party (paid)",
         "detail": "A crawl cannot discover backlinks; needs an external index"},
        {"name": "Email reports (SMTP)", "status": "active" if (svc.db.get_setting("smtp") or {}).get("host") else "not set up",
         "type": "free, your own mail server", "detail": "Settings → Email reports"},
        {"name": "SEO knowledge library", "status": "active", "type": "built-in",
         "detail": "24 categories, your 5 stage guides, Google document summaries, rule catalogue; full-text search with cited answers"},
        {"name": "Google documentation update feed", "status": "active (manual check)" if not svc.db.get_setting("kb_auto_check", False) else "active (daily)",
         "type": "free RSS, no key", "detail": "Flags stored documents for review when Google updates them"},
        {"name": "AI assistant (LLM)", "status": "not used", "type": "would require an LLM API key",
         "detail": "Rule-based recommendations and the knowledge library work without AI"},
    ]


def make_handler(svc):
    class Handler(BaseHTTPRequestHandler):
        server_version = "SiteCrawler/2.0"

        def log_message(self, *args):
            pass

        def _send(self, code, body, ctype="application/json; charset=utf-8", filename=None):
            if isinstance(body, (dict, list)) or body is None:
                body = json.dumps(body, default=str)
            data = body.encode("utf-8") if isinstance(body, str) else body
            self.send_response(code)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(len(data)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("Referrer-Policy", "no-referrer")
            if getattr(self, "_set_cookie", None):
                self.send_header("Set-Cookie", self._set_cookie)
                self._set_cookie = None
            if svc.mode.enabled and svc.mode.secure:
                self.send_header("Strict-Transport-Security", "max-age=31536000")
            if ctype.startswith("text/html"):
                self.send_header("Content-Security-Policy",
                                 "default-src 'self'; script-src 'self' 'unsafe-inline'; style-src 'self' 'unsafe-inline'; "
                                 "img-src 'self' data:; connect-src 'self'; frame-ancestors 'none'")
            if filename:
                self.send_header("Content-Disposition", f'attachment; filename="{filename}"')
            self.end_headers()
            self.wfile.write(data)

        def _host_ok(self):
            return svc.mode.host_ok(self.headers.get("Host"))

        def _body(self):
            n = int(self.headers.get("Content-Length") or 0)
            if n > MAX_BODY:
                raise ApiError(413, "Request too large")
            raw = self.rfile.read(n) if n else b""
            if not raw:
                return {}
            try:
                return json.loads(raw)
            except ValueError:
                raise ApiError(400, "Body must be JSON")

        def _dispatch(self, method):
            if not self._host_ok():
                return self._send(403, {"error": "Forbidden host"})
            u = urlparse(self.path)
            if method != "GET" and self.headers.get("X-Requested-With") != "SiteCrawler":
                return self._send(403, {"error": "Missing X-Requested-With header"})
            if method == "GET" and not u.path.startswith("/api/"):
                return self._static(u.path)
            mode = svc.mode
            if u.path == "/api/session":
                return self._send(200, {"server_mode": mode.enabled, "logged_in": mode.logged_in(self)})
            if u.path == "/api/login" and method == "POST":
                try:
                    cookie, err = mode.login(self, (self._body() or {}).get("password", "")) if mode.enabled else (None, None)
                except ApiError as e:
                    return self._send(e.code, {"error": str(e)})
                if err:
                    return self._send(429 if "Too many" in err else 401, {"error": err})
                self._set_cookie = cookie
                return self._send(200, {"logged_in": True})
            if u.path == "/api/logout" and method == "POST":
                self._set_cookie = mode.logout(self) if mode.enabled else None
                return self._send(200, {"logged_in": False})
            if not mode.logged_in(self):
                return self._send(401, {"error": "Please log in", "login_required": True})
            q = {k: v[0] for k, v in parse_qs(u.query).items()}
            for m, rx, fn in ROUTES:
                if m != method:
                    continue
                mt = rx.match(u.path)
                if mt:
                    try:
                        body = self._body() if method in ("POST", "PUT", "PATCH", "DELETE") else {}
                        res = fn(svc, q, body, *[int(g) if g.isdigit() else g for g in mt.groups()])
                        if isinstance(res, tuple):
                            return self._send(200, res[0], res[1], res[2] if len(res) > 2 else None)
                        return self._send(200, res)
                    except ApiError as e:
                        return self._send(e.code, {"error": str(e)})
                    except KeyError as e:
                        return self._send(404, {"error": str(e).strip("'\"")})
                    except (ValueError, RuntimeError) as e:
                        return self._send(400, {"error": str(e)})
                    except Exception as e:
                        traceback.print_exc()
                        return self._send(500, {"error": f"Internal error: {type(e).__name__}"})
            return self._send(404, {"error": "Not found"})

        def _static(self, path):
            if path in ("/", ""):
                path = "/index.html"
            full = os.path.normpath(os.path.join(STATIC_DIR, path.lstrip("/")))
            if os.path.commonpath([full, STATIC_DIR]) != STATIC_DIR or not os.path.isfile(full):
                full = os.path.join(STATIC_DIR, "index.html")
            ctype = {".html": "text/html; charset=utf-8", ".js": "text/javascript", ".css": "text/css",
                     ".svg": "image/svg+xml", ".png": "image/png", ".ico": "image/x-icon"}.get(os.path.splitext(full)[1], "application/octet-stream")
            with open(full, "rb") as f:
                return self._send(200, f.read(), ctype)

        def do_GET(self):
            self._dispatch("GET")

        def do_POST(self):
            self._dispatch("POST")

        def do_PUT(self):
            self._dispatch("PUT")

        def do_PATCH(self):
            self._dispatch("PATCH")

        def do_DELETE(self):
            self._dispatch("DELETE")

    return Handler


# ---------------------------------------------------------------- routes
@route("GET", r"/api/health")
def r_health(svc, q, b):
    return {"ok": True, "time": time.time(), "running_crawls": list(svc.running)}


@route("GET", r"/api/integrations")
def r_integrations(svc, q, b):
    return integrations(svc)


@route("GET", r"/api/settings")
def r_settings(svc, q, b):
    return svc.app_settings()


@route("PUT", r"/api/settings")
def r_settings_put(svc, q, b):
    return svc.update_settings(b)


@route("GET", r"/api/methodology")
def r_method(svc, q, b):
    return {"methodology": METHODOLOGY.format(**svc.analysis_settings()["severity_weights"]),
            "checks": [{"code": k, "category": v[0], "severity": v[1], "name": v[2], "fix": v[3]} for k, v in CATALOG.items()]}


@route("POST", r"/api/quick-audit")
def r_quick_audit(svc, q, b):
    return svc.quick_audit(b.get("url", ""))


@route("GET", r"/api/projects")
def r_projects(svc, q, b):
    return svc.list_projects()


@route("POST", r"/api/projects")
def r_project_create(svc, q, b):
    return svc.create_project(b)


@route("GET", r"/api/projects/(\d+)")
def r_project(svc, q, b, pid):
    return svc.get_project(pid)


@route("PUT", r"/api/projects/(\d+)")
def r_project_update(svc, q, b, pid):
    return svc.update_project(pid, b)


@route("DELETE", r"/api/projects/(\d+)")
def r_project_delete(svc, q, b, pid):
    svc.delete_project(pid)
    return {"ok": True}


@route("POST", r"/api/projects/(\d+)/crawl")
def r_crawl_start(svc, q, b, pid):
    return {"crawl_id": svc.start_crawl(pid, b.get("config") or {})}


@route("GET", r"/api/projects/(\d+)/crawls")
def r_crawls(svc, q, b, pid):
    return svc.list_crawls(pid, q.get("kind"))


@route("GET", r"/api/projects/(\d+)/dashboard")
def r_dashboard(svc, q, b, pid):
    p = svc.get_project(pid)
    cid = svc.latest_crawl_id(pid)
    crawl = svc.crawl_light(cid) if cid else None
    prev = svc.db.scalar("SELECT id FROM crawls WHERE project_id=? AND kind='site' AND state IN ('done','stopped') AND id<? "
                         "ORDER BY id DESC LIMIT 1", (pid, cid)) if cid else None
    open_counts = {r["severity"]: r["n"] for r in svc.db.query(
        "SELECT severity, COUNT(*) n FROM issues WHERE project_id=? AND status IN ('open','in_progress') GROUP BY severity", (pid,))}
    top = svc.db.query("SELECT code, name, severity, category, COUNT(*) n FROM issues WHERE project_id=? AND status IN ('open','in_progress') "
                       "GROUP BY code ORDER BY CASE severity WHEN 'critical' THEN 0 WHEN 'warning' THEN 1 WHEN 'notice' THEN 2 ELSE 3 END, n DESC LIMIT 8", (pid,))
    return {"project": p, "crawl": crawl, "previous_scores": svc.crawl(prev).get("scores") if prev else None,
            "open_issues": open_counts, "top_issues": top, "history": svc.list_crawls(pid, "site")[:12],
            "alerts": svc.alerts(pid, unread_only=True)[:10],
            "running": [cid2 for cid2 in svc.running if svc.db.scalar("SELECT project_id FROM crawls WHERE id=?", (cid2,)) == pid],
            "pagespeed": svc.list_pagespeed(pid)[:2]}


@route("POST", r"/api/crawls/(\d+)/stop")
def r_crawl_stop(svc, q, b, cid):
    return {"stopped": svc.stop_crawl(cid)}


@route("GET", r"/api/crawls/(\d+)")
def r_crawl(svc, q, b, cid):
    return svc.crawl_light(cid)


@route("GET", r"/api/crawls/(\d+)/pages")
def r_pages(svc, q, b, cid):
    return svc.list_pages(cid, q)


@route("GET", r"/api/crawls/(\d+)/page")
def r_page(svc, q, b, cid):
    return svc.page_detail(cid, q.get("url", ""))


@route("GET", r"/api/crawls/(\d+)/section/(\w+)")
def r_section(svc, q, b, cid, section):
    return svc.crawl_section(cid, section)


@route("GET", r"/api/crawls/(\d+)/keywords")
def r_site_kw(svc, q, b, cid):
    return svc.site_keywords(cid)


@route("GET", r"/api/crawls/compare")
def r_compare(svc, q, b):
    return svc.compare(int(q["a"]), int(q["b"]), "path" if q.get("map") == "path" else None)


@route("GET", r"/api/crawls/(\d+)/report\.html")
def r_report(svc, q, b, cid):
    return build_report(svc, cid), "text/html; charset=utf-8", (f"seo-report-crawl-{cid}.html" if q.get("download") else None)


@route("GET", r"/api/crawls/(\d+)/export/(\w+)\.csv")
def r_export(svc, q, b, cid, what):
    return svc.export_csv(cid, what), "text/csv; charset=utf-8", f"crawl-{cid}-{what}.csv"


@route("GET", r"/api/crawls/(\d+)/export\.json")
def r_export_json(svc, q, b, cid):
    return svc.export_json(cid), "application/json; charset=utf-8", f"crawl-{cid}.json"


@route("GET", r"/api/projects/(\d+)/issues")
def r_issues(svc, q, b, pid):
    return svc.list_issues(pid, q)


@route("PATCH", r"/api/issues/(\d+)")
def r_issue_update(svc, q, b, iid):
    return svc.update_issue(iid, b)


@route("POST", r"/api/projects/(\d+)/issues/bulk")
def r_issue_bulk(svc, q, b, pid):
    return svc.bulk_update_issues(pid, b)


@route("PUT", r"/api/projects/(\d+)/overrides")
def r_override(svc, q, b, pid):
    svc.set_override(pid, b.get("url", ""), b.get("category", ""))
    return {"ok": True}


@route("POST", r"/api/projects/(\d+)/keywords/research")
def r_kw_research(svc, q, b, pid):
    return svc.keyword_research(pid, b)


@route("GET", r"/api/projects/(\d+)/keywords")
def r_kw_list(svc, q, b, pid):
    return svc.list_keywords(pid, q)


@route("POST", r"/api/projects/(\d+)/keywords")
def r_kw_save(svc, q, b, pid):
    return svc.save_keywords(pid, b.get("keywords") or [], b.get("list_name", ""))


@route("POST", r"/api/projects/(\d+)/keywords/import")
def r_kw_import(svc, q, b, pid):
    return svc.import_keywords_csv(pid, b.get("csv", ""), b.get("list_name", ""))


@route("POST", r"/api/projects/(\d+)/keywords/delete")
def r_kw_delete(svc, q, b, pid):
    svc.delete_keywords(pid, b.get("ids") or [])
    return {"ok": True}


@route("GET", r"/api/projects/(\d+)/keywords/export\.csv")
def r_kw_export(svc, q, b, pid):
    return svc.keywords_csv(pid), "text/csv; charset=utf-8", f"project-{pid}-keywords.csv"


@route("PATCH", r"/api/keywords/(\d+)")
def r_kw_update(svc, q, b, kid):
    return svc.update_keyword(kid, b)


@route("GET", r"/api/projects/(\d+)/competitors")
def r_comp(svc, q, b, pid):
    return svc.competitor_overview(pid)


@route("POST", r"/api/projects/(\d+)/competitors/crawl")
def r_comp_crawl(svc, q, b, pid):
    from .urls import normalize_url
    dom = (b.get("domain") or "").strip()
    url = normalize_url(dom if "://" in dom else "https://" + dom)
    if not url:
        raise ValueError("Enter a valid competitor domain")
    return {"crawl_id": svc.start_crawl(pid, {"max_pages": int(b.get("max_pages") or 300)}, kind="competitor", target_url=url)}


@route("POST", r"/api/projects/(\d+)/pagespeed")
def r_ps(svc, q, b, pid):
    url = (b.get("url") or "").strip()
    if not url.startswith(("http://", "https://")):
        raise ValueError("Enter a full URL starting with http:// or https://")
    return svc.run_pagespeed(pid, url, b.get("strategy", "mobile"))


@route("GET", r"/api/projects/(\d+)/pagespeed")
def r_ps_list(svc, q, b, pid):
    return svc.list_pagespeed(pid)


@route("GET", r"/api/projects/(\d+)/alerts")
def r_alerts(svc, q, b, pid):
    return svc.alerts(pid)


@route("POST", r"/api/projects/(\d+)/alerts/read")
def r_alerts_read(svc, q, b, pid):
    svc.mark_alerts_read(pid)
    return {"ok": True}


@route("POST", r"/api/render-check")
def r_render(svc, q, b):
    from .render import render_check
    from .http import host_is_public
    url = (b.get("url") or "").strip()
    if not url.startswith(("http://", "https://")):
        raise ValueError("Enter a full URL")
    if not svc.private_allowed():
        ok, why = host_is_public(urlparse(url).hostname)
        if not ok:
            raise ValueError(f"Blocked for safety: {why}")
    return render_check(url, mobile=bool(b.get("mobile")))


def serve(svc, port=8765, host="127.0.0.1"):
    server = ThreadingHTTPServer((host, port), make_handler(svc))
    svc.port = server.server_address[1]
    return server


@route("GET", r"/api/schema/template")
def r_schema_template(svc, q, b):
    from .schema import RULES, suggested_jsonld
    t = q.get("type", "Organization")
    return {"type": t, "jsonld": suggested_jsonld(t), "known_types": sorted(RULES)}



# ---------------------------------------------------------------- knowledge library
@route("GET", r"/api/knowledge")
def r_kb(svc, q, b):
    return svc.kb.overview()


@route("GET", r"/api/knowledge/ask")
def r_kb_ask(svc, q, b):
    return svc.kb.ask(q.get("q", ""), include_unreviewed=q.get("unreviewed") == "1")


@route("GET", r"/api/knowledge/search")
def r_kb_search(svc, q, b):
    return svc.kb.search(q.get("q", ""), limit=int(q.get("limit", 20)), include_unreviewed=q.get("unreviewed") == "1")


@route("GET", r"/api/knowledge/categories/([a-z_]+)")
def r_kb_cat(svc, q, b, slug):
    return svc.kb.category(slug)


@route("GET", r"/api/knowledge/documents")
def r_kb_docs(svc, q, b):
    return svc.kb.documents(q)


@route("GET", r"/api/knowledge/documents/(\d+)")
def r_kb_doc(svc, q, b, did):
    return svc.kb.document(did)


@route("POST", r"/api/knowledge/documents/(\d+)/review")
def r_kb_review(svc, q, b, did):
    return svc.kb.review(did, b.get("action", ""), b.get("note", ""))


@route("DELETE", r"/api/knowledge/documents/(\d+)")
def r_kb_delete(svc, q, b, did):
    svc.kb.delete_document(did)
    return {"ok": True}


@route("POST", r"/api/knowledge/documents/(\d+)/reimport")
def r_kb_reimport(svc, q, b, did):
    d = svc.kb.document(did)
    if not (d["url"] or "").startswith("http"):
        raise ValueError("Only documents imported from a web address can be re-imported")
    return svc.kb.import_url(d["url"], svc.kb_fetcher(), category=d["category"])


@route("POST", r"/api/knowledge/import/url")
def r_kb_import_url(svc, q, b):
    url = (b.get("url") or "").strip()
    if not url.startswith(("http://", "https://")):
        raise ValueError("Enter a full URL starting with https://")
    return svc.kb.import_url(url, svc.kb_fetcher(), category=b.get("category") or None)


@route("POST", r"/api/knowledge/import/file")
def r_kb_import_file(svc, q, b):
    import base64
    try:
        data = base64.b64decode(b.get("data_base64") or "")
    except Exception:
        raise ValueError("File data must be base64 encoded")
    if not data:
        raise ValueError("The file is empty")
    return svc.kb.import_file(b.get("filename") or "upload.txt", data, category=b.get("category") or None)


@route("POST", r"/api/knowledge/manual")
def r_kb_manual(svc, q, b):
    return svc.kb.add_manual(b)


@route("GET", r"/api/knowledge/rules")
def r_kb_rules(svc, q, b):
    return svc.kb.rules()


@route("GET", r"/api/knowledge/rules/([a-z0-9_]+)")
def r_kb_rule(svc, q, b, code):
    return svc.kb.rule(code)


@route("GET", r"/api/knowledge/ranking-systems")
def r_kb_rank(svc, q, b):
    return svc.kb.ranking_systems()


@route("GET", r"/api/knowledge/sources")
def r_kb_sources(svc, q, b):
    return svc.kb.sources()


@route("GET", r"/api/knowledge/jobs")
def r_kb_jobs(svc, q, b):
    return svc.kb.import_jobs()


@route("GET", r"/api/knowledge/updates")
def r_kb_updates(svc, q, b):
    return svc.kb.changes()


@route("POST", r"/api/knowledge/updates/check")
def r_kb_updates_check(svc, q, b):
    return svc.kb.check_updates(svc.kb_fetcher(), b.get("feed_url") or "https://developers.google.com/search/updates/search_docs_updates.rss")


@route("POST", r"/api/knowledge/updates/(\d+)")
def r_kb_update_mark(svc, q, b, cid):
    svc.kb.mark_change(cid, b.get("status", "reviewed"))
    return {"ok": True}


@route("GET", r"/api/crawls/(\d+)/diagnose")
def r_diagnose(svc, q, b, cid):
    from .diagnose import diagnose
    url = (q.get("url") or "").strip()
    if not url:
        raise ValueError("Enter the page URL to diagnose")
    if "://" not in url:
        crawl = svc.crawl(cid)
        base = (crawl.get("meta") or {}).get("start_url") or svc.get_project(crawl["project_id"])["url"]
        from urllib.parse import urljoin
        url = urljoin(base, url)
    from .urls import normalize_url
    return diagnose(svc, cid, normalize_url(url) or url, q.get("keyword"))



# ---------------------------------------------------------------- list mode, custom extraction, sitemap generator
@route("POST", r"/api/projects/(\d+)/list-crawl")
def r_list_crawl(svc, q, b, pid):
    urls = b.get("urls") or []
    if isinstance(urls, str):
        urls = urls.splitlines()
    return {"crawl_id": svc.start_crawl(pid, {"extra_urls": urls}, kind="list")}


@route("GET", r"/api/crawls/(\d+)/list-results")
def r_list_results(svc, q, b, cid):
    return svc.list_results(cid)


@route("GET", r"/api/crawls/(\d+)/custom")
def r_custom(svc, q, b, cid):
    return svc.custom_results(cid, q.get("rule"), q.get("only"))


@route("GET", r"/api/crawls/(\d+)/sitemap\.xml")
def r_sitemap(svc, q, b, cid):
    from urllib.parse import urlparse
    part = int(q["part"]) if q.get("part", "").isdigit() else None
    c = svc.crawl(cid)
    start = (c.get("meta") or {}).get("start_url") or svc.get_project(c["project_id"])["url"]
    origin = "{0.scheme}://{0.netloc}".format(urlparse(start))
    xml = svc.sitemap_xml(cid, part, index_base=origin, images=q.get("images") == "1")
    name = f"sitemap-{part}.xml" if part else ("sitemap_index.xml" if "<sitemapindex" in xml else "sitemap.xml")
    return xml, "application/xml; charset=utf-8", name


@route("GET", r"/api/crawls/(\d+)/sitemap-info")
def r_sitemap_info(svc, q, b, cid):
    urls = svc.sitemap_urls(cid)
    return {"url_count": len(urls), "with_lastmod": sum(1 for _, lm in urls if lm), "files": max(1, -(-len(urls) // 50000)),
            "sample": [u for u, _ in urls[:10]]}



# ---------------------------------------------------------------- Google Search Console (read-only)
@route("GET", r"/api/gsc/status")
def r_gsc_status(svc, q, b):
    return svc.gsc.status()


@route("PUT", r"/api/gsc/client")
def r_gsc_client(svc, q, b):
    return svc.gsc.save_client(b.get("client_json") or "")


@route("POST", r"/api/gsc/connect")
def r_gsc_connect(svc, q, b):
    return svc.gsc.auth_start(svc.gsc_redirect_uri(), b.get("features") or ["search_console"])


@route("GET", r"/api/gsc/callback")
def r_gsc_callback(svc, q, b):
    import html as _h
    try:
        svc.gsc.auth_callback(q.get("code", ""), q.get("state", ""), q.get("error"))
        title, msg = "Search Console connected", "You can close this tab and go back to SiteCrawler."
    except ValueError as e:
        title, msg = "Connection failed", str(e)
    page = (f"<!doctype html><meta charset='utf-8'><title>{_h.escape(title)}</title><body style='font:16px system-ui;padding:40px;"
            f"background:#10161c;color:#e4e9ee'><h1>{_h.escape(title)}</h1><p>{_h.escape(msg)}</p><p><a style='color:#5ce1c6' "
            f"href='/#/searchconsole'>Back to SiteCrawler</a></p></body>")
    return page, "text/html; charset=utf-8"


@route("POST", r"/api/gsc/disconnect")
def r_gsc_disconnect(svc, q, b):
    return svc.gsc.disconnect()


@route("GET", r"/api/gsc/sites")
def r_gsc_sites(svc, q, b):
    return svc.gsc.sites()


@route("GET", r"/api/projects/(\d+)/gsc")
def r_gsc_project(svc, q, b, pid):
    svc.get_project(pid)
    return {"status": svc.gsc.status(), "property": svc.db.get_setting(f"gsc_property_{pid}")}


@route("PUT", r"/api/projects/(\d+)/gsc-property")
def r_gsc_property(svc, q, b, pid):
    svc.get_project(pid)
    site = (b.get("site_url") or "").strip()
    if site and site not in [s["site_url"] for s in svc.gsc.sites()]:
        raise ValueError("That property isn't in your Search Console account")
    svc.db.set_setting(f"gsc_property_{pid}", site or None)
    return {"property": site or None}


_SITES_CACHE = {"at": 0, "sites": []}


def _allowed_sites(svc):
    import time as _t
    if _t.time() - _SITES_CACHE["at"] > 600:
        _SITES_CACHE.update(at=_t.time(), sites=[x["site_url"] for x in svc.gsc.sites()])
    return _SITES_CACHE["sites"]


def _prop(svc, pid, site=None):
    """The property to read: one chosen on screen for this request (any site in your Search Console list),
    otherwise the project's default."""
    site = (site or "").strip()
    if site:
        if site not in _allowed_sites(svc):
            _SITES_CACHE["at"] = 0  # maybe newly added: refresh once
            if site not in _allowed_sites(svc):
                raise ValueError("That property isn't in your Search Console account")
        return site
    p = svc.db.get_setting(f"gsc_property_{pid}")
    if not p:
        raise ValueError("Choose a Search Console property")
    return p


@route("GET", r"/api/projects/(\d+)/gsc/performance")
def r_gsc_perf(svc, q, b, pid):
    dim = q.get("dim") if q.get("dim") in ("page", "query") else "page"
    days = int(q.get("days", 28)) if str(q.get("days", "28")).isdigit() else 28
    return svc.gsc.query(_prop(svc, pid, q.get("site")), min(max(days, 7), 480), (dim,))


@route("GET", r"/api/projects/(\d+)/gsc/opportunities")
def r_gsc_opps(svc, q, b, pid):
    days = int(q.get("days", 28)) if str(q.get("days", "28")).isdigit() else 28
    return svc.gsc.opportunities(_prop(svc, pid, q.get("site")), min(max(days, 7), 480))


@route("POST", r"/api/projects/(\d+)/gsc/inspect")
def r_gsc_inspect(svc, q, b, pid):
    url = (b.get("url") or "").strip()
    if not url.startswith(("http://", "https://")):
        raise ValueError("Enter a full URL")
    return svc.gsc.inspect(_prop(svc, pid, b.get("site")), url)



# ---------------------------------------------------------------- speed test engines
@route("GET", r"/api/speed/status")
def r_speed_status(svc, q, b):
    return svc.speed_status()


@route("POST", r"/api/lighthouse/install")
def r_lh_install(svc, q, b):
    from .lighthouse import install_async
    install_async()
    return svc.speed_status()



# ---------------------------------------------------------------- stored source, anchor text
@route("GET", r"/api/crawls/(\d+)/source")
def r_source(svc, q, b, cid):
    # served as plain text with nosniff, so the crawled page's code can never run inside the app
    return svc.page_source(cid, q.get("url", ""), rendered=q.get("rendered") == "1"), "text/plain; charset=utf-8"


@route("GET", r"/api/crawls/(\d+)/anchors")
def r_anchors(svc, q, b, cid):
    return svc.anchor_report(cid, q.get("position") or None, q.get("q") or None)



# ---------------------------------------------------------------- batch 2: segments, structure, migrations, Excel
@route("GET", r"/api/projects/(\d+)/segments")
def r_segments_get(svc, q, b, pid):
    svc.get_project(pid)
    return svc.get_segments(pid)


@route("PUT", r"/api/projects/(\d+)/segments")
def r_segments_put(svc, q, b, pid):
    return svc.save_segments(pid, b.get("segments") or [])


@route("GET", r"/api/crawls/(\d+)/segments")
def r_segment_summary(svc, q, b, cid):
    return svc.segment_summary(svc.crawl(cid)["project_id"], cid)


@route("GET", r"/api/crawls/(\d+)/structure")
def r_structure(svc, q, b, cid):
    from . import structure
    svc.crawl(cid)
    mode = q.get("mode", "tree")
    if mode == "directory":
        return structure.directory_tree(svc, cid)
    if mode == "graph":
        return structure.link_graph(svc, cid, min(800, int(q.get("limit", 400))))
    return structure.crawl_tree(svc, cid, min(2000, int(q.get("limit", 800))))


@route("GET", r"/api/crawls/all")
def r_all_crawls(svc, q, b):
    return svc.db.query("SELECT c.id, c.kind, c.state, c.finished_at, c.project_id, p.name project FROM crawls c JOIN projects p ON p.id=c.project_id "
                        "WHERE c.state IN ('done','stopped') AND c.kind IN ('site','list') ORDER BY c.id DESC LIMIT 200")


@route("GET", r"/api/redirect-suggestions")
def r_redirect_suggestions(svc, q, b):
    res = svc.redirect_suggestions(int(q["old"]), int(q["new"]), "path" if q.get("map", "path") == "path" else None)
    if q.get("format") == "csv":
        import csv, io
        buf = io.StringIO()
        w = csv.writer(buf)
        w.writerow(["old_url", "suggested_new_url", "score", "method"])
        for r in res["suggestions"]:
            w.writerow([r["old_url"], r["suggested_url"] or "", r["score"], r["method"]])
        return buf.getvalue(), "text/csv; charset=utf-8", f"redirect-suggestions-{q['old']}-to-{q['new']}.csv"
    return res


@route("GET", r"/api/crawls/(\d+)/export\.xlsx")
def r_xlsx(svc, q, b, cid):
    return svc.export_xlsx(cid), "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", f"sitecrawler-crawl-{cid}.xlsx"



# ---------------------------------------------------------------- batch 3: bulk speed tests, screenshots
@route("POST", r"/api/projects/(\d+)/speed/bulk")
def r_bulk_speed(svc, q, b, pid):
    return svc.start_bulk_speed(pid, b.get("strategy", "mobile"), b.get("limit", 50), b.get("segment") or None)


@route("GET", r"/api/projects/(\d+)/speed/bulk")
def r_bulk_speed_status(svc, q, b, pid):
    svc.get_project(pid)
    return svc.bulk_speed_status(pid)


@route("POST", r"/api/projects/(\d+)/speed/bulk/stop")
def r_bulk_speed_stop(svc, q, b, pid):
    return svc.stop_bulk_speed(pid)


@route("GET", r"/api/crawls/(\d+)/screenshot")
def r_screenshot(svc, q, b, cid):
    return svc.screenshot(cid, q.get("url", "")), "image/jpeg"



# ---------------------------------------------------------------- batch 4: Analytics, orphans, Sheets, email
@route("GET", r"/api/ga/properties")
def r_ga_props(svc, q, b):
    return svc.gsc.ga_properties()


@route("GET", r"/api/projects/(\d+)/ga")
def r_ga_project(svc, q, b, pid):
    svc.get_project(pid)
    return {"status": svc.gsc.status(), "property": svc.db.get_setting(f"ga4_property_{pid}")}


@route("PUT", r"/api/projects/(\d+)/ga-property")
def r_ga_property(svc, q, b, pid):
    svc.get_project(pid)
    prop = (b.get("property") or "").strip()
    if prop and prop not in [p["property"] for p in svc.gsc.ga_properties()]:
        raise ValueError("That property isn't in your Google Analytics account")
    svc.db.set_setting(f"ga4_property_{pid}", prop or None)
    return {"property": prop or None}


@route("GET", r"/api/projects/(\d+)/analytics")
def r_analytics(svc, q, b, pid):
    days = int(q.get("days", 28)) if str(q.get("days", "28")).isdigit() else 28
    return svc.analytics_report(pid, min(max(days, 7), 365))


@route("GET", r"/api/projects/(\d+)/orphans")
def r_orphans(svc, q, b, pid):
    sources = [s for s in (q.get("sources") or "gsc,ga").split(",") if s in ("gsc", "ga")]
    return svc.orphan_report(pid, None, sources)


@route("POST", r"/api/crawls/(\d+)/export/sheets")
def r_export_sheets(svc, q, b, cid):
    return svc.export_google_sheets(cid)


@route("GET", r"/api/email/settings")
def r_email_get(svc, q, b):
    return svc.email_settings()


@route("PUT", r"/api/email/settings")
def r_email_put(svc, q, b):
    return svc.save_email_settings(b)


@route("POST", r"/api/email/test")
def r_email_test(svc, q, b):
    return svc.send_test_email(b.get("to"))


@route("POST", r"/api/crawls/(\d+)/email")
def r_email_report(svc, q, b, cid):
    return svc.send_crawl_report(svc.crawl(cid)["project_id"], cid, b.get("to"))



@route("GET", r"/api/crawls/(\d+)/ngrams")
def r_ngrams(svc, q, b, cid):
    return svc.ngrams(cid, q.get("n", 2), q.get("url") or None, q.get("segment") or None)



# ---------------------------------------------------------------- technology detection
@route("GET", r"/api/crawls/(\d+)/technologies")
def r_technologies(svc, q, b, cid):
    svc.crawl(cid)
    return svc.technologies(cid)


@route("POST", r"/api/tech-check")
def r_tech_check(svc, q, b):
    return svc.tech_check(b.get("url") or "", bool(b.get("render")))



@route("GET", r"/api/crawls/(\d+)/anchors/links")
def r_anchor_links(svc, q, b, cid):
    return svc.anchor_links(cid, q.get("anchor", ""))



@route("GET", r"/api/crawls/(\d+)/path")
def r_link_path(svc, q, b, cid):
    return svc.link_path(cid, q.get("url", ""))


@route("GET", r"/api/crawls/(\d+)/depth-chart")
def r_depth_chart(svc, q, b, cid):
    return svc.depth_chart(cid)



@route("PUT", r"/api/projects/(\d+)/custom-rules")
def r_custom_rules_put(svc, q, b, pid):
    return svc.save_custom_rules(pid, b.get("rules") or [])


@route("POST", r"/api/crawls/(\d+)/custom/run")
def r_custom_run(svc, q, b, cid):
    return svc.run_custom_rules(cid)



@route("POST", r"/api/projects/(\d+)/competitors/speed")
def r_comp_speed(svc, q, b, pid):
    return svc.test_competitor_speed(pid)


@route("GET", r"/api/projects/(\d+)/competitors/speed")
def r_comp_speed_status(svc, q, b, pid):
    return svc.speed_jobs.get(f"comp{pid}") or {"state": "idle"}


@route("GET", r"/api/compare-pages")
def r_compare_pages(svc, q, b):
    return svc.compare_pages(int(q["a"]), q["url_a"], int(q["b"]), q["url_b"])



@route("GET", r"/api/projects/(\d+)/targeting")
def r_targeting(svc, q, b, pid):
    """Keyword targeting for a crawl (a competitor's or your own); competitor results are compared with your latest crawl."""
    from . import targeting
    svc.get_project(pid)
    mine = svc.latest_crawl_id(pid)
    all_comps = q.get("crawl") == "all"
    if all_comps:
        ov = svc.competitor_overview(pid)
        comp_cids = [(c["domain"], c["crawl"]["id"]) for c in ov["competitors"] if c.get("crawl") and c["crawl"]["state"] in ("done", "stopped")]
        if not comp_cids:
            raise ValueError("Crawl a competitor first")
    else:
        cid = int(q.get("crawl") or mine or 0)
        c = svc.crawl(cid)
        if c["project_id"] != pid:
            raise ValueError("That crawl belongs to another project")
        if cid == mine:
            res = targeting.analyse(svc, cid)
            res["is_own_site"] = True
            res["page_keywords"] = targeting.page_main_keywords(res)
            return res
    gsc_rows, gsc_note = None, None
    prop = svc.db.get_setting(f"gsc_property_{pid}")
    if prop and svc.gsc.status().get("features", {}).get("search_console"):
        try:
            gsc_rows = svc.gsc.query(prop, 28, ("query",), row_limit=5000)["rows"]
        except ValueError as e:
            gsc_note = str(e)
    if all_comps:
        res = targeting.compare_all(svc, comp_cids, mine, gsc_rows)
        res["page_keywords"] = []
        res["competitors"] = [d for d, _ in comp_cids]
    else:
        res = targeting.compare(svc, cid, mine, gsc_rows)
        res["page_keywords"] = targeting.page_main_keywords(res)
    targeting.enrich(svc, res["keywords"], mine)
    res.update(is_own_site=False, gsc=bool(gsc_rows), gsc_note=gsc_note, all_competitors=all_comps)
    return res



@route("GET", r"/api/crawls/(\d+)/geo-local")
def r_geo_local(svc, q, b, cid):
    return svc.geo_local_report(cid)
