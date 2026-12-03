"""Google Search Console integration (read-only).

OAuth 2.0 for installed/desktop apps with the loopback redirect (http://127.0.0.1:<port>/api/gsc/callback),
PKCE (S256) and a single-use state token. Scope: webmasters.readonly.

The user supplies their own OAuth client (Google Cloud Console -> Credentials -> OAuth client ID -> Desktop app).
Tokens are stored in the local SQLite database on the user's computer.
"""
import base64
import hashlib
import json
import re
import secrets
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import date, timedelta

SCOPE = "https://www.googleapis.com/auth/webmasters.readonly"
# Permissions the user can choose. Each is read-only or the narrowest available:
# drive.file only allows working with spreadsheets SiteCrawler itself creates (no access to other files).
FEATURE_SCOPES = {
    "search_console": "https://www.googleapis.com/auth/webmasters.readonly",
    "analytics": "https://www.googleapis.com/auth/analytics.readonly",
    "sheets": "https://www.googleapis.com/auth/drive.file",
}
DEFAULT_ENDPOINTS = {
    "auth_url": "https://accounts.google.com/o/oauth2/v2/auth",
    "token_url": "https://oauth2.googleapis.com/token",
    "revoke_url": "https://oauth2.googleapis.com/revoke",
    "api_base": "https://www.googleapis.com/webmasters/v3",
    "inspect_url": "https://searchconsole.googleapis.com/v1/urlInspection/index:inspect",
    "ga_admin": "https://analyticsadmin.googleapis.com/v1beta",
    "ga_data": "https://analyticsdata.googleapis.com/v1beta",
    "sheets_api": "https://sheets.googleapis.com/v4",
}
STATE_TTL = 600
CACHE_TTL = 86400

CACHE_SCHEMA = "CREATE TABLE IF NOT EXISTS gsc_cache(key TEXT PRIMARY KEY, data TEXT, at REAL)"


class GSCError(ValueError):
    pass


class SearchConsole:
    def __init__(self, db):
        self.db = db
        with db.lock:
            db.conn.execute(CACHE_SCHEMA)
            db.conn.commit()

    # ------------------------------------------------------------------ configuration
    @property
    def ep(self):
        e = dict(DEFAULT_ENDPOINTS)
        e.update(self.db.get_setting("gsc_endpoints", {}) or {})  # overridable for testing
        return e

    def save_client(self, raw):
        """Accepts the JSON downloaded from Google Cloud ({"installed": {...}}) or {"client_id", "client_secret"}."""
        try:
            data = json.loads(raw) if isinstance(raw, str) else (raw or {})
        except ValueError:
            raise GSCError("That isn't valid JSON. Paste the whole file downloaded from Google Cloud.")
        c = data.get("installed") or data.get("web") or data
        cid, secret = (c.get("client_id") or "").strip(), (c.get("client_secret") or "").strip()
        if not cid.endswith(".apps.googleusercontent.com") or not secret:
            raise GSCError("The JSON needs a client_id ending in .apps.googleusercontent.com and a client_secret.")
        server = bool(getattr(self, "server_redirect", None))
        if "web" in data and not server:
            raise GSCError("This is a 'Web application' client. On your own computer, create a 'Desktop app' OAuth client instead.")
        if "installed" in data and server:
            raise GSCError("On a server, create a 'Web application' OAuth client with this authorised redirect URI: " + self.server_redirect)
        if "web" in data and server and data["web"].get("redirect_uris") and self.server_redirect not in data["web"]["redirect_uris"]:
            raise GSCError("Add this exact authorised redirect URI to the Web application client in Google Cloud, then download the JSON again: "
                           + self.server_redirect)
        self.db.set_setting("gsc_client", {"client_id": cid, "client_secret": secret})
        return self.status()

    def status(self):
        client = self.db.get_setting("gsc_client")
        tok = self.db.get_setting("gsc_token") or {}
        granted = tok.get("scopes")
        if granted is None and tok.get("refresh_token"):
            granted = [FEATURE_SCOPES["search_console"]]  # connections made before permissions could be chosen
        granted = granted or []
        return {"client_configured": bool(client), "connected": bool(tok.get("refresh_token")),
                "client_id_hint": (client or {}).get("client_id", "")[:12] + "…" if client else None,
                "connected_at": tok.get("connected_at"),
                "features": {f: sc in granted for f, sc in FEATURE_SCOPES.items()},
                "server_redirect": getattr(self, "server_redirect", None)}

    def require(self, feature):
        st = self.status()
        if not st["connected"]:
            raise GSCError("Google isn't connected. Connect it in Settings → Google.")
        if not st["features"].get(feature):
            raise GSCError(f"Google access for {feature.replace('_', ' ').title()} wasn't granted. In Settings → Google, tick it and click Connect again.")

    # ------------------------------------------------------------------ OAuth
    def auth_start(self, redirect_uri, features=None):
        features = [f for f in (features or ["search_console"]) if f in FEATURE_SCOPES] or ["search_console"]
        client = self.db.get_setting("gsc_client")
        if not client:
            raise GSCError("Add your Google OAuth client first (Settings → Search Console).")
        verifier = secrets.token_urlsafe(64)
        challenge = base64.urlsafe_b64encode(hashlib.sha256(verifier.encode()).digest()).rstrip(b"=").decode()
        state = secrets.token_urlsafe(24)
        self.db.set_setting("gsc_state", {"state": state, "verifier": verifier, "redirect_uri": redirect_uri, "at": time.time()})
        q = {"client_id": client["client_id"], "redirect_uri": redirect_uri, "response_type": "code",
             "scope": " ".join(FEATURE_SCOPES[f] for f in features), "include_granted_scopes": "true",
             "access_type": "offline", "prompt": "consent", "state": state, "code_challenge": challenge,
             "code_challenge_method": "S256"}
        return {"auth_url": f"{self.ep['auth_url']}?{urllib.parse.urlencode(q)}"}

    def auth_callback(self, code, state, error=None):
        saved = self.db.get_setting("gsc_state") or {}
        self.db.set_setting("gsc_state", {})  # single use
        if error:
            raise GSCError(f"Google returned: {error}")
        if not saved or not state or not secrets.compare_digest(str(saved.get("state", "")), str(state)):
            raise GSCError("This sign-in link isn't valid (state mismatch). Start the connection again from Settings.")
        if time.time() - saved.get("at", 0) > STATE_TTL:
            raise GSCError("The sign-in took too long. Start the connection again.")
        client = self.db.get_setting("gsc_client") or {}
        tok = self._token_request({"code": code, "client_id": client.get("client_id"), "client_secret": client.get("client_secret"),
                                   "redirect_uri": saved["redirect_uri"], "grant_type": "authorization_code",
                                   "code_verifier": saved["verifier"]})
        if not tok.get("refresh_token"):
            raise GSCError("Google didn't return a refresh token. Remove SiteCrawler's access in your Google account and connect again.")
        self.db.set_setting("gsc_token", {"refresh_token": tok["refresh_token"], "access_token": tok.get("access_token"),
                                          "scopes": (tok.get("scope") or SCOPE).split(),
                                          "expires_at": time.time() + int(tok.get("expires_in", 3600)) - 60, "connected_at": time.time()})
        return self.status()

    def disconnect(self):
        tok = self.db.get_setting("gsc_token") or {}
        if tok.get("refresh_token"):
            try:
                self._post_form(self.ep["revoke_url"], {"token": tok["refresh_token"]})
            except Exception:
                pass  # revoking is best effort; local token is removed either way
        self.db.set_setting("gsc_token", {})
        with self.db.lock:
            self.db.conn.execute("DELETE FROM gsc_cache")
            self.db.conn.commit()
        return self.status()

    def _access_token(self):
        tok = self.db.get_setting("gsc_token") or {}
        if not tok.get("refresh_token"):
            raise GSCError("Search Console isn't connected.")
        if tok.get("access_token") and time.time() < tok.get("expires_at", 0):
            return tok["access_token"]
        client = self.db.get_setting("gsc_client") or {}
        new = self._token_request({"refresh_token": tok["refresh_token"], "client_id": client.get("client_id"),
                                   "client_secret": client.get("client_secret"), "grant_type": "refresh_token"})
        tok.update(access_token=new["access_token"], expires_at=time.time() + int(new.get("expires_in", 3600)) - 60)
        self.db.set_setting("gsc_token", tok)
        return tok["access_token"]

    def _token_request(self, form):
        try:
            return self._post_form(self.ep["token_url"], form)
        except urllib.error.HTTPError as e:
            try:
                msg = json.loads(e.read().decode()).get("error_description") or ""
            except Exception:
                msg = ""
            if e.code in (400, 401) and form.get("grant_type") == "refresh_token":
                self.db.set_setting("gsc_token", {})
                raise GSCError("Google rejected the saved sign-in (it may have been revoked). Connect Search Console again.")
            raise GSCError(f"Google sign-in failed (HTTP {e.code}). {msg}".strip())

    @staticmethod
    def _post_form(url, form):
        req = urllib.request.Request(url, data=urllib.parse.urlencode(form).encode(), method="POST",
                                     headers={"Content-Type": "application/x-www-form-urlencoded"})
        with urllib.request.urlopen(req, timeout=30) as r:
            return json.loads(r.read().decode() or "{}")

    def _api(self, method, url, body=None):
        req = urllib.request.Request(url, method=method, data=json.dumps(body).encode() if body is not None else None,
                                     headers={"Authorization": f"Bearer {self._access_token()}", "Content-Type": "application/json"})
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                return json.loads(r.read().decode() or "{}")
        except urllib.error.HTTPError as e:
            try:
                msg = json.loads(e.read().decode()).get("error", {}).get("message", "")
            except Exception:
                msg = ""
            hint = " You may not have access to this property in Search Console." if e.code == 403 else ""
            raise GSCError(f"Search Console API error (HTTP {e.code}). {msg}{hint}".strip())
        except urllib.error.URLError as e:
            raise GSCError(f"Couldn't reach Google: {e.reason}")

    # ------------------------------------------------------------------ cache
    def _cached(self, key, fn, ttl=CACHE_TTL):
        row = self.db.one("SELECT data, at FROM gsc_cache WHERE key=?", (key,))
        if row and time.time() - row["at"] < ttl:
            d = json.loads(row["data"]) if isinstance(row["data"], str) else row["data"]
            d["_cached_at"] = row["at"]
            return d
        d = fn()
        self.db.execute("INSERT OR REPLACE INTO gsc_cache(key, data, at) VALUES(?,?,?)", (key, json.dumps(d), time.time()))
        d["_cached_at"] = time.time()
        return d

    # ------------------------------------------------------------------ data
    def sites(self):
        self.require("search_console")
        d = self._api("GET", f"{self.ep['api_base']}/sites")
        return sorted(({"site_url": s["siteUrl"], "permission": s.get("permissionLevel")} for s in d.get("siteEntry", [])
                       if s.get("permissionLevel") != "siteUnverifiedUser"), key=lambda s: s["site_url"])

    def query(self, site, days=28, dimensions=("page",), page=None, row_limit=1000):
        self.require("search_console")
        end = date.today() - timedelta(days=2)  # recent days are incomplete in Search Console
        start = end - timedelta(days=days - 1)
        body = {"startDate": start.isoformat(), "endDate": end.isoformat(), "dimensions": list(dimensions), "rowLimit": row_limit,
                "dataState": "final"}
        if page:
            body["dimensionFilterGroups"] = [{"filters": [{"dimension": "page", "operator": "equals", "expression": page}]}]
        key = f"q|{site}|{days}|{','.join(dimensions)}|{page or ''}|{row_limit}|{end}"

        def fetch():
            d = self._api("POST", f"{self.ep['api_base']}/sites/{urllib.parse.quote(site, safe='')}/searchAnalytics/query", body)
            rows = [{**{dim: r["keys"][i] for i, dim in enumerate(dimensions)}, "clicks": r.get("clicks", 0),
                     "impressions": r.get("impressions", 0), "ctr": round(100 * r.get("ctr", 0), 2),
                     "position": round(r.get("position", 0), 1)} for r in d.get("rows", [])]
            return {"start": start.isoformat(), "end": end.isoformat(), "rows": rows}
        return self._cached(key, fetch)

    def inspect(self, site, url):
        self.require("search_console")
        def fetch():
            d = self._api("POST", self.ep["inspect_url"], {"inspectionUrl": url, "siteUrl": site})
            r = (d.get("inspectionResult") or {}).get("indexStatusResult") or {}
            return {"verdict": r.get("verdict"), "coverage": r.get("coverageState"), "indexing_state": r.get("indexingState"),
                    "robots_txt": r.get("robotsTxtState"), "page_fetch": r.get("pageFetchState"),
                    "google_canonical": r.get("googleCanonical"), "user_canonical": r.get("userCanonical"),
                    "last_crawl": r.get("lastCrawlTime"), "crawled_as": r.get("crawledAs"),
                    "sitemaps": r.get("sitemap") or [], "referring_urls": (r.get("referringUrls") or [])[:10],
                    "link": (d.get("inspectionResult") or {}).get("inspectionResultLink")}
        return self._cached(f"i|{site}|{url}", fetch)

    def opportunities(self, site, days=28):
        """Striking-distance queries (positions 8-20) and low-CTR queries, from page+query data."""
        rows = self.query(site, days, ("page", "query"), row_limit=5000)["rows"]
        striking = sorted([r for r in rows if 8 <= r["position"] <= 20 and r["impressions"] >= 20],
                          key=lambda r: -r["impressions"])[:100]
        expected = lambda pos: 25 if pos <= 1.5 else 12 if pos <= 3 else 6 if pos <= 5 else 3 if pos <= 10 else 1
        low_ctr = sorted([dict(r, expected_ctr=expected(r["position"])) for r in rows
                          if r["position"] <= 10 and r["impressions"] >= 100 and r["ctr"] < expected(r["position"]) / 2],
                         key=lambda r: -r["impressions"])[:100]
        return {"striking_distance": striking, "low_ctr": low_ctr,
                "note": "Low CTR compares each query with a rough typical CTR for its position (a SiteCrawler heuristic, not Google data)."}


# ---------------------------------------------------------------------- Google Analytics 4 and Sheets
def _ga_props(self):
    self.require("analytics")
    d = self._api("GET", f"{self.ep['ga_admin']}/accountSummaries?pageSize=200")
    out = []
    for acc in d.get("accountSummaries", []):
        for p in acc.get("propertySummaries", []):
            out.append({"property": p["property"], "name": p.get("displayName", p["property"]), "account": acc.get("displayName", "")})
    return out


def _ga_pages(self, prop, days=28, limit=10000):
    """Per page path: views, sessions, users, engagement rate (%) and key events, from the GA4 Data API."""
    self.require("analytics")
    if not re.match(r"^properties/\d+$", prop or ""):
        raise GSCError("Choose a Google Analytics 4 property")
    body = {"dateRanges": [{"startDate": f"{int(days)}daysAgo", "endDate": "yesterday"}], "dimensions": [{"name": "pagePath"}],
            "metrics": [{"name": n} for n in ("screenPageViews", "sessions", "totalUsers", "engagementRate", "keyEvents")],
            "limit": int(limit), "orderBys": [{"metric": {"metricName": "screenPageViews"}, "desc": True}]}

    def fetch():
        d = self._api("POST", f"{self.ep['ga_data']}/{prop}:runReport", body)
        rows = []
        for r in d.get("rows", []):
            m = [x.get("value") for x in r.get("metricValues", [])]
            num = lambda v: float(v) if v not in (None, "") else 0.0
            rows.append({"path": r["dimensionValues"][0]["value"], "views": int(num(m[0])), "sessions": int(num(m[1])), "users": int(num(m[2])),
                         "engagement_rate": round(100 * num(m[3]), 1), "key_events": round(num(m[4]), 1)})
        return {"days": days, "rows": rows, "row_count": d.get("rowCount", len(rows))}
    return self._cached(f"ga|{prop}|{days}|{limit}", fetch)


def _sheets_export(self, title, sheets, max_rows=50000):
    """Create a new spreadsheet (drive.file: only files SiteCrawler creates) and fill one tab per sheet.
    valueInputOption RAW stores everything as entered, so text from crawled pages can't become formulas."""
    self.require("sheets")
    sheets = [(n[:90], rows[:max_rows]) for n, rows in sheets if rows]
    total = sum(len(r) * max((len(x) for x in r), default=0) for _, r in sheets)
    if total > 9_000_000:
        raise GSCError("Too much data for one Google Sheet (10 million cell limit). Export to Excel instead.")
    created = self._api("POST", f"{self.ep['sheets_api']}/spreadsheets",
                        {"properties": {"title": title}, "sheets": [{"properties": {"title": n}} for n, _ in sheets]})
    sid = created["spreadsheetId"]
    for name, rows in sheets:
        clean = [["" if v is None else v for v in row] for row in rows]
        for start in range(0, len(clean), 10000):
            self._api("POST", f"{self.ep['sheets_api']}/spreadsheets/{sid}/values:batchUpdate",
                      {"valueInputOption": "RAW", "data": [{"range": f"'{name}'!A{start + 1}", "values": clean[start:start + 10000]}]})
    return {"spreadsheet_id": sid, "url": created.get("spreadsheetUrl") or f"https://docs.google.com/spreadsheets/d/{sid}/edit",
            "sheets": [n for n, _ in sheets]}


SearchConsole.ga_properties = _ga_props
SearchConsole.ga_pages = _ga_pages
SearchConsole.sheets_export = _sheets_export


def property_for(svc, pid):
    return svc.db.get_setting(f"gsc_property_{pid}")
