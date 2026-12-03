"""Google PageSpeed Insights API v5 (free; an API key raises the quota but is optional).

Lab data comes from Lighthouse run by Google; field data comes from the Chrome UX Report and is only
present for URLs/origins with enough real-user traffic. They are kept separate.
"""
import json
import urllib.error
import urllib.parse
import urllib.request

API = "https://www.googleapis.com/pagespeedonline/v5/runPagespeed"
LAB_METRICS = {
    "first-contentful-paint": "First Contentful Paint",
    "largest-contentful-paint": "Largest Contentful Paint",
    "total-blocking-time": "Total Blocking Time",
    "cumulative-layout-shift": "Cumulative Layout Shift",
    "speed-index": "Speed Index",
    "server-response-time": "Server response time (TTFB, lab)",
    "interactive": "Time to Interactive",
}
FIELD_METRICS = {
    "LARGEST_CONTENTFUL_PAINT_MS": "LCP", "INTERACTION_TO_NEXT_PAINT": "INP", "CUMULATIVE_LAYOUT_SHIFT_SCORE": "CLS",
    "FIRST_CONTENTFUL_PAINT_MS": "FCP", "EXPERIMENTAL_TIME_TO_FIRST_BYTE": "TTFB",
}


def run_pagespeed(url, strategy="mobile", api_key="", timeout=120):
    if strategy not in ("mobile", "desktop"):
        strategy = "mobile"
    params = [("url", url), ("strategy", strategy)] + [("category", c) for c in
                                                         ("performance", "accessibility", "best-practices", "seo")]
    if api_key:
        params.append(("key", api_key))
    req = urllib.request.Request(f"{API}?{urllib.parse.urlencode(params)}", headers={"User-Agent": "SiteCrawler/2.0"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            raw = json.loads(r.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        try:
            msg = json.loads(e.read().decode("utf-8")).get("error", {}).get("message", "")
        except Exception:
            msg = ""
        hint = " Add a free API key in Settings to raise the quota." if e.code == 429 else ""
        return {"error": f"PageSpeed API returned HTTP {e.code}. {msg}{hint}".strip(), "url": url, "strategy": strategy}
    except Exception as e:
        return {"error": f"Could not reach the PageSpeed API: {e}", "url": url, "strategy": strategy}
    return parse_result(raw, url, strategy)


def parse_result(raw, url, strategy):
    lh = raw.get("lighthouseResult", {}) or {}
    audits = lh.get("audits", {}) or {}
    cats = {k: (round(v["score"] * 100) if v.get("score") is not None else None)
            for k, v in (lh.get("categories") or {}).items()}
    lab = {}
    for key, label in LAB_METRICS.items():
        a = audits.get(key)
        if a:
            disp = a.get("displayValue")
            if key == "server-response-time" and a.get("numericValue") is not None:
                disp = f"{round(a['numericValue'])} ms"  # Lighthouse's text is a sentence ("Root document took …")
            lab[key] = {"label": label, "display": disp, "value": a.get("numericValue"),
                        "score": a.get("score")}
    opportunities, diagnostics = [], []
    for key, a in audits.items():
        details = a.get("details") or {}
        if a.get("score") is None or a.get("score", 1) >= 0.9:
            continue
        items = []
        raw_items = details.get("items")
        for it in (raw_items if isinstance(raw_items, list) else [])[:10]:  # some Lighthouse 12 audits use an object here
            if not isinstance(it, dict):
                continue
            res = it.get("url")
            if not res and isinstance(it.get("source"), dict):
                res = it["source"].get("url")
            if not res and isinstance(it.get("node"), dict):
                res = it["node"].get("snippet")
            items.append({"resource": res, "wasted_bytes": it.get("wastedBytes"), "wasted_ms": it.get("wastedMs"),
                          "total_bytes": it.get("totalBytes")})
        entry = {"id": key, "title": a.get("title"), "description": a.get("description"),
                 "display": a.get("displayValue"), "score": a.get("score"),
                 "savings_ms": details.get("overallSavingsMs"), "savings_bytes": details.get("overallSavingsBytes"),
                 "items": items}
        (opportunities if details.get("type") == "opportunity" else diagnostics).append(entry)
    opportunities.sort(key=lambda o: -(o["savings_ms"] or 0))

    def field(block):
        if not block or not block.get("metrics"):
            return None
        out = {"overall": block.get("overall_category"), "metrics": {}}
        for k, label in FIELD_METRICS.items():
            m = block["metrics"].get(k)
            if m:
                val = m.get("percentile")
                if k == "CUMULATIVE_LAYOUT_SHIFT_SCORE" and val is not None:
                    val = val / 100
                out["metrics"][label] = {"p75": val, "category": m.get("category")}
        return out

    from .carbon import estimate as _carbon
    weight = (audits.get("total-byte-weight") or {}).get("numericValue")
    return {
        "page_weight_bytes": weight, "carbon": _carbon(weight),
        "url": url, "strategy": strategy, "fetched_url": lh.get("finalUrl") or lh.get("finalDisplayedUrl"),
        "lighthouse_version": lh.get("lighthouseVersion"), "fetch_time": lh.get("fetchTime"),
        "category_scores": cats, "lab": lab,
        "field_url": field(raw.get("loadingExperience")), "field_origin": field(raw.get("originLoadingExperience")),
        "opportunities": opportunities[:25], "diagnostics": diagnostics[:25],
        "source": "Google PageSpeed Insights API v5 (lab: Lighthouse; field: Chrome UX Report)",
        "error": None,
    }
