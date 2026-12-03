"""Application service: orchestrates crawls, analysis, persistence, issue lifecycle, alerts and scheduling."""
import csv
import os
import io
import re
import json
import threading
import time
from collections import Counter, defaultdict
from urllib.parse import urlparse

from . import keywords as kwmod
from .analyzer import CATALOG, DEFAULT_SETTINGS, METHODOLOGY, analyze
from .crawler import DEFAULT_CONFIG, Crawler
from .db import dumps
from .segments import assign as seg_assign
from .urls import normalize_url, site_key, valid_host

ISSUE_STATUSES = ["open", "in_progress", "fixed", "verified", "ignored", "false_positive"]
SCHEDULES = {"daily": 86400, "weekly": 7 * 86400, "monthly": 30 * 86400}
KEYWORD_PAGE_CAP = 3000
PROJECT_FIELDS = ["name", "url", "description", "country", "city", "language", "search_engine", "industry",
                  "competitors", "keywords", "brand_terms", "crawl_config", "schedule", "alert_config",
                  "ownership_confirmed"]


def _csv_safe(v):
    """Prevent CSV/formula injection: text from crawled sites must not start a spreadsheet formula."""
    if isinstance(v, str) and v[:1] in ("=", "+", "-", "@", "\t", "\r"):
        return "'" + v
    return v


class _SafeWriter:
    def __init__(self, buf):
        self.w = csv.writer(buf)

    def writerow(self, row):
        self.w.writerow([_csv_safe(c) for c in row])


class Service:
    def __init__(self, db):
        self.db = db
        self.running = {}  # crawl_id -> Crawler
        self.lock = threading.Lock()
        self._sched_stop = threading.Event()
        from .analyzer import CATALOG as _CAT
        from .knowledge import Knowledge
        self.kb = Knowledge(db, _CAT)
        from .gsc import SearchConsole
        self.gsc = SearchConsole(db)
        self.speed_jobs = {}
        from .auth import ServerMode
        self.mode = ServerMode()
        if self.mode.enabled:
            self.gsc.server_redirect = f"{self.mode.public_url}/api/gsc/callback"
        self.port = 8765
        # crawls interrupted by a restart can never finish
        self.db.execute("UPDATE crawls SET state='interrupted', finished_at=? WHERE state IN ('running','analyzing','stopping')",
                        (time.time(),))

    def private_allowed(self):
        """Crawling localhost/private networks: a local-mode setting; on a server only with SITECRAWLER_ALLOW_PRIVATE=1."""
        if self.mode.enabled:
            return self.mode.allow_private
        return bool(self.db.get_setting("allow_private_networks", False))

    def base_url(self):
        return self.mode.public_url if self.mode.enabled else f"http://127.0.0.1:{self.port}"

    def gsc_redirect_uri(self):
        return f"{self.base_url()}/api/gsc/callback"

    # ------------------------------------------------------------------ settings
    def analysis_settings(self):
        s = json.loads(json.dumps(DEFAULT_SETTINGS))
        saved = self.db.get_setting("analysis", {}) or {}
        for k, v in saved.items():
            if isinstance(v, dict) and isinstance(s.get(k), dict):
                s[k].update(v)
            else:
                s[k] = v
        return s

    def app_settings(self):
        return {"analysis": self.analysis_settings(),
                "pagespeed_api_key_set": bool(self.db.get_setting("pagespeed_api_key")),
                "allow_private_networks": self.private_allowed(),
                "auto_pagespeed": bool(self.db.get_setting("auto_pagespeed", True)),
                "kb_auto_check": bool(self.db.get_setting("kb_auto_check", False)),
                "crawl_retention_days": int(self.db.get_setting("crawl_retention_days", 0) or 0),
                "spell_ignore": self.db.get_setting("spell_ignore", "") or "",
                "methodology": METHODOLOGY.format(**self.analysis_settings()["severity_weights"])}

    def update_settings(self, body):
        if "analysis" in body and isinstance(body["analysis"], dict):
            cur = self.db.get_setting("analysis", {}) or {}
            for k, v in body["analysis"].items():
                if k in DEFAULT_SETTINGS:
                    cur[k] = v
            self.db.set_setting("analysis", cur)
        if "pagespeed_api_key" in body:
            self.db.set_setting("pagespeed_api_key", (body["pagespeed_api_key"] or "").strip())
        if "spell_ignore" in body:
            self.db.set_setting("spell_ignore", str(body["spell_ignore"] or "")[:20000])
        if "crawl_retention_days" in body:
            self.db.set_setting("crawl_retention_days", max(0, int(body["crawl_retention_days"] or 0)))
        if "speed_engine" in body:
            if body["speed_engine"] not in ("auto", "local", "google"):
                raise ValueError("speed_engine must be auto, local or google")
            self.db.set_setting("speed_engine", body["speed_engine"])
        if "kb_auto_check" in body:
            self.db.set_setting("kb_auto_check", bool(body["kb_auto_check"]))
        if "auto_pagespeed" in body:
            self.db.set_setting("auto_pagespeed", bool(body["auto_pagespeed"]))
        if "allow_private_networks" in body:
            self.db.set_setting("allow_private_networks", bool(body["allow_private_networks"]))
        self.db.log("settings_updated", ",".join(body.keys()))
        return self.app_settings()

    # ------------------------------------------------------------------ projects
    def list_projects(self):
        rows = self.db.query("SELECT * FROM projects ORDER BY id DESC")
        for p in rows:
            last = self.db.one("SELECT id, state, finished_at, scores, stats FROM crawls WHERE project_id=? AND kind='site' "
                               "ORDER BY id DESC LIMIT 1", (p["id"],))
            p["last_crawl"] = last
            p["open_issues"] = self.db.scalar("SELECT COUNT(*) FROM issues WHERE project_id=? AND status IN ('open','in_progress')",
                                              (p["id"],))
        return rows

    def get_project(self, pid):
        p = self.db.one("SELECT * FROM projects WHERE id=?", (pid,))
        if not p:
            raise KeyError("Project not found")
        return p

    def _clean_project(self, body, partial=False):
        out = {}
        for f in PROJECT_FIELDS:
            if f not in body:
                continue
            v = body[f]
            if f in ("competitors", "keywords", "brand_terms"):
                if isinstance(v, str):
                    v = [x.strip() for x in v.replace("\n", ",").split(",")]
                v = [x for x in (str(i).strip() for i in v or []) if x][:200]
            elif f in ("crawl_config", "alert_config"):
                v = v if isinstance(v, dict) else {}
                if f == "alert_config":
                    if v.get("email_mode") not in (None, "off", "scheduled", "all"):
                        raise ValueError("Email reports must be off, scheduled or all")
                    if v.get("email_to"):
                        from .mailer import parse_addresses
                        parse_addresses(v["email_to"])
                if f == "crawl_config" and v.get("custom_rules"):
                    from .custom import validate_rules
                    v["custom_rules"] = validate_rules(v["custom_rules"])
            elif f == "schedule":
                v = v if v in SCHEDULES or v == "none" else "none"
            elif f == "ownership_confirmed":
                v = 1 if v else 0
            else:
                v = str(v or "").strip()[:2000]
            out[f] = v
        if "url" in out:
            u = out["url"] if "://" in out["url"] else "https://" + out["url"]
            n = normalize_url(u)
            if not n or not valid_host(urlparse(n).hostname):
                raise ValueError("Enter a valid website URL")
            out["url"] = n
        if not partial:
            if not out.get("url"):
                raise ValueError("Website URL is required")
            out.setdefault("name", site_key(urlparse(out["url"]).hostname))
        if "name" in out and not out["name"]:
            out["name"] = site_key(urlparse(out.get("url", "")).hostname) or "Website"
        return out

    def create_project(self, body):
        d = self._clean_project(body)
        d["created_at"] = time.time()
        cols = list(d.keys())
        pid = self.db.execute(f"INSERT INTO projects({','.join(cols)}) VALUES({','.join('?' * len(cols))})",
                              [dumps(d[c]) if isinstance(d[c], (list, dict)) else d[c] for c in cols])
        self.db.log("project_created", f"{pid} {d['url']}")
        return self.get_project(pid)

    def update_project(self, pid, body):
        self.get_project(pid)
        d = self._clean_project(body, partial=True)
        if d:
            sets = ", ".join(f"{c}=?" for c in d)
            self.db.execute(f"UPDATE projects SET {sets} WHERE id=?",
                            [dumps(v) if isinstance(v, (list, dict)) else v for v in d.values()] + [pid])
        return self.get_project(pid)

    def delete_project(self, pid):
        for cid, c in list(self.running.items()):
            row = self.db.one("SELECT project_id FROM crawls WHERE id=?", (cid,))
            if row and row["project_id"] == pid:
                c.stop()
        with self.db.transaction() as conn:
            crawl_ids = [r[0] for r in conn.execute("SELECT id FROM crawls WHERE project_id=?", (pid,))]
            for cid in crawl_ids:
                conn.execute("DELETE FROM pages WHERE crawl_id=?", (cid,))
                conn.execute("DELETE FROM links WHERE crawl_id=?", (cid,))
            for t in ("crawls", "issues", "keywords", "pagespeed", "alerts", "page_overrides"):
                conn.execute(f"DELETE FROM {t} WHERE project_id=?", (pid,))
            conn.execute("DELETE FROM projects WHERE id=?", (pid,))
        self.db.log("project_deleted", str(pid))

    def set_override(self, pid, url, category):
        if category:
            self.db.execute("INSERT OR REPLACE INTO page_overrides(project_id, url, category) VALUES(?,?,?)", (pid, url, category))
        else:
            self.db.execute("DELETE FROM page_overrides WHERE project_id=? AND url=?", (pid, url))
        self.db.execute("UPDATE pages SET category=? WHERE url=? AND crawl_id IN (SELECT id FROM crawls WHERE project_id=?)",
                        (category or "other", url, pid))

    # ------------------------------------------------------------------ one-step audit
    def quick_audit(self, url):
        """Find or create the project for this website and start (or reuse) its crawl."""
        url = (url or "").strip()
        if not url:
            raise ValueError("Enter a website address, for example example.com")
        target = url if "://" in url else "https://" + url
        n = normalize_url(target)
        if not n or not valid_host(urlparse(n).hostname):
            raise ValueError("That doesn't look like a website address")
        host = site_key(urlparse(n).hostname)
        proj = next((p for p in self.db.query("SELECT * FROM projects ORDER BY id DESC")
                     if site_key(urlparse(p["url"]).hostname) == host), None)
        created = proj is None
        if created:
            proj = self.create_project({"url": target, "name": host})
        for cid in list(self.running):
            row = self.db.one("SELECT project_id, kind FROM crawls WHERE id=?", (cid,))
            if row and row["project_id"] == proj["id"] and row["kind"] == "site":
                return {"project_id": proj["id"], "crawl_id": cid, "url": proj["url"], "new_project": created, "already_running": True}
        cid = self.start_crawl(proj["id"], trigger="quick")
        return {"project_id": proj["id"], "crawl_id": cid, "url": proj["url"], "new_project": created, "already_running": False}

    def _auto_pagespeed(self, pid, url):
        if os.environ.get("SITECRAWLER_TESTING"):
            return  # test crawls must not trigger real speed tests
        try:
            engine = self.speed_engine()
            if engine == "google" and self.psi_paused_until():
                return  # Google's shared quota is exhausted today; don't keep failing after every crawl
            self.run_pagespeed(pid, url, "mobile", auto=True)
        except Exception as e:
            print("Automatic speed test failed:", e)

    # ------------------------------------------------------------------ crawling
    def start_crawl(self, pid, overrides=None, kind="site", target_url=None, trigger="manual", allow_private=None):
        project = self.get_project(pid)
        with self.lock:
            for cid in self.running:
                row = self.db.one("SELECT project_id, kind, target_url FROM crawls WHERE id=?", (cid,))
                if row and row["project_id"] == pid and row["kind"] == kind and (kind == "site" or row["target_url"] == target_url):
                    raise RuntimeError("A crawl for this target is already running")
            cfg = dict(DEFAULT_CONFIG)
            cfg.update(project.get("crawl_config") or {})
            cfg.update({k: v for k, v in (overrides or {}).items() if k in DEFAULT_CONFIG})
            if kind == "list":
                urls = [u.strip() for u in (overrides or {}).get("extra_urls", []) if u and u.strip()][:10000]
                if not urls:
                    raise ValueError("Paste at least one URL to check")
                cfg.update(list_mode=True, extra_urls=urls, use_sitemaps=False, check_external=False, max_pages=len(urls), max_depth=0)
            if kind == "competitor":
                cfg["max_pages"] = min(int(cfg.get("max_pages", 300)), int((overrides or {}).get("max_pages", 300)))
                cfg["check_external"] = False
                cfg["extra_urls"] = []
            cfg["allow_private"] = self.private_allowed() if allow_private is None else allow_private
            # exposed-file probing is security testing: only for sites the user confirmed they own, and never for competitors
            cfg["security_probes"] = bool(cfg.get("security_probes")) and bool(project.get("ownership_confirmed")) and kind == "site"
            if kind == "competitor":
                cfg["custom_rules"] = []
                cfg["screenshots"] = cfg["run_axe"] = False
                cfg["custom_js"] = []
            url = target_url or project["url"]
            crawl_id = self.db.execute(
                "INSERT INTO crawls(project_id, kind, target_url, started_at, state, config, trigger, log) VALUES(?,?,?,?,?,?,?,?)",
                (pid, kind, url, time.time(), "running", dumps(cfg), trigger, ""))
            buf = {"pages": [], "links": []}

            def on_page(record, links):
                buf["pages"].append(record)
                for l in links:
                    buf["links"].append((crawl_id, record["url"], l["url"], l.get("anchor", ""), int(bool(l.get("nofollow"))),
                                         int(bool(l.get("internal"))), l.get("tag", "a"), l.get("position")))
                if len(buf["pages"]) >= 25 or len(buf["links"]) >= 2000:
                    self._flush(crawl_id, buf)

            if cfg.get("screenshots"):
                cfg["screenshot_dir"] = self.screenshot_dir(crawl_id)
            try:
                crawler = Crawler(url, cfg, on_page=on_page)
            except ValueError:
                self.db.execute("UPDATE crawls SET state='failed', finished_at=? WHERE id=?", (time.time(), crawl_id))
                raise
            self.running[crawl_id] = crawler
        threading.Thread(target=self._run, args=(crawl_id, crawler, project, kind, buf), daemon=True).start()
        self.db.log("crawl_started", f"project={pid} crawl={crawl_id} kind={kind} {url}")
        return crawl_id

    def _flush(self, crawl_id, buf):
        pages, links = buf["pages"], buf["links"]
        buf["pages"], buf["links"] = [], []
        import gzip as _gz
        rows = []
        for r in pages:
            text = r.pop("text", None)
            raw_html, rend_html = r.pop("__html", None), r.pop("__rendered_html", None)
            rows.append((crawl_id, r["url"], r.get("kind", "page"), r.get("status"), r.get("depth"), r.get("title", ""),
                         r.get("word_count"), r.get("response_ms"), dumps(r), text,
                         _gz.compress(raw_html.encode("utf-8"), 6) if raw_html else None,
                         _gz.compress(rend_html.encode("utf-8"), 6) if rend_html else None))
        with self.db.transaction() as conn:
            conn.executemany("INSERT OR IGNORE INTO pages(crawl_id, url, kind, status, depth, title, word_count, response_ms, data, text, "
                             "html_gz, rendered_gz) VALUES(?,?,?,?,?,?,?,?,?,?,?,?)", rows)
            conn.executemany("INSERT INTO links(crawl_id, source, target, anchor, nofollow, internal, tag, position) VALUES(?,?,?,?,?,?,?,?)", links)

    def stop_crawl(self, crawl_id):
        c = self.running.get(crawl_id)
        if c:
            c.stop()
            return True
        return False

    def _run(self, crawl_id, crawler, project, kind, buf):
        try:
            crawler.run()
            self._flush(crawl_id, buf)
            self.db.execute("UPDATE crawls SET state='analyzing', log=? WHERE id=?", ("\n".join(crawler.logs), crawl_id))
            self._analyze(crawl_id, crawler, project, kind)
            final_state = "stopped" if crawler.stop_event.is_set() else "done"
            if kind == "site" and self.db.get_setting("auto_pagespeed", True):
                threading.Thread(target=self._auto_pagespeed, args=(project["id"], crawler.start_url), daemon=True).start()
        except Exception as e:
            crawler.logs.append(f"[{time.strftime('%H:%M:%S')}] Analysis failed: {type(e).__name__}: {e}")
            final_state = "failed"
            import traceback
            traceback.print_exc()
        finally:
            with self.lock:
                self.running.pop(crawl_id, None)
            self.db.execute("UPDATE crawls SET state=?, finished_at=?, stats=?, log=? WHERE id=?",
                            (final_state, time.time(), dumps(crawler.stats()), "\n".join(crawler.logs), crawl_id))

    def _page_records(self, crawl_id, kinds=("page", "blocked", "external", "image", "pdf")):
        q = f"SELECT data FROM pages WHERE crawl_id=? AND kind IN ({','.join('?' * len(kinds))})"
        return [r["data"] for r in self.db.query(q, (crawl_id, *kinds))]

    def _get_text(self, crawl_id):
        def get(url):
            return self.db.scalar("SELECT text FROM pages WHERE crawl_id=? AND url=? AND kind='page'", (crawl_id, url)) or ""
        return get

    def _pages_text(self, crawl_id, cap=KEYWORD_PAGE_CAP):
        rows = self.db.query("SELECT url, data, text FROM pages WHERE crawl_id=? AND kind='page' AND status BETWEEN 200 AND 299 "
                             "AND text IS NOT NULL ORDER BY depth, id LIMIT ?", (crawl_id, cap))
        return [(r["url"], r["data"], r["text"] or "") for r in rows if not r["data"].get("final_url")]

    def _analyze(self, crawl_id, crawler, project, kind):
        log = crawler.logs.append
        log(f"[{time.strftime('%H:%M:%S')}] Running SEO analysis")
        overrides = {r["url"]: r["category"] for r in self.db.query("SELECT url, category FROM page_overrides WHERE project_id=?",
                                                                     (project["id"],))}
        links = [{"source": r["source"], "target": r["target"], "anchor": r["anchor"], "nofollow": r["nofollow"],
                  "internal": r["internal"], "tag": r["tag"], "position": r["position"]}
                 for r in self.db.query("SELECT source, target, anchor, nofollow, internal, tag, position FROM links WHERE crawl_id=?", (crawl_id,))]
        ctx = {"start_url": crawler.start_url, "pages": self._page_records(crawl_id), "links": links,
               "sitemap_urls": crawler.sitemap_urls, "sitemap_files": crawler.sitemap_files,
               "robots_found": crawler.robots_found, "overrides": overrides, "site_checks": crawler.site_checks,
               "list_mode": kind == "list", "sitemap_hreflang": crawler.sitemap_hreflang,
               "spell_ignore": [w.strip().lower() for w in (self.db.get_setting("spell_ignore", "") or "").replace(",", "\n").splitlines() if w.strip()],
               "target_keywords": project.get("keywords") or [] if kind == "site" else []}
        result = analyze(ctx, self.analysis_settings(), get_text=self._get_text(crawl_id))
        sitemap = crawler.sitemap_urls
        rows = []
        segments = self.get_segments(project["id"])
        page_by_url = {pg["url"]: pg for pg in ctx["pages"] if pg.get("kind", "page") == "page"}
        for url, sc in result["page_scores"].items():
            p = page_by_url.get(url, {})
            seg = seg_assign({"url": url, "status": p.get("status"), "title": p.get("title"), "category": result["categories"].get(url, "other"),
                              "word_count": p.get("word_count"), "depth": p.get("depth"), "data": p}, segments)
            rows.append((result["categories"].get(url, "other"), result["inlink_counts"].get(url, 0), int(url in sitemap),
                         sc.get("overall"), dumps(sc), dumps(result["schema"].get(url)), result["link_scores"].get(url), seg, crawl_id, url))
        with self.db.transaction() as conn:
            conn.executemany("UPDATE pages SET category=?, inlinks=?, in_sitemap=?, score=?, scores=?, schema_result=?, link_score=?, segment=? "
                             "WHERE crawl_id=? AND url=? AND kind='page'", rows)
            if result.get("click_depths"):  # true shortest click depth; NULL = no link path from the start page
                conn.executemany("UPDATE pages SET depth=? WHERE crawl_id=? AND url=? AND kind='page'",
                                 [(d, crawl_id, u) for u, d in result["click_depths"].items()])
        pages_text = self._pages_text(crawl_id)
        site_phr = kwmod.site_phrases(pages_text)
        cannibal = kwmod.cannibalization(pages_text, result["inlink_counts"]) if kind == "site" else []
        cats = Counter(result["categories"].values())
        html_pages = [p for p in ctx["pages"] if p.get("kind") == "page" and p.get("titles") is not None and not p.get("final_url")]
        summary = {
            "html_pages": len(html_pages),
            "categories": dict(cats),
            "avg_words": round(sum(p.get("word_count", 0) for p in html_pages) / max(1, len(html_pages))),
            "avg_response_ms": round(sum(p.get("response_ms", 0) for p in html_pages) / max(1, len(html_pages))),
            "pct_with_description": round(100 * sum(1 for p in html_pages if any(p.get("meta_descriptions", []))) / max(1, len(html_pages))),
            "pct_with_h1": round(100 * sum(1 for p in html_pages if any(h["level"] == 1 for h in p.get("headings", []))) / max(1, len(html_pages))),
            "schema_types": dict(Counter(i["type"] for r in result["schema"].values() if r for i in r["items"] if not i["nested"])),
            "avg_internal_links": round(sum(p.get("links_out", 0) for p in html_pages) / max(1, len(html_pages)), 1),
            "js_dependent_pages": sum(1 for p in html_pages if (p.get("render") or {}).get("js_dependent")),
        }
        summary["diagnosis"] = self._diagnose(ctx["pages"], html_pages, crawler)
        sev = Counter(i["severity"] for i in result["issues"])
        meta = {
            "start_url": crawler.start_url, "robots_found": crawler.robots_found, "robots_txt": crawler.robots_txt,
            "sitemap_files": crawler.sitemap_files, "sitemap_url_count": len(sitemap), "site_checks": crawler.site_checks,
            "sitemap_urls": dict(list(sitemap.items())[:50000]),
            "assets": dict(list(crawler.assets.items())[:20000]), "duplicates": result["duplicates"],
            "blog": result["blog"], "keyword_coverage": result["keyword_coverage"], "site_phrases": site_phr,
            "cannibalization": cannibal, "summary": summary, "methodology": result["methodology"],
            "issue_counts": dict(sev), "issue_total": len(result["issues"]),
            "issues_by_code": dict(Counter(i["code"] for i in result["issues"])),
            "analysis_settings": result["settings"],
            "keyword_page_cap": KEYWORD_PAGE_CAP if len(pages_text) >= KEYWORD_PAGE_CAP else None,
        }
        if kind == "site":
            meta["crawl_issues"] = [{k: i[k] for k in ("fingerprint", "code", "severity", "url", "category")}
                                    for i in result["issues"]]
        self.db.execute("UPDATE crawls SET scores=?, meta=? WHERE id=?", (dumps(result["site_scores"]), dumps(meta), crawl_id))
        if kind == "site":
            crawled = {p["url"] for p in ctx["pages"]}
            self._sync_issues(project["id"], crawl_id, result["issues"], crawled, crawler.start_url,
                              complete=not crawler.stop_event.is_set())
            self._make_alerts(project, crawl_id)
            self._after_site_crawl(project, crawl_id, log)
        log(f"[{time.strftime('%H:%M:%S')}] Analysis complete: {len(result['issues'])} findings, "
            f"overall score {result['site_scores'].get('overall')}")

    @staticmethod
    def _diagnose(all_pages, html_pages, crawler):
        """Plain-language explanation when a crawl collected little or no content."""
        pages = [p for p in all_pages if p.get("kind", "page") == "page"]
        statuses = Counter(str(p.get("status") or "failed") for p in pages)
        start = next((p for p in pages if p["url"] == crawler.start_url), pages[0] if pages else None)
        words = sum(p.get("word_count", 0) for p in html_pages)
        out = {"status_counts": dict(statuses), "problem": None, "advice": None}
        if not pages:
            out["problem"] = "No pages were fetched."
            out["advice"] = "Check the address is correct and the site is online."
        elif not html_pages:
            st = start.get("status") if start else None
            err = (start or {}).get("error") or ""
            if "Blocked for safety" in err:
                out["problem"] = "The address points to a local or private network."
                out["advice"] = "Turn on private networks in Settings if this is your own development site."
            elif st in (401, 403, 429, 503) or st is None and "Connection" in err:
                out["problem"] = f"The website refused the crawler (homepage returned {st or err})."
                out["advice"] = ("Many sites block unknown bots. If you own the site or have permission, open Website projects → "
                                 "Edit → Crawl settings, set User agent to 'Chrome desktop', add a delay of 1 second, and audit again.")
            elif start and start.get("final_url"):
                out["problem"] = f"The homepage redirects to another website ({start['final_url']})."
                out["advice"] = "Audit that address instead."
            else:
                out["problem"] = f"No HTML pages returned content (homepage status {st or err})."
                out["advice"] = "Open the Pages screen with 'Everything' selected to see each URL's status."
        elif words / max(1, len(html_pages)) < 60 and len(html_pages) <= 5:
            out["problem"] = (f"Only {len(html_pages)} page(s) with very little text were found. The site most likely builds its "
                              f"pages with JavaScript, so the raw HTML has almost no text or links.")
            out["advice"] = ("Install the free Playwright add-on (pip install playwright, then playwright install chromium), "
                             "turn on 'Render JavaScript' in Website projects → Edit → Crawl settings, and audit again.")
        return out

    # ------------------------------------------------------------------ issue lifecycle
    def _sync_issues(self, pid, crawl_id, issues, crawled_urls, start_url, complete=True, only_codes=None):
        """only_codes: limit verification of no-longer-detected issues to these checks (used by partial runs such as bulk speed tests)."""
        now = time.time()
        existing = {r["fingerprint"]: r for r in
                    self.db.query("SELECT id, fingerprint, status, history, url, code FROM issues WHERE project_id=?", (pid,))}
        seen = set()
        with self.db.transaction() as conn:
            for i in issues:
                fp = i["fingerprint"]
                if fp in seen:
                    continue
                seen.add(fp)
                if fp in existing:
                    r = existing[fp]
                    hist = r["history"] or []
                    status = r["status"]
                    if status in ("fixed", "verified"):
                        hist.append({"at": now, "crawl_id": crawl_id, "event": f"Detected again (was {status}); reopened"})
                        status = "open"
                    conn.execute("UPDATE issues SET last_detected=?, last_crawl_id=?, severity=?, evidence=?, description=?, "
                                 "name=?, fix=?, status=?, history=? WHERE id=?",
                                 (now, crawl_id, i["severity"], dumps(i["evidence"]), i["description"], i["name"], i["fix"],
                                  status, dumps(hist[-50:]), r["id"]))
                else:
                    conn.execute("INSERT INTO issues(project_id, fingerprint, url, category, code, name, description, severity, "
                                 "evidence, fix, first_detected, last_detected, first_crawl_id, last_crawl_id, status, history) "
                                 "VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                                 (pid, fp, i["url"], i["category"], i["code"], i["name"], i["description"], i["severity"],
                                  dumps(i["evidence"]), i["fix"], now, now, crawl_id, crawl_id, "open",
                                  dumps([{"at": now, "crawl_id": crawl_id, "event": "Detected"}])))
            for fp, r in existing.items():
                if only_codes is not None and r["code"] not in only_codes:
                    continue
                if fp in seen or r["status"] not in ("open", "in_progress", "fixed"):
                    continue
                from .analyzer import SITE_LEVEL_CODES
                site_level = r["code"] in SITE_LEVEL_CODES
                if r["url"] in crawled_urls or (site_level and complete):
                    hist = (r["history"] or []) + [{"at": now, "crawl_id": crawl_id,
                                                    "event": "Not detected on re-crawl; verified as fixed"}]
                    conn.execute("UPDATE issues SET status='verified', history=? WHERE id=?", (dumps(hist[-50:]), r["id"]))

    def list_issues(self, pid, f):
        where, args = ["project_id=?"], [pid]
        status = f.get("status") or "active"
        if status == "active":
            where.append("status IN ('open','in_progress')")
        elif status != "all":
            where.append("status=?"); args.append(status)
        for col in ("severity", "category", "code"):
            if f.get(col):
                where.append(f"{col}=?"); args.append(f[col])
        if f.get("q"):
            where.append("(url LIKE ? OR name LIKE ? OR description LIKE ?)"); args += [f"%{f['q']}%"] * 3
        if f.get("url"):
            where.append("url=?"); args.append(f["url"])
        if f.get("segment"):
            cid = self.latest_crawl_id(pid)
            where.append("url IN (SELECT url FROM pages WHERE crawl_id=? AND kind='page' AND COALESCE(segment,'Other')=?)")
            args += [cid or 0, f["segment"]]
        w = " AND ".join(where)
        total = self.db.scalar(f"SELECT COUNT(*) FROM issues WHERE {w}", args)
        order = "CASE severity WHEN 'critical' THEN 0 WHEN 'warning' THEN 1 WHEN 'notice' THEN 2 ELSE 3 END, code, url"
        limit, offset = min(int(f.get("limit", 100)), 1000), int(f.get("offset", 0))
        rows = self.db.query(f"SELECT * FROM issues WHERE {w} ORDER BY {order} LIMIT ? OFFSET ?", args + [limit, offset])
        facets = self.db.query(f"SELECT code, name, severity, category, COUNT(*) n FROM issues WHERE {w} GROUP BY code ORDER BY "
                               f"CASE severity WHEN 'critical' THEN 0 WHEN 'warning' THEN 1 WHEN 'notice' THEN 2 ELSE 3 END, n DESC", args)
        return {"total": total, "issues": rows, "groups": facets}

    def update_issue(self, iid, body):
        r = self.db.one("SELECT * FROM issues WHERE id=?", (iid,))
        if not r:
            raise KeyError("Issue not found")
        hist = r["history"] or []
        sets, args = [], []
        if "status" in body:
            if body["status"] not in ISSUE_STATUSES:
                raise ValueError(f"Status must be one of {ISSUE_STATUSES}")
            if body["status"] != r["status"]:
                hist.append({"at": time.time(), "event": f"Status {r['status']} -> {body['status']} (manual)"})
            sets.append("status=?"); args.append(body["status"])
        for f in ("assignee", "notes"):
            if f in body:
                sets.append(f"{f}=?"); args.append(str(body[f])[:5000])
        if sets:
            sets.append("history=?"); args.append(dumps(hist[-50:]))
            self.db.execute(f"UPDATE issues SET {', '.join(sets)} WHERE id=?", args + [iid])
        return self.db.one("SELECT * FROM issues WHERE id=?", (iid,))

    def bulk_update_issues(self, pid, body):
        ids = [int(i) for i in body.get("ids", [])][:5000]
        for i in ids:
            r = self.db.one("SELECT project_id FROM issues WHERE id=?", (i,))
            if r and r["project_id"] == pid:
                self.update_issue(i, {k: v for k, v in body.items() if k in ("status", "assignee", "notes")})
        return {"updated": len(ids)}

    # ------------------------------------------------------------------ crawl reads
    def crawl(self, cid):
        c = self.db.one("SELECT * FROM crawls WHERE id=?", (cid,))
        if not c:
            raise KeyError("Crawl not found")
        live = self.running.get(cid)
        if live:
            c["stats"] = live.stats()
            c["log"] = "\n".join(live.logs[-300:])
        return c

    def crawl_light(self, cid):
        c = self.crawl(cid)
        meta = c.get("meta") or {}
        if isinstance(meta, dict):
            c["meta"] = {k: v for k, v in meta.items() if k not in ("sitemap_urls", "assets", "site_phrases", "crawl_issues",
                                                                     "blog", "duplicates", "cannibalization", "robots_txt")}
        return c

    def list_crawls(self, pid, kind=None):
        q = "SELECT id, project_id, kind, target_url, started_at, finished_at, state, stats, scores, trigger FROM crawls WHERE project_id=?"
        args = [pid]
        if kind:
            q += " AND kind=?"; args.append(kind)
        rows = self.db.query(q + " ORDER BY id DESC LIMIT 200", args)
        for r in rows:
            if r["id"] in self.running:
                r["stats"] = self.running[r["id"]].stats()
                r["state"] = self.running[r["id"]].state
        return rows

    def latest_crawl_id(self, pid, kind="site", target=None):
        q = "SELECT id FROM crawls WHERE project_id=? AND kind=? AND state IN ('done','stopped')"
        args = [pid, kind]
        if target:
            q += " AND target_url=?"; args.append(target)
        return self.db.scalar(q + " ORDER BY id DESC LIMIT 1", args)

    def list_pages(self, cid, f):
        where, args = ["crawl_id=?"], [cid]
        kind = f.get("kind") or "page"
        if kind != "all":
            where.append("kind=?"); args.append(kind)
        st = f.get("status")
        if st == "broken":
            where.append("(status IS NULL OR status>=400)")
        elif st == "redirect":
            where.append("json_extract(data, '$.final_url') != ''")
        elif st == "ok":
            where.append("status BETWEEN 200 AND 299")
        if f.get("category"):
            where.append("category=?"); args.append(f["category"])
        if f.get("segment"):
            where.append("COALESCE(segment,'Other')=?"); args.append(f["segment"])
        if f.get("depth") not in (None, ""):
            if f["depth"] == "none":
                where.append("depth IS NULL")
            elif str(f["depth"]).endswith("+"):
                where.append("depth>=?"); args.append(int(str(f["depth"])[:-1]))
            elif str(f["depth"]).isdigit():
                where.append("depth=?"); args.append(int(f["depth"]))
        if f.get("q"):
            where.append("(url LIKE ? OR title LIKE ?)"); args += [f"%{f['q']}%"] * 2
        if f.get("since_id"):
            where.append("id>?"); args.append(int(f["since_id"]))
        sorts = {"url": "url", "status": "status", "depth": "depth", "words": "word_count", "ms": "response_ms",
                 "score": "score", "inlinks": "inlinks", "id": "id", "link_score": "link_score"}
        sort = sorts.get(f.get("sort", "id"), "id")
        direction = "DESC" if f.get("dir") == "desc" else "ASC"
        w = " AND ".join(where)
        total = self.db.scalar(f"SELECT COUNT(*) FROM pages WHERE {w}", args)
        limit, offset = min(int(f.get("limit", 100)), 2000), int(f.get("offset", 0))
        rows = self.db.query(f"SELECT id, url, kind, status, depth, category, segment, title, word_count, response_ms, inlinks, link_score, "
                             f"in_sitemap, score, json_extract(data,'$.final_url') final_url, json_extract(data,'$.error') error, "
                             f"json_extract(data,'$.note') note, json_extract(data,'$.referrer') referrer "
                             f"FROM pages WHERE {w} ORDER BY {sort} {direction} NULLS LAST, id LIMIT ? OFFSET ?",
                             args + [limit, offset])
        return {"total": total, "pages": rows}

    def page_detail(self, cid, url):
        p = self.db.one("SELECT * FROM pages WHERE crawl_id=? AND url=? ORDER BY CASE kind WHEN 'page' THEN 0 ELSE 1 END LIMIT 1",
                        (cid, url))
        if not p:
            raise KeyError("URL not found in this crawl")
        crawl = self.db.one("SELECT project_id FROM crawls WHERE id=?", (cid,))
        data = p["data"]
        text = p.pop("text") or ""
        p["has_source"] = bool(p.pop("html_gz", None))
        p["has_rendered_source"] = bool(p.pop("rendered_gz", None))
        p["text_sample"] = text[:1500]
        p["inlinks_list"] = self.db.query("SELECT source, anchor, nofollow, position FROM links WHERE crawl_id=? AND target=? AND tag!='img' "
                                          "LIMIT 200", (cid, url))
        p["outlinks_list"] = self.db.query("SELECT l.target, l.anchor, l.nofollow, l.internal, l.tag, l.position, p.status FROM links l "
                                           "LEFT JOIN pages p ON p.crawl_id=l.crawl_id AND p.url=l.target AND p.kind IN ('page','external') "
                                           "WHERE l.crawl_id=? AND l.source=? AND l.tag!='img' LIMIT 500", (cid, url))
        p["issues"] = self.db.query("SELECT * FROM issues WHERE project_id=? AND url=? ORDER BY "
                                    "CASE severity WHEN 'critical' THEN 0 WHEN 'warning' THEN 1 WHEN 'notice' THEN 2 ELSE 3 END",
                                    (crawl["project_id"], url))
        if text and data.get("titles") is not None:
            p["keywords"] = kwmod.page_keywords(data, text)
            p["readability_note"] = "Flesch Reading Ease, English heuristic"
        p["override"] = self.db.scalar("SELECT category FROM page_overrides WHERE project_id=? AND url=?", (crawl["project_id"], url))
        return p

    def crawl_section(self, cid, section):
        c = self.crawl(cid)
        meta = c.get("meta") or {}
        if section == "schema":
            rows = self.db.query("SELECT url, schema_result FROM pages WHERE crawl_id=? AND kind='page' AND schema_result IS NOT NULL "
                                 "AND schema_result != 'null'", (cid,))
            pages = [{"url": r["url"], "items": r["schema_result"]["items"], "problems": r["schema_result"]["problems"]}
                     for r in rows if r["schema_result"] and (r["schema_result"]["items"] or r["schema_result"]["problems"])]
            types = Counter(i["type"] for p in pages for i in p["items"] if not i["nested"])
            no_schema = self.db.scalar("SELECT COUNT(*) FROM pages WHERE crawl_id=? AND kind='page' AND schema_result IS NOT NULL "
                                       "AND json_array_length(json_extract(schema_result,'$.items'))=0", (cid,))
            return {"pages": pages, "types": dict(types), "pages_without_schema": no_schema}
        if section == "sitemaps":
            sm = meta.get("sitemap_urls") or {}
            crawled = {r["url"]: r for r in self.db.query("SELECT url, status, kind, inlinks FROM pages WHERE crawl_id=?", (cid,))}
            not_in_sitemap = self.db.query("SELECT url FROM pages WHERE crawl_id=? AND kind='page' AND in_sitemap=0 AND status BETWEEN 200 AND 299 "
                                           "AND json_extract(data,'$.final_url')='' LIMIT 500", (cid,))
            return {"files": meta.get("sitemap_files", []), "robots_found": meta.get("robots_found"),
                    "robots_txt": meta.get("robots_txt", ""), "url_count": meta.get("sitemap_url_count", 0),
                    "listed_not_crawled": [u for u in list(sm)[:5000] if u not in crawled][:500],
                    "crawled_not_in_sitemap": [r["url"] for r in not_in_sitemap]}
        if section in ("blog", "duplicates", "cannibalization", "site_phrases", "keyword_coverage", "assets", "summary"):
            return meta.get(section)
        raise KeyError("Unknown section")

    # ------------------------------------------------------------------ comparisons & alerts
    def compare(self, a, b, map_mode=None):
        """Compare crawl a (older / staging) to crawl b (newer / live). map_mode='path' matches URLs by path+query, so
        crawls of different hosts (staging vs live, old domain vs new) can be compared."""
        from urllib.parse import urlparse as _up

        def key(u):
            if map_mode == "path":
                p = _up(u)
                return (p.path or "/") + (("?" + p.query) if p.query else "")
            return u

        def snapshot(cid):
            rows = self.db.query("SELECT url, status, title, word_count, inlinks, segment, data FROM pages WHERE crawl_id=? AND kind='page'", (cid,))
            out = {}
            for r in rows:
                d = r["data"] or {}
                robots = " ".join(d.get("meta_robots") or []).lower() + " " + (d.get("headers") or {}).get("x-robots-tag", "").lower()
                canon = (d.get("canonicals") or [None])[0]
                out[key(r["url"])] = {
                    "url": r["url"], "status": r["status"], "title": r["title"] or "", "d": (d.get("meta_descriptions") or [""])[0] or "",
                    "h1": " | ".join(h["text"] for h in d.get("headings", []) if h["level"] == 1), "canonical": key(canon) if canon else "",
                    "indexable": bool(r["status"] and 200 <= r["status"] < 300 and "noindex" not in robots and (not canon or key(canon) == key(r["url"]))),
                    "words": r["word_count"] or 0, "hash": d.get("text_hash"), "inlinks": r["inlinks"] or 0,
                    "schema": sorted({t for raw in (d.get("jsonld_raw") or []) for t in re.findall(r'"@type"\s*:\s*"([^"]+)"', raw or "")}),
                    "custom": d.get("custom") or {}}
            return out
        ca, cb = self.crawl(a), self.crawl(b)
        sa, sb = snapshot(a), snapshot(b)
        ok = lambda r: r["status"] and r["status"] < 400
        both = [k for k in sb if k in sa and ok(sb[k]) and ok(sa[k])]

        def changes(field, label=None):
            return [{"url": sb[k]["url"], "before": sa[k][field], "after": sb[k][field]} for k in both if (sa[k][field] or "") != (sb[k][field] or "")][:500]
        word_changes = [{"url": sb[k]["url"], "before": sa[k]["words"], "after": sb[k]["words"]} for k in both
                        if abs(sb[k]["words"] - sa[k]["words"]) >= 50 and abs(sb[k]["words"] - sa[k]["words"]) >= 0.2 * max(1, sa[k]["words"])][:500]
        content_changed = [sb[k]["url"] for k in both if sa[k]["hash"] and sb[k]["hash"] and sa[k]["hash"] != sb[k]["hash"]][:1000]
        index_changes = [{"url": sb[k]["url"], "before": "indexable" if sa[k]["indexable"] else "not indexable",
                          "after": "indexable" if sb[k]["indexable"] else "not indexable"} for k in both if sa[k]["indexable"] != sb[k]["indexable"]][:500]
        inlink_changes = [{"url": sb[k]["url"], "before": sa[k]["inlinks"], "after": sb[k]["inlinks"]} for k in both
                          if abs(sb[k]["inlinks"] - sa[k]["inlinks"]) >= max(3, 0.5 * max(1, sa[k]["inlinks"]))][:500]
        schema_changes = [{"url": sb[k]["url"], "before": ", ".join(sa[k]["schema"]) or "none", "after": ", ".join(sb[k]["schema"]) or "none"}
                          for k in both if sa[k]["schema"] != sb[k]["schema"]][:500]
        custom_changes = []
        for k in both:
            for name in set(sa[k]["custom"]) | set(sb[k]["custom"]):
                va, vb = sa[k]["custom"].get(name) or {}, sb[k]["custom"].get(name) or {}
                fa_, fb_ = va.get("values", va.get("match")), vb.get("values", vb.get("match"))
                if fa_ != fb_:
                    custom_changes.append({"url": sb[k]["url"], "rule": name, "before": fa_, "after": fb_})
        added = sorted(sb[k]["url"] for k in sb if k not in sa and ok(sb[k]))
        removed = sorted(sa[k]["url"] for k in sa if k not in sb and ok(sa[k]))
        new_broken = sorted(sb[k]["url"] for k in sb if not ok(sb[k]) and (k not in sa or ok(sa[k])))
        fixed_broken = sorted(sb[k]["url"] for k in sa if not ok(sa[k]) and k in sb and ok(sb[k]))
        fa = {i["fingerprint"]: i for i in (ca.get("meta") or {}).get("crawl_issues", [])}
        fb = {i["fingerprint"]: i for i in (cb.get("meta") or {}).get("crawl_issues", [])}
        sc_a, sc_b = ca.get("scores") or {}, cb.get("scores") or {}
        return {
            "map_mode": map_mode or "url",
            "a": {"id": a, "finished_at": ca["finished_at"], "scores": sc_a, "pages": len(sa), "project_id": ca["project_id"]},
            "b": {"id": b, "finished_at": cb["finished_at"], "scores": sc_b, "pages": len(sb), "project_id": cb["project_id"]},
            "score_change": {k: (sc_b.get(k) - sc_a.get(k)) if isinstance(sc_b.get(k), (int, float)) and isinstance(sc_a.get(k), (int, float)) else None
                             for k in set(sc_a) | set(sc_b)},
            "added_urls": added[:1000], "removed_urls": removed[:1000], "new_broken": new_broken[:1000],
            "fixed_broken": fixed_broken[:1000], "title_changes": changes("title"), "description_changes": changes("d"),
            "h1_changes": changes("h1"), "canonical_changes": changes("canonical"), "indexability_changes": index_changes,
            "word_count_changes": word_changes, "content_changed": content_changed, "inlink_changes": inlink_changes,
            "structured_data_changes": schema_changes, "custom_extraction_changes": custom_changes[:500],
            "issues_new": len(set(fb) - set(fa)), "issues_resolved": len(set(fa) - set(fb)),
            "issues_new_by_code": dict(Counter(fb[f]["code"] for f in set(fb) - set(fa))),
            "issues_resolved_by_code": dict(Counter(fa[f]["code"] for f in set(fa) - set(fb))),
            "sitemap_url_count": [(ca.get("meta") or {}).get("sitemap_url_count"), (cb.get("meta") or {}).get("sitemap_url_count")],
            "drift": self._drift(sa, sb, both, index_changes, new_broken, schema_changes, word_changes),
        }

    @staticmethod
    def _drift(sa, sb, both, index_changes, new_broken, schema_changes, word_changes):
        """Severity-ranked SEO changes between two crawls (seo-drift skill: critical / warning / info)."""
        items = []
        for x in index_changes:
            if x["after"] == "not indexable":
                items.append(("critical", "Page became not indexable", x["url"], x["before"], x["after"]))
        for u in new_broken:
            items.append(("critical", "Page became broken", u, "OK", "error"))
        for k in both:
            a, b = sa[k], sb[k]
            if a["title"] and not b["title"]:
                items.append(("critical", "Title removed", b["url"], a["title"], ""))
            if a["canonical"] != b["canonical"] and b["canonical"] and b["canonical"] != k:
                items.append(("warning", "Canonical now points to another URL", b["url"], a["canonical"] or "(self)", b["canonical"]))
            if a["h1"] and not b["h1"]:
                items.append(("warning", "H1 removed", b["url"], a["h1"], ""))
            elif a["h1"] != b["h1"]:
                items.append(("info", "H1 changed", b["url"], a["h1"], b["h1"]))
            if a["title"] and b["title"] and a["title"] != b["title"]:
                items.append(("info", "Title changed", b["url"], a["title"], b["title"]))
            if (a["d"] or "") != (b["d"] or ""):
                items.append(("info", "Description changed", b["url"], a["d"], b["d"]))
        for x in schema_changes:
            gone = sorted(set(x["before"].split(", ")) - set(x["after"].split(", ")) - {"none"})
            if gone:
                items.append(("warning", "Structured data removed", x["url"], ", ".join(gone), x["after"]))
        for x in word_changes:
            if x["after"] < 0.5 * x["before"]:
                items.append(("warning", "Content more than halved", x["url"], x["before"], x["after"]))
        order = {"critical": 0, "warning": 1, "info": 2}
        items.sort(key=lambda i: order[i[0]])
        return {"counts": {lvl: sum(1 for i in items if i[0] == lvl) for lvl in order},
                "items": [{"severity": a, "change": b, "url": c, "before": d, "after": e} for a, b, c, d, e in items[:400]]}

    def redirect_suggestions(self, old_cid, new_cid, map_mode="path"):
        """For URLs in the old crawl that are gone (or broken) in the new one, suggest the best matching new page."""
        from .redirects import suggest
        cmp = self.compare(old_cid, new_cid, map_mode)
        gone = set(cmp["removed_urls"])
        load = lambda cid, urls=None: [dict(r) for r in self.db.query(
            "SELECT url, title, data, text FROM pages WHERE crawl_id=? AND kind='page' AND status BETWEEN 200 AND 299", (cid,)) if urls is None or r["url"] in urls]
        old_pages = load(old_cid, gone)
        new_pages = [p for p in load(new_cid) if not (p["data"] or {}).get("final_url")]
        if not old_pages:
            return {"suggestions": [], "note": "No URLs from the old crawl are missing in the new crawl."}
        return {"suggestions": suggest(old_pages, new_pages), "note": "Suggestions are based on paths, slugs and content similarity "
                "(TF-IDF), not AI. Check each before adding the redirect."}

    def _make_alerts(self, project, crawl_id):
        prev = self.db.scalar("SELECT id FROM crawls WHERE project_id=? AND kind='site' AND state IN ('done','stopped') AND id<? "
                              "ORDER BY id DESC LIMIT 1", (project["id"], crawl_id))
        if not prev:
            return
        cmp = self.compare(prev, crawl_id)
        cfg = {"score_drop": 5, "new_urls": True, "removed_urls": True, "new_broken": True, "metadata_changes": True,
               "sitemap_changes": True, "new_critical": True}
        cfg.update(project.get("alert_config") or {})
        alerts = []
        if cfg["new_broken"] and cmp["new_broken"]:
            alerts.append(("new_broken", "critical", f"{len(cmp['new_broken'])} URL(s) newly broken (4xx/5xx/failed)", cmp["new_broken"][:50]))
        if cfg["new_urls"] and cmp["added_urls"]:
            alerts.append(("new_urls", "info", f"{len(cmp['added_urls'])} new URL(s) found", cmp["added_urls"][:50]))
        if cfg["removed_urls"] and cmp["removed_urls"]:
            alerts.append(("removed_urls", "warning", f"{len(cmp['removed_urls'])} URL(s) no longer found", cmp["removed_urls"][:50]))
        if cfg["metadata_changes"] and (cmp["title_changes"] or cmp["description_changes"]):
            alerts.append(("metadata_changes", "info", f"{len(cmp['title_changes'])} title and {len(cmp['description_changes'])} "
                                                       f"description change(s)", (cmp["title_changes"] + cmp["description_changes"])[:50]))
        drift = cmp.get("drift") or {}
        became_noindex = [i for i in drift.get("items", []) if i["change"] == "Page became not indexable"]
        if became_noindex:
            alerts.append(("became_noindex", "critical", f"{len(became_noindex)} page(s) became not indexable since the last crawl", became_noindex[:50]))
        lost = [i for i in drift.get("items", []) if i["change"] in ("Title removed", "Structured data removed", "Canonical now points to another URL", "H1 removed")]
        if lost:
            alerts.append(("seo_elements_lost", "warning", f"{len(lost)} SEO change(s) to review: titles, H1s, canonicals or structured data removed or redirected", lost[:50]))
        drop = cmp["score_change"].get("overall")
        if drop is not None and -drop >= float(cfg["score_drop"]):
            alerts.append(("score_drop", "warning", f"Overall health score dropped by {-drop} points", cmp["score_change"]))
        smc = cmp["sitemap_url_count"]
        if cfg["sitemap_changes"] and smc[0] is not None and smc[0] != smc[1]:
            alerts.append(("sitemap_change", "info", f"Sitemap URL count changed from {smc[0]} to {smc[1]}", smc))
        crit = cmp["issues_new_by_code"]
        crit_new = {k: v for k, v in crit.items() if CATALOG.get(k, ("", ""))[1] == "critical"}
        if cfg["new_critical"] and crit_new:
            alerts.append(("new_critical", "critical", f"{sum(crit_new.values())} new critical issue(s)", crit_new))
        now = time.time()
        self.db.executemany("INSERT INTO alerts(project_id, crawl_id, type, severity, message, data, created_at) VALUES(?,?,?,?,?,?,?)",
                            [(project["id"], crawl_id, t, s, m, dumps(d), now) for t, s, m, d in alerts])

    def alerts(self, pid, unread_only=False):
        q = "SELECT * FROM alerts WHERE project_id=?" + (" AND read=0" if unread_only else "") + " ORDER BY id DESC LIMIT 200"
        return self.db.query(q, (pid,))

    def mark_alerts_read(self, pid):
        self.db.execute("UPDATE alerts SET read=1 WHERE project_id=?", (pid,))

    # ------------------------------------------------------------------ keywords
    def keyword_research(self, pid, body):
        project = self.get_project(pid)
        seeds = body.get("seeds") or []
        if isinstance(seeds, str):
            seeds = [s.strip() for s in seeds.replace("\n", ",").split(",")]
        seeds = [s for s in seeds if s][:20]
        if not seeds:
            raise ValueError("Enter at least one seed keyword, topic, product or service")
        brand = project.get("brand_terms") or [project["name"]]
        city = body.get("city") if body.get("city") is not None else project.get("city", "")
        cid = self.latest_crawl_id(pid)
        site_phr = []
        if cid:
            site_phr = ((self.crawl(cid).get("meta") or {}).get("site_phrases")) or []
        comp_phr = []
        for row in self.db.query("SELECT id, meta FROM crawls WHERE project_id=? AND kind='competitor' AND state IN ('done','stopped') "
                                 "ORDER BY id DESC LIMIT 10", (pid,)):
            comp_phr += (row["meta"] or {}).get("site_phrases", [])
        rows = kwmod.expand_seeds(seeds, brand, city, site_phr, comp_phr)
        saved = {r["keyword"]: r for r in self.db.query("SELECT keyword, search_volume, volume_source FROM keywords WHERE project_id=?", (pid,))}
        if cid:
            mapping = kwmod.map_keywords_to_pages([r["keyword"] for r in rows], self._pages_text(cid, 1500))
            for r in rows:
                m = mapping.get(r["keyword"])
                r["mapped_url"] = m["url"] if m else None
                r["mapping_evidence"] = m["evidence"] if m else []
        for r in rows:
            s = saved.get(r["keyword"])
            if s and s.get("search_volume") is not None:
                r["search_volume"] = s["search_volume"]
                r["volume_status"] = f"Provider-reported ({s['volume_source']})"
        clusters = kwmod.cluster_keywords(rows)
        name_by_kw = {k: c["name"] for c in clusters for k in c["keywords"]}
        for r in rows:
            r["cluster"] = name_by_kw.get(r["keyword"])
            r["retrieved_at"] = time.time()
        return {"keywords": rows, "clusters": clusters, "based_on_crawl": cid,
                "sources_note": "Ideas come from your crawled pages, crawled competitor pages and seed+modifier templates. "
                                "Template ideas are not validated demand. " + kwmod.VOLUME_UNAVAILABLE}

    def save_keywords(self, pid, rows, list_name=""):
        now = time.time()
        n = 0
        with self.db.transaction() as conn:
            for r in rows[:5000]:
                kw = " ".join(str(r.get("keyword", "")).lower().split())
                if not kw:
                    continue
                intent = r.get("intent") or kwmod.classify_intent(kw)["intent"]
                reason = r.get("intent_reason") or kwmod.classify_intent(kw)["reason"]
                vol = r.get("search_volume")
                vol = int(vol) if str(vol or "").strip().isdigit() else None
                conn.execute(
                    "INSERT INTO keywords(project_id, keyword, source, intent, intent_reason, types, search_volume, volume_source, "
                    "cpc, difficulty, mapped_url, cluster, tags, list_name, created_at, updated_at) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?) "
                    "ON CONFLICT(project_id, keyword) DO UPDATE SET updated_at=excluded.updated_at, "
                    "list_name=CASE WHEN excluded.list_name!='' THEN excluded.list_name ELSE keywords.list_name END, "
                    "mapped_url=COALESCE(excluded.mapped_url, keywords.mapped_url), cluster=COALESCE(excluded.cluster, keywords.cluster), "
                    "search_volume=COALESCE(excluded.search_volume, keywords.search_volume), "
                    "volume_source=COALESCE(excluded.volume_source, keywords.volume_source)",
                    (pid, kw, r.get("source", "manual"), intent, reason, dumps(r.get("types") or kwmod.keyword_types(kw)),
                     vol, (r.get("volume_source") or "user import") if vol is not None else None,
                     float(r["cpc"]) if str(r.get("cpc") or "").replace(".", "", 1).isdigit() else None, None,
                     r.get("mapped_url"), r.get("cluster"), dumps(r.get("tags") or []), list_name or r.get("list_name", ""), now, now))
                n += 1
        return {"saved": n}

    def list_keywords(self, pid, f):
        where, args = ["project_id=?"], [pid]
        if f.get("intent"):
            where.append("intent=?"); args.append(f["intent"])
        if f.get("list"):
            where.append("list_name=?"); args.append(f["list"])
        if f.get("favorite"):
            where.append("favorite=1")
        if f.get("q"):
            where.append("keyword LIKE ?"); args.append(f"%{f['q']}%")
        if f.get("exclude"):
            for t in str(f["exclude"]).split(","):
                if t.strip():
                    where.append("keyword NOT LIKE ?"); args.append(f"%{t.strip()}%")
        if f.get("min_words"):
            where.append("(length(keyword) - length(replace(keyword,' ',''))+1) >= ?"); args.append(int(f["min_words"]))
        if f.get("max_words"):
            where.append("(length(keyword) - length(replace(keyword,' ',''))+1) <= ?"); args.append(int(f["max_words"]))
        if f.get("min_volume"):
            where.append("search_volume >= ?"); args.append(int(f["min_volume"]))
        rows = self.db.query(f"SELECT * FROM keywords WHERE {' AND '.join(where)} ORDER BY favorite DESC, keyword LIMIT 5000", args)
        lists = [r["list_name"] for r in self.db.query("SELECT DISTINCT list_name FROM keywords WHERE project_id=? AND list_name!=''", (pid,))]
        return {"keywords": rows, "lists": lists}

    def update_keyword(self, kid, body):
        r = self.db.one("SELECT * FROM keywords WHERE id=?", (kid,))
        if not r:
            raise KeyError("Keyword not found")
        hist = r["history"] or []
        sets, args = [], []
        for f in ("favorite", "list_name", "mapped_url", "tags", "search_volume", "volume_source"):
            if f in body:
                v = body[f]
                if f == "tags":
                    v = dumps([t.strip() for t in (v.split(",") if isinstance(v, str) else v) if t.strip()])
                if f == "favorite":
                    v = 1 if v else 0
                if f == "search_volume":
                    v = int(v) if str(v).strip().isdigit() else None
                    hist.append({"at": time.time(), "event": f"volume set to {v} ({body.get('volume_source', 'manual')})"})
                sets.append(f"{f}=?"); args.append(v)
        if sets:
            sets += ["history=?", "updated_at=?"]
            args += [dumps(hist[-50:]), time.time()]
            self.db.execute(f"UPDATE keywords SET {', '.join(sets)} WHERE id=?", args + [kid])
        return self.db.one("SELECT * FROM keywords WHERE id=?", (kid,))

    def delete_keywords(self, pid, ids):
        self.db.executemany("DELETE FROM keywords WHERE project_id=? AND id=?", [(pid, int(i)) for i in ids])

    def import_keywords_csv(self, pid, text, list_name=""):
        reader = csv.DictReader(io.StringIO(text))
        if not reader.fieldnames:
            raise ValueError("CSV is empty")
        fields = {f.lower().strip(): f for f in reader.fieldnames}
        kcol = fields.get("keyword") or fields.get("keywords") or fields.get("query") or reader.fieldnames[0]
        vcol = fields.get("search_volume") or fields.get("volume") or fields.get("avg. monthly searches")
        rows = []
        for r in reader:
            row = {"keyword": r.get(kcol, ""), "source": "csv import"}
            if vcol and str(r.get(vcol, "")).replace(",", "").strip().isdigit():
                row["search_volume"] = int(str(r[vcol]).replace(",", "").strip())
                row["volume_source"] = "user CSV import"
            rows.append(row)
        return self.save_keywords(pid, rows, list_name)

    def site_keywords(self, cid):
        meta = self.crawl(cid).get("meta") or {}
        return {"site_phrases": meta.get("site_phrases", []), "cannibalization": meta.get("cannibalization", []),
                "keyword_coverage": meta.get("keyword_coverage"), "page_cap": meta.get("keyword_page_cap")}

    # ------------------------------------------------------------------ competitors
    def competitor_overview(self, pid):
        project = self.get_project(pid)
        mine_id = self.latest_crawl_id(pid)
        out = {"site": None, "competitors": [], "gaps": {}}
        mine_meta = {}
        if mine_id:
            c = self.crawl(mine_id)
            mine_meta = c.get("meta") or {}
            out["site"] = {"url": project["url"], "crawl_id": mine_id, "summary": mine_meta.get("summary"),
                           "scores": c.get("scores"), "pages": (c.get("stats") or {}).get("crawled")}
        for comp in project.get("competitors") or []:
            url = comp if "://" in comp else "https://" + comp
            n = normalize_url(url)
            row = self.db.one("SELECT id, state, meta, stats, scores, finished_at, target_url FROM crawls WHERE project_id=? AND kind='competitor' "
                              "AND (target_url=? OR target_url LIKE ?) ORDER BY id DESC LIMIT 1", (pid, n, f"%{site_key(urlparse(n).hostname)}%"))
            entry = {"domain": comp, "url": n, "crawl": None}
            if row:
                if row["id"] in self.running:
                    row["state"] = "running"
                    row["stats"] = self.running[row["id"]].stats()
                meta = row.get("meta") or {}
                entry["crawl"] = {"id": row["id"], "state": row["state"], "finished_at": row["finished_at"],
                                  "summary": meta.get("summary"), "scores": row.get("scores"), "stats": row.get("stats")}
                if meta.get("site_phrases") and mine_meta.get("site_phrases") is not None:
                    out["gaps"][comp] = kwmod.content_gap(mine_meta.get("site_phrases", []), meta["site_phrases"])
            out["competitors"].append(entry)
        # extra metrics, homepage speed, change watch and gaps with your closest page
        if out["site"]:
            out["site"]["metrics"] = self.crawl_metrics(mine_id)
            out["site"]["speed"] = self._latest_speed(pid, project["url"])
        for e in out["competitors"]:
            c = e.get("crawl")
            if c and c["state"] in ("done", "stopped"):
                c["metrics"] = self.crawl_metrics(c["id"])
                prev = self.db.scalar("SELECT MAX(id) FROM crawls WHERE project_id=? AND kind='competitor' AND target_url=(SELECT target_url FROM crawls WHERE id=?) "
                                      "AND state IN ('done','stopped') AND id<?", (pid, c["id"], c["id"]))
                if prev:
                    cmp = self.compare(prev, c["id"])
                    c["changes"] = {"since_crawl": prev, "new_pages": cmp["added_urls"][:50], "removed_pages": cmp["removed_urls"][:50],
                                    "title_changes": cmp["title_changes"][:30], "structured_data_changes": cmp["structured_data_changes"][:30],
                                    "content_changed": len(cmp["content_changed"]), "word_count_changes": cmp["word_count_changes"][:30]}
            e["speed"] = self._latest_speed(pid, e["url"])
        if mine_id and out["gaps"]:
            mine_pages = self._closest_page_index(mine_id)
            comp_crawl = {e["domain"]: e["crawl"]["id"] for e in out["competitors"] if e.get("crawl")}
            for dom, gaps in out["gaps"].items():
                for g in gaps[:80]:
                    g["closest_page"] = self._closest_page(g["phrase"], mine_pages)
                    g["competitor_crawl_id"] = comp_crawl.get(dom)
                    g["suggestion"] = ("Improve your closest page to cover this topic" if g["closest_page"] and g["closest_page"]["score"] >= 2
                                       else "Consider a new page (or section) on this topic")
        out["note"] = ("Comparison uses only pages crawled from each site. Organic rankings, traffic and backlinks are not "
                       "available without a connected data provider.")
        return out

    def crawl_metrics(self, cid):
        """Comparable numbers for a crawl (your site or a competitor's)."""
        r = self.db.one("SELECT COUNT(*) pages, ROUND(AVG(word_count)) words, ROUND(AVG(response_ms)) ms, ROUND(AVG(depth),1) depth, "
                        "SUM(CASE WHEN depth IS NULL THEN 1 ELSE 0 END) unlinked, ROUND(AVG(score)) score, "
                        "SUM(CASE WHEN COALESCE(title,'')!='' THEN 1 ELSE 0 END) titled FROM pages "
                        "WHERE crawl_id=? AND kind='page' AND status BETWEEN 200 AND 299 AND COALESCE(json_extract(data,'$.final_url'),'')=''", (cid,)) or {}
        broken = self.db.scalar("SELECT COUNT(*) FROM pages WHERE crawl_id=? AND kind='page' AND (status>=400 OR status IS NULL)", (cid,)) or 0
        links = self.db.scalar("SELECT COUNT(*) FROM links WHERE crawl_id=? AND internal=1 AND tag IN ('a','area')", (cid,)) or 0
        tech = [t["name"] for t in self.technologies(cid)["technologies"] if t["category"] in
                ("CMS", "E-commerce", "Page builder", "JavaScript framework", "Analytics", "Tag manager", "CDN", "Hosting / PaaS", "SEO plugin")][:12]
        pages = r.get("pages") or 0
        return {"pages": pages, "avg_words": r.get("words"), "avg_response_ms": r.get("ms"), "avg_click_depth": r.get("depth"),
                "not_linked": r.get("unlinked") or 0, "avg_score": r.get("score"), "pct_titled": round(100 * (r.get("titled") or 0) / pages) if pages else None,
                "broken": broken, "links_per_page": round(links / pages, 1) if pages else None, "technologies": tech}

    def _latest_speed(self, pid, url):
        from .urls import normalize_url
        n = (normalize_url(url) or url).rstrip("/")
        row = self.db.one("SELECT data, fetched_at FROM pagespeed WHERE project_id=? AND (url=? OR url=?) ORDER BY fetched_at DESC LIMIT 1", (pid, n, n + "/"))
        if not row:
            return None
        d = row["data"] or {}
        lab = d.get("lab") or {}
        return {"performance": (d.get("category_scores") or {}).get("performance"), "lcp": (lab.get("largest-contentful-paint") or {}).get("display"),
                "lcp_ms": (lab.get("largest-contentful-paint") or {}).get("value"), "fetched_at": row["fetched_at"]}

    def test_competitor_speed(self, pid):
        """Speed-test your homepage and each competitor's homepage in the background (local Lighthouse when installed)."""
        project = self.get_project(pid)
        urls = [project["url"]] + [c if "://" in c else "https://" + c for c in project.get("competitors") or []]
        job = self.speed_jobs.get(f"comp{pid}")
        if job and job["state"] == "running":
            raise ValueError("Homepage speed tests are already running")
        job = {"state": "running", "total": len(urls), "done": 0, "errors": []}
        self.speed_jobs[f"comp{pid}"] = job

        def run():
            from .urls import normalize_url
            for u in urls:
                d = self.run_pagespeed(pid, normalize_url(u) or u, "mobile", auto=True, extra={"competitor_speed": True})
                if d.get("error"):
                    job["errors"].append({"url": u, "error": d["error"][:200]})
                job["done"] += 1
            job["state"] = "done"
        threading.Thread(target=run, daemon=True).start()
        return job

    def _closest_page_index(self, cid):
        from .redirects import _tokens
        out = []
        for r in self.db.query("SELECT url, title, data, substr(text,1,4000) t FROM pages WHERE crawl_id=? AND kind='page' AND status BETWEEN 200 AND 299", (cid,)):
            d = r["data"] or {}
            if d.get("final_url"):
                continue
            heads = " ".join(h["text"] for h in d.get("headings", []) if h["level"] <= 2)
            out.append({"url": r["url"], "title": r["title"] or "", "strong": set(_tokens(f"{r['title']} {heads}")), "body": set(_tokens(r["t"] or ""))})
        return out

    @staticmethod
    def _closest_page(phrase, pages):
        from .redirects import _tokens
        want = set(_tokens(phrase))
        if not want:
            return None
        best = max(pages, key=lambda p: (2 * len(want & p["strong"]) + len(want & p["body"])), default=None)
        if not best:
            return None
        score = 2 * len(want & best["strong"]) + len(want & best["body"])
        return {"url": best["url"], "title": best["title"], "score": score} if score else None

    @staticmethod
    def _sentence_grams(text, sizes=(2, 3), stop=None):
        """Phrase counts built inside sentences only, so the end of one sentence never joins the next."""
        from collections import Counter as _C
        grams = _C()
        for sent in re.split(r"[.!?;:|\n\u0964]+|\s[-–—]\s", (text or "").lower()):
            words = re.findall(r"[a-z0-9\u0900-\u0dff][a-z0-9'\u0900-\u0dff-]*", sent)
            for n in sizes:
                for i in range(len(words) - n + 1):
                    g = words[i:i + n]
                    if stop and (g[0] in stop or g[-1] in stop):
                        continue
                    if all(w.isdigit() for w in g):
                        continue
                    grams[" ".join(g)] += 1
        return grams

    def compare_pages(self, cid_a, url_a, cid_b, url_b):
        """Your page vs a competitor's page: content, structure, markup, and the phrases each uses that the other doesn't."""
        from collections import Counter as _C
        from .keywords import STOPWORDS

        def info(cid, url):
            r = self.db.one("SELECT url, title, word_count, response_ms, depth, data, text FROM pages WHERE crawl_id=? AND url=? AND kind='page'", (cid, url))
            if not r:
                raise KeyError(f"{url} isn't in crawl #{cid}")
            d = r["data"] or {}
            grams = self._sentence_grams(r["text"], (2, 3), STOPWORDS)
            schema = sorted({t for raw in (d.get("jsonld_raw") or []) + (d.get("microdata_json") or []) + (d.get("rdfa_json") or [])
                             for t in re.findall(r'"@type"\s*:\s*"([^"]+)"', raw or "")})
            links = self.db.query("SELECT internal FROM links WHERE crawl_id=? AND source=? AND tag IN ('a','area')", (cid, url))
            return {"url": url, "title": r["title"] or "", "description": (d.get("meta_descriptions") or [""])[0] or "", "words": r["word_count"] or 0,
                    "response_ms": r["response_ms"], "click_depth": r["depth"], "h1": [h["text"] for h in d.get("headings", []) if h["level"] == 1][:3],
                    "h2": [h["text"] for h in d.get("headings", []) if h["level"] == 2][:25], "schema": schema, "images": len(d.get("images") or []),
                    "images_without_alt": sum(1 for i in d.get("images") or [] if i.get("alt") is None),
                    "internal_links": sum(1 for l in links if l["internal"]), "external_links": sum(1 for l in links if not l["internal"]),
                    "faq_like": sum(1 for h in d.get("headings", []) if h["text"].strip().endswith("?")), "_grams": grams}
        a, b = info(cid_a, url_a), info(cid_b, url_b)
        ga, gb = a.pop("_grams"), b.pop("_grams")
        def pick(src, other, limit):
            rows = [(g, n) for g, n in src.most_common(600) if g not in other]
            repeated = [x for x in rows if x[1] >= 2]
            return [{"phrase": g, "count": n} for g, n in (repeated if len(repeated) >= 8 else rows)][:limit]  # hide one-offs when there's enough signal
        theirs = pick(gb, ga, 40)
        mine = pick(ga, gb, 25)
        shared = [{"phrase": g, "yours": ga[g], "theirs": gb[g]} for g, _ in (ga & gb).most_common(25)]
        return {"yours": a, "theirs": b, "only_theirs": theirs, "only_yours": mine, "shared": shared,
                "schema_missing": [t for t in b["schema"] if t not in a["schema"]],
                "h2_topics_missing": [h for h in b["h2"] if not set(re.findall(r"\w{4,}", h.lower())) & set(re.findall(r"\w{4,}", " ".join(a["h2"] + a["h1"] + [a["title"]]).lower()))][:15]}

    # ------------------------------------------------------------------ pagespeed
    # ---- speed test engines: local Lighthouse (no key, no quota) or Google's PageSpeed API (keyless shared quota)
    def speed_engine(self):
        """Resolve the engine to use now: 'local' or 'google'."""
        from .lighthouse import status as lh_status
        pref = self.db.get_setting("speed_engine", "auto") or "auto"
        if pref == "local":
            return "local"
        if pref == "google":
            return "google"
        return "local" if lh_status()["ready"] else "google"

    def psi_paused_until(self):
        until = self.db.get_setting("psi_paused_until", 0) or 0
        return until if until > time.time() else 0

    @staticmethod
    def _next_pacific_midnight():
        """Google's daily quota resets at midnight Pacific time."""
        from datetime import datetime, timedelta, timezone
        try:
            from zoneinfo import ZoneInfo
            tz = ZoneInfo("America/Los_Angeles")
        except Exception:  # Windows without the tzdata package: use PST
            tz = timezone(timedelta(hours=-8))
        now = datetime.now(tz)
        nxt = (now + timedelta(days=1)).replace(hour=0, minute=5, second=0, microsecond=0)
        return nxt.timestamp()

    def speed_status(self):
        from .lighthouse import status as lh_status
        return {"preference": self.db.get_setting("speed_engine", "auto") or "auto", "engine": self.speed_engine(),
                "local": lh_status(), "google_paused_until": self.psi_paused_until(),
                "google_key_set": bool(self.db.get_setting("pagespeed_api_key"))}

    def run_pagespeed(self, pid, url, strategy, auto=False, extra=None):
        from urllib.parse import urlparse as _up
        from .http import host_is_public
        engine = self.speed_engine()
        host = _up(url).hostname or ""
        private_ok = self.private_allowed()
        if engine == "local":
            if not private_ok and not host_is_public(host)[0]:
                return {"error": "Blocked for safety: that address is on a private network. Turn on private networks in Settings to test your own dev site.",
                        "url": url, "strategy": strategy, "engine": "local"}
            from .lighthouse import run_local
            data = run_local(url, strategy)
        else:
            if not host_is_public(host)[0]:
                return {"error": "Google can't reach local or private addresses. Use the local speed test for development sites.",
                        "url": url, "strategy": strategy, "engine": "google"}
            until = self.psi_paused_until()
            if until:
                return {"error": "Google's free shared quota is used up for today (it resets at midnight Pacific time). "
                                 "Install the local speed test on the PageSpeed screen to test without any key or limit.",
                        "url": url, "strategy": strategy, "engine": "google", "paused_until": until}
            from .pagespeed import run_pagespeed
            data = run_pagespeed(url, strategy, self.db.get_setting("pagespeed_api_key") or "")
            data["engine"] = "google"
            if data.get("error") and "HTTP 429" in data["error"]:
                self.db.set_setting("psi_paused_until", self._next_pacific_midnight())
                data["error"] = ("Google's free shared quota is used up for today, because every keyless user worldwide shares it. "
                                 "Automatic speed tests are paused until it resets (midnight Pacific time). "
                                 "Install the local speed test on the PageSpeed screen to test now, with no key and no limit.")
                data["paused_until"] = self.psi_paused_until()
        if not data.get("error"):
            if extra:
                data.update(extra)
            self.db.execute("INSERT INTO pagespeed(project_id, url, strategy, fetched_at, data) VALUES(?,?,?,?,?)",
                            (pid, url, strategy, time.time(), dumps(data)))
        return data

    # ---- bulk speed tests across crawled pages
    SPEED_CODES = ("lab_lcp_poor", "lab_cls_poor", "lab_tbt_poor", "lab_perf_poor", "carbon_rating_poor")

    def bulk_speed_targets(self, cid, limit=50, segment=None):
        args, extra = [cid], ""
        if segment:
            extra = " AND COALESCE(segment,'Other')=?"
            args.append(segment)
        rows = self.db.query("SELECT url, data FROM pages WHERE crawl_id=? AND kind='page' AND status BETWEEN 200 AND 299" + extra +
                             " ORDER BY COALESCE(link_score,-1) DESC, depth, id", args)
        out = []
        for r in rows:
            d = r["data"] or {}
            robots = " ".join(d.get("meta_robots") or []).lower()
            canon = (d.get("canonicals") or [None])[0]
            if d.get("final_url") or d.get("titles") is None or "noindex" in robots or (canon and canon.rstrip("/") != r["url"].rstrip("/")):
                continue
            out.append(r["url"])
            if len(out) >= limit:
                break
        return out

    def start_bulk_speed(self, pid, strategy="mobile", limit=50, segment=None):
        cid = self.latest_crawl_id(pid)
        if not cid:
            raise ValueError("Run a crawl first")
        job = self.speed_jobs.get(pid)
        if job and job["state"] == "running":
            raise ValueError("A bulk speed test is already running for this project")
        targets = self.bulk_speed_targets(cid, max(1, min(int(limit or 50), 500)), segment)
        if not targets:
            raise ValueError("No indexable pages to test in the latest crawl")
        job = {"state": "running", "crawl_id": cid, "strategy": strategy if strategy in ("mobile", "desktop") else "mobile",
               "engine": self.speed_engine(), "total": len(targets), "done": 0, "failed": 0, "current": None, "errors": [],
               "started_at": time.time(), "stop": False}
        self.speed_jobs[pid] = job
        threading.Thread(target=self._bulk_speed_run, args=(pid, cid, targets, job), daemon=True).start()
        return self.bulk_speed_status(pid)

    def _bulk_speed_run(self, pid, cid, targets, job):
        from .analyzer import _issue
        results, tested = [], []
        try:
            for url in targets:
                if job["stop"]:
                    job["state"] = "stopped"
                    break
                job["current"] = url
                data = self.run_pagespeed(pid, url, job["strategy"], auto=True, extra={"bulk_crawl_id": cid})
                if data.get("error"):
                    job["failed"] += 1
                    job["errors"].append({"url": url, "error": data["error"][:300]})
                    if data.get("paused_until"):  # Google's shared quota ran out: stop rather than fail every page
                        job["state"] = "stopped"
                        job["stop_reason"] = data["error"]
                        break
                else:
                    results.append(data)
                    tested.append(url)
                job["done"] += 1
            issues = []
            for d in results:
                lab, u = d.get("lab") or {}, d["url"]
                lcp = (lab.get("largest-contentful-paint") or {}).get("value")
                cls = (lab.get("cumulative-layout-shift") or {}).get("value")
                tbt = (lab.get("total-blocking-time") or {}).get("value")
                perf = (d.get("category_scores") or {}).get("performance")
                if lcp and lcp > 4000:
                    issues.append(_issue("lab_lcp_poor", u, {"lcp_ms": round(lcp), "strategy": d["strategy"]}, f"Largest Contentful Paint {lcp / 1000:.1f}s (poor is over 4.0s)."))
                if cls is not None and cls > 0.25:
                    issues.append(_issue("lab_cls_poor", u, {"cls": round(cls, 3), "strategy": d["strategy"]}, f"Cumulative Layout Shift {cls:.2f} (poor is over 0.25)."))
                if tbt and tbt > 600:
                    issues.append(_issue("lab_tbt_poor", u, {"tbt_ms": round(tbt), "strategy": d["strategy"]}, f"Total Blocking Time {round(tbt)}ms (poor is over 600ms)."))
                if perf is not None and perf < 50:
                    issues.append(_issue("lab_perf_poor", u, {"performance_score": perf, "strategy": d["strategy"]}, f"Lighthouse performance score {perf}/100."))
                cb = d.get("carbon") or {}
                if cb.get("rating") in ("E", "F"):
                    issues.append(_issue("carbon_rating_poor", u, {"grams_per_view": cb["grams_per_view"], "rating": cb["rating"], "transfer_kb": cb["transfer_kb"]},
                                         f"Estimated {cb['grams_per_view']} g CO2e per view (rating {cb['rating']})."))
            if tested:
                project = self.get_project(pid)
                self._sync_issues(pid, cid, issues, set(tested), project["url"], complete=False, only_codes=set(self.SPEED_CODES))
            if job["state"] == "running":
                job["state"] = "done"
        except Exception as e:
            job["state"] = "failed"
            job["errors"].append({"url": job.get("current"), "error": f"{type(e).__name__}: {e}"})
        finally:
            job["current"] = None
            job["finished_at"] = time.time()

    def bulk_speed_status(self, pid):
        job = dict(self.speed_jobs.get(pid) or {})
        job.pop("stop", None)
        cid = job.get("crawl_id") or self.latest_crawl_id(pid)
        rows = self.db.query("SELECT url, strategy, fetched_at, data FROM pagespeed WHERE project_id=? AND json_extract(data,'$.bulk_crawl_id')=? "
                             "ORDER BY fetched_at DESC", (pid, cid or 0))
        seen, results = set(), []
        for r in rows:
            key = (r["url"], r["strategy"])
            if key in seen:
                continue
            seen.add(key)
            d = r["data"] or {}
            lab = d.get("lab") or {}
            results.append({"url": r["url"], "strategy": r["strategy"], "fetched_at": r["fetched_at"], "engine": d.get("engine"),
                            "scores": d.get("category_scores") or {},
                            "lcp": (lab.get("largest-contentful-paint") or {}).get("display"), "cls": (lab.get("cumulative-layout-shift") or {}).get("display"),
                            "tbt": (lab.get("total-blocking-time") or {}).get("display"), "carbon": d.get("carbon")})
        grams = [x["carbon"]["grams_per_view"] for x in results if x.get("carbon")]
        return {"job": job or None, "crawl_id": cid, "results": results,
                "carbon_average": {"grams_per_view": round(sum(grams) / len(grams), 3), "rating": __import__("seo.carbon", fromlist=["rating"]).rating(sum(grams) / len(grams))} if grams else None}

    def stop_bulk_speed(self, pid):
        job = self.speed_jobs.get(pid)
        if job and job["state"] == "running":
            job["stop"] = True
        return self.bulk_speed_status(pid)

    def list_pagespeed(self, pid):
        return self.db.query("SELECT id, url, strategy, fetched_at, data FROM pagespeed WHERE project_id=? ORDER BY id DESC LIMIT 100", (pid,))

    # ------------------------------------------------------------------ scheduler
    def start_scheduler(self):
        threading.Thread(target=self._scheduler_loop, daemon=True).start()

    def _scheduler_loop(self):
        while not self._sched_stop.wait(60):
            try:
                self.run_due_schedules()
            except Exception as e:
                print("Scheduler error:", e)
            try:
                self.apply_retention()
            except Exception as e:
                print("Crawl retention failed:", e)
            try:  # documentation-update monitor (daily, only when enabled)
                if self.db.get_setting("kb_auto_check", False) and time.time() - (self.db.get_setting("kb_last_feed_check", 0) or 0) > 86400:
                    self.kb.check_updates(self.kb_fetcher())
            except Exception as e:
                print("Knowledge update check failed:", e)

    def kb_fetcher(self):
        from .http import Fetcher
        return Fetcher(timeout=30, retries=1, allow_private=self.private_allowed())

    def run_due_schedules(self, now=None):
        now = now or time.time()
        started = []
        for p in self.db.query("SELECT id, schedule, last_scheduled_at FROM projects WHERE schedule != 'none'"):
            interval = SCHEDULES.get(p["schedule"])
            if not interval or (p["last_scheduled_at"] and now - p["last_scheduled_at"] < interval):
                continue
            try:
                cid = self.start_crawl(p["id"], trigger="scheduled")
                started.append(cid)
                self.db.execute("UPDATE projects SET last_scheduled_at=? WHERE id=?", (now, p["id"]))
            except RuntimeError:
                pass
        return started

    # ------------------------------------------------------------------ after each site crawl: Google orphans, email report
    def _after_site_crawl(self, project, crawl_id, log):
        pid = project["id"]
        try:
            st = self.gsc.status()
            sources = [s for s, ok in (("gsc", st["features"].get("search_console") and self.db.get_setting(f"gsc_property_{pid}")),
                                       ("ga", st["features"].get("analytics") and self.db.get_setting(f"ga4_property_{pid}"))) if ok]
            if st["connected"] and sources:
                rep = self.orphan_report(pid, crawl_id, sources, sync=True)
                log(f"[{time.strftime('%H:%M:%S')}] Google data: {len(rep['orphans'])} page(s) known to Google but not reached by links")
        except Exception as e:
            log(f"[{time.strftime('%H:%M:%S')}] Google data check skipped: {e}")
        try:
            trigger = self.db.scalar("SELECT trigger FROM crawls WHERE id=?", (crawl_id,))
            mode = ((project.get("alert_config") or {}).get("email_mode") or "off")
            if mode == "all" or (mode == "scheduled" and trigger == "scheduled"):
                res = self.send_crawl_report(pid, crawl_id)
                log(f"[{time.strftime('%H:%M:%S')}] Email report sent to {', '.join(res['to'])}")
        except Exception as e:
            log(f"[{time.strftime('%H:%M:%S')}] Email report failed: {e}")

    # ------------------------------------------------------------------ email
    def email_settings(self, public=True):
        cfg = dict(self.db.get_setting("smtp", {}) or {})
        if public:
            cfg["password_set"] = bool(cfg.pop("password", ""))
        return cfg

    def save_email_settings(self, body):
        from .mailer import validate_settings, parse_addresses
        old = self.db.get_setting("smtp", {}) or {}
        cfg = dict(body)
        if not cfg.get("password"):
            cfg["password"] = old.get("password", "")  # blank field keeps the saved password
        clean = validate_settings(cfg)
        if clean["default_to"]:
            parse_addresses(clean["default_to"])
        self.db.set_setting("smtp", clean)
        return self.email_settings()

    def send_test_email(self, to=None):
        from .mailer import send
        cfg = self.db.get_setting("smtp", {}) or {}
        return send(cfg, to or cfg.get("default_to") or cfg.get("from_addr"), "SiteCrawler test email",
                    "This is a test email from SiteCrawler. Email reports are working.")

    def send_crawl_report(self, pid, cid, to=None):
        from html import escape as esc
        from .mailer import send
        cfg = self.db.get_setting("smtp", {}) or {}
        project = self.get_project(pid)
        to = to or (project.get("alert_config") or {}).get("email_to") or cfg.get("default_to")
        if not to:
            raise ValueError("Add a recipient in the project's alert settings or the email settings")
        c = self.crawl(cid)
        sc = c.get("scores") or {}
        prev = self.db.scalar("SELECT MAX(id) FROM crawls WHERE project_id=? AND kind='site' AND state IN ('done','stopped') AND id<?", (pid, cid))
        cmp = self.compare(prev, cid) if prev else None
        delta = (cmp or {}).get("score_change", {}).get("overall")
        open_issues = self.db.query("SELECT name, url, severity FROM issues WHERE project_id=? AND status IN ('open','in_progress') AND last_crawl_id=? "
                                    "ORDER BY CASE severity WHEN 'critical' THEN 0 WHEN 'warning' THEN 1 ELSE 2 END, id LIMIT 15", (pid, cid))
        counts = (c.get("meta") or {}).get("issue_counts") or {}
        new_crit = sum(v for k, v in ((cmp or {}).get("issues_new_by_code") or {}).items()
                       if (self.db.scalar("SELECT severity FROM issues WHERE project_id=? AND code=? LIMIT 1", (pid, k)) == "critical"))
        subject = (f"SiteCrawler: {project['name']} scored {sc.get('overall', '–')}" + (f" ({'+' if delta > 0 else ''}{delta})" if delta else "")
                   + (f" – {new_crit} new critical finding(s)" if new_crit else ""))
        lines = [f"SiteCrawler report for {project['name']} ({project['url']})", f"Crawl #{cid}, finished {time.strftime('%Y-%m-%d %H:%M', time.localtime(c.get('finished_at') or 0))}", "",
                 "Scores: " + ", ".join(f"{k} {v}" for k, v in sc.items()), f"Open findings: {counts.get('critical', 0)} critical, {counts.get('warning', 0)} warnings, {counts.get('notice', 0)} notices"]
        if cmp:
            lines += ["", "Changes since the previous crawl:", f"  {cmp['issues_new']} new findings, {cmp['issues_resolved']} resolved",
                      f"  {len(cmp['new_broken'])} newly broken URLs, {len(cmp['fixed_broken'])} fixed", f"  {len(cmp['added_urls'])} new URLs, {len(cmp['removed_urls'])} no longer found",
                      f"  {len(cmp['title_changes'])} title changes, {len(cmp['indexability_changes'])} indexability changes"]
            lines += [f"    + {code}: {n}" for code, n in sorted(cmp["issues_new_by_code"].items(), key=lambda x: -x[1])[:8]]
        lines += ["", "Top open findings:"] + [f"  [{i['severity']}] {i['name']} – {i['url']}" for i in open_issues]
        lines += ["", f"Details: {self.base_url()}/#/dashboard", "The issues CSV is attached."]
        rows = "".join(f"<tr><td>{esc(i['severity'])}</td><td>{esc(i['name'])}</td><td style='word-break:break-all'>{esc(i['url'])}</td></tr>" for i in open_issues)
        html = (f"<div style='font-family:Segoe UI,Arial,sans-serif;max-width:720px'><h2 style='margin:0 0 4px'>{esc(project['name'])}: score {esc(str(sc.get('overall', '–')))}"
                + (f" <span style='color:{'#15803d' if delta > 0 else '#b91c1c'}'>({'+' if delta > 0 else ''}{delta})</span>" if delta else "") + "</h2>"
                f"<p style='color:#555;margin:0 0 12px'>{esc(project['url'])} · crawl #{cid}</p>"
                + "<p>" + " · ".join(f"<b>{esc(k)}</b> {esc(str(v))}" for k, v in sc.items()) + "</p>"
                + (f"<p><b>Since the previous crawl:</b> {cmp['issues_new']} new findings, {cmp['issues_resolved']} resolved, {len(cmp['new_broken'])} newly broken URLs, "
                   f"{len(cmp['indexability_changes'])} indexability changes.</p>" if cmp else "")
                + f"<h3>Top open findings</h3><table cellpadding='6' style='border-collapse:collapse;font-size:13px'>{rows}</table>"
                f"<p style='color:#555'>Details: {esc(self.base_url())}/#/dashboard. The issues CSV is attached.</p></div>")
        csv_bytes = self.export_csv(cid, "issues").encode("utf-8")
        res = send(cfg, to, subject, "\n".join(lines), html, [(f"issues-crawl-{cid}.csv", csv_bytes, "text/csv")])
        self.db.log("email_report", f"crawl {cid} report sent to {', '.join(res['to'])}")
        return res

    # ------------------------------------------------------------------ Google Analytics 4 joined with the crawl
    def _page_index(self, cid):
        from urllib.parse import urlparse as _up
        out = {}
        for r in self.db.query("SELECT url, status, data, segment FROM pages WHERE crawl_id=? AND kind IN ('page','blocked')", (cid,)):
            d = r["data"] or {}
            p = _up(r["url"])
            robots = " ".join(d.get("meta_robots") or []).lower() + " " + (d.get("headers") or {}).get("x-robots-tag", "").lower()
            canon = (d.get("canonicals") or [None])[0]
            indexable = bool(r["status"] and 200 <= r["status"] < 300 and not d.get("final_url") and "noindex" not in robots
                             and (not canon or canon.rstrip("/") == r["url"].rstrip("/")))
            key = (p.path.rstrip("/") or "/") + (("?" + p.query) if p.query else "")
            out[key] = {"url": r["url"], "status": r["status"], "indexable": indexable, "redirect": bool(d.get("final_url")),
                        "noindex": "noindex" in robots, "segment": r["segment"]}
        return out

    def analytics_report(self, pid, days=28):
        from urllib.parse import urlparse as _up
        prop = self.db.get_setting(f"ga4_property_{pid}")
        if not prop:
            raise ValueError("Choose the Google Analytics 4 property for this project first")
        cid = self.latest_crawl_id(pid)
        ga = self.gsc.ga_pages(prop, days)
        idx = self._page_index(cid) if cid else {}
        rows, seen = [], set()
        for g in ga["rows"]:
            p = _up(g["path"])
            key = (p.path.rstrip("/") or "/") + (("?" + p.query) if p.query else "")
            c = idx.get(key) or idx.get(p.path.rstrip("/") or "/")
            if c:
                seen.add(c["url"])
            rows.append(dict(g, url=c["url"] if c else None, status=c["status"] if c else None, indexable=c["indexable"] if c else None,
                             in_crawl=bool(c), problem=(("broken" if c["status"] and c["status"] >= 400 else "redirect" if c["redirect"] else
                                                         "noindex" if c["noindex"] else None) if c else None)))
        healthy_no_traffic = [c["url"] for c in idx.values() if c["indexable"] and c["url"] not in seen][:500]
        return {"property": prop, "days": days, "crawl_id": cid, "rows": rows[:2000],
                "traffic_on_problem_pages": [r for r in rows if r["problem"] and r["views"] > 0][:300],
                "healthy_no_traffic": healthy_no_traffic,
                "not_in_crawl": [r for r in rows if not r["in_crawl"] and r["views"] > 0][:300],
                "note": "GA4 page paths are matched to crawled URLs by path. Pages with no views may simply be new or seasonal."}

    # ------------------------------------------------------------------ orphan pages known to Google
    def orphan_report(self, pid, cid=None, sources=("gsc", "ga"), days=28, sync=False):
        """Pages that appear in Search Console or Analytics but that no crawled link (or the crawl) reached."""
        from urllib.parse import urlparse as _up
        from .urls import site_key, normalize_url
        cid = cid or self.latest_crawl_id(pid)
        if not cid:
            raise ValueError("Run a crawl first")
        project = self.get_project(pid)
        root = site_key(_up(project["url"]).hostname or "")
        origin = "{0.scheme}://{0.netloc}".format(_up(project["url"]))
        idx = self._page_index(cid)
        crawled_keys = set(idx)
        found, errors = {}, []

        def consider(url, src, metrics):
            p = _up(url)
            if site_key(p.hostname or "") != root:
                return
            key = (p.path.rstrip("/") or "/") + (("?" + p.query) if p.query else "")
            if key in crawled_keys or (p.path.rstrip("/") or "/") in crawled_keys:
                return
            n = normalize_url(url, param_mode="keep") or url
            e = found.setdefault(n, {"url": n, "sources": [], "clicks": 0, "impressions": 0, "views": 0, "sessions": 0})
            if src not in e["sources"]:
                e["sources"].append(src)
            for k, v in metrics.items():
                e[k] += v
        if "gsc" in sources and self.db.get_setting(f"gsc_property_{pid}"):
            try:
                for r in self.gsc.query(self.db.get_setting(f"gsc_property_{pid}"), days, ("page",), row_limit=5000)["rows"]:
                    if r["impressions"] > 0:
                        consider(r["page"], "Search Console", {"clicks": r["clicks"], "impressions": r["impressions"]})
            except ValueError as e:
                errors.append(f"Search Console: {e}")
        if "ga" in sources and self.db.get_setting(f"ga4_property_{pid}"):
            try:
                for r in self.gsc.ga_pages(self.db.get_setting(f"ga4_property_{pid}"), days)["rows"]:
                    if r["views"] > 0 and r["path"].startswith("/"):
                        consider(origin + r["path"], "Analytics", {"views": r["views"], "sessions": r["sessions"]})
            except ValueError as e:
                errors.append(f"Analytics: {e}")
        orphans = sorted(found.values(), key=lambda x: -(x["impressions"] + x["views"]))
        if sync and not errors:
            from .analyzer import _issue
            issues = [_issue("orphan_known_to_google", o["url"], {"seen_in": o["sources"], "clicks": o["clicks"], "impressions": o["impressions"],
                                                                   "views": o["views"]},
                             "Google " + (" and Analytics" if len(o["sources"]) > 1 else "") + f"knows this page ({', '.join(o['sources'])}), "
                             "but no crawled page links to it.") for o in orphans[:300]]
            checked = {i["url"] for i in self.db.query("SELECT url FROM issues WHERE project_id=? AND code='orphan_known_to_google'", (pid,))}
            checked |= {c["url"] for c in idx.values()} | {o["url"] for o in orphans}
            self._sync_issues(pid, cid, issues, checked, project["url"], complete=False, only_codes={"orphan_known_to_google"})
        return {"crawl_id": cid, "orphans": orphans[:1000], "errors": errors, "sources": list(sources)}

    # ------------------------------------------------------------------ technologies
    def technologies(self, cid):
        from .techdetect import outdated
        rows = self.db.query("SELECT url, json_extract(data,'$.tech') t FROM pages WHERE crawl_id=? AND kind='page' AND json_extract(data,'$.tech') IS NOT NULL", (cid,))
        agg, scanned = {}, 0
        for r in rows:
            techs = r["t"] if isinstance(r["t"], list) else json.loads(r["t"] or "[]")
            scanned += 1
            for t in techs:
                a = agg.setdefault(t["name"], {"name": t["name"], "category": t["category"], "versions": Counter(), "pages": 0, "confidence": "low",
                                               "evidence": [], "ids": set(), "example_url": r["url"]})
                a["pages"] += 1
                if t.get("version"):
                    a["versions"][t["version"]] += 1
                if ["low", "medium", "high"].index(t["confidence"]) > ["low", "medium", "high"].index(a["confidence"]):
                    a["confidence"] = t["confidence"]
                for e in t.get("evidence") or []:
                    if e not in a["evidence"] and len(a["evidence"]) < 5:
                        a["evidence"].append(e)
                a["ids"].update(t.get("ids") or [])
        out = []
        for a in agg.values():
            versions = [v for v, _ in a["versions"].most_common()]
            item = {"name": a["name"], "category": a["category"], "version": versions[0] if versions else None, "all_versions": versions[:5],
                    "pages": a["pages"], "share": round(100 * a["pages"] / max(1, scanned)), "confidence": a["confidence"], "evidence": a["evidence"],
                    "ids": sorted(a["ids"])[:10], "example_url": a["example_url"]}
            item["warning"] = outdated(item)
            out.append(item)
        out.sort(key=lambda x: (x["category"], -x["pages"], x["name"]))
        return {"crawl_id": cid, "pages_scanned": scanned, "technologies": out,
                "note": "Detected from headers, cookies, generator tags, script/stylesheet URLs, HTML patterns and (with rendering) JavaScript. Server-side tools behind a CDN are often invisible."}

    def tech_check(self, url, render=False):
        """Detect technologies on any single URL without a full audit (one request, like a browser visit)."""
        from .extract import extract
        from .http import Fetcher, decode_body
        from .techdetect import detect, outdated, js_probe_script
        from .urls import normalize_url
        u = normalize_url(url if "://" in url else "https://" + url, param_mode="keep")
        if not u:
            raise ValueError("Enter a website address, e.g. sweetcrumb.in")
        f = Fetcher(timeout=20, retries=1, allow_private=self.private_allowed())
        r = f.fetch(u, read="html")
        if r.get("status") is None:
            raise ValueError(f"Couldn't open {u}: {r.get('error') or 'no response'}")
        html = decode_body(r["body"], r.get("content_type", "")) if r.get("body") else ""
        d = extract(html) if html else {"scripts": [], "stylesheets": [], "meta": {}}
        js, render_note = None, None
        if render:
            from .render import get_renderer
            rnd, why = get_renderer()
            if rnd:
                try:
                    diag = rnd.render(r.get("final_url") or u, timeout=20, extras={"tech_js": js_probe_script()})
                    js = diag.get("js_tech")
                except Exception as e:
                    render_note = f"Rendering failed: {e}"
                finally:
                    rnd.close()
            else:
                render_note = f"JavaScript rendering unavailable: {why}"
        techs = detect(html, r.get("headers") or {}, (r.get("headers") or {}).get("set-cookie") or [], d.get("scripts", []), d.get("stylesheets", []),
                       d.get("meta") or {}, js)
        for t in techs:
            t["warning"] = outdated(t)
            t.pop("score", None)
        return {"url": u, "final_url": r.get("final_url") or u, "status": r.get("status"), "technologies": techs, "rendered": bool(js is not None),
                "render_note": render_note}

    # ------------------------------------------------------------------ AI search & local SEO report (seo-geo, seo-local skills)
    def geo_local_report(self, cid):
        from . import geolocal
        c = self.crawl(cid)
        meta = c.get("meta") or {}
        sc = meta.get("site_checks") or {}
        start = meta.get("start_url") or self.get_project(c["project_id"])["url"]
        rows = self.db.query("SELECT url, title, status, category, data FROM pages WHERE crawl_id=? AND kind='page' AND status BETWEEN 200 AND 299 "
                             "AND COALESCE(json_extract(data,'$.final_url'),'')='' LIMIT 3000", (cid,))
        pages = []
        for r in rows:
            d = dict(r["data"] or {})
            d.update(url=r["url"], title=r["title"], status=r["status"], kind="page")
            pages.append((d, r["category"]))
        geo = [(d, cat, geolocal.page_geo(d)) for d, cat in pages]
        n = max(1, len(geo))
        pct = lambda key: round(100 * sum(1 for _, _, g in geo if g["checks"][key]) / n)
        articles = [g for _, cat, g in geo if cat == "blog_article"]
        js_pages = self.db.scalar("SELECT COUNT(DISTINCT url) FROM issues WHERE project_id=? AND last_crawl_id=? AND code IN ('js_content_dependent','app_shell_html') "
                                  "AND status IN ('open','in_progress')", (c["project_id"], cid)) or 0
        weakest = sorted(geo, key=lambda x: x[2]["readiness"])[:25]
        prof = geolocal.local_profile([d for d, _ in pages], start)
        gaps = geolocal.local_schema_gaps(prof["best_local_schema"]) if prof["local_schema"] else None
        prof.pop("best_local_schema", None)
        checklist = [
            ("Google Business Profile", "Claim and verify it, choose the most accurate primary category, add photos, hours and services, and get reviews steadily.", "business.google.com"),
            ("Bing Places", "Claim it: Bing powers Copilot and is a source for ChatGPT.", "bingplaces.com"),
            ("Apple Business Connect", "Claim your Apple Maps listing.", "businessconnect.apple.com"),
            ("Justdial", "Major Indian local directory; keep name, phone and area identical to your site.", "justdial.com"),
            ("Sulekha", "Indian service directory with reviews.", "sulekha.com"),
            ("Facebook / Instagram business pages", "Use the same name and phone; add them to sameAs in your schema.", ""),
            ("Reviews", "Ask every customer; reply to reviews; aim for no gaps longer than 2–3 weeks. Never pre-screen who gets asked (review gating is against Google policy).", ""),
        ]
        return {
            "crawl_id": cid,
            "ai": {"crawlers": sc.get("ai_crawlers") or [], "robots_found": sc.get("robots_found"), "llms_txt": sc.get("llms_txt"),
                   "content_signals": sc.get("content_signals") or [], "private_disallows": sc.get("private_disallows") or [],
                   "pages": len(geo), "pct_question_headings": pct("question_headings"), "pct_lists_or_tables": pct("lists_or_tables"),
                   "pct_early_answer": pct("early_direct_answer"), "pct_short_paragraphs": pct("short_paragraphs"),
                   "articles": len(articles), "articles_dated": sum(1 for g in articles if g["dated"]), "js_dependent_pages": js_pages,
                   "avg_readiness": round(sum(g["readiness"] for _, _, g in geo) / n) if geo else None,
                   "weakest_pages": [{"url": d["url"], "title": d.get("title") or "", "readiness": g["readiness"],
                                      "missing": [k for k, v in g["checks"].items() if not v]} for d, _, g in weakest],
                   "note": "Google says optimising for AI search is still SEO. Readiness is a checklist heuristic for quotable passages, not a prediction of citations."},
            "local": dict(prof, schema_gaps=gaps, manual_checklist=[{"item": a, "advice": b, "site": s} for a, b, s in checklist],
                          note="Checked from your website only. Business Profile category, reviews, rankings in the map pack and directory listings can't be seen from your site; use the checklist."),
        }

    # ------------------------------------------------------------------ N-grams
    def ngrams(self, cid, n=2, url=None, segment=None, limit=200):
        from .keywords import STOPWORDS
        n = max(1, min(int(n or 2), 4))
        where, args = ["crawl_id=?", "kind='page'", "status BETWEEN 200 AND 299"], [cid]
        if url:
            where.append("url=?"); args.append(url)
        if segment:
            where.append("COALESCE(segment,'Other')=?"); args.append(segment)
        total, docs = Counter(), Counter()
        pages = 0
        for r in self.db.query(f"SELECT text FROM pages WHERE {' AND '.join(where)} LIMIT 5000", args):
            c = self._sentence_grams(r["text"], (n,), STOPWORDS if n > 1 else STOPWORDS)
            pages += 1
            total.update(c)
            docs.update(c.keys())
        rows = [{"gram": g, "count": k, "pages": docs[g]} for g, k in total.most_common(limit)]
        return {"n": n, "pages": pages, "rows": rows}

    # ------------------------------------------------------------------ segments
    def get_segments(self, pid):
        return self.db.get_setting(f"segments_{pid}", []) or []

    def save_segments(self, pid, segments):
        from .segments import validate
        self.get_project(pid)
        segs = validate(segments)
        self.db.set_setting(f"segments_{pid}", segs)
        cid = self.latest_crawl_id(pid)
        if cid:
            self.reassign_segments(pid, cid)
        return segs

    def reassign_segments(self, pid, cid):
        from .segments import assign
        segs = self.get_segments(pid)
        rows = self.db.query("SELECT id, url, status, title, category, word_count, depth, data FROM pages WHERE crawl_id=? AND kind='page'", (cid,))
        upd = [(assign(dict(r), segs), r["id"]) for r in rows]
        with self.db.transaction() as conn:
            conn.executemany("UPDATE pages SET segment=? WHERE id=?", upd)
        return len(upd)

    def segment_summary(self, pid, cid):
        rows = self.db.query("SELECT COALESCE(segment,'Other') segment, COUNT(*) pages, ROUND(AVG(score)) avg_score, "
                             "SUM(CASE WHEN status>=400 OR status IS NULL THEN 1 ELSE 0 END) broken, ROUND(AVG(word_count)) avg_words, "
                             "ROUND(AVG(inlinks),1) avg_inlinks FROM pages WHERE crawl_id=? AND kind='page' GROUP BY 1 ORDER BY pages DESC", (cid,))
        issue_rows = self.db.query("SELECT COALESCE(p.segment,'Other') segment, i.severity, COUNT(*) n FROM issues i JOIN pages p "
                                   "ON p.crawl_id=? AND p.url=i.url AND p.kind='page' WHERE i.project_id=? AND i.status IN ('open','in_progress') "
                                   "AND i.last_crawl_id=? GROUP BY 1, 2", (cid, pid, cid))
        by = defaultdict(dict)
        for r in issue_rows:
            by[r["segment"]][r["severity"]] = r["n"]
        out = [dict(r, issues=by.get(r["segment"], {})) for r in rows]
        colors = {s["name"]: s.get("color") for s in self.get_segments(pid)}
        for o in out:
            o["color"] = colors.get(o["segment"]) or ""
        return out

    # ------------------------------------------------------------------ stored source, anchor text, retention
    def screenshot_dir(self, cid):
        return os.path.join(os.path.dirname(os.path.abspath(self.db.path)), "screenshots", str(int(cid)))

    def screenshot(self, cid, url):
        import hashlib
        p = os.path.join(self.screenshot_dir(cid), hashlib.sha1(url.encode()).hexdigest()[:20] + ".jpg")
        if not os.path.isfile(p):
            raise KeyError("No screenshot for this page (turn on screenshots in crawl settings)")
        with open(p, "rb") as fh:
            return fh.read()

    def page_source(self, cid, url, rendered=False):
        import gzip as _gz
        col = "rendered_gz" if rendered else "html_gz"
        blob = self.db.scalar(f"SELECT {col} FROM pages WHERE crawl_id=? AND url=? AND kind='page'", (cid, url))
        if not blob:
            raise KeyError("No stored source for this page (turn on 'Store HTML' in crawl settings)")
        return _gz.decompress(blob).decode("utf-8", "replace")

    def anchor_report(self, cid, position=None, q=None, limit=500):
        where, args = ["crawl_id=?", "internal=1", "tag IN ('a','area')"], [cid]
        if position:
            where.append("position=?"); args.append(position)
        if q:
            where.append("anchor LIKE ?"); args.append(f"%{q}%")
        w = " AND ".join(where)
        anchors = self.db.query(f"SELECT anchor, COUNT(*) n, COUNT(DISTINCT target) targets, COUNT(DISTINCT source) sources, "
                                f"GROUP_CONCAT(DISTINCT position) positions FROM links WHERE {w} GROUP BY lower(anchor) ORDER BY n DESC LIMIT ?",
                                args + [limit])
        by_pos = {r["position"] or "unknown": r["n"] for r in self.db.query(
            "SELECT position, COUNT(*) n FROM links WHERE crawl_id=? AND internal=1 AND tag IN ('a','area') GROUP BY position", (cid,))}
        return {"anchors": anchors, "by_position": by_pos, "positions_recorded": any(k != "unknown" for k in by_pos)}

    def anchor_links(self, cid, anchor, limit=500):
        """Every internal link using this anchor text (case-insensitive): where it is, where it points, and the target's status."""
        rows = self.db.query("SELECT l.source, l.target, l.position, l.nofollow, l.anchor, p.status FROM links l LEFT JOIN pages p "
                             "ON p.crawl_id=l.crawl_id AND p.url=l.target AND p.kind='page' "
                             "WHERE l.crawl_id=? AND l.internal=1 AND l.tag IN ('a','area') AND lower(l.anchor)=lower(?) ORDER BY l.target, l.source LIMIT ?",
                             (cid, anchor, limit))
        targets = sorted({r["target"] for r in rows})
        return {"anchor": anchor, "links": rows, "targets": targets,
                "positions_recorded": any(r["position"] for r in rows)}

    _path_cache = {}

    def link_path(self, cid, url):
        """Shortest click path from the start page to this page, through followable internal links."""
        from .analyzer import link_graph, shortest_clicks
        n_links = self.db.scalar("SELECT COUNT(*) FROM links WHERE crawl_id=?", (cid,))
        cached = self._path_cache.get(cid)
        if not cached or cached[0] != n_links:
            links = [dict(r) for r in self.db.query("SELECT source, target, nofollow, internal, tag FROM links WHERE crawl_id=?", (cid,))]
            start = (self.crawl(cid).get("meta") or {}).get("start_url")
            dist, preds, routes = shortest_clicks(start, link_graph(links))
            cached = (n_links, start, dist, preds, routes)
            self._path_cache = {cid: cached}  # keep only the latest crawl in memory
        _, start, dist, preds, routes = cached
        page = self.db.one("SELECT url, json_extract(data,'$.referrer') ref FROM pages WHERE crawl_id=? AND url=? AND kind='page'", (cid, url))
        if not page:
            raise KeyError("URL not found in this crawl")
        linking = self.db.scalar("SELECT COUNT(DISTINCT source) FROM links WHERE crawl_id=? AND target=? AND internal=1 AND tag IN ('a','area') "
                                 "AND source != target", (cid, url)) or 0
        if url not in dist:
            ref = page["ref"] or ""
            how = "the XML sitemap" if ref == "(sitemap)" else "a manual or list-mode URL" if "list" in ref or "manual" in ref else \
                  "nofollow links only" if linking else "no crawled link"
            return {"url": url, "reachable": False, "clicks": None, "path": [], "routes": 0, "linking_pages": linking, "found_via": how}
        chain, cur = [url], url
        while cur != start and preds.get(cur):
            cur = preds[cur][0]
            chain.append(cur)
        chain.reverse()
        titles = {r["url"]: r["title"] for r in self.db.query(
            f"SELECT url, title FROM pages WHERE crawl_id=? AND url IN ({','.join('?' * len(chain))})", (cid, *chain))}
        steps = []
        for i, u in enumerate(chain):
            anchor = None
            if i:
                anchor = self.db.scalar("SELECT anchor FROM links WHERE crawl_id=? AND source=? AND target=? AND nofollow=0 ORDER BY anchor='' LIMIT 1",
                                        (cid, chain[i - 1], u))
            steps.append({"url": u, "title": titles.get(u) or "", "anchor": anchor})
        return {"url": url, "reachable": True, "clicks": dist[url], "path": steps, "routes": routes.get(url, 1),
                "linking_pages": linking, "shortest_route_parents": len(preds.get(url, []))}

    def depth_chart(self, cid):
        rows = self.db.query("SELECT depth, COUNT(*) n FROM pages WHERE crawl_id=? AND kind='page' AND status BETWEEN 200 AND 299 "
                             "AND COALESCE(json_extract(data,'$.final_url'),'')='' GROUP BY depth", (cid,))
        buckets = {"0": 0, "1": 0, "2": 0, "3": 0, "4+": 0}
        unlinked = 0
        for r in rows:
            if r["depth"] is None:
                unlinked += r["n"]
            else:
                buckets[str(r["depth"]) if r["depth"] < 4 else "4+"] += r["n"]
        return {"buckets": buckets, "not_linked": unlinked, "limit": self.analysis_settings()["deep_clicks"]}

    def apply_retention(self, now=None):
        """Delete crawls older than the retention period, always keeping the latest finished crawl of each kind per project."""
        days = int(self.db.get_setting("crawl_retention_days", 0) or 0)
        if days <= 0:
            return 0
        cutoff = (now or time.time()) - days * 86400
        keep = {r["id"] for r in self.db.query("SELECT MAX(id) id FROM crawls WHERE state IN ('done','stopped') GROUP BY project_id, kind")}
        old = [r["id"] for r in self.db.query("SELECT id FROM crawls WHERE COALESCE(finished_at, started_at) < ? AND state NOT IN ('running','analyzing')",
                                               (cutoff,)) if r["id"] not in keep and r["id"] not in self.running]
        with self.db.transaction() as conn:
            for cid in old:
                conn.execute("DELETE FROM pages WHERE crawl_id=?", (cid,))
                conn.execute("DELETE FROM links WHERE crawl_id=?", (cid,))
                conn.execute("DELETE FROM alerts WHERE crawl_id=?", (cid,))
                conn.execute("DELETE FROM crawls WHERE id=?", (cid,))
        import shutil
        for cid in old:
            shutil.rmtree(self.screenshot_dir(cid), ignore_errors=True)
        if old:
            self.db.log("crawl_retention", f"deleted {len(old)} crawl(s) older than {days} days")
        return len(old)

    # ------------------------------------------------------------------ custom extraction, list mode, sitemap
    def custom_results(self, cid, rule=None, only=None):
        rows = self.db.query("SELECT url, json_extract(data,'$.custom') c FROM pages WHERE crawl_id=? AND kind='page' "
                             "AND json_extract(data,'$.custom') IS NOT NULL ORDER BY id", (cid,))
        out, names = [], []
        for r in rows:
            c = r["c"] if isinstance(r["c"], dict) else json.loads(r["c"] or "{}")
            for n in c:
                if n not in names:
                    names.append(n)
            if rule and only in ("match", "no_match"):
                hit = (c.get(rule) or {}).get("match")
                if (only == "match") != bool(hit):
                    continue
            out.append({"url": r["url"], "results": c})
        summary = {n: sum(1 for x in out if (x["results"].get(n) or {}).get("match")) for n in names}
        crawl = self.crawl(cid)
        defs = {r["name"]: r for r in ((self.get_project(crawl["project_id"]).get("crawl_config") or {}).get("custom_rules") or [])}
        for r in (self.get_project(crawl["project_id"]).get("crawl_config") or {}).get("custom_js") or []:
            defs.setdefault(r.get("name"), {"name": r.get("name"), "type": "js", "pattern": "custom JavaScript"})
        total = self.db.scalar("SELECT COUNT(*) FROM pages WHERE crawl_id=? AND kind='page' AND status BETWEEN 200 AND 299", (cid,)) or 0
        return {"rules": names, "pages": out, "matches": summary, "definitions": defs, "pages_total": total}

    def save_custom_rules(self, pid, rules):
        from .custom import validate_rules
        p = self.get_project(pid)
        cfg = dict(p.get("crawl_config") or {})
        cfg["custom_rules"] = validate_rules(rules or [])
        self.update_project(pid, {"crawl_config": cfg})
        return cfg["custom_rules"]

    def run_custom_rules(self, cid):
        """Run the project's custom rules on the HTML stored for each page of this crawl: no re-crawl needed.
        Custom JavaScript snippet results (which need a browser) are kept from the crawl."""
        import gzip as _gz
        from .custom import run_rules, validate_rules
        c = self.crawl(cid)
        rules = validate_rules((self.get_project(c["project_id"]).get("crawl_config") or {}).get("custom_rules") or [])
        rows = self.db.query("SELECT id, data, text, html_gz, rendered_gz FROM pages WHERE crawl_id=? AND kind='page' "
                             "AND status BETWEEN 200 AND 299", (cid,))
        updated = skipped = 0
        upd = []
        for r in rows:
            blob = r["rendered_gz"] or r["html_gz"]
            if not blob:
                skipped += 1
                continue
            html = _gz.decompress(blob).decode("utf-8", "replace")
            data = r["data"] or {}
            keep_js = {k: v for k, v in (data.get("custom") or {}).items() if (v or {}).get("type") == "js"}
            data["custom"] = dict(run_rules(rules, html, r["text"] or ""), **keep_js)
            upd.append((dumps(data), r["id"]))
            updated += 1
        with self.db.transaction() as conn:
            conn.executemany("UPDATE pages SET data=? WHERE id=?", upd)
        return {"pages_updated": updated, "pages_without_html": skipped, "rules": len(rules),
                "note": None if not skipped else f"{skipped} page(s) have no stored HTML (turn on 'Store page HTML' and crawl again to include them)."}

    def list_results(self, cid):
        rows = self.db.query("SELECT url, status, title, json_extract(data,'$.final_url') f, json_extract(data,'$.redirect_chain') ch, "
                             "json_extract(data,'$.error') e, json_extract(data,'$.note') n, kind FROM pages WHERE crawl_id=? AND kind IN ('page','blocked') ORDER BY id", (cid,))
        final_status = {r["url"]: r["status"] for r in rows}
        out = []
        for r in rows:
            chain = r["ch"] if isinstance(r["ch"], list) else json.loads(r["ch"] or "[]")
            out.append({"url": r["url"], "status": chain[0]["status"] if chain else r["status"], "title": r["title"], "final_url": r["f"] or "", "hops": len(chain),
                        "chain": [f"{c['url']} ({c['status']})" for c in chain], "error": r["e"], "note": r["n"], "blocked": r["kind"] == "blocked",
                        "final_status": r["status"]})  # status of the last response in the chain
        return out

    def sitemap_urls(self, cid):
        """Indexable, self-canonical 200 HTML pages from a crawl, with honest lastmod (from Last-Modified only)."""
        from email.utils import parsedate_to_datetime
        rows = self.db.query("SELECT url, data FROM pages WHERE crawl_id=? AND kind='page' AND status BETWEEN 200 AND 299 ORDER BY depth, id", (cid,))
        out = []
        for r in rows:
            d = r["data"] or {}
            if d.get("final_url") or d.get("titles") is None:
                continue
            robots = " ".join(d.get("meta_robots") or []).lower() + " " + (d.get("headers") or {}).get("x-robots-tag", "").lower()
            if "noindex" in robots or "none" in [t.strip() for t in robots.split(",")]:
                continue
            canon = (d.get("canonicals") or [None])[0]
            if canon and canon.rstrip("/") != r["url"].rstrip("/"):
                continue
            lastmod = None
            lm = (d.get("headers") or {}).get("last-modified")
            if lm:
                try:
                    lastmod = parsedate_to_datetime(lm).strftime("%Y-%m-%d")
                except (TypeError, ValueError):
                    pass
            out.append((r["url"], lastmod))
        return out

    def sitemap_xml(self, cid, part=None, index_base=None, images=False):
        from xml.sax.saxutils import escape
        urls = self.sitemap_urls(cid)
        img_map = {}
        if images:
            ok_imgs = {r["url"] for r in self.db.query("SELECT url FROM pages WHERE crawl_id=? AND kind='image' AND status BETWEEN 200 AND 299", (cid,))}
            for r in self.db.query("SELECT url, json_extract(data,'$.images') imgs FROM pages WHERE crawl_id=? AND kind='page'", (cid,)):
                imgs = r["imgs"] if isinstance(r["imgs"], list) else json.loads(r["imgs"] or "[]")
                img_map[r["url"]] = list(dict.fromkeys(i["src"] for i in imgs if i.get("src") in ok_imgs))[:1000]
        chunk = 50000
        parts = [urls[i:i + chunk] for i in range(0, len(urls), chunk)] or [[]]
        if part is None and len(parts) > 1:
            body = "".join(f"<sitemap><loc>{escape(index_base)}/sitemap-{i + 1}.xml</loc></sitemap>" for i in range(len(parts)))
            return f'<?xml version="1.0" encoding="UTF-8"?>\n<sitemapindex xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">{body}</sitemapindex>\n'
        sel = parts[(part or 1) - 1] if 0 < (part or 1) <= len(parts) else []
        body = "".join(f"<url><loc>{escape(u)}</loc>" + (f"<lastmod>{lm}</lastmod>" if lm else "")
                       + "".join(f"<image:image><image:loc>{escape(i)}</image:loc></image:image>" for i in img_map.get(u, []))
                       + "</url>\n" for u, lm in sel)
        ns = ' xmlns:image="http://www.google.com/schemas/sitemap-image/1.1"' if images else ""
        return f'<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9"{ns}>\n{body}</urlset>\n'

    def _export_sheets_data(self, cid):
        import csv as _csv
        c = self.crawl(cid)
        m, sc = c.get("meta") or {}, c.get("scores") or {}
        overview = [["Item", "Value"], ["Crawl", cid], ["Start URL", m.get("start_url", "")], ["Finished", time.strftime("%Y-%m-%d %H:%M", time.localtime(c.get("finished_at") or 0))],
                    ["URLs crawled", (c.get("stats") or {}).get("crawled")], ["Overall score", sc.get("overall")]]
        overview += [[f"Score: {k}", v] for k, v in sc.items() if k != "overall"]
        sheets = [("Overview", overview)]
        for what, name in (("pages", "Pages"), ("issues", "Issues"), ("links", "Links"), ("external", "External"), ("images", "Images"), ("custom", "Custom extraction")):
            try:
                rows = list(_csv.reader(io.StringIO(self.export_csv(cid, what))))
            except Exception:
                continue
            rows = [[x[1:] if x[:1] == "'" and x[1:2] in ("=", "+", "-", "@") else x for x in r] for r in rows]  # writers re-neutralise
            rows = [[(int(x) if x.isdigit() and len(x) < 15 else x) for x in r] for r in rows]
            if len(rows) > 1:
                sheets.append((name, rows))
        seg = self.segment_summary(c["project_id"], cid)
        if seg:
            sheets.append(("Segments", [["Segment", "Pages", "Avg score", "Broken", "Avg words", "Avg inlinks", "Critical", "Warnings"]] +
                           [[r["segment"], r["pages"], r["avg_score"], r["broken"], r["avg_words"], r["avg_inlinks"], r["issues"].get("critical", 0),
                             r["issues"].get("warning", 0)] for r in seg]))
        return sheets

    def export_xlsx(self, cid):
        from .xlsx import workbook
        return workbook(self._export_sheets_data(cid))

    def export_google_sheets(self, cid):
        c = self.crawl(cid)
        name = self.get_project(c["project_id"])["name"]
        sheets = self._export_sheets_data(cid)
        # RAW input keeps text as text; leading = + - @ from crawled pages can't become formulas in Sheets
        return self.gsc.sheets_export(f"SiteCrawler – {name} – crawl {cid} ({time.strftime('%Y-%m-%d')})", sheets)

    # ------------------------------------------------------------------ exports
    def export_csv(self, cid, what):
        buf = io.StringIO()
        w = _SafeWriter(buf)
        if what == "pages":
            w.writerow(["url", "status", "category", "title", "words", "depth", "inlinks", "in_sitemap", "response_ms", "score",
                        "final_url", "error"])
            for r in self.db.query("SELECT url, status, category, title, word_count, depth, inlinks, in_sitemap, response_ms, score, "
                                   "json_extract(data,'$.final_url') f, json_extract(data,'$.error') e FROM pages WHERE crawl_id=? AND kind='page' ORDER BY id", (cid,)):
                w.writerow([r["url"], r["status"], r["category"], r["title"], r["word_count"], r["depth"], r["inlinks"], r["in_sitemap"],
                            r["response_ms"], r["score"], r["f"], r["e"]])
        elif what == "issues":
            pid = self.crawl(cid)["project_id"]
            w.writerow(["id", "severity", "category", "issue", "url", "description", "evidence", "fix", "status", "first_detected", "last_detected"])
            for r in self.db.query("SELECT * FROM issues WHERE project_id=? ORDER BY id", (pid,)):
                w.writerow([r["id"], r["severity"], r["category"], r["name"], r["url"], r["description"], dumps(r["evidence"]), r["fix"],
                            r["status"], time.strftime("%Y-%m-%d %H:%M", time.localtime(r["first_detected"])),
                            time.strftime("%Y-%m-%d %H:%M", time.localtime(r["last_detected"]))])
        elif what == "links":
            w.writerow(["source", "target", "anchor", "nofollow", "internal", "tag", "target_status"])
            for r in self.db.query("SELECT l.*, p.status FROM links l LEFT JOIN pages p ON p.crawl_id=l.crawl_id AND p.url=l.target "
                                   "AND p.kind IN ('page','external') WHERE l.crawl_id=?", (cid,)):
                w.writerow([r["source"], r["target"], r["anchor"], r["nofollow"], r["internal"], r["tag"], r["status"]])
        elif what == "external":
            w.writerow(["url", "status", "error", "found_on"])
            for r in self.db.query("SELECT url, status, json_extract(data,'$.error') e, json_extract(data,'$.referrer') ref FROM pages "
                                   "WHERE crawl_id=? AND kind='external'", (cid,)):
                w.writerow([r["url"], r["status"], r["e"], r["ref"]])
        elif what == "custom":
            res = self.custom_results(cid)
            w.writerow(["url"] + [f"{n}" for n in res["rules"]])
            for p in res["pages"]:
                row = [p["url"]]
                for n in res["rules"]:
                    x = p["results"].get(n) or {}
                    row.append(" | ".join(x["values"]) if x.get("values") is not None else ("yes" if x.get("match") else "no"))
                w.writerow(row)
        elif what == "images":
            w.writerow(["image_url", "status", "size_kb", "content_type", "first_used_on", "error"])
            for r in self.db.query("SELECT url, status, json_extract(data,'$.bytes') b, json_extract(data,'$.content_type') t, "
                                   "json_extract(data,'$.referrer') ref, json_extract(data,'$.error') e FROM pages WHERE crawl_id=? AND kind='image' "
                                   "ORDER BY json_extract(data,'$.bytes') DESC", (cid,)):
                w.writerow([r["url"], r["status"], round(r["b"] / 1024) if r["b"] else "", r["t"], r["ref"], r["e"]])
        elif what == "redirects":
            w.writerow(["url", "status", "hops", "redirect_chain", "final_url", "final_status"])
            for r in self.list_results(cid) if self.crawl(cid)["kind"] == "list" else [x for x in self.list_results(cid) if x["final_url"]]:
                w.writerow([r["url"], r["status"], r["hops"], " -> ".join(r["chain"]), r["final_url"], r["final_status"]])
        elif what == "keywords":
            pid = self.crawl(cid)["project_id"] if cid else None
            self._keywords_csv(w, pid)
        else:
            raise KeyError("Unknown export")
        return buf.getvalue()

    def keywords_csv(self, pid):
        buf = io.StringIO()
        self._keywords_csv(_SafeWriter(buf), pid)
        return buf.getvalue()

    def _keywords_csv(self, w, pid):
        w.writerow(["keyword", "intent", "intent_reason", "types", "search_volume", "volume_source", "source", "cluster",
                    "mapped_url", "list", "tags", "favorite"])
        for r in self.db.query("SELECT * FROM keywords WHERE project_id=? ORDER BY keyword", (pid,)):
            w.writerow([r["keyword"], r["intent"], r["intent_reason"], ",".join(r["types"] or []),
                        r["search_volume"] if r["search_volume"] is not None else "", r["volume_source"] or "unavailable",
                        r["source"], r["cluster"], r["mapped_url"], r["list_name"], ",".join(r["tags"] or []), r["favorite"]])

    def export_json(self, cid):
        c = self.crawl(cid)
        pages = self.db.query("SELECT url, kind, status, category, score, data FROM pages WHERE crawl_id=?", (cid,))
        issues = self.db.query("SELECT * FROM issues WHERE project_id=? AND last_crawl_id=?", (c["project_id"], cid))
        return dumps({"crawl": {k: c[k] for k in ("id", "project_id", "target_url", "started_at", "finished_at", "state", "stats", "scores")},
                      "summary": (c.get("meta") or {}).get("summary"), "pages": pages, "issues": issues})
