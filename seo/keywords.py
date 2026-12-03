"""Keyword research from first-party data.

Sources used here, each labelled on every row:
  - "site content": phrases actually found in crawled pages (with page counts as evidence)
  - "competitor content": phrases found on crawled competitor pages
  - "template": seed + modifier combinations. These are ideas, NOT validated search demand.
Search volume, CPC and difficulty are never estimated here; they are reported as unavailable unless a
connected provider supplies them.
"""
import math
import re
from collections import Counter, defaultdict

from .extract import words

VOLUME_UNAVAILABLE = "Search volume data unavailable from connected sources."

STOPWORDS = set("""
a about above after again against all am an and any are aren't as at be because been before being below between
both but by can can't cannot could couldn't did didn't do does doesn't doing don't down during each few for from
further had hadn't has hasn't have haven't having he he'd he'll he's her here here's hers herself him himself his
how how's i i'd i'll i'm i've if in into is isn't it it's its itself let's me more most mustn't my myself no nor
not of off on once only or other ought our ours ourselves out over own same shan't she she'd she'll she's should
shouldn't so some such than that that's the their theirs them themselves then there there's these they they'd
they'll they're they've this those through to too under until up very was wasn't we we'd we'll we're we've were
weren't what what's when when's where where's which while who who's whom why why's with won't would wouldn't you
you'd you'll you're you've your yours yourself yourselves also just get got one two new use using used may will
can like us via per etc within without across around near among upon onto off yet still even ever every much many
s t re ve ll d m click read more home menu skip content search copyright rights reserved privacy policy terms cookie
cookies login sign log subscribe newsletter share facebook twitter linkedin instagram youtube email phone contact
""".split())

TRANSACTIONAL = ["buy", "price", "prices", "pricing", "cost", "costs", "cheap", "cheapest", "deal", "deals", "discount",
                 "coupon", "order", "purchase", "hire", "book", "booking", "near me", "fare", "fares", "tariff", "for sale", "shop", "subscribe", "download",
                 "quote", "rent", "rental", "delivery", "free trial", "sign up"]
COMMERCIAL = ["best", "top", "review", "reviews", "vs", "versus", "compare", "comparison", "alternative",
              "alternatives", "rated", "recommended", "affordable", "premium", "pros and cons"]
INFORMATIONAL = ["how", "what", "why", "when", "where", "who", "which", "guide", "tutorial", "tips", "ideas",
                 "examples", "meaning", "definition", "learn", "steps", "benefits", "history", "is", "does", "can",
                 "recipe", "recipes", "distance", "route map", "places to visit", "things to do", "itinerary", "weather", "timings",
                 "facts", "vs", "difference", "explained", "checklist", "types of"]
NAVIGATIONAL = ["login", "log in", "sign in", "website", "official", "contact", "address", "phone number",
                "customer service", "app"]
QUESTION_WORDS = ("how", "what", "why", "when", "where", "who", "which", "can", "does", "is", "are", "should", "will")
SEASONAL = ["january", "february", "march", "april", "may", "june", "july", "august", "september", "october",
            "november", "december", "christmas", "diwali", "holi", "eid", "black friday", "cyber monday", "summer",
            "winter", "monsoon", "spring", "autumn", "new year", "valentine", "back to school", "festive"]

TEMPLATES = {
    "question": ["how to {s}", "what is {s}", "why {s}", "how does {s} work", "how much does {s} cost",
                 "is {s} worth it", "when to {s}", "{s} for beginners"],
    "commercial": ["best {s}", "top {s}", "{s} reviews", "{s} alternatives", "{s} comparison", "affordable {s}"],
    "transactional": ["{s} price", "{s} cost", "buy {s}", "{s} online", "{s} services", "hire {s}", "{s} quote"],
    "informational": ["{s} guide", "{s} tips", "{s} ideas", "{s} examples", "{s} benefits", "types of {s}"],
    "comparison": ["{s} vs", "{s} or", "{s} versus"],
    "local": ["{s} near me", "{s} in {city}", "best {s} in {city}", "{s} {city}"],
}


def stem(w):
    for suf, rep in (("ies", "y"), ("ing", ""), ("ed", ""), ("es", ""), ("s", "")):
        if w.endswith(suf) and len(w) - len(suf) >= 3:
            return w[: len(w) - len(suf)] + rep
    return w


def content_words(text):
    return [w for w in words(text) if w not in STOPWORDS and not w.isdigit() and len(w) > 1]


def ngrams(tokens, n):
    return [" ".join(tokens[i:i + n]) for i in range(len(tokens) - n + 1)]


def phrases(text, max_n=3):
    """Candidate phrases: n-grams that neither start nor end with a stopword."""
    toks = words(text)
    out = []
    for n in range(1, max_n + 1):
        for i in range(len(toks) - n + 1):
            g = toks[i:i + n]
            if g[0] in STOPWORDS or g[-1] in STOPWORDS or any(t.isdigit() for t in g) or any(len(t) < 2 for t in g):
                continue
            out.append(" ".join(g))
    return out


def page_keywords(page, text, top=15):
    """Top phrases for one page, weighted by where they appear. Returns evidence of locations."""
    title = page.get("title") or ""
    h1 = " ".join(h["text"] for h in page.get("headings", []) if h["level"] == 1)
    heads = " ".join(h["text"] for h in page.get("headings", []) if h["level"] > 1)
    desc = " ".join(page.get("meta_descriptions", []))
    weights = Counter()
    where = defaultdict(set)
    for field, txt, w in (("title", title, 5), ("h1", h1, 4), ("headings", heads, 2), ("description", desc, 2),
                          ("body", text, 1)):
        for ph in phrases(txt):
            mult = 1.4 if " " in ph else 1.0
            weights[ph] += w * mult
            where[ph].add(field)
    ranked = sorted(weights.items(), key=lambda kv: -kv[1])
    out = []
    for ph, sc in ranked:
        if len(out) >= top:
            break
        if any(ph in o["phrase"] and ph != o["phrase"] for o in out):
            continue  # skip fragments of an already-chosen longer phrase
        out.append({"phrase": ph, "weight": round(sc, 1), "found_in": sorted(where[ph])})
    return out


def site_phrases(pages_text, top=200):
    """pages_text: list of (url, page, text). Phrase -> page document frequency with title/H1 evidence."""
    df = Counter()
    title_df = Counter()
    pages_for = defaultdict(list)
    for url, page, text in pages_text:
        th = f"{page.get('title', '')} " + " ".join(h["text"] for h in page.get("headings", []) if h["level"] <= 2)
        seen = set(phrases(text + " " + th))
        th_set = set(phrases(th))
        for ph in seen:
            df[ph] += 1
            if len(pages_for[ph]) < 5:
                pages_for[ph].append(url)
        for ph in th_set:
            title_df[ph] += 1
    n = max(1, len(pages_text))
    scored = []
    min_df = 2 if n >= 5 else 1
    for ph, d in df.items():
        if d < min_df and title_df[ph] == 0:
            continue
        if d / n > 0.8 and n > 5:
            continue  # boilerplate (navigation/footer)
        score = (title_df[ph] * 3 + d) * (1.5 if " " in ph else 1.0) * math.log(1 + n / d)
        scored.append({"phrase": ph, "pages": d, "in_titles_or_headings": title_df[ph], "example_urls": pages_for[ph],
                       "score": round(score, 2)})
    scored.sort(key=lambda r: -r["score"])
    return scored[:top]


# Service or product nouns: a bare "outstation taxi" or "coorg cab" is someone looking to hire or buy, not to learn.
SERVICE_TERMS = ("cab", "cabs", "taxi", "taxis", "car rental", "rental", "rentals", "hire", "chauffeur", "driver", "drop", "pickup", "pick up",
                 "transfer", "transfers", "tempo traveller", "bus", "tour package", "tour packages", "package", "packages", "tours", "hotel", "hotels",
                 "resort", "homestay", "flights", "tickets", "delivery", "service", "services", "repair", "repairs", "installation", "agency",
                 "company", "contractor", "shop", "store", "showroom", "dealer", "clinic", "salon", "classes", "coaching", "courier", "movers",
                 "packers", "catering", "cake", "cakes", "bakery", "florist", "near me")


def classify_intent(keyword, brand_terms=()):
    """Rule-based intent with an explanation. Confidence reflects how many rules matched."""
    k = " " + keyword.lower().strip() + " "
    hits = {"transactional": [], "commercial": [], "informational": [], "navigational": []}
    for label, terms in (("transactional", TRANSACTIONAL), ("commercial", COMMERCIAL),
                         ("informational", INFORMATIONAL), ("navigational", NAVIGATIONAL)):
        for t in terms:
            if f" {t} " in k:
                hits[label].append(t)
    for b in brand_terms:
        if b and f" {b.lower()} " in k:
            hits["navigational"].append(f"brand term '{b}'")
    if k.strip().split()[0] in QUESTION_WORDS and not hits["informational"]:
        hits["informational"].append(k.strip().split()[0])
    order = ["transactional", "commercial", "navigational", "informational"]
    matched = [lbl for lbl in order if hits[lbl]]
    if not matched:
        svc = [t for t in SERVICE_TERMS if f" {t} " in k]
        if svc:
            return {"intent": "transactional", "confidence": "medium",
                    "reason": f"Names a service or product people hire or buy ({', '.join(svc[:3])}); no other intent words."}
        return {"intent": "informational", "confidence": "low",
                "reason": "No intent modifiers matched; defaulted to informational."}
    # brand-only queries are navigational; brand + transactional words stay transactional
    primary = matched[0]
    if primary == "navigational" and hits["informational"] and not any("brand" in h for h in hits["navigational"]):
        primary = "informational"
    reason = "; ".join(f"{lbl}: {', '.join(hits[lbl])}" for lbl in matched)
    return {"intent": "commercial investigation" if primary == "commercial" else primary,
            "confidence": "high" if len(hits[primary]) > 1 or len(matched) == 1 else "medium",
            "reason": f"Matched {reason}."}


def keyword_types(keyword, brand_terms=(), city=""):
    k = keyword.lower()
    n = len(k.split())
    types = ["short-tail" if n <= 2 else ("long-tail" if n >= 4 else "mid-tail")]
    if k.split()[0] in QUESTION_WORDS:
        types.append("question")
    if city and city.lower() in k or "near me" in k:
        types.append("local")
    if any(f" {t} " in f" {k} " for t in ("vs", "versus", "compare", "comparison", "alternative", "alternatives")):
        types.append("comparison")
    if any(b and b.lower() in k for b in brand_terms):
        types.append("brand")
    if any(sw in k for sw in SEASONAL) or re.search(r"\b20\d{2}\b", k):
        types.append("seasonal")
    return types


def expand_seeds(seeds, brand_terms=(), city="", site_phr=None, competitor_phr=None, limit=400):
    """Generate keyword ideas. Every row carries its source and states volume as unavailable."""
    rows, seen = [], set()

    def add(kw, source, evidence=None):
        kw = " ".join(kw.lower().split())
        if not kw or kw in seen or len(kw) > 80:
            return
        seen.add(kw)
        intent = classify_intent(kw, brand_terms)
        rows.append({"keyword": kw, "source": source, "intent": intent["intent"], "intent_reason": intent["reason"],
                     "intent_confidence": intent["confidence"], "types": keyword_types(kw, brand_terms, city),
                     "search_volume": None, "volume_status": VOLUME_UNAVAILABLE, "difficulty": None, "cpc": None,
                     "evidence": evidence or {}})

    for seed in seeds:
        seed = " ".join(seed.lower().split())
        if not seed:
            continue
        add(seed, "seed (user input)")
        seed_tokens = {stem(t) for t in content_words(seed)}
        for src_name, phr in (("site content", site_phr or []), ("competitor content", competitor_phr or [])):
            for r in phr:
                ptoks = {stem(t) for t in content_words(r["phrase"])}
                if seed_tokens and seed_tokens & ptoks and r["phrase"] != seed:
                    add(r["phrase"], src_name, {"pages": r["pages"], "example_urls": r["example_urls"][:3]})
        for group, tpls in TEMPLATES.items():
            for t in tpls:
                if "{city}" in t and not city:
                    continue
                add(t.format(s=seed, city=city), f"template ({group})",
                    {"note": "Generated combination; demand not validated"})
    return rows[:limit]


def cluster_keywords(keywords, threshold=0.5):
    """Greedy clustering on stemmed content tokens (Jaccard). Returns clusters with a recommendation."""
    items = []
    for k in keywords:
        toks = {stem(t) for t in content_words(k["keyword"])} or set(words(k["keyword"]))
        items.append((k, toks))
    clusters = []
    for k, toks in sorted(items, key=lambda x: -len(x[1])):
        best, best_sim = None, 0
        for c in clusters:
            inter = len(toks & c["tokens"])
            sim = inter / max(1, min(len(toks), len(c["core"])))
            if sim > best_sim:
                best, best_sim = c, sim
        if best and best_sim >= threshold:
            best["keywords"].append(k)
            best["tokens"] |= toks
        else:
            clusters.append({"core": toks, "tokens": set(toks), "keywords": [k]})
    out = []
    for c in clusters:
        intents = Counter(k["intent"] for k in c["keywords"])
        main_intent, n_main = intents.most_common(1)[0]
        mixed = len(intents) > 1
        name = max(c["keywords"], key=lambda k: (k.get("source", "").startswith("seed"), -len(k["keyword"])))["keyword"]
        if mixed:
            rec = (f"Mixed intent ({', '.join(f'{i}: {n}' for i, n in intents.items())}). Target the {main_intent} "
                   f"keywords on one page and give the others their own pages.")
        else:
            rec = f"Same intent ({main_intent}) and overlapping terms: these can usually be targeted on one page."
        out.append({"name": name, "intent": main_intent, "size": len(c["keywords"]), "mixed_intent": mixed,
                    "recommendation": rec, "keywords": [k["keyword"] for k in c["keywords"]]})
    out.sort(key=lambda c: -c["size"])
    return out


def map_keywords_to_pages(keywords, pages_text):
    """Best existing page for each keyword based on on-page placement."""
    out = {}
    for kw in keywords:
        kwl = kw.lower()
        kt = {stem(t) for t in content_words(kwl)}
        best = None
        for url, page, text in pages_text:
            title = (page.get("title") or "").lower()
            h1 = " ".join(h["text"] for h in page.get("headings", []) if h["level"] == 1).lower()
            score = 0
            ev = []
            if kwl in title:
                score += 30; ev.append("exact in title")
            elif kt and kt <= {stem(t) for t in content_words(title)}:
                score += 15; ev.append("all terms in title")
            if kwl in h1:
                score += 25; ev.append("exact in H1")
            path = url.lower().replace("-", " ").replace("_", " ")
            if kt and all(t in path for t in kt):
                score += 10; ev.append("terms in URL")
            cnt = text.lower().count(kwl)
            if cnt:
                score += min(20, cnt * 4); ev.append(f"{cnt}x in body")
            if score and (best is None or score > best["score"]):
                best = {"url": url, "score": score, "evidence": ev}
        out[kw] = best
    return out


def cannibalization(pages_text, inlink_counts, min_sim=0.6):
    """Candidate pages targeting the same topic, from titles/H1 and top page phrases.
    Without ranking data these are candidates, not confirmed ranking conflicts."""
    profiles = []
    for url, page, text in pages_text:
        title = page.get("title") or ""
        h1 = " ".join(h["text"] for h in page.get("headings", []) if h["level"] == 1)
        toks = {stem(t) for t in content_words(f"{title} {h1}")}
        if len(toks) < 2:
            continue
        top = [k["phrase"] for k in page_keywords(page, text, top=5) if " " in k["phrase"]][:3]
        intent = classify_intent(title)["intent"]
        profiles.append({"url": url, "tokens": toks, "top": top, "title": title, "intent": intent,
                         "words": page.get("word_count", 0), "inlinks": inlink_counts.get(url, 0)})
    groups, used = [], set()
    for i, a in enumerate(profiles):
        if a["url"] in used:
            continue
        members = [a]
        for b in profiles[i + 1:]:
            if b["url"] in used:
                continue
            sim = len(a["tokens"] & b["tokens"]) / max(1, len(a["tokens"] | b["tokens"]))
            shared = set(a["top"]) & set(b["top"])
            if (sim >= min_sim or shared) and a["intent"] == b["intent"]:
                members.append(dict(b, _sim=round(sim, 2), _shared=sorted(shared)))
        if len(members) > 1:
            for m in members:
                used.add(m["url"])
            primary = max(members, key=lambda m: (m["inlinks"], m["words"]))
            groups.append({
                "topic": " / ".join(sorted(a["tokens"] & members[1]["tokens"]))[:80] or a["title"],
                "intent": a["intent"],
                "pages": [{"url": m["url"], "title": m["title"], "internal_inlinks": m["inlinks"], "words": m["words"],
                           "title_similarity": m.get("_sim", 1.0), "shared_phrases": m.get("_shared", [])} for m in members],
                "recommended_primary": primary["url"],
                "basis": "Title/H1 term overlap and shared top phrases with the same intent. No ranking data was used.",
                "suggestion": "Make the recommended primary page the main target (most internal links/content). "
                              "Merge and 301 the others into it, or rewrite them to target clearly different queries.",
            })
    return groups


def content_gap(site_phr, competitor_phr, limit=100):
    """Phrases prominent on competitor pages (titles/headings) but absent from the site."""
    mine = {r["phrase"] for r in site_phr}
    mine_tokens = {stem(t) for r in site_phr for t in r["phrase"].split()}
    gaps = []
    for r in competitor_phr:
        if r["phrase"] in mine or r["in_titles_or_headings"] == 0:
            continue
        toks = {stem(t) for t in r["phrase"].split()}
        partial = bool(toks & mine_tokens)
        gaps.append({"phrase": r["phrase"], "competitor_pages": r["pages"],
                     "in_competitor_titles_or_headings": r["in_titles_or_headings"],
                     "example_competitor_urls": r["example_urls"][:3],
                     "coverage_on_your_site": "partial (some terms used)" if partial else "none"})
    gaps.sort(key=lambda g: (-g["in_competitor_titles_or_headings"], -g["competitor_pages"]))
    return gaps[:limit]
