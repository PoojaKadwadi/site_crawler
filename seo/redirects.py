"""Redirect suggestions for migrations (no AI): match each old URL to the most similar new page using
1) identical path, 2) identical last path segment (slug), 3) TF-IDF cosine similarity of title, headings, URL words and text."""
import math
import re
from collections import Counter
from urllib.parse import urlparse

from .keywords import STOPWORDS

_TOK = re.compile(r"[a-z0-9\u0900-\u0dff]+")


def _tokens(text):
    return [t for t in _TOK.findall((text or "").lower()) if t not in STOPWORDS and len(t) > 1]


def _doc(page):
    d = page.get("data") or {}
    path = urlparse(page["url"]).path.replace("-", " ").replace("_", " ").replace("/", " ")
    heads = " ".join(h["text"] for h in d.get("headings", []) if h["level"] <= 2)
    title = page.get("title") or ""
    # title and URL words count more than body text
    return _tokens(f"{title} {title} {path} {path} {heads} {heads} {(page.get('text') or '')[:3000]}")


def suggest(old_pages, new_pages, min_score=0.12, top=3):
    """old_pages/new_pages: dicts with url, title, data, text. Returns suggestions for every old page."""
    new_by_path = {urlparse(p["url"]).path.rstrip("/").lower(): p["url"] for p in new_pages}
    new_by_slug = {}
    for p in new_pages:
        slug = urlparse(p["url"]).path.rstrip("/").rsplit("/", 1)[-1].lower()
        if slug:
            new_by_slug.setdefault(slug, []).append(p["url"])
    docs = [Counter(_doc(p)) for p in new_pages]
    df = Counter(t for d in docs for t in d)
    n = max(1, len(docs))
    idf = {t: math.log((1 + n) / (1 + c)) + 1 for t, c in df.items()}

    def vec(cnt):
        v = {t: (1 + math.log(c)) * idf.get(t, math.log(1 + n) + 1) for t, c in cnt.items()}
        norm = math.sqrt(sum(x * x for x in v.values())) or 1
        return {t: x / norm for t, x in v.items()}
    new_vecs = [vec(d) for d in docs]
    out = []
    for op in old_pages:
        path = urlparse(op["url"]).path.rstrip("/").lower()
        slug = path.rsplit("/", 1)[-1]
        if path in new_by_path:
            out.append({"old_url": op["url"], "suggested_url": new_by_path[path], "score": 1.0, "method": "same path", "alternatives": []})
            continue
        if slug and len(new_by_slug.get(slug, [])) == 1:
            out.append({"old_url": op["url"], "suggested_url": new_by_slug[slug][0], "score": 0.95, "method": "same slug", "alternatives": []})
            continue
        ov = vec(Counter(_doc(op)))
        scored = sorted(((sum(w * nv.get(t, 0) for t, w in ov.items()), new_pages[i]["url"]) for i, nv in enumerate(new_vecs)), reverse=True)[:top]
        if scored and scored[0][0] >= min_score:
            out.append({"old_url": op["url"], "suggested_url": scored[0][1], "score": round(scored[0][0], 2), "method": "content similarity",
                        "alternatives": [{"url": u, "score": round(s, 2)} for s, u in scored[1:] if s >= min_score]})
        else:
            out.append({"old_url": op["url"], "suggested_url": None, "score": round(scored[0][0], 2) if scored else 0, "method": "no good match",
                        "alternatives": [{"url": u, "score": round(s, 2)} for s, u in scored if s > 0][:top]})
    return out
