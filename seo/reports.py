"""Self-contained HTML audit report (printable to PDF from the browser)."""
import html
import time
from collections import defaultdict

from .analyzer import CATALOG, SEVERITY_ORDER
from .knowledge_seed import BASIS
from .rules import rule_for

LIMITATIONS = [
    "Scores are internal, rule-based measures described in the methodology section. They are not Google ranking scores.",
    "Only URLs reachable from the start page, the XML sitemaps and any manual URL list were crawled, within the configured limits.",
    "Response times are measured from the machine running the crawler and include network latency.",
    "Search volume, keyword difficulty, CPC, rankings, traffic and backlinks are not included unless a data provider is connected.",
    "Keyword ideas marked 'template' are generated combinations, not validated search demand.",
    "Readability uses the Flesch Reading Ease formula, which is designed for English text.",
    "Structured data is checked against Schema.org property rules; it is not Google's Rich Results Test.",
    "Each finding states its basis: official Google guidance, a technical standard, an industry best practice, or a SiteCrawler heuristic (such as length thresholds). Heuristics are not Google requirements.",
    "JavaScript rendering, when enabled, uses Playwright/Chromium. It is an independent browser and not identical to Google's renderer.",
    "Fixing findings does not guarantee ranking changes; Google's ranking systems and weights are not public.",
]


def e(v):
    return html.escape("" if v is None else str(v))


def fmt_time(t):
    return time.strftime("%d %b %Y %H:%M", time.localtime(t)) if t else "-"


def build_report(svc, cid):
    c = svc.crawl(cid)
    project = svc.get_project(c["project_id"])
    meta = c.get("meta") or {}
    stats = c.get("stats") or {}
    scores = c.get("scores") or {}
    prev_id = svc.db.scalar("SELECT id FROM crawls WHERE project_id=? AND kind='site' AND state IN ('done','stopped') AND id<? "
                            "ORDER BY id DESC LIMIT 1", (c["project_id"], cid))
    prev = svc.crawl(prev_id) if prev_id else None
    cmp = svc.compare(prev_id, cid) if prev_id else None
    issues = svc.db.query("SELECT * FROM issues WHERE project_id=? AND last_crawl_id=? AND status NOT IN ('ignored','false_positive')",
                          (c["project_id"], cid))
    groups = defaultdict(list)
    for i in issues:
        groups[i["code"]].append(i)
    w = (meta.get("analysis_settings") or {}).get("severity_weights", {"critical": 25, "warning": 10, "notice": 3, "observation": 0})
    plan = sorted(groups.items(), key=lambda kv: (SEVERITY_ORDER[kv[1][0]["severity"]], -len(kv[1]) * w.get(kv[1][0]["severity"], 0)))
    ps = svc.db.query("SELECT url, strategy, fetched_at, data FROM pagespeed WHERE project_id=? ORDER BY id DESC LIMIT 6", (c["project_id"],))
    sev_counts = defaultdict(int)
    for i in issues:
        sev_counts[i["severity"]] += 1

    out = []
    a = out.append
    a(f"""<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>SEO audit: {e(project['name'])} ({fmt_time(c['finished_at'])})</title><style>{CSS}</style></head><body><main>
<div class="noprint bar"><button onclick="window.print()">Save as PDF / Print</button></div>
<header><p class="eyebrow">SEO audit report</p><h1>{e(project['name'])}</h1>
<p class="muted">{e(meta.get('start_url') or project['url'])} &middot; Audit date {fmt_time(c['finished_at'])} &middot; Crawl #{cid}
{' &middot; stopped early' if c['state'] == 'stopped' else ''}</p></header>""")

    a("<section><h2>Scores</h2><p class='muted'>Internal rule-based scores (0-100). Not Google metrics.</p><table><tr><th>Category</th>"
      "<th class='n'>Score</th><th class='n'>Previous</th><th class='n'>Change</th></tr>")
    pscores = (prev or {}).get("scores") or {}
    for k in ["overall", "technical", "onpage", "content", "internal_linking", "structured_data", "mobile", "accessibility",
              "performance", "security", "keywords"]:
        if k not in scores:
            continue
        v, pv = scores.get(k), pscores.get(k)
        ch = (v - pv) if isinstance(v, (int, float)) and isinstance(pv, (int, float)) else None
        a(f"<tr><td>{e(k.replace('_', ' ').title())}</td><td class='n'><b>{e(v if v is not None else 'n/a')}</b></td>"
          f"<td class='n'>{e(pv if pv is not None else '-')}</td><td class='n {'up' if (ch or 0) > 0 else 'down' if (ch or 0) < 0 else ''}'>"
          f"{'' if ch is None else ('+' if ch > 0 else '') + str(ch)}</td></tr>")
    a("</table></section>")

    summ = meta.get("summary") or {}
    a("<section><h2>Crawl summary</h2><div class='grid'>")
    for label, val in [("URLs crawled", stats.get("crawled")), ("HTML pages", summ.get("html_pages")), ("OK", stats.get("ok")),
                       ("Redirected", stats.get("redirected")), ("Broken / failed", stats.get("broken")),
                       ("Blocked by robots.txt", stats.get("blocked_by_robots")), ("URLs in sitemaps", meta.get("sitemap_url_count")),
                       ("External links", stats.get("external_links")), ("Assets found", stats.get("assets")),
                       ("Still queued at stop", stats.get("queued")), ("Avg words / page", summ.get("avg_words")),
                       ("Avg response (ms)", summ.get("avg_response_ms"))]:
        a(f"<div class='stat'><b>{e(val if val is not None else '-')}</b><span>{e(label)}</span></div>")
    a("</div>")
    cats = summ.get("categories") or {}
    if cats:
        a("<p class='muted'>Page types: " + ", ".join(f"{e(k.replace('_', ' '))} {v}" for k, v in sorted(cats.items(), key=lambda x: -x[1])) + "</p>")
    a(f"<p class='muted'>Findings: {sev_counts['critical']} critical, {sev_counts['warning']} warnings, {sev_counts['notice']} notices, "
      f"{sev_counts['observation']} observations.</p></section>")

    a("<section><h2>Priority action plan</h2><p class='muted'>Ordered by severity, then by number of affected URLs.</p><ol class='plan'>")
    for code, items in plan:
        cat, sev, name, fix = CATALOG.get(code, ("", items[0]["severity"], items[0]["name"], items[0]["fix"]))
        rule = rule_for(code, CATALOG) if code in CATALOG else {}
        refs = "".join(f"<li><a href='{e(u)}'>{e(u)}</a></li>" for u in rule.get("refs", []))
        a(f"<li><div class='ph'><span class='sev {e(items[0]['severity'])}'>{e(items[0]['severity'])}</span><b>{e(name)}</b>"
          f"<span class='muted'>{len(items)} URL(s) &middot; {e(cat.replace('_', ' '))} &middot; basis: {e(BASIS.get(rule.get('basis'), 'n/a'))}</span></div>"
          f"<p><b>Why it matters:</b> {e(rule.get('why', ''))}</p><p><b>Recommended fix (solution):</b> {e(fix)}</p>"
          + (f"<p class='muted'><b>Verify:</b> {e(rule.get('verify'))}</p>" if rule.get('verify') else "")
          + (f"<details><summary>References</summary><ul>{refs}</ul></details>" if refs else "")
          + "<details><summary>Affected URLs and evidence</summary><ul>")
        for i in items[:25]:
            a(f"<li><code>{e(i['url'])}</code><br><span class='muted'>{e(i['description'])}</span></li>")
        if len(items) > 25:
            a(f"<li class='muted'>…and {len(items) - 25} more (see the issues CSV)</li>")
        a("</ul></details></li>")
    if not plan:
        a("<li>No open findings.</li>")
    a("</ol></section>")

    blog = meta.get("blog") or []
    if blog:
        a(f"<section><h2>Blog content ({len(blog)} articles)</h2><table><tr><th>Article</th><th class='n'>Words</th><th>Last updated</th><th>Flags</th></tr>")
        for b in sorted(blog, key=lambda b: -len(b["flags"]))[:60]:
            a(f"<tr><td>{e(b['title'] or b['url'])}<br><code>{e(b['url'])}</code></td><td class='n'>{e(b['word_count'])}</td>"
              f"<td>{e((b['modified'] or b['published'] or '-')[:10])}</td><td>{e(', '.join(b['flags']) or 'none')}</td></tr>")
        a("</table></section>")

    dups = meta.get("duplicates") or {}
    if dups.get("exact") or dups.get("near"):
        a("<section><h2>Duplicate content</h2><ul>")
        for g in dups.get("exact", [])[:20]:
            a("<li>Identical text: " + ", ".join(f"<code>{e(u)}</code>" for u in g[:6]) + "</li>")
        for p in dups.get("near", [])[:30]:
            a(f"<li>{int(p['similarity'] * 100)}% similar: <code>{e(p['a'])}</code> and <code>{e(p['b'])}</code></li>")
        a("</ul></section>")

    kc = meta.get("keyword_coverage") or {}
    a("<section><h2>Keywords</h2>")
    if kc.get("keywords"):
        a("<h3>Target keyword coverage</h3><table><tr><th>Keyword</th><th>Best page</th><th class='n'>Coverage</th><th>Found in</th></tr>")
        for k in kc["keywords"]:
            found = ", ".join(x for x, v in (k.get("checks") or {}).items() if v) or "not found"
            a(f"<tr><td>{e(k['keyword'])}</td><td><code>{e(k.get('url') or '-')}</code></td><td class='n'>{e(k['score'])}</td><td>{e(found)}</td></tr>")
        a("</table>")
    else:
        a("<p class='muted'>No target keywords set for this project.</p>")
    sp = meta.get("site_phrases") or []
    if sp:
        a("<h3>Main topics found on the site</h3><p>" + ", ".join(f"{e(r['phrase'])} <span class='muted'>({r['pages']} pages)</span>" for r in sp[:30]) + "</p>")
    can = meta.get("cannibalization") or []
    if can:
        a("<h3>Possible keyword cannibalization</h3><p class='muted'>Based on title/H1 overlap; no ranking data used.</p><ul>")
        for g in can[:15]:
            a(f"<li><b>{e(g['topic'])}</b>: " + ", ".join(f"<code>{e(p['url'])}</code>" for p in g["pages"])
              + f"<br><span class='muted'>Suggested primary: {e(g['recommended_primary'])}</span></li>")
        a("</ul>")
    a(f"<p class='muted'>Search volume: unavailable from connected sources.</p></section>")

    if ps:
        a("<section><h2>Speed (PageSpeed Insights)</h2><table><tr><th>URL</th><th>Device</th><th class='n'>Performance</th>"
          "<th>LCP (lab)</th><th>CLS (lab)</th><th>TBT (lab)</th><th>Field data (p75)</th><th>Tested</th></tr>")
        for r in ps:
            d = r["data"] or {}
            lab = d.get("lab", {})
            fld = d.get("field_url") or d.get("field_origin")
            fs = ", ".join(f"{k} {v['p75']}" for k, v in (fld or {}).get("metrics", {}).items()) if fld else "not available"
            a(f"<tr><td><code>{e(r['url'])}</code></td><td>{e(r['strategy'])}</td><td class='n'>{e((d.get('category_scores') or {}).get('performance'))}</td>"
              f"<td>{e(lab.get('largest-contentful-paint', {}).get('display'))}</td><td>{e(lab.get('cumulative-layout-shift', {}).get('display'))}</td>"
              f"<td>{e(lab.get('total-blocking-time', {}).get('display'))}</td><td>{e(fs)}</td><td>{fmt_time(r['fetched_at'])}</td></tr>")
        a("</table></section>")

    if cmp:
        a(f"<section><h2>Changes since crawl #{prev_id} ({fmt_time(prev['finished_at'])})</h2><ul>"
          f"<li>{len(cmp['added_urls'])} new URLs, {len(cmp['removed_urls'])} URLs no longer found</li>"
          f"<li>{len(cmp['new_broken'])} newly broken, {len(cmp['fixed_broken'])} previously broken now OK</li>"
          f"<li>{cmp['issues_new']} new findings, {cmp['issues_resolved']} resolved</li>"
          f"<li>{len(cmp['title_changes'])} title changes, {len(cmp['description_changes'])} description changes</li></ul></section>")

    a("<section><h2>Data sources</h2><ul><li>Direct crawl of the website by SiteCrawler (HTML, HTTP headers, robots.txt, XML sitemaps)</li>")
    if ps:
        a("<li>Google PageSpeed Insights API v5 (Lighthouse lab data, Chrome UX Report field data)</li>")
    a("</ul><h2>Methodology</h2><pre>" + e(meta.get("methodology", "")) + "</pre><h2>Limitations</h2><ul>"
      + "".join(f"<li>{e(x)}</li>" for x in LIMITATIONS) + "</ul></section>")
    a(f"<footer class='muted'>Generated {fmt_time(time.time())} by SiteCrawler.</footer></main>"
      "<script>addEventListener('beforeprint',()=>document.querySelectorAll('details').forEach(d=>d.open=true))</script></body></html>")
    return "".join(out)


CSS = """
:root{--ink:#16212c;--muted:#5f6b77;--line:#d6dce2;--bg:#fff;--accent:#0d6e78;--crit:#b8332a;--warn:#9a6212;--note:#2f5f8a}
@media (prefers-color-scheme:dark){:root{--ink:#e4e9ee;--muted:#93a0ad;--line:#2a3642;--bg:#10161c;--accent:#3fb6c2;--crit:#ff7a6e;--warn:#e3a94f;--note:#8ab8e6}}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--ink);font:14px/1.55 system-ui,-apple-system,"Segoe UI",Roboto,sans-serif}
main{max-width:980px;margin:0 auto;padding:32px 24px}h1{font-size:28px;margin:4px 0}h2{font-size:18px;margin:32px 0 8px;border-top:1px solid var(--line);padding-top:20px}
h3{font-size:15px;margin:18px 0 6px}.eyebrow{text-transform:uppercase;letter-spacing:.08em;font-size:12px;color:var(--accent);margin:0;font-weight:600}
.muted{color:var(--muted)}table{width:100%;border-collapse:collapse;font-size:13px}th,td{text-align:left;padding:6px 8px;border-bottom:1px solid var(--line);vertical-align:top}
th{color:var(--muted);font-weight:600}.n{text-align:right;font-variant-numeric:tabular-nums}.up{color:#237a4b}.down{color:var(--crit)}
code{font-size:12px;word-break:break-all}.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(150px,1fr));gap:10px}
.stat{border:1px solid var(--line);border-radius:8px;padding:10px}.stat b{display:block;font-size:20px}.stat span{color:var(--muted);font-size:12px}
.plan>li{margin-bottom:14px}.ph{display:flex;gap:10px;align-items:baseline;flex-wrap:wrap}.plan p{margin:4px 0}
.sev{font-size:11px;text-transform:uppercase;font-weight:700;letter-spacing:.04em}.sev.critical{color:var(--crit)}.sev.warning{color:var(--warn)}.sev.notice,.sev.observation{color:var(--note)}
pre{white-space:pre-wrap;font-size:12px;background:rgba(127,127,127,.08);padding:12px;border-radius:8px}footer{margin-top:40px}
.bar{position:sticky;top:0;padding:8px 0;background:var(--bg)}button{font:inherit;padding:8px 14px;border-radius:6px;border:1px solid var(--line);background:var(--accent);color:#fff;cursor:pointer}
@media print{.noprint{display:none}details{display:block}details>summary{display:none}details>*{display:block}h2{break-after:avoid}body{font-size:11px}}
"""
