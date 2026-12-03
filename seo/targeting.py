"""Keyword targeting: which phrases a site deliberately targets, inferred from its strongest on-page signals.

Weights per page where a phrase appears: title 5, H1 4, URL slug 3, meta description 2, H2 1.5; plus internal link text
pointing to pages (2 x log2(1 + links)) and body repetition (log2(1 + uses)). Phrases in most page titles are treated as the
brand / site name and left out. This shows what a site optimises for on its pages, not what it actually ranks for.
"""
import math
import re
from collections import defaultdict
from urllib.parse import urlparse

from .keywords import STOPWORDS

W = {"title": 5.0, "h1": 4.0, "slug": 3.0, "desc": 2.0, "h2": 1.5}
# Words that are filler in prose but meaningful in search keywords ("one way cab", "best taxi", "near me", "cheap cab")
KEYWORD_WORDS = {"one", "two", "near", "me", "best", "top", "new", "free", "cheap", "online", "same", "day", "24x7", "24", "7", "all"}
EDGE_STOP = frozenset(STOPWORDS) - KEYWORD_WORDS            # words a keyword may START with ("one way cab", "best taxi")
END_STOP = frozenset(STOPWORDS) - {"me", "online", "24x7", "day", "free"}  # only these filler words may END one ("near me")
_TOKEN = re.compile(r"[a-z0-9\u0900-\u0dff][a-z0-9'\u0900-\u0dff]*")


def _phrases(text, sizes=(2, 3, 4)):
    out = set()
    for sent in re.split(r"[.!?;:|,()\[\]\n\u0964/–—-]+", (text or "").lower()):
        words = _TOKEN.findall(sent)
        for n in sizes:
            for i in range(len(words) - n + 1):
                g = words[i:i + n]
                if g[0] in EDGE_STOP or g[-1] in END_STOP or all(w.isdigit() or w in KEYWORD_WORDS for w in g):
                    continue
                out.add(" ".join(g))
    return out


def _body_counts(text):
    counts = defaultdict(int)
    for sent in re.split(r"[.!?;:|\n\u0964]+", (text or "").lower()):
        words = _TOKEN.findall(sent)
        for n in (2, 3, 4):
            for i in range(len(words) - n + 1):
                g = words[i:i + n]
                if g[0] in EDGE_STOP or g[-1] in END_STOP:
                    continue
                counts[" ".join(g)] += 1
    return counts


def analyse(svc, cid, limit=150):
    rows = svc.db.query("SELECT url, title, data, text FROM pages WHERE crawl_id=? AND kind='page' AND status BETWEEN 200 AND 299", (cid,))
    pages = []
    for r in rows:
        d = r["data"] or {}
        if d.get("final_url") or d.get("titles") is None:
            continue
        slug = urlparse(r["url"]).path.replace("-", " ").replace("_", " ")
        pages.append({"url": r["url"], "title": r["title"] or "",
                      "fields": {"title": _phrases(r["title"]), "h1": _phrases(" . ".join(h["text"] for h in d.get("headings", []) if h["level"] == 1)),
                                 "slug": _phrases(slug), "desc": _phrases(" . ".join(d.get("meta_descriptions") or [])),
                                 "h2": _phrases(" . ".join(h["text"] for h in d.get("headings", []) if h["level"] == 2))},
                      "body": _body_counts(r["text"])})
    if not pages:
        return {"crawl_id": cid, "pages": 0, "keywords": [], "brand_phrases": []}
    # internal link text: which phrases are used to link, and to which pages
    anchor_total, anchor_to = defaultdict(int), defaultdict(lambda: defaultdict(int))
    for l in svc.db.query("SELECT target, anchor FROM links WHERE crawl_id=? AND internal=1 AND tag IN ('a','area') AND anchor != ''", (cid,)):
        for ph in _phrases(l["anchor"]):
            anchor_total[ph] += 1
            anchor_to[ph][l["target"]] += 1
    # brand / site-name phrases: in most titles
    title_df = defaultdict(int)
    for p in pages:
        for ph in p["fields"]["title"]:
            title_df[ph] += 1
    brand = {ph for ph, n in title_df.items() if len(pages) >= 4 and n / len(pages) >= 0.6}
    stats = defaultdict(lambda: {"title": 0, "h1": 0, "slug": 0, "desc": 0, "h2": 0, "body": 0, "pages": set(), "page_scores": defaultdict(float)})
    for p in pages:
        strong = set()
        for f, phs in p["fields"].items():
            for ph in phs:
                if ph in brand:
                    continue
                st = stats[ph]
                st[f] += 1
                st["page_scores"][p["url"]] += W[f]
                strong.add(ph)
        for ph in strong:
            stats[ph]["pages"].add(p["url"])
            n = p["body"].get(ph, 0)
            stats[ph]["body"] += n
            stats[ph]["page_scores"][p["url"]] += math.log2(1 + n)
    for ph, targets in anchor_to.items():
        if ph in stats:
            for t, n in targets.items():
                stats[ph]["page_scores"][t] += math.log2(1 + n)
    titles = {p["url"]: p["title"] for p in pages}
    out = []
    for ph, st in stats.items():
        score = sum(W[f] * st[f] for f in W) + 2 * math.log2(1 + anchor_total.get(ph, 0)) + math.log2(1 + st["body"])
        # require at least one strong placement (title, H1 or URL), or repeated use elsewhere
        if not (st["title"] or st["h1"] or st["slug"]) and score < 6:
            continue
        main = max(st["page_scores"].items(), key=lambda x: x[1])[0] if st["page_scores"] else None
        out.append({"keyword": ph, "score": round(score, 1), "title": st["title"], "h1": st["h1"], "url": st["slug"], "description": st["desc"],
                    "h2": st["h2"], "anchors": anchor_total.get(ph, 0), "body_uses": st["body"], "pages": len(st["pages"]),
                    "main_page": {"url": main, "title": titles.get(main, "")} if main else None})
    out.sort(key=lambda x: (-x["score"], -len(x["keyword"].split()), x["keyword"]))  # on ties, the fuller keyword first
    # drop a phrase when a longer phrase containing it scores at least as well on the same main page (keeps the list readable)
    kept = []
    for row in out:
        if any(row["keyword"] in k["keyword"] and k["keyword"] != row["keyword"] and k["score"] >= row["score"] * 0.9
               and (k["main_page"] or {}).get("url") == (row["main_page"] or {}).get("url") for k in kept[:300]):
            continue
        kept.append(row)
        if len(kept) >= limit:
            break
    return {"crawl_id": cid, "pages": len(pages), "keywords": kept, "brand_phrases": sorted(brand)[:10]}


def compare(svc, comp_cid, mine_cid, gsc_rows=None, limit=150):
    """Competitor targeting, with how strongly your own site targets each keyword (and your Search Console numbers)."""
    theirs = analyse(svc, comp_cid, limit)
    mine = analyse(svc, mine_cid, 2000) if mine_cid else {"keywords": []}
    by = {k["keyword"]: k for k in mine["keywords"]}
    gsc = {r["query"].lower(): r for r in (gsc_rows or [])}
    for k in theirs["keywords"]:
        m = by.get(k["keyword"])
        if m and (m["title"] or m["h1"] or m["url"]):
            k["you"] = {"status": "targeted", "score": m["score"], "main_page": m["main_page"]}
        elif m:
            k["you"] = {"status": "weak", "score": m["score"], "main_page": m["main_page"]}
        else:
            k["you"] = {"status": "missing", "score": 0, "main_page": None}
        g = gsc.get(k["keyword"])
        if g:
            k["you"]["impressions"], k["you"]["clicks"], k["you"]["position"] = g["impressions"], g["clicks"], g["position"]
    return theirs



# ---------------------------------------------------------------- additions from the connected SEO skills
# content-brief: website relevance rule; gap priority = impact x competitive advantage / effort. cluster: intent per keyword.
def page_main_keywords(result):
    """The keyword each page most clearly targets (highest-scoring keyword whose main page it is)."""
    best = {}
    for k in result["keywords"]:
        mp = k.get("main_page")
        if mp and (mp["url"] not in best or k["score"] > best[mp["url"]]["score"]):
            where = [lab for key, lab in (("title", "Title"), ("h1", "H1"), ("url", "URL"), ("anchors", "Link text"), ("description", "Description"), ("h2", "H2")) if k.get(key)]
            best[mp["url"]] = {"url": mp["url"], "title": mp.get("title", ""), "main_keyword": k["keyword"], "score": k["score"], "where": where}
    return sorted(best.values(), key=lambda x: -x["score"])


def _my_vocabulary(svc, mine_cid):
    vocab = set()
    if mine_cid:
        for r in svc.db.query("SELECT title, text FROM pages WHERE crawl_id=? AND kind='page' AND status BETWEEN 200 AND 299", (mine_cid,)):
            vocab |= set(_TOKEN.findall(f"{r['title'] or ''} {r['text'] or ''}".lower()))
    return vocab


def enrich(svc, rows, mine_cid):
    """Intent, website relevance (for gaps) and priority for each competitor keyword."""
    from .keywords import classify_intent
    vocab = _my_vocabulary(svc, mine_cid)
    for k in rows:
        k["intent"] = classify_intent(k["keyword"])["intent"]
        st = (k.get("you") or {}).get("status", "missing")
        if st == "targeted":
            k["priority"] = 0.0
            continue
        if st == "weak":
            effort = 1.0                                   # strengthen a page that already mentions it
        else:
            related = any(w in vocab for w in k["keyword"].split() if w not in STOPWORDS)
            k["relevance"] = "related words on your site" if related else "check you offer this"
            effort = 2.0 if related else 4.0              # new page; check relevance first if unrelated
        k["priority"] = round(k["score"] * max(1, k.get("competitors", 1)) / effort, 1)
    return rows


def compare_all(svc, comp_cids, mine_cid, gsc_rows=None, limit=200):
    """Merge several competitors: keywords many competitors target rise to the top."""
    merged = {}
    for domain, cid in comp_cids:
        res = compare(svc, cid, mine_cid, gsc_rows, limit)
        for k in res["keywords"]:
            m = merged.get(k["keyword"])
            entry = {"domain": domain, "crawl_id": cid, "score": k["score"], "main_page": k.get("main_page")}
            if not m:
                merged[k["keyword"]] = dict(k, competitors=1, by=[entry], crawl_id=cid)
            else:
                m["competitors"] += 1
                m["by"].append(entry)
                if k["score"] > m["score"]:
                    m.update({x: k[x] for x in ("score", "title", "h1", "url", "description", "h2", "main_page") if x in k}, crawl_id=cid)
    rows = sorted(merged.values(), key=lambda r: (-r["competitors"], -r["score"]))[:limit]
    return {"keywords": rows, "brand_phrases": [], "pages": 0}
