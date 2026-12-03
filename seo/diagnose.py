"""'Why isn't this page ranking?' - a per-page diagnosis that walks the five stages
(Discovery -> Crawling -> Rendering -> Indexing -> Ranking) and stops at the first blocker.

It uses only crawl evidence. Whether Google actually indexed the page, which canonical it chose, which
searches it appears for, competition and backlinks need Search Console or other data; the diagnosis
says so explicitly instead of guessing.
"""
import re
from urllib.parse import urlparse

from . import keywords as kwmod

STAGES = [
    ("discovery", "1. Discovery", "Can Google find this page?"),
    ("crawling", "2. Crawling", "Can Googlebot fetch it?"),
    ("rendering", "3. Rendering", "Can Google see the content?"),
    ("indexing", "4. Indexing", "Is it eligible to be stored as itself?"),
    ("ranking", "5. Ranking signals", "Is it a strong answer for its topic?"),
]

CODE_STAGE = {}
for code in ("orphan_page", "deep_page"):
    CODE_STAGE[code] = "discovery"
for code in ("http_4xx", "http_5xx", "fetch_failed", "redirect_loop", "redirect_chain", "temporary_redirect", "blocked_by_robots",
             "slow_response", "redirect_to_homepage", "link_to_redirect", "large_page", "no_compression", "robots_blocks_site"):
    CODE_STAGE[code] = "crawling"
for code in ("js_content_dependent", "js_metadata_changed", "js_console_errors", "js_failed_requests", "js_render_failed",
             "app_shell_html", "img_lazy_no_src", "hero_image_lazy", "resources_blocked_by_robots"):
    CODE_STAGE[code] = "rendering"
for code in ("noindex", "canonical_missing", "canonical_multiple", "canonical_target_problem", "canonicalised", "noindex_canonical_conflict",
             "exact_duplicate", "near_duplicate", "thin_content", "soft_404", "sitemap_noindex", "sitemap_noncanonical", "param_duplicate",
             "trailing_slash_duplicate", "pagination_canonical_first", "canonical_has_tracking", "canonical_to_homepage",
             "missing_page_returns_200", "homepage_noindex", "site_mostly_noindex", "robots_directives_conflict",
             "unavailable_after_passed", "hreflang_invalid_code", "hreflang_no_return", "hreflang_canonical_conflict"):
    CODE_STAGE[code] = "indexing"

# issues that stop the page at their stage regardless of their severity label
BLOCKERS = {"http_4xx", "http_5xx", "fetch_failed", "redirect_loop", "blocked_by_robots", "robots_blocks_site", "js_render_failed",
            "noindex", "canonicalised", "canonical_to_homepage", "soft_404", "noindex_canonical_conflict", "exact_duplicate",
            "homepage_noindex", "unavailable_after_passed", "hreflang_canonical_conflict"}
SITE_WIDE_FOR_PAGE = {"robots_blocks_site", "missing_page_returns_200", "site_mostly_noindex"}

CANT_KNOW = [
    ("Is it actually indexed?", "Search Console → URL Inspection → paste the URL. Shows whether the page is on Google and why not."),
    ("Which canonical did Google choose?", "URL Inspection → 'Google-selected canonical'. Your declared canonical is only a hint."),
    ("Which searches does it appear for, and at what position?", "Search Console → Performance → filter by this page."),
    ("Who outranks it, and how strong are they?", "Search the keyword in Google and compare the top results with this page."),
    ("How many sites link to it?", "Search Console → Links → Top linked pages (or a backlink tool)."),
    ("Does anyone search for this topic?", "Google Keyword Planner or Search Console impressions."),
]


def _status(findings):
    if any(f["blocker"] for f in findings):
        return "fail"
    if any(f["severity"] in ("critical", "warning") for f in findings):
        return "warn"
    return "pass"


def diagnose(svc, cid, url, keyword=None):
    crawl = svc.crawl(cid)
    pid = crawl["project_id"]
    project = svc.get_project(pid)
    start = (crawl.get("meta") or {}).get("start_url") or project["url"]
    row = svc.db.one("SELECT * FROM pages WHERE crawl_id=? AND rtrim(url,'/')=rtrim(?,'/') "
                     "ORDER BY CASE kind WHEN 'page' THEN 0 WHEN 'blocked' THEN 1 ELSE 2 END LIMIT 1", (cid, url))
    stages = {k: {"key": k, "title": t, "question": q, "status": "pass", "findings": [], "evidence": []} for k, t, q in STAGES}
    result = {"url": url, "crawl_id": cid, "crawled_at": crawl.get("finished_at"), "stages": stages, "keyword": None,
              "cant_check_here": [{"question": a, "where": b} for a, b in CANT_KNOW]}

    def add(stage, name, detail, severity="warning", blocker=False, code=None, issue_id=None):
        stages[stage]["findings"].append({"name": name, "detail": detail, "severity": severity, "blocker": blocker,
                                          "code": code, "issue_id": issue_id})

    # ---------------------------------------------------------------- not in the crawl at all
    if not row:
        add("discovery", "Page not found by the crawl",
            "No crawled page links to this URL and it isn't in the sitemap (or the crawl limit was reached first). "
            "Google relies on the same roads: links and sitemaps.", "critical", True)
        for k in ("crawling", "rendering", "indexing", "ranking"):
            stages[k]["status"] = "unknown"
        stages["discovery"]["status"] = "fail"
        return _verdict(result, ["discovery"])

    data = row["data"] or {}
    url = row["url"]
    result["url"] = url
    issues = svc.db.query("SELECT id, code, name, description, severity, status FROM issues WHERE project_id=? AND url=? "
                          "AND status IN ('open','in_progress') AND last_crawl_id=?", (pid, url, cid))
    site_issues = svc.db.query("SELECT id, code, name, description, severity FROM issues WHERE project_id=? AND url=? "
                               "AND status IN ('open','in_progress') AND last_crawl_id=? AND code IN (%s)" %
                               ",".join("?" * len(SITE_WIDE_FOR_PAGE)), (pid, start, cid, *SITE_WIDE_FOR_PAGE))

    # ---------------------------------------------------------------- 1. Discovery
    inl = svc.db.scalar("SELECT COUNT(DISTINCT source) FROM links WHERE crawl_id=? AND target=? AND internal=1 AND tag NOT IN ('img','redirect') "
                        "AND source != target", (cid, url)) or 0
    is_home = urlparse(url).path in ("", "/")
    stages["discovery"]["evidence"] = [f"{inl} internal page(s) link here", f"Click depth: {row['depth'] if row['depth'] is not None else '–'}",
                                       "Listed in sitemap" if row["in_sitemap"] else "Not in the sitemap",
                                       f"Found via: {data.get('referrer') or 'start URL'}"]
    if not is_home and inl == 0:
        add("discovery", "No internal links point here",
            "Only reachable through " + ("the sitemap" if row["in_sitemap"] else "a manual list or the start URL") +
            ". Pages without internal links get little attention and may sit at 'Discovered – currently not indexed'.",
            "warning", False, "orphan_page")
    elif not is_home and inl < 3:
        add("discovery", "Few internal links", f"Only {inl} page(s) link here. More links from relevant pages signal importance.", "notice")

    # ---------------------------------------------------------------- 2. Crawling
    st = row["status"]
    stages["crawling"]["evidence"] = [f"HTTP status: {st or data.get('error') or '–'}", f"Response time: {data.get('response_ms', '–')} ms (crawler-measured)"]
    if row["kind"] == "blocked":
        add("crawling", "Blocked by robots.txt", "Googlebot isn't allowed to fetch this URL, so Google can't read its content.",
            "critical", True, "blocked_by_robots")
    elif st is None:
        add("crawling", "Page couldn't be fetched", data.get("error") or "Connection failed", "critical", True, "fetch_failed")
    elif st >= 400:
        add("crawling", f"Returns HTTP {st}", "Error pages can't be indexed. Restore the page, 301 it, or fix the links to it.", "critical", True, "http_4xx" if st < 500 else "http_5xx")
    elif data.get("final_url"):
        add("crawling", "This URL redirects", f"It redirects to {data['final_url']}. Google ranks the destination, not this address. "
            "Diagnose the destination URL instead.", "critical", True)
        result["redirects_to"] = data["final_url"]

    # ---------------------------------------------------------------- 3-5 from crawl issues
    from .rules import SECURITY_CATALOG
    for i in issues + site_issues:
        if i["code"] in SECURITY_CATALOG or i["code"] in ("axe_violations", "carbon_rating_poor"):
            continue  # security, accessibility and carbon findings are shown in Issues, not as ranking stages
        stage = CODE_STAGE.get(i["code"], "ranking")
        if stage == "crawling" and i["code"] in ("blocked_by_robots", "fetch_failed", "http_4xx", "http_5xx"):
            continue  # already explained above with clearer wording
        blocker = i["code"] in BLOCKERS
        add(stage, i["name"], i["description"], i["severity"], blocker, i["code"], i["id"])

    rnd = data.get("render") or {}
    if rnd and not rnd.get("error"):
        stages["rendering"]["evidence"] = [f"Raw HTML: {rnd.get('raw_words')} words, {rnd.get('raw_links')} links",
                                           f"After JavaScript: {rnd.get('rendered_words')} words, {rnd.get('rendered_links')} links"]
    elif data.get("titles") is not None:
        stages["rendering"]["evidence"] = [f"Raw HTML: {data.get('word_count', 0)} words, {data.get('links_out', 0)} links",
                                           "JavaScript rendering wasn't run for this page"]
    if data.get("blocked_resources"):
        add("rendering", "Scripts/styles blocked by robots.txt", f"{len(data['blocked_resources'])} file(s) this page needs are disallowed.",
            "warning", False, "resources_blocked_by_robots")

    canon = (data.get("canonicals") or [None])[0]
    robots = ", ".join(data.get("meta_robots") or []) or (data.get("headers") or {}).get("x-robots-tag") or "none"
    stages["indexing"]["evidence"] = [f"Declared canonical: {canon or 'none'}", f"Robots directives: {robots}",
                                      f"Visible words: {data.get('word_count', '–')}",
                                      "Actual index status: check Search Console URL Inspection"]
    if any(f["code"] == "canonicalised" for f in stages["indexing"]["findings"]):
        for f in stages["indexing"]["findings"]:
            if f["code"] == "canonicalised":
                f["detail"] = f"This page asks Google to index {canon} instead. That's correct only if this page is a duplicate."

    # ---------------------------------------------------------------- 5. topic & keyword
    text = svc.db.scalar("SELECT text FROM pages WHERE id=?", (row["id"],)) or ""
    if data.get("titles") is not None:
        topics = kwmod.page_keywords(data, text, top=5)
        kw = (keyword or "").strip().lower()
        if not kw:
            cov = ((crawl.get("meta") or {}).get("keyword_coverage") or {}).get("keywords") or []
            mapped = [k["keyword"] for k in cov if k.get("url") == url]
            kw = mapped[0].lower() if mapped else ""
            result["keyword_source"] = "project target keyword" if mapped else None
        else:
            result["keyword_source"] = "you entered it"
        result["apparent_topics"] = [t["phrase"] for t in topics]
        stages["ranking"]["evidence"] = [f"Apparent topic (from title, headings, text): {', '.join(result['apparent_topics'][:3]) or '–'}",
                                         f"Internal links pointing here: {inl}"]
        if kw:
            result["keyword"] = kw
            title = (data.get("title") or "").lower()
            h1 = " ".join(h["text"] for h in data.get("headings", []) if h["level"] == 1).lower()
            desc = " ".join(data.get("meta_descriptions") or []).lower()
            path = urlparse(url).path.lower().replace("-", " ").replace("/", " ")
            body = text.lower()
            kw_words = [w for w in re.findall(r"[a-z0-9]+", kw) if w not in kwmod.STOPWORDS] or kw.split()
            checks = {"title": kw in title, "h1": kw in h1, "url": all(w in path for w in kw_words),
                      "meta description": kw in desc, "body text": kw in body,
                      "all words somewhere in body": all(w in body for w in kw_words)}
            result["keyword_checks"] = checks
            intent = kwmod.classify_intent(kw)
            result["keyword_intent"] = intent
            missing = [k for k in ("title", "h1", "body text") if not checks[k]]
            if not checks["body text"] and not checks["all words somewhere in body"]:
                add("ranking", f"\"{kw}\" doesn't appear on the page", "The page's text doesn't mention this search term or all its words. "
                    "Google matches meaning, not only exact words, but a page that never covers the topic rarely ranks for it.", "warning")
            elif missing:
                add("ranking", f"\"{kw}\" missing from: {', '.join(missing)}",
                    "The title and main heading are strong signals of what a page is about.", "notice")
            groups = [g for g in ((crawl.get("meta") or {}).get("cannibalization") or []) if any(p["url"] == url for p in g["pages"])]
            for g in groups:
                others = [p["url"] for p in g["pages"] if p["url"] != url]
                add("ranking", "Competes with your own pages", f"Overlapping topic \"{g['topic']}\" with: {', '.join(others[:3])}. "
                    f"Suggested primary page: {g['recommended_primary']}.", "warning")

    # ---------------------------------------------------------------- Google's own data (when Search Console is connected)
    _google(svc, pid, url, result, add, stages)

    # ---------------------------------------------------------------- statuses & verdict
    order = [k for k, _, _ in STAGES]
    blocked_at = None
    for k in order:
        s = stages[k]
        if blocked_at:
            s["status"] = "unknown" if k in ("rendering", "indexing", "ranking") and blocked_at in ("discovery", "crawling") else _status(s["findings"])
            if s["status"] == "unknown":
                s["note"] = f"Not checked: the page is stopped at {stages[blocked_at]['title']}."
            continue
        s["status"] = _status(s["findings"])
        if s["status"] == "fail":
            blocked_at = k
    for s in stages.values():
        s["findings"].sort(key=lambda f: (not f["blocker"], {"critical": 0, "warning": 1, "notice": 2, "observation": 3}.get(f["severity"], 4)))
    return _verdict(result, order)


def _google(svc, pid, url, result, add, stages):
    gsc = getattr(svc, "gsc", None)
    prop = svc.db.get_setting(f"gsc_property_{pid}") if gsc else None
    if not gsc or not prop or not gsc.status()["connected"]:
        result["google"] = None
        return
    g = {"property": prop}
    try:
        ins = gsc.inspect(prop, url)
        g["inspection"] = ins
        stages["indexing"]["evidence"] = [e for e in stages["indexing"]["evidence"] if "Search Console" not in e] + [
            f"Google: {ins.get('coverage') or ins.get('verdict') or 'unknown'}",
            f"Google-selected canonical: {ins.get('google_canonical') or '–'}",
            f"Last crawled by Google: {(ins.get('last_crawl') or '–')[:10]}"]
        if ins.get("verdict") and ins["verdict"] != "PASS":
            add("indexing", f"Google: {ins.get('coverage') or 'not indexed'}",
                "This is Google's own status from URL Inspection (Search Console).", "critical", ins["verdict"] in ("FAIL", "NEUTRAL"))
        gc = (ins.get("google_canonical") or "").rstrip("/")
        if gc and gc != url.rstrip("/"):
            add("indexing", "Google chose a different canonical", f"Google treats {ins['google_canonical']} as the main version of this page, "
                "so this URL won't rank itself.", "warning", True)
    except ValueError as e:
        g["inspection_error"] = str(e)
    try:
        perf = gsc.query(prop, 28, ("query",), page=url, row_limit=25)
        rows = perf["rows"]
        clicks, impr = sum(r["clicks"] for r in rows), sum(r["impressions"] for r in rows)
        g["performance"] = {"start": perf["start"], "end": perf["end"], "clicks": clicks, "impressions": impr,
                            "top_queries": rows[:10]}
        stages["ranking"]["evidence"] = stages["ranking"]["evidence"] + [
            f"Google, last 28 days: {clicks} clicks, {impr} impressions" + (f", best query \"{rows[0]['query']}\" at position {rows[0]['position']}" if rows else "")]
        if impr == 0 and stages["indexing"]["status"] != "fail":
            add("ranking", "No impressions in Google", "The page didn't appear in any search results in the last 28 days.", "warning")
    except ValueError as e:
        g["performance_error"] = str(e)
    result["google"] = g
    answered = {"Is it actually indexed?", "Which canonical did Google choose?", "Which searches does it appear for, and at what position?"}
    if "inspection" in g:
        result["cant_check_here"] = [c for c in result["cant_check_here"] if c["question"] not in answered or
                                     (c["question"] == "Which searches does it appear for, and at what position?" and "performance" not in g)]


def _verdict(result, order):
    stages = result["stages"]
    fail = next((k for k in order if stages[k]["status"] == "fail"), None)
    warn = next((k for k in order if stages[k]["status"] == "warn"), None)
    if fail:
        f = stages[fail]["findings"][0]
        result["verdict"] = {"level": "blocked", "stage": fail,
                             "headline": f"Main blocker at {stages[fail]['title']}: {f['name']}",
                             "explanation": f["detail"] + " Fix this first: later stages can't help while this blocks the page."}
    elif warn:
        f = next(x for x in stages[warn]["findings"] if x["severity"] in ("critical", "warning"))
        result["verdict"] = {"level": "weak", "stage": warn,
                             "headline": f"No hard blocker. Biggest weakness at {stages[warn]['title']}: {f['name']}",
                             "explanation": f["detail"]}
    else:
        result["verdict"] = {"level": "clear", "stage": None,
                             "headline": "No technical blocker found in the crawl",
                             "explanation": "The page can be found, fetched, read and indexed as far as a crawler can tell. If it still doesn't rank, "
                                            "the cause is likely outside what a crawl can measure: competition, links from other sites, content "
                                            "depth compared with the pages that do rank, or low search demand. Use the checks below."}
    return result
