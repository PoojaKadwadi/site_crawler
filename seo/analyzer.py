"""SEO analysis engine.

Every issue carries: code, category, severity, url, name, description, evidence (dict), fix.
Scores are internal, rule-based and documented in METHODOLOGY; they are NOT Google ranking scores.
"""
import hashlib
import json
import re
import time
from collections import defaultdict, Counter
from datetime import datetime, timezone
from urllib.parse import urlparse

from .extract import hamming, jaccard, shingles, words
from .schema import validate_jsonld
from .urls import url_depth, url_structure_problems

# code: (category, severity, name, fix)
CATALOG = {
    # technical / indexability
    "http_4xx": ("technical", "critical", "Broken page (4xx)",
                 "Restore the page, 301-redirect it to the closest relevant page, or update the links pointing to it."),
    "http_5xx": ("technical", "critical", "Server error (5xx)",
                 "Check server logs for this URL; fix the application error or capacity problem."),
    "fetch_failed": ("technical", "critical", "Page could not be fetched",
                     "Check DNS, TLS certificate and server availability for this URL."),
    "redirect_loop": ("technical", "critical", "Redirect loop", "Fix the redirect rules so the URL resolves to a final 200 page."),
    "redirect_chain": ("technical", "warning", "Redirect chain",
                       "Redirect the first URL straight to the final destination and update links to point there."),
    "temporary_redirect": ("technical", "notice", "Temporary redirect (302/307)",
                           "If the move is permanent, use a 301/308 redirect."),
    "link_to_redirect": ("internal_linking", "notice", "Internal links point to a redirecting URL",
                         "Update internal links to point directly at the final URL."),
    "soft_404": ("technical", "warning", "Possible soft 404",
                 "If the page no longer exists, return a real 404/410 status; otherwise add real content."),
    "blocked_by_robots": ("technical", "notice", "Blocked by robots.txt",
                          "Confirm this URL should be blocked. Blocked pages can still be indexed from links without content."),
    "noindex": ("technical", "notice", "Page is set to noindex",
                "Confirm the page should be excluded from search results; remove the directive if not."),
    "canonical_missing": ("technical", "notice", "No canonical tag",
                          "Add <link rel=\"canonical\"> pointing to the preferred URL (often the page itself)."),
    "canonical_multiple": ("technical", "warning", "Multiple canonical tags",
                           "Keep a single canonical tag; search engines may ignore conflicting ones."),
    "canonical_target_problem": ("technical", "warning", "Canonical points to a problem URL",
                                 "Point the canonical at a live, indexable 200 URL."),
    "canonicalised": ("technical", "observation", "Canonicalised to another URL",
                      "Expected for duplicates/variants; make sure the target is the page you want ranked."),
    "noindex_canonical_conflict": ("technical", "warning", "noindex combined with canonical to another URL",
                                   "Use one signal: either canonicalise to the preferred page or noindex, not both."),
    "sitemap_non200": ("technical", "warning", "Sitemap lists a non-200 URL",
                       "Remove broken or erroring URLs from the XML sitemap."),
    "sitemap_redirect": ("technical", "warning", "Sitemap lists a redirecting URL",
                         "List the final destination URL in the sitemap instead."),
    "sitemap_noindex": ("technical", "warning", "Sitemap lists a noindex URL",
                        "Remove noindex pages from the sitemap, or remove the noindex."),
    "sitemap_noncanonical": ("technical", "warning", "Sitemap lists a non-canonical URL",
                             "List only canonical URLs in the sitemap."),
    "sitemap_blocked": ("technical", "warning", "Sitemap lists a URL blocked by robots.txt",
                        "Remove it from the sitemap or allow it in robots.txt."),
    "sitemap_error": ("technical", "warning", "Sitemap file problem", "Fix the sitemap file so it returns 200 and valid XML."),
    "no_sitemap": ("technical", "notice", "No XML sitemap found",
                   "Publish an XML sitemap and reference it in robots.txt with a Sitemap: line."),
    "no_robots": ("technical", "observation", "No robots.txt file",
                  "Optional, but a robots.txt with a Sitemap: line helps discovery."),
    "orphan_page": ("internal_linking", "warning", "Orphan page (no internal links to it)",
                    "Link to this page from relevant pages, or remove it from the sitemap if it is obsolete."),
    "deep_page": ("internal_linking", "notice", "Page is many clicks from the homepage",
                  "Link to it from higher-level pages (navigation, hubs, related content)."),
    "url_structure": ("technical", "observation", "URL structure observation",
                      "Prefer short, lowercase, hyphenated URLs for new pages. Do not change existing URLs without redirects."),
    "trailing_slash_duplicate": ("technical", "warning", "Same page with and without trailing slash",
                                 "301-redirect one form to the other and link consistently."),
    "param_duplicate": ("technical", "warning", "Parameter URLs duplicate a page",
                        "Canonicalise parameter variants to the clean URL or stop linking to them."),
    "insecure_internal_link": ("technical", "warning", "Links to the http:// version of the site",
                               "Link to https:// URLs directly."),
    "mixed_content": ("technical", "warning", "Mixed content (http resources on an https page)",
                      "Load images and resources over https."),
    # on-page
    "title_missing": ("onpage", "critical", "Missing or empty title", "Add a unique, descriptive <title> (about 30-60 characters)."),
    "title_multiple": ("onpage", "warning", "Multiple title tags", "Keep exactly one <title> element."),
    "title_too_long": ("onpage", "notice", "Title may be truncated in results",
                       "Shorten to roughly 60 characters, leading with the main topic."),
    "title_too_short": ("onpage", "notice", "Very short title", "Expand the title to describe the page (about 30-60 characters)."),
    "title_duplicate": ("onpage", "warning", "Duplicate title", "Write a unique title for each page."),
    "desc_missing": ("onpage", "warning", "Missing meta description",
                     "Add a meta description (about 70-160 characters) summarising the page."),
    "desc_multiple": ("onpage", "warning", "Multiple meta descriptions", "Keep one meta description tag."),
    "desc_too_long": ("onpage", "notice", "Meta description may be truncated", "Trim to about 160 characters."),
    "desc_too_short": ("onpage", "notice", "Very short meta description", "Expand to about 70-160 characters."),
    "desc_duplicate": ("onpage", "warning", "Duplicate meta description", "Write a unique description for each page."),
    "h1_missing": ("onpage", "warning", "No H1 heading", "Add one H1 that states the page's main topic."),
    "h1_multiple": ("onpage", "observation", "More than one H1 (structural observation)",
                    "Not an error in HTML5; a single clear H1 usually makes structure easier to read."),
    "heading_empty": ("onpage", "notice", "Empty heading tag", "Remove empty headings or add text."),
    "heading_skip": ("onpage", "notice", "Heading levels skipped", "Use headings in order (H2 under H1, H3 under H2)."),
    # content
    "thin_content": ("content", "warning", "Thin content",
                     "Expand with useful, original information, merge with a related page, or noindex if it has no search value."),
    "exact_duplicate": ("content", "warning", "Exact duplicate content",
                        "Consolidate duplicates with a 301 or canonical to one preferred URL."),
    "near_duplicate": ("content", "warning", "Near-duplicate content",
                       "Differentiate the pages or consolidate them into one stronger page."),
    "low_readability": ("content", "observation", "Hard-to-read text (English heuristic)",
                        "Shorter sentences and simpler words make content easier to read."),
    # mobile & accessibility
    "viewport_missing": ("mobile", "warning", "No viewport meta tag",
                         "Add <meta name=\"viewport\" content=\"width=device-width, initial-scale=1\">."),
    "viewport_not_responsive": ("mobile", "notice", "Viewport not set to device width",
                                "Use width=device-width so the page adapts to phones."),
    "viewport_blocks_zoom": ("accessibility", "notice", "Viewport prevents zooming",
                             "Remove user-scalable=no / maximum-scale=1 so users can zoom."),
    "lang_missing": ("accessibility", "warning", "No language declared",
                     "Add a lang attribute to <html>, e.g. <html lang=\"en\">."),
    "img_alt_missing": ("accessibility", "warning", "Images without alt attribute",
                        "Add descriptive alt text; use alt=\"\" for purely decorative images."),
    "empty_link_text": ("accessibility", "notice", "Links without accessible text",
                        "Give every link visible text, an aria-label, or an image with alt text."),
    "form_unlabelled": ("accessibility", "notice", "Form fields without labels",
                        "Associate each field with a <label> or aria-label."),
    # internal linking
    "links_to_broken": ("internal_linking", "warning", "Page links to broken internal URLs",
                        "Update or remove the broken links on this page."),
    "broken_external_link": ("internal_linking", "warning", "Page links to broken external URLs",
                             "Update or remove the broken outbound links."),
    "dead_end": ("internal_linking", "notice", "No internal links on page", "Add links to related pages and navigation."),
    "nofollow_internal": ("internal_linking", "notice", "Internal links marked nofollow",
                          "Remove rel=nofollow from internal links unless intentional."),
    # structured data
    "schema_invalid_json": ("structured_data", "warning", "Invalid JSON-LD", "Fix the JSON syntax so it can be parsed."),
    "schema_missing_required": ("structured_data", "warning", "Structured data missing required property",
                                "Add the missing property with a real value that matches visible content."),
    "schema_missing_recommended": ("structured_data", "notice", "Structured data missing recommended properties",
                                   "Add the recommended properties where you have the information."),
    "schema_invalid_value": ("structured_data", "warning", "Invalid structured data value", "Correct the value format."),
    "schema_duplicate": ("structured_data", "notice", "Duplicate structured data objects",
                         "Merge duplicates into one object per entity."),
    "schema_mismatch": ("structured_data", "notice", "Structured data differs from visible content",
                        "Make structured data match what users see on the page."),
    # performance (crawler-measured)
    "slow_response": ("performance", "warning", "Slow server response (crawler-measured)",
                      "Investigate server time, caching and page weight. Run PageSpeed for lab/field metrics."),
    "large_page": ("performance", "notice", "Large HTML document", "Reduce inline scripts/styles and markup size."),
    "no_compression": ("performance", "notice", "HTML served without compression", "Enable gzip or brotli on the server."),
}

from .rules import JS_CATALOG  # noqa: E402
CATALOG.update(JS_CATALOG)

SITE_LEVEL_CODES = {"no_sitemap", "no_robots", "sitemap_error", "robots_blocks_site", "ai_bots_blocked", "robots_no_sitemap_line",
                    "ai_search_bots_blocked", "org_sameas_missing", "localbusiness_schema_missing", "localbusiness_schema_incomplete",
                    "phone_not_clickable", "nap_phone_inconsistent", "local_title_no_city", "dynamic_rendering_suspect",
                    "indexable_not_in_sitemap", "robots_lists_private_paths",
                    "missing_page_returns_200", "host_variant_not_redirected", "host_variant_temporary", "param_url_explosion",
                    "no_cache_validators", "resources_blocked_by_robots", "sitemap_obsolete_tags", "sitemap_lastmod_uniform",
                    "security_headers_missing", "hsts_missing", "cookie_flags_missing", "tls_certificate_invalid", "tls_certificate_expiring",
                    "https_missing", "site_served_over_http", "server_version_disclosed", "exposed_sensitive_file",
                    "homepage_noindex", "site_mostly_noindex", "trust_info_missing", "tech_outdated"}
ISO639_1 = set("aa ab ae af ak am an ar as av ay az ba be bg bh bi bm bn bo br bs ca ce ch co cr cs cu cv cy da de dv dz ee el en eo es et eu fa ff fi fj fo fr "
                "fy ga gd gl gn gu gv ha he hi ho hr ht hu hy hz ia id ie ig ii ik io is it iu ja jv ka kg ki kj kk kl km kn ko kr ks ku kv kw ky la lb lg li ln "
                "lo lt lu lv mg mh mi mk ml mn mr ms mt my na nb nd ne ng nl nn no nr nv ny oc oj om or os pa pi pl ps pt qu rm rn ro ru rw sa sc sd se sg si "
                "sk sl sm sn so sq sr ss st su sv sw ta te tg th ti tk tl tn to tr ts tt tw ty ug uk ur uz ve vi vo wa wo xh yi yo za zh zu".split())
ISO3166 = set("ad ae af ag ai al am ao aq ar as at au aw ax az ba bb bd be bf bg bh bi bj bl bm bn bo bq br bs bt bv bw by bz ca cc cd cf cg ch ci ck cl cm cn "
              "co cr cu cv cw cx cy cz de dj dk dm do dz ec ee eg eh er es et fi fj fk fm fo fr ga gb gd ge gf gg gh gi gl gm gn gp gq gr gs gt gu gw gy hk hm "
              "hn hr ht hu id ie il im in io iq ir is it je jm jo jp ke kg kh ki km kn kp kr kw ky kz la lb lc li lk lr ls lt lu lv ly ma mc md me mf mg mh mk "
              "ml mm mn mo mp mq mr ms mt mu mv mw mx my mz na nc ne nf ng ni nl no np nr nu nz om pa pe pf pg ph pk pl pm pn pr ps pt pw py qa re ro rs ru rw "
              "sa sb sc sd se sg sh si sj sk sl sm sn so sr ss st sv sx sy sz tc td tf tg th tj tk tl tm tn to tr tt tv tw tz ua ug um us uy uz va vc ve vg vi "
              "vn vu wf ws ye yt za zm zw".split())
COMMON_LANG_MISTAKES = {"jp": "ja", "cn": "zh", "kr": "ko", "dk": "da", "se": None, "gr": "el", "cz": "cs", "ua": "uk", "eng": "en", "fre": "fr", "ger": "de", "spa": "es", "hin": "hi"}


def hreflang_problem(code):
    """Why an hreflang value is invalid for Google (ISO 639-1 language, optional ISO 15924 script, optional ISO 3166-1 alpha-2 region), or None."""
    c = (code or "").strip()
    if c.lower() == "x-default":
        return None
    parts = c.split("-")
    lang = parts[0].lower()
    if lang in COMMON_LANG_MISTAKES and COMMON_LANG_MISTAKES[lang] and lang not in ISO639_1:
        return f"use '{COMMON_LANG_MISTAKES[lang]}'"
    if len(lang) != 2 or lang not in ISO639_1:
        return "language must be an ISO 639-1 two-letter code" if lang not in ISO3166 else "a country code alone isn't valid; add the language first (e.g. en-" + lang.upper() + ")"
    rest = parts[1:]
    if rest and len(rest[0]) == 4 and rest[0].isalpha():   # script subtag, e.g. zh-Hant
        rest = rest[1:]
    if len(rest) > 1:
        return "too many parts"
    if rest:
        reg = rest[0].lower()
        if reg.isdigit():
            return "numeric regions (e.g. 419) aren't supported by Google; use specific countries"
        if reg == "uk":
            return "use 'GB' for the United Kingdom"
        if reg not in ISO3166:
            return f"'{rest[0]}' isn't an ISO 3166-1 country code"
    return None


HREFLANG_RE = re.compile(r"^(x-default|[a-z]{2,3}(-([a-z]{2}|[a-z]{4}|\d{3}))?)$", re.I)
BAD_REGIONS = {"uk": "gb"}  # 'en-UK' is a common mistake for 'en-GB'
HYPE_RE = re.compile(r"(\bbest\b|#1\b|\bno\.? ?1\b|100\s?%|\bguaranteed?\b|\bcheapest\b|\bworld'?s best\b|\btop[- ]rated\b|\bnumber one\b)", re.I)
GENERIC_AUTHORS = {"admin", "administrator", "editor", "staff", "webmaster", "author", "team", "user"}
MONTHS = {m: i for i, m in enumerate(["jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec"], 1)}


# Arial character widths (units per 1000 em). Google shows titles at ~20px and descriptions at ~14px Arial.
_ARIAL = {" ": 278, "!": 278, '"': 355, "#": 556, "$": 556, "%": 889, "&": 667, "'": 191, "(": 333, ")": 333, "*": 389, "+": 584,
          ",": 278, "-": 333, ".": 278, "/": 278, ":": 278, ";": 278, "<": 584, "=": 584, ">": 584, "?": 556, "@": 1015, "[": 278,
          "]": 278, "_": 556, "|": 260, "–": 556, "—": 1000, "’": 222, "“": 333, "”": 333, "·": 278, "•": 350}
_ARIAL.update({c: 556 for c in "0123456789abdeghnopqu"})
_ARIAL.update({"c": 500, "f": 278, "i": 222, "j": 222, "k": 500, "l": 222, "m": 833, "r": 333, "s": 500, "t": 278, "v": 500,
               "w": 722, "x": 500, "y": 500, "z": 500})
_ARIAL.update({"A": 667, "B": 667, "C": 722, "D": 722, "E": 667, "F": 611, "G": 778, "H": 722, "I": 278, "J": 500, "K": 667,
               "L": 556, "M": 833, "N": 722, "O": 778, "P": 667, "Q": 778, "R": 722, "S": 667, "T": 611, "U": 722, "V": 667,
               "W": 944, "X": 667, "Y": 667, "Z": 611})


def pixel_width(text, font_px):
    """Approximate rendered width in pixels (Arial). Non-Latin scripts use an average width; a heuristic."""
    total = 0
    for ch in text or "":
        total += _ARIAL.get(ch, 600 if ord(ch) < 0x0250 else 700)
    return round(total * font_px / 1000)


def _directive_tokens(p):
    """robots directives per source: each meta robots/googlebot tag and the X-Robots-Tag header."""
    srcs = [("meta", c) for c in p.get("meta_robots", []) if c]
    xr = (p.get("headers") or {}).get("x-robots-tag", "")
    if xr:
        srcs.append(("X-Robots-Tag", xr.lower()))
    return [(n, [t.strip() for t in c.split(",") if t.strip()]) for n, c in srcs]


def _parse_unavailable_after(v):
    v = v.strip()
    m = re.search(r"(\d{4})-(\d{2})-(\d{2})", v)
    if m:
        return datetime(int(m.group(1)), int(m.group(2)), int(m.group(3)), tzinfo=timezone.utc)
    m = re.search(r"(\d{1,2})[ -]([a-z]{3})[a-z]*[ -](\d{4})", v.lower())
    if m and m.group(2) in MONTHS:
        return datetime(int(m.group(3)), MONTHS[m.group(2)], int(m.group(1)), tzinfo=timezone.utc)
    return None


PRIVATE_PATH = re.compile(r"/(cart|basket|checkout|my-account|account|login|log-in|signin|sign-in|register|signup|wp-admin|search|thank-you|thankyou|order-received)(/|$|\?)", re.I)
TRACKING_IN_URL = re.compile(r"[?&](utm_[a-z]+|fbclid|gclid|msclkid|dclid|mc_eid|_ga|phpsessid|sessionid|sid)=", re.I)
PAGINATION = re.compile(r"([?&](page|p|pg)=(\d+))|(/page/(\d+))", re.I)

SEVERITY_ORDER = {"critical": 0, "warning": 1, "notice": 2, "observation": 3}
DEFAULT_SETTINGS = {
    "severity_weights": {"critical": 25, "warning": 10, "notice": 3, "observation": 0},
    "category_weights": {"technical": 25, "onpage": 20, "content": 15, "internal_linking": 10,
                         "structured_data": 5, "mobile": 10, "accessibility": 10, "performance": 5, "keywords": 10, "security": 10},
    "thin_words": 200, "title_max": 60, "title_min": 30, "desc_max": 160, "desc_min": 70,
    "slow_ms": 1500, "deep_clicks": 3, "near_dup_threshold": 0.85, "image_kb_max": 200,
    "title_px_max": 580, "desc_px_max": 985,
}
SCORE_CATEGORIES = ["technical", "onpage", "content", "internal_linking", "structured_data", "mobile",
                    "accessibility", "performance", "security"]

METHODOLOGY = """Internal scoring methodology (not a Google metric).

1. Every check produces issues with a severity: critical, warning, notice or observation.
2. For each crawled page and each category, the page starts at 100 and loses points per issue:
   critical {critical}, warning {warning}, notice {notice}, observation {observation} (minimum 0).
3. A category's site score is the average of its page scores. Technical uses every crawled internal URL;
   other categories use HTML pages that returned 200.
4. Site-wide issues (e.g. no sitemap, sitemap errors) subtract their weight directly from the category score.
5. The keyword score exists only when target keywords are set: for each keyword the best-matching page gets
   points for the keyword in title (30), H1 (25), URL (15), meta description (15) and body text (15).
6. Overall health is the weighted average of available category scores using the category weights in Settings.
"""

CATEGORY_RULES = [
    ("legal", r"/(privacy|terms|cookie|cookies|disclaimer|legal|refund|returns|gdpr|imprint|tos)(-policy)?(/|$|\.)"),
    ("contact", r"/(contact|contact-us|get-in-touch|support)(/|$|\.)"),
    ("about", r"/(about|about-us|company|team|our-story|who-we-are)(/|$|\.)"),
    ("pricing", r"/(pricing|prices|plans|rates)(/|$|\.)"),
    ("faq", r"/(faq|faqs|help|questions)(/|$|\.)"),
    ("location", r"/(locations?|branches|stores?|near-me|areas?-we-serve|service-areas?)(/|$|\.)"),
    ("landing", r"/(lp|landing|promo|offer|campaign)s?(/|$|\.)"),
    ("product", r"/(products?|p|item|shop/[^/]+/[^/]+)/[^/]+"),
    ("category", r"/(category|categories|collections?|c|shop|store|department)(/|$)"),
    ("service", r"/(services?|solutions?|what-we-do)(/|$)"),
]


def classify(page, jsonld_types):
    path = urlparse(page["url"]).path.lower()
    if path in ("", "/", "/index.html", "/index.php", "/home"):
        return "homepage"
    types = set(jsonld_types)
    og_type = (page.get("og") or {}).get("type", "")
    if types & {"Article", "BlogPosting", "NewsArticle", "TechArticle"} or og_type == "article":
        return "blog_article"
    if re.search(r"/(blog|news|articles?|insights|posts?|journal|stories)(/(page/\d+|category/[^/]+|tag/[^/]+)?/?)?$", path) \
            or re.search(r"/(tag|tags|author)/", path):
        return "blog_listing"
    if re.search(r"/(blog|news|articles?|insights|posts?|journal|stories)/.+", path) or re.search(r"/\d{4}/\d{2}/", path):
        return "blog_article"
    if "Product" in types:
        return "product"
    if types & {"FAQPage"}:
        return "faq"
    for name, rx in CATEGORY_RULES:
        if re.search(rx, path):
            return name
    if types & ({"LocalBusiness"}):
        return "location"
    return "other"


FOLLOW_TAGS = ("a", "area", "link", "redirect", "meta_refresh")
GENERIC_ALT = {"image", "img", "photo", "picture", "pic", "banner", "graphic", "untitled", "placeholder", "click here", "here", "thumbnail",
               "default", "image description", "alt", "alt text", "logo image", "icon"}
# From the seo-schema skill (checked October 2026): types with no Google rich result any more
DEPRECATED_SCHEMA = {"HowTo": "rich results removed September 2023", "SpecialAnnouncement": "deprecated 31 July 2025",
                     "CourseInfo": "retired June 2025", "EstimatedSalary": "retired June 2025", "LearningVideo": "retired June 2025",
                     "ClaimReview": "no Search rich result since June 2025 (Fact Check Explorer still reads it)", "VehicleListing": "retired June 2025"}


def _newest_date(p):
    """Newest publish/update date on a page (meta, <time datetime>, structured data), as a timestamp."""
    import calendar
    vals = [(p.get("meta") or {}).get("article:modified_time"), (p.get("meta") or {}).get("article:published_time")]
    vals += (p.get("structure") or {}).get("time_values") or []
    for raw in (p.get("jsonld_raw") or []):
        vals += re.findall(r'"date(?:Modified|Published)"\s*:\s*"([^"]+)"', raw or "")
    best = None
    for v in vals:
        m = re.match(r"(\d{4})-(\d{2})-(\d{2})", str(v or ""))
        if m:
            try:
                ts = calendar.timegm((int(m.group(1)), int(m.group(2)), int(m.group(3)), 0, 0, 0))
            except (ValueError, OverflowError):
                continue
            best = max(best or ts, ts)
    return best


def link_graph(links):
    """Followable internal links (nofollow excluded, redirects pass through) as {source: [targets]}."""
    adj = defaultdict(list)
    seen = set()
    for l in links:
        if l.get("internal") and not l.get("nofollow") and (l.get("tag") or "a") in FOLLOW_TAGS and l["source"] != l["target"]:
            k = (l["source"], l["target"])
            if k not in seen:
                seen.add(k)
                adj[l["source"]].append(l["target"])
    return adj


def shortest_clicks(start, adj):
    """Breadth-first search from the start page: true shortest click depth, all shortest predecessors and route counts."""
    from collections import deque
    dist, preds, routes = {start: 0}, defaultdict(list), {start: 1}
    q = deque([start])
    while q:
        u = q.popleft()
        for v in adj.get(u, ()):
            if v not in dist:
                dist[v] = dist[u] + 1
                preds[v].append(u)
                routes[v] = routes[u]
                q.append(v)
            elif dist[v] == dist[u] + 1:
                preds[v].append(u)
                routes[v] = min(routes[v] + routes[u], 10 ** 6)
    return dist, preds, routes


def link_scores(pages, links, damping=0.85, iterations=40):
    """Internal PageRank over followable internal links, scaled 0-100 on a log scale (like Screaming Frog's Link Score).
    Redirects pass their score to the destination. Returns {url: score}."""
    import math
    nodes = [p["url"] for p in pages if p.get("kind", "page") == "page" and p.get("status") and p["status"] < 400]
    idx = set(nodes)
    out = defaultdict(set)
    for l in links:
        if l["source"] in idx and l["target"] in idx and l["source"] != l["target"] and l.get("internal") \
                and not l.get("nofollow") and l.get("tag") in ("a", "area", "link", "redirect", None):
            out[l["source"]].add(l["target"])
    n = len(nodes)
    if not n:
        return {}
    pr = {u: 1.0 / n for u in nodes}
    for _ in range(iterations):
        dangling = sum(pr[u] for u in nodes if not out[u])
        new = {u: (1 - damping) / n + damping * dangling / n for u in nodes}
        for u in nodes:
            if out[u]:
                share = damping * pr[u] / len(out[u])
                for v in out[u]:
                    new[v] += share
        pr = new
    lo, hi = min(pr.values()), max(pr.values())
    if hi <= lo * 1.000001:
        return {u: 100 for u in nodes}
    return {u: round(100 * (math.log(pr[u]) - math.log(lo)) / (math.log(hi) - math.log(lo))) for u in nodes}


def _issue(code, url, evidence, description, severity=None):
    cat, sev, name, fix = CATALOG[code]
    key_src = f"{code}|{url}|{evidence.get('_key', '')}"
    evidence = {k: v for k, v in evidence.items() if k != "_key"}
    return {"code": code, "category": cat, "severity": severity or sev, "url": url, "name": name,
            "description": description, "evidence": evidence, "fix": fix,
            "fingerprint": hashlib.sha1(key_src.encode("utf-8")).hexdigest()}


def analyze(ctx, settings=None, get_text=None):
    """ctx: start_url, pages[list of records], links[list of dicts source,target,anchor,nofollow,internal,tag],
    sitemap_urls{url:lastmod}, sitemap_files[], robots_found, target_keywords[], overrides{url:category}
    get_text(url) -> stored body text (for near-duplicate verification)."""
    s = json.loads(json.dumps(DEFAULT_SETTINGS))
    for k, v in (settings or {}).items():
        if isinstance(v, dict) and isinstance(s.get(k), dict):
            s[k].update(v)
        elif v is not None:
            s[k] = v
    issues = []
    pages = [p for p in ctx["pages"] if p.get("kind", "page") == "page"]
    blocked = [p for p in ctx["pages"] if p.get("kind") == "blocked"]
    externals = [p for p in ctx["pages"] if p.get("kind") == "external"]
    by_url = {p["url"]: p for p in pages}
    img_info = {p["url"]: p for p in ctx["pages"] if p.get("kind") == "image"}
    blocked_urls = {p["url"] for p in blocked}
    sitemap = ctx.get("sitemap_urls") or {}
    start = ctx["start_url"]
    click_depth, _, _ = shortest_clicks(start, link_graph(ctx["links"]))
    start_scheme = urlparse(start).scheme

    def ok_html(p):
        return p.get("status") and 200 <= p["status"] < 300 and "html" in (p.get("content_type") or "html") \
            and not p.get("final_url") and "titles" in p

    html_pages = [p for p in pages if ok_html(p)]
    for p in html_pages:
        robots = " ".join(p.get("meta_robots", [])).lower()
        xrt = (p.get("headers") or {}).get("x-robots-tag", "").lower()
        p["_noindex"] = "noindex" in robots or "none" in [r.strip() for r in robots.split(",")] or "noindex" in xrt

    # link graph
    inlinks, outlinks = defaultdict(set), defaultdict(list)
    for l in ctx["links"]:
        if l.get("tag") in ("img", "redirect"):
            continue
        outlinks[l["source"]].append(l)
        if l.get("internal") and l["source"] != l["target"]:
            inlinks[l["target"]].add(l["source"])

    def linked_from(url, n=10):
        return sorted(inlinks.get(url, []))[:n]

    # per-page schema + classification
    schema_results, categories, jsonld_types = {}, {}, {}
    for p in html_pages:
        h1 = next((h["text"] for h in p.get("headings", []) if h["level"] == 1), "")
        res = validate_jsonld(p.get("jsonld_raw", []), p.get("title", ""), h1)
        for fmt, key in (("Microdata", "microdata_json"), ("RDFa", "rdfa_json")):
            if p.get(key):
                extra = validate_jsonld(p[key], p.get("title", ""), h1)
                for it in extra["items"]:
                    it["format"] = fmt
                for pr in extra["problems"]:
                    pr["format"] = fmt
                    pr["message"] = f"[{fmt}] " + pr.get("message", "")
                res = {"items": res["items"] + extra["items"], "problems": res["problems"] + extra["problems"]}
        schema_results[p["url"]] = res
        jsonld_types[p["url"]] = [i["type"] for i in res["items"] if not i["nested"]] + list(p.get("microdata", []))
    overrides = ctx.get("overrides") or {}
    for p in pages:
        categories[p["url"]] = overrides.get(p["url"]) or (classify(p, jsonld_types.get(p["url"], [])) if ok_html(p) else "other")

    # ---------------------------------------------------------------- status / redirects
    for p in pages:
        u, st = p["url"], p.get("status")
        ev = {"status": st, "linked_from": linked_from(u), "referrer": p.get("referrer", "")}
        if p.get("redirect_loop"):
            issues.append(_issue("redirect_loop", u, dict(ev, chain=p.get("redirect_chain")),
                                 f"Following redirects from this URL loops back on itself."))
        elif st is None:
            issues.append(_issue("fetch_failed", u, dict(ev, error=p.get("error")), f"Request failed: {p.get('error')}"))
        elif 400 <= st < 500:
            issues.append(_issue("http_4xx", u, ev, f"Returned HTTP {st}. Linked from {len(inlinks.get(u, []))} crawled page(s)."))
        elif st >= 500:
            issues.append(_issue("http_5xx", u, ev, f"Returned HTTP {st}."))
        chain = p.get("redirect_chain") or []
        if chain and not p.get("redirect_loop"):
            hops = [f"{c['url']} ({c['status']})" for c in chain] + [p.get("final_url") or "?"]
            if len(chain) > 1:
                issues.append(_issue("redirect_chain", u, {"hops": hops, "linked_from": linked_from(u)},
                                     f"{len(chain)} redirects before reaching the final URL."))
            if any(c["status"] in (302, 307) for c in chain):
                issues.append(_issue("temporary_redirect", u, {"hops": hops},
                                     "Uses a temporary redirect status."))
            fin = p.get("final_url") or ""
            if fin and u != start and urlparse(fin).path in ("", "/") and urlparse(u).path not in ("", "/"):
                issues.append(_issue("redirect_to_homepage", u, {"hops": hops, "linked_from": linked_from(u)},
                                     "This URL redirects to the homepage instead of a matching page."))
            if inlinks.get(u):
                issues.append(_issue("link_to_redirect", u, {"redirects_to": p.get("final_url"),
                                                             "linked_from": linked_from(u, 25)},
                                     f"{len(inlinks[u])} page(s) link to this URL, which redirects to {p.get('final_url')}."))

    for p in blocked:
        sev = "warning" if p["url"] in sitemap else None
        issues.append(_issue("blocked_by_robots", p["url"], {"linked_from": linked_from(p["url"]),
                                                             "in_sitemap": p["url"] in sitemap},
                             "robots.txt disallows crawling this URL.", severity=sev))

    # ---------------------------------------------------------------- per-page HTML checks
    titles, descs = defaultdict(list), defaultdict(list)
    blocked_res, blocked_pages, canon_home = set(), [], []
    for p in html_pages:
        u = p["url"]
        cat = categories[u]
        tl = p.get("titles", [])
        title = (tl[0] if tl else "").strip()
        if not title:
            issues.append(_issue("title_missing", u, {"titles_found": tl}, "The page has no title text."))
        else:
            titles[title.lower()].append(u)
            if len(tl) > 1:
                issues.append(_issue("title_multiple", u, {"titles_found": tl}, f"{len(tl)} <title> elements found."))
            tpx = pixel_width(title, 20)
            if tpx > s["title_px_max"]:
                issues.append(_issue("title_too_long", u, {"title": title, "length": len(title), "pixel_width": tpx, "limit_px": s["title_px_max"]},
                                     f"Title is about {tpx}px wide ({len(title)} characters); Google typically truncates titles near "
                                     f"{s['title_px_max']}px."))
            elif len(title) < s["title_min"]:
                issues.append(_issue("title_too_short", u, {"title": title, "length": len(title)},
                                     f"Title is only {len(title)} characters."))
        dl = p.get("meta_descriptions", [])
        desc = (dl[0] if dl else "").strip()
        if not desc:
            issues.append(_issue("desc_missing", u, {"found": dl}, "No meta description, or it is empty."))
        else:
            descs[desc.lower()].append(u)
            if len(dl) > 1:
                issues.append(_issue("desc_multiple", u, {"found": dl}, f"{len(dl)} meta descriptions found."))
            dpx = pixel_width(desc, 14)
            if dpx > s["desc_px_max"]:
                issues.append(_issue("desc_too_long", u, {"description": desc, "length": len(desc), "pixel_width": dpx, "limit_px": s["desc_px_max"]},
                                     f"Description is about {dpx}px wide ({len(desc)} characters); snippets are typically cut near {s['desc_px_max']}px."))
            elif len(desc) < s["desc_min"]:
                issues.append(_issue("desc_too_short", u, {"description": desc, "length": len(desc)},
                                     f"Description is only {len(desc)} characters."))
        heads = p.get("headings", [])
        h1s = [h for h in heads if h["level"] == 1]
        if not h1s:
            issues.append(_issue("h1_missing", u, {"headings": heads[:10]}, "No <h1> element found."))
        elif len(h1s) > 1:
            issues.append(_issue("h1_multiple", u, {"h1": [h["text"] for h in h1s]},
                                 f"{len(h1s)} H1 elements. Reported as a structural observation, not a ranking error."))
        empty = [h for h in heads if not h["text"]]
        if empty:
            issues.append(_issue("heading_empty", u, {"count": len(empty), "levels": [f"h{h['level']}" for h in empty]},
                                 f"{len(empty)} empty heading(s)."))
        prev = 0
        for h in heads:
            if prev and h["level"] > prev + 1:
                issues.append(_issue("heading_skip", u, {"from": f"h{prev}", "to": f"h{h['level']}", "text": h["text"]},
                                     f"Jumps from H{prev} to H{h['level']} (\"{h['text'][:60]}\")."))
                break
            prev = h["level"]

        # indexability
        robots = " ".join(p.get("meta_robots", [])).lower()
        xrt = (p.get("headers") or {}).get("x-robots-tag", "").lower()
        noindex = p["_noindex"]
        if noindex:
            issues.append(_issue("noindex", u, {"meta_robots": p.get("meta_robots"), "x_robots_tag": xrt or None},
                                 "Excluded from search results by " + ("X-Robots-Tag header" if "noindex" in xrt else "meta robots") + "."))
        canon = [c for c in p.get("canonicals", []) if c]
        if not canon:
            issues.append(_issue("canonical_missing", u, {}, "No canonical tag."))
        else:
            if len(set(canon)) > 1:
                issues.append(_issue("canonical_multiple", u, {"canonicals": canon}, f"{len(canon)} different canonical URLs declared."))
            target = canon[0]
            if target != u:
                tp = by_url.get(target)
                problem = None
                if target in blocked_urls:
                    problem = "blocked by robots.txt"
                elif tp:
                    if tp.get("status") is None or tp["status"] >= 400:
                        problem = f"returns {tp.get('status') or tp.get('error')}"
                    elif tp.get("final_url"):
                        problem = f"redirects to {tp['final_url']}"
                    elif tp.get("_noindex"):
                        problem = "is noindex"
                if problem:
                    issues.append(_issue("canonical_target_problem", u, {"canonical": target, "problem": problem},
                                         f"Canonical target {target} {problem}."))
                else:
                    issues.append(_issue("canonicalised", u, {"canonical": target}, f"Canonical points to {target}."))
                if noindex:
                    issues.append(_issue("noindex_canonical_conflict", u, {"canonical": target},
                                         "Page is noindex and also canonicalised to another URL."))

        # content
        wc = p.get("word_count", 0)
        if wc < s["thin_words"] and cat not in ("contact", "legal") and not noindex:
            issues.append(_issue("thin_content", u, {"word_count": wc, "threshold": s["thin_words"], "page_type": cat},
                                 f"{wc} words of visible text (threshold {s['thin_words']})."))
        if p.get("readability") is not None and p["readability"] < 30 and wc >= 150:
            issues.append(_issue("low_readability", u, {"flesch_reading_ease": p["readability"]},
                                 f"Flesch Reading Ease {p['readability']} (below 30 is very difficult)."))
        # soft 404
        h1t = h1s[0]["text"].lower() if h1s else ""
        if re.search(r"\b(404|not found|page (does not|doesn't) exist|no longer available|under maintenance|maintenance mode|"
                     r"coming soon|back soon|under construction)\b", f"{title.lower()} {h1t}"):
            issues.append(_issue("soft_404", u, {"title": title, "h1": h1t, "status": p["status"]},
                                 f"Returns {p['status']} but the title/H1 says the page was not found."))

        # mobile & accessibility
        vp = (p.get("viewport") or "").lower().replace(" ", "")
        if not p.get("viewport"):
            issues.append(_issue("viewport_missing", u, {}, "No <meta name=\"viewport\">."))
        else:
            if "width=device-width" not in vp:
                issues.append(_issue("viewport_not_responsive", u, {"viewport": p["viewport"]}, f"Viewport is \"{p['viewport']}\"."))
            if "user-scalable=no" in vp or "user-scalable=0" in vp or re.search(r"maximum-scale=1(\.0)?(,|$)", vp):
                issues.append(_issue("viewport_blocks_zoom", u, {"viewport": p["viewport"]}, "Users cannot pinch-zoom."))
        if not p.get("lang"):
            issues.append(_issue("lang_missing", u, {}, "<html> has no lang attribute."))
        imgs = p.get("images", [])
        no_alt = [i["src"] for i in imgs if i.get("alt") is None]
        if no_alt:
            issues.append(_issue("img_alt_missing", u, {"count": len(no_alt), "total_images": len(imgs), "images": no_alt[:20]},
                                 f"{len(no_alt)} of {len(imgs)} images have no alt attribute."))
        if start_scheme == "https" and u.startswith("https:"):
            mixed = [i["src"] for i in imgs if (i.get("src") or "").startswith("http:")]
            if mixed:
                issues.append(_issue("mixed_content", u, {"resources": mixed[:20]}, f"{len(mixed)} image(s) loaded over http."))
        if p.get("inputs_without_label"):
            issues.append(_issue("form_unlabelled", u, {"count": p["inputs_without_label"]},
                                 f"{p['inputs_without_label']} form field(s) have no associated label."))

        # links
        outs = outlinks.get(u, [])
        internal_outs = [l for l in outs if l.get("internal")]
        empty_text = [l["target"] for l in outs if not (l.get("anchor") or "").strip() and l.get("tag") == "a"]
        if empty_text:
            issues.append(_issue("empty_link_text", u, {"count": len(empty_text), "links": empty_text[:15]},
                                 f"{len(empty_text)} link(s) have no text or alt text."))
        if not internal_outs:
            issues.append(_issue("dead_end", u, {}, "This page has no links to other pages on the site."))
        nf = [l["target"] for l in internal_outs if l.get("nofollow")]
        if nf:
            issues.append(_issue("nofollow_internal", u, {"links": nf[:15], "count": len(nf)}, f"{len(nf)} internal nofollow link(s)."))
        if start_scheme == "https":
            insecure = sorted({l["target"] for l in internal_outs if l["target"].startswith("http:")})
            if insecure:
                issues.append(_issue("insecure_internal_link", u, {"links": insecure[:15]},
                                     f"{len(insecure)} internal link(s) use http://."))
        depth = click_depth.get(u)  # true shortest route through followable links (None = no link path; orphan checks cover that)
        if depth is not None and depth > s["deep_clicks"]:
            issues.append(_issue("deep_page", u, {"clicks": depth}, f"The shortest route from the start page takes {depth} clicks."))
        probs = url_structure_problems(u)
        if probs:
            issues.append(_issue("url_structure", u, {"observations": probs}, "URL " + "; ".join(probs) + "."))

        # performance
        if p.get("response_ms", 0) > s["slow_ms"]:
            issues.append(_issue("slow_response", u, {"response_ms": p["response_ms"], "threshold_ms": s["slow_ms"]},
                                 f"Took {p['response_ms']} ms to download (measured from the crawler, includes network)."))
        if p.get("size", 0) > 1_000_000:
            issues.append(_issue("large_page", u, {"bytes": p["size"]}, f"HTML is {p['size'] // 1024} KB."))
        enc = (p.get("headers") or {}).get("content-encoding", "")
        if p.get("size", 0) > 20_000 and not enc:
            issues.append(_issue("no_compression", u, {"bytes": p["size"]}, "No Content-Encoding header on a large HTML response."))

        # JavaScript rendering comparison (only when rendering ran for this page)
        rnd = p.get("render") or {}
        if rnd.get("error"):
            issues.append(_issue("js_render_failed", u, {"error": rnd["error"]}, f"Rendering failed: {rnd['error'][:160]}"))
        elif rnd:
            if rnd.get("js_dependent"):
                issues.append(_issue("js_content_dependent", u, {"raw_words": rnd.get("raw_words"), "rendered_words": rnd.get("rendered_words"),
                                                                 "raw_links": rnd.get("raw_links"), "rendered_links": rnd.get("rendered_links"),
                                                                 "links_only_after_render": rnd.get("links_only_after_render", [])[:15]},
                                     f"Raw HTML has {rnd.get('raw_words')} words and {rnd.get('raw_links')} links; after JavaScript "
                                     f"{rnd.get('rendered_words')} words and {rnd.get('rendered_links')} links."))
            md = rnd.get("metadata_differences") or {}
            important = {k: v for k, v in md.items() if k in ("title", "description", "canonical", "robots", "h1")}
            if important:
                issues.append(_issue("js_metadata_changed", u, {"differences": important},
                                     "JavaScript changes: " + ", ".join(important) + "."))
            errs = (rnd.get("page_errors") or []) + (rnd.get("console_errors") or [])
            if errs:
                issues.append(_issue("js_console_errors", u, {"errors": errs[:15]}, f"{len(errs)} JavaScript error(s) while rendering."))
            if rnd.get("failed_requests"):
                issues.append(_issue("js_failed_requests", u, {"requests": rnd["failed_requests"][:15]},
                                     f"{len(rnd['failed_requests'])} request(s) failed while rendering."))

        # ---- checks from the Discovery / Crawling / Rendering guides
        hy = p.get("link_hygiene") or {}
        if hy.get("non_crawlable"):
            issues.append(_issue("links_not_crawlable", u, {"elements": [x["code"] for x in hy["non_crawlable"]]},
                                 f"{len(hy['non_crawlable'])} link-like element(s) have no crawlable href."))
        if hy.get("hash_routes"):
            issues.append(_issue("hash_route_links", u, {"links": hy["hash_routes"]}, f"{len(hy['hash_routes'])} link(s) use #/ routes."))
        if hy.get("generic_anchors"):
            issues.append(_issue("generic_anchor_text", u, {"links": [f"\"{x['anchor']}\" → {x['href']}" for x in hy["generic_anchors"]]},
                                 f"{len(hy['generic_anchors'])} link(s) use vague text like \"click here\"."))
        if hy.get("relative_no_slash"):
            issues.append(_issue("relative_link_no_slash", u, {"links": hy["relative_no_slash"]},
                                 f"{len(hy['relative_no_slash'])} relative link(s) without a leading slash."))
        if hy.get("mixed_format"):
            issues.append(_issue("mixed_url_format", u, {"links": [f"{x['href']} ({x['problem']})" for x in hy["mixed_format"]]},
                                 f"{len(hy['mixed_format'])} internal link(s) use a different URL format."))
        if hy.get("load_more") and not hy.get("has_pagination"):
            issues.append(_issue("load_more_no_pagination", u, {"buttons": [b for b in p.get("buttons", []) if re.search(r"more", b, re.I)][:5]},
                                 "Has a Load More button but no numbered page links."))
        if cat not in ("homepage", "legal", "contact") and len([x for x in urlparse(u).path.split("/") if x]) >= 2 \
                and not p.get("breadcrumb_nav") and "BreadcrumbList" not in jsonld_types.get(u, []):
            issues.append(_issue("breadcrumb_missing", u, {"url_depth": len([x for x in urlparse(u).path.split("/") if x])},
                                 "No breadcrumb links or BreadcrumbList data on this deep page."))
        if p.get("blocked_resources"):
            blocked_res.update(p["blocked_resources"])
            blocked_pages.append(u)
        if p.get("raw_app_shell") and not rnd:
            issues.append(_issue("app_shell_html", u, {"raw_words": wc}, f"Raw HTML has only {wc} words inside an app container."))
        raw_canon = (p.get("canonicals_as_written") or [""])[0] or ""
        if raw_canon and TRACKING_IN_URL.search(raw_canon):
            issues.append(_issue("canonical_has_tracking", u, {"canonical_as_written": raw_canon}, f"Canonical is {raw_canon}."))
        if canon and canon[0] == start and u != start:
            canon_home.append(u)
        pm = PAGINATION.search(u)
        if pm and int(pm.group(3) or pm.group(5) or 0) >= 2 and canon and canon[0] != u and not PAGINATION.search(canon[0] or ""):
            issues.append(_issue("pagination_canonical_first", u, {"canonical": canon[0]}, f"Page {pm.group(3) or pm.group(5)} is canonicalised to {canon[0]}."))
        lazy_nosrc = [i.get("src") for i in imgs if i.get("src_missing")]
        if lazy_nosrc:
            issues.append(_issue("img_lazy_no_src", u, {"images": lazy_nosrc[:15]}, f"{len(lazy_nosrc)} image(s) have their URL only in data-src."))
        if imgs and (imgs[0].get("loading") or "").lower() == "lazy":
            issues.append(_issue("hero_image_lazy", u, {"image": imgs[0].get("src")}, "The first image on the page uses loading=\"lazy\"."))
        nodim = [i.get("src") for i in imgs if not (i.get("width") and i.get("height"))]
        if len(nodim) >= 3:
            issues.append(_issue("img_no_dimensions", u, {"count": len(nodim), "images": nodim[:10]}, f"{len(nodim)} images have no width/height."))
        og = p.get("og") or {}
        if not og.get("title") and not og.get("image"):
            issues.append(_issue("og_missing", u, {}, "No og:title or og:image in the server HTML."))
        if not p.get("charset") and "charset" not in (p.get("headers") or {}).get("content-type", "").lower():
            issues.append(_issue("charset_missing", u, {}, "No <meta charset> and no charset in the Content-Type header."))
        if PRIVATE_PATH.search(urlparse(u).path + ("?" + urlparse(u).query if urlparse(u).query else "")) and not noindex:
            issues.append(_issue("private_page_indexable", u, {"path": urlparse(u).path}, "This private/utility page can be indexed."))

        # ---- Stage 4 (Indexing guide): robots directives, hreflang
        dir_srcs = _directive_tokens(p)
        all_tokens = [t for _, ts in dir_srcs for t in ts]
        flat = set(t.split(":")[0].strip() for t in all_tokens)
        conflicts = []
        if "noindex" in flat and ("index" in flat or "all" in flat):
            conflicts.append("index vs noindex")
        if "nofollow" in flat and ("follow" in flat or "all" in flat):
            conflicts.append("follow vs nofollow")
        if len({c for n, c in [(n, ",".join(sorted(ts))) for n, ts in dir_srcs]}) > 1 and len(dir_srcs) > 1 and not conflicts:
            conflicts.append("several different robots instructions")
        if conflicts:
            issues.append(_issue("robots_directives_conflict", u, {"sources": [f"{n}: {', '.join(ts)}" for n, ts in dir_srcs], "conflict": conflicts},
                                 "Different robots instructions on one page (" + "; ".join(conflicts) + "). Google applies the most restrictive."))
        restrictive = [t for t in all_tokens if t in ("nosnippet", "noimageindex", "max-snippet:0", "max-image-preview:none")
                       or t.replace(" ", "") in ("max-snippet:0", "max-image-preview:none")]
        if restrictive and not noindex:
            issues.append(_issue("restrictive_snippet_directives", u, {"directives": restrictive}, "Limits how Google can show this page: " + ", ".join(restrictive) + "."))
        ua = [t for t in all_tokens if t.startswith("unavailable_after")]
        if ua:
            when = _parse_unavailable_after(ua[0].split(":", 1)[1] if ":" in ua[0] else "")
            if when and when < datetime.now(timezone.utc):
                issues.append(_issue("unavailable_after_passed", u, {"directive": ua[0], "date": when.strftime("%Y-%m-%d")},
                                     f"unavailable_after date {when:%Y-%m-%d} has passed; Google drops the page after it."))
        hl = [h for h in p.get("hreflang", []) if h.get("lang")]
        if hl:
            bad = [f"{h['lang']} ({why})" for h in hl for why in [hreflang_problem(h["lang"])] if why]
            if bad:
                issues.append(_issue("hreflang_invalid_code", u, {"codes": bad}, "Invalid hreflang code(s): " + ", ".join(bad) + "."))
            if canon and canon[0] and canon[0] != u:
                issues.append(_issue("hreflang_canonical_conflict", u, {"canonical": canon[0], "hreflang": [f"{h['lang']}: {h['href']}" for h in hl][:10]},
                                     f"Has hreflang alternates but canonicalises to {canon[0]}; language versions should be self-canonical."))
            for h in hl:
                alt = by_url.get(h["href"])
                if alt is not None and h["href"] != u and ok_html(alt) and u not in [x.get("href") for x in alt.get("hreflang", [])]:
                    issues.append(_issue("hreflang_no_return", u, {"alternate": h["href"], "lang": h["lang"], "_key": h["href"]},
                                         f"{h['href']} ({h['lang']}) doesn't link back with hreflang, so Google may ignore the pair."))

        # ---- Stage 5 (Ranking guide): relevance & trust signals
        td = p.get("term_density") or {}
        stuffed = []
        if td.get("word_pct", 0) >= 8 and td.get("word_count", 0) >= 12:
            stuffed.append(f"\"{td['top_word']}\" is {td['word_pct']}% of all words")
        if td.get("phrase_pct", 0) >= 6 and td.get("phrase_count", 0) >= 8:
            stuffed.append(f"\"{td['top_phrase']}\" makes up {td['phrase_pct']}% of the text")
        tw = [w for w in re.findall(r"[a-z]+", title.lower()) if len(w) > 3]
        rep = [w for w in set(tw) if tw.count(w) >= 3]
        if rep:
            stuffed.append(f"title repeats \"{rep[0]}\" {tw.count(rep[0])} times")
        if stuffed:
            issues.append(_issue("keyword_stuffing", u, {"signals": stuffed}, "Repetition that reads as keyword stuffing: " + "; ".join(stuffed) + "."))
        if "near me" in title.lower() or td.get("near_me", 0) >= 3:
            issues.append(_issue("near_me_overuse", u, {"in_title": "near me" in title.lower(), "in_text": td.get("near_me", 0)},
                                 "Uses \"near me\" as a keyword. Google adds location itself; show your real address and service area instead."))
        hype_src = " | ".join([title, (dl[0] if dl else ""), h1s[0]["text"] if h1s else ""])
        hype = sorted({m.group(0).strip().lower() for m in HYPE_RE.finditer(hype_src)})
        if hype:
            issues.append(_issue("hype_claims", u, {"phrases": hype, "where": "title / description / H1"},
                                 "Unverifiable claims in key places: " + ", ".join(hype) + "."))
        if cat == "blog_article":
            auth = (p.get("meta") or {}).get("author") or ""
            for raw in p.get("jsonld_raw", []):
                m = re.search(r'"author"\s*:\s*(\{[^}]*"name"\s*:\s*"([^"]+)"|"([^"]+)")', raw)
                if m:
                    auth = auth or (m.group(2) or m.group(3) or "")
            if auth.strip().lower() in GENERIC_AUTHORS:
                issues.append(_issue("author_generic", u, {"author": auth}, f"The author is shown as \"{auth}\" rather than a real person."))
            commercial = {"product", "service", "category", "pricing", "landing", "location"}
            if not any(categories.get(l["target"]) in commercial for l in internal_outs):
                issues.append(_issue("blog_no_commercial_links", u, {"internal_links": len(internal_outs)},
                                     "This article doesn't link to any product, service, category or location page."))
        biz_types = {"Organization", "LocalBusiness"} | __import__("seo.schema", fromlist=["LOCAL_SUBTYPES"]).LOCAL_SUBTYPES
        for it in schema_results[u]["items"]:
            if not it["nested"] and it["type"] in biz_types and ({"aggregateRating", "review"} & set(it["properties"])):
                issues.append(_issue("self_serving_reviews", u, {"type": it["type"], "_key": it["type"]},
                                     f"{it['type']} markup includes review stars about the business itself."))
                break
        if get_text and any(it["type"] in ("Product", "Offer") for it in schema_results[u]["items"]) or (
                get_text and any(it["type"] in biz_types for it in schema_results[u]["items"] if not it["nested"])):
            vis = re.sub(r"[\s,]", "", get_text(u) or "")
            for raw in p.get("jsonld_raw", []):
                for price in re.findall(r'"price"\s*:\s*"?([0-9]+(?:\.[0-9]+)?)"?', raw):
                    pv = price.rstrip("0").rstrip(".") if "." in price else price
                    if pv and pv not in vis:
                        issues.append(_issue("schema_price_not_visible", u, {"structured_data_price": price, "_key": price},
                                             f"Structured data says price {price}, but that price isn't visible on the page."))
                for tel in re.findall(r'"telephone"\s*:\s*"([^"]+)"', raw):
                    digits = re.sub(r"\D", "", tel)[-8:]
                    if len(digits) >= 6 and digits not in re.sub(r"\D", "", vis):
                        issues.append(_issue("schema_contact_not_visible", u, {"telephone": tel, "_key": tel},
                                             f"Structured data phone {tel} isn't shown on the page."))

        # ---- browser checks: accessibility (axe-core) and mobile usability
        axe = (rnd or {}).get("axe")
        if axe:
            rank = {"critical": 0, "serious": 1, "moderate": 2, "minor": 3}
            worst = min((rank.get(v.get("impact") or "minor", 3) for v in axe), default=3)
            issues.append(_issue("axe_violations", u, {"violations": [f"{v['id']} ({v.get('impact') or 'n/a'}, {v['nodes']} element(s)): {v['help']}" for v in
                                                                      sorted(axe, key=lambda v: rank.get(v.get("impact") or "minor", 3))][:20],
                                                       "help_links": [v.get("help_url") for v in axe][:20]},
                                 f"{len(axe)} WCAG rule(s) fail on this page ({sum(v['nodes'] for v in axe)} element(s)).",
                                 severity="warning" if worst <= 1 else "notice" if worst == 2 else "observation"))
        mob = (rnd or {}).get("mobile") or {}
        if mob and not mob.get("error"):
            if mob.get("horizontal_scroll"):
                issues.append(_issue("mobile_horizontal_scroll", u, {"viewport_px": mob["viewport"], "page_width_px": mob["scroll_width"]},
                                     f"The page is {mob['scroll_width']}px wide on a {mob['viewport']}px phone screen, so visitors must scroll sideways."))
            if mob.get("text_elements") and mob.get("small_text", 0) / max(1, mob["text_elements"]) > 0.25:
                issues.append(_issue("mobile_small_text", u, {"small_text_elements": mob["small_text"], "text_elements": mob["text_elements"],
                                                              "examples": mob.get("small_text_samples")},
                                     f"{mob['small_text']} of {mob['text_elements']} text elements are smaller than 12px on mobile."))
            if mob.get("small_targets", 0) >= 3:
                issues.append(_issue("mobile_small_targets", u, {"small_targets": mob["small_targets"], "targets": mob["targets"],
                                                                 "examples": mob.get("small_target_samples")},
                                     f"{mob['small_targets']} links or buttons are smaller than 24×24px on mobile."))

        # ---- social previews: Twitter/X cards and Open Graph images
        og, tw = p.get("og") or {}, p.get("twitter") or {}
        if (og.get("title") or og.get("image")) and not tw.get("card"):
            issues.append(_issue("twitter_card_missing", u, {"open_graph": True}, "Has Open Graph tags but no twitter:card, so X/Twitter shows a small preview at best."))
        if og.get("image"):
            ogr = p.get("og_image_resolved")
            info = img_info.get(ogr) if ogr else None
            if not re.match(r"^https?://", og["image"]):
                issues.append(_issue("og_image_problem", u, {"og_image": og["image"], "problem": "relative URL"}, "og:image must be a full URL (https://…); social apps ignore relative paths."))
            elif info is not None and (info.get("status") is None or info["status"] >= 400):
                issues.append(_issue("og_image_problem", u, {"og_image": og["image"], "status": info.get("status") or info.get("error")}, "The og:image doesn't load, so shares show no picture."))

        # ---- image extras: long alt text, invalid srcset
        long_alt = [(i.get("src"), len(i.get("alt") or "")) for i in imgs if len(i.get("alt") or "") > 125]
        if long_alt:
            issues.append(_issue("img_alt_too_long", u, {"images": [f"{s} ({n} characters)" for s, n in long_alt][:10]}, f"{len(long_alt)} image(s) have alt text over 125 characters."))
        bad_srcset = []
        for i in imgs:
            for cand in [c.strip() for c in (i.get("srcset") or "").split(",") if c.strip()]:
                parts = cand.split()
                if len(parts) > 2 or (len(parts) == 2 and not re.match(r"^\d+(\.\d+)?[wx]$", parts[1])):
                    bad_srcset.append(f"{i.get('src')}: “{cand[:60]}”")
        if bad_srcset:
            issues.append(_issue("img_srcset_invalid", u, {"candidates": bad_srcset[:10]}, f"{len(bad_srcset)} srcset entr(y/ies) have an invalid width/density descriptor."))

        # ---- AMP
        if p.get("is_amp"):
            probs = []
            scripts = p.get("scripts") or []
            if not any("cdn.ampproject.org/v0.js" in sc for sc in scripts):
                probs.append("missing the AMP runtime script (https://cdn.ampproject.org/v0.js)")
            other = [sc for sc in scripts if "cdn.ampproject.org" not in sc]
            if other:
                probs.append(f"{len(other)} custom script(s), which AMP doesn't allow")
            if not canon:
                probs.append("no rel=canonical pointing to the main (non-AMP) page")
            if not p.get("viewport"):
                probs.append("no meta viewport")
            if probs:
                issues.append(_issue("amp_invalid", u, {"problems": probs}, "AMP page problems: " + "; ".join(probs) + ". (Basic checks, not the full AMP validator.)"))
        if p.get("amphtml"):
            amp_p = by_url.get(p["amphtml"])
            if amp_p is not None and (not amp_p.get("status") or amp_p["status"] >= 400):
                issues.append(_issue("amp_link_broken", u, {"amphtml": p["amphtml"], "status": amp_p.get("status")}, f"The linked AMP version returns {amp_p.get('status') or 'an error'}."))

        # ---- skill gap review part 2 (seo-technical, seo-content, seo-schema, seo-images)
        if (p.get("size") or 0) > 2 * 1024 * 1024 or (p.get("truncated") and (p.get("size") or 0) >= 2 * 1024 * 1024):
            issues.append(_issue("html_over_2mb", u, {"bytes": p.get("size")}, f"The HTML is {round((p.get('size') or 0) / 1048576, 1)} MB; Googlebot reads only the first 2 MB."))
        ht = p.get("hidden_text") or {}
        if ht.get("chars", 0) >= 300:
            issues.append(_issue("hidden_text", u, {"hidden_characters": ht["chars"], "samples": ht.get("samples")},
                                 f"{ht['chars']} characters of text are hidden with inline styles or the hidden attribute (accordions, tabs and menus excluded). Review by hand."))
        inv = p.get("invisible_chars") or {}
        if inv.get("tag_chars"):
            issues.append(_issue("invisible_characters", u, inv, f"{inv['tag_chars']} invisible Unicode tag character(s) in the text (used to smuggle hidden instructions).", severity="notice"))
        elif inv.get("count", 0) >= 10:
            issues.append(_issue("invisible_characters", u, inv, f"{inv['count']} invisible characters (zero-width or direction marks) in the text."))
        if p.get("back_button_script"):
            issues.append(_issue("back_button_hijack_suspect", u, {"script_excerpt": p["back_button_script"][:200]},
                                 "An inline script changes browser history and listens for the Back button. Check it doesn't stop visitors leaving."))
        mob2 = (rnd or {}).get("mobile") or {}
        if mob2.get("interstitial"):
            issues.append(_issue("intrusive_interstitial", u, {"covering_elements": mob2.get("interstitial_samples")},
                                 "A fixed overlay covers at least 40% of the phone screen when the page loads."))
        bad_alt = []
        for i in imgs:
            alt = (i.get("alt") or "").strip()
            if not alt:
                continue
            base = (i.get("src") or "").split("?")[0].rsplit("/", 1)[-1].lower()
            if (alt.lower() in GENERIC_ALT or re.search(r"\.(jpe?g|png|gif|webp|avif|svg)$", alt, re.I) or re.match(r"^(img|dsc|pxl|screenshot)[_ -]?\d", alt, re.I)
                    or (base and alt.lower() == base)):
                bad_alt.append(f"{i.get('src')}: “{alt[:40]}”")
        if bad_alt:
            issues.append(_issue("img_alt_not_descriptive", u, {"images": bad_alt[:10]}, f"{len(bad_alt)} image(s) have alt text that doesn't describe the image."))
        legacy = []
        for i in imgs:
            info = img_info.get(i.get("src") or "")
            if info and (info.get("content_type") or "") in ("image/jpeg", "image/png") and (info.get("bytes") or 0) > 100 * 1024 \
                    and "accept" not in (info.get("vary") or "").lower():
                legacy.append(f"{i.get('src')} ({info['content_type'].split('/')[1].upper()}, {info['bytes'] // 1024} KB)")
        if legacy:
            issues.append(_issue("img_legacy_format", u, {"images": legacy[:10]}, f"{len(legacy)} large image(s) are served as JPEG/PNG; WebP or AVIF would be smaller."))
        sch_types = {it["type"] for it in (schema_results.get(u) or {}).get("items", []) if not it.get("nested")}
        dep = sorted(sch_types & set(DEPRECATED_SCHEMA))
        if dep:
            issues.append(_issue("schema_deprecated_type", u, {"types": {t: DEPRECATED_SCHEMA[t] for t in dep}},
                                 "Structured data type(s) no longer used for Google rich results: " + ", ".join(dep) + "."))
        if "FAQPage" in sch_types:
            issues.append(_issue("faq_no_rich_results", u, {"type": "FAQPage"}, "FAQ rich results were retired for all sites on 7 May 2026. The markup is harmless; don't expect expandable FAQ results."))
        if categories.get(u) == "blog_article":
            newest = _newest_date(p)
            if newest and (time.time() - newest) > 365 * 86400:
                issues.append(_issue("stale_content", u, {"last_dated": time.strftime("%Y-%m-%d", time.gmtime(newest))},
                                     f"Last dated {time.strftime('%d %b %Y', time.gmtime(newest))}, over 12 months ago."))

        # ---- non-HTTP redirects
        mr = p.get("meta_refresh")
        if mr and mr.get("url") and mr["url"].rstrip("/") != u.rstrip("/"):
            issues.append(_issue("meta_refresh_redirect", u, {"delay_seconds": mr["delay"], "target": mr["url"]},
                                 f"Redirects with a meta refresh after {mr['delay']:g}s to {mr['url']}."))
        rnd_url = (rnd or {}).get("rendered_url")
        js_targets = list(p.get("js_redirects") or [])
        confirmed = bool(rnd_url and rnd_url.rstrip("/") != u.rstrip("/") and not (rnd or {}).get("error"))
        if confirmed or js_targets:
            issues.append(_issue("js_redirect", u, {"script_targets": js_targets, "browser_ended_on": rnd_url if confirmed else None,
                                                    "confirmed_by_rendering": confirmed},
                                 ("JavaScript sends visitors to " + (rnd_url if confirmed else js_targets[0]) + ".") +
                                 ("" if confirmed else " Found in the page's script; turn on JavaScript rendering to confirm.")))

        # ---- security (per page)
        if u.startswith("http:") and p.get("has_password"):
            issues.append(_issue("password_over_http", u, {"page": u}, "A password field is served over unencrypted http."))
        elif u.startswith("https:"):
            bad_forms = [f for f in p.get("form_actions", []) if (f or "").lower().startswith("http://")]
            if bad_forms:
                issues.append(_issue("insecure_form", u, {"form_actions": bad_forms[:5], "has_password": p.get("has_password")},
                                     f"{len(bad_forms)} form(s) on this https page submit to http://.",
                                     severity="critical" if p.get("has_password") else None))
        if re.match(r"^index of /", (p.get("title") or "").strip().lower()):
            issues.append(_issue("directory_listing", u, {"title": p.get("title")}, "The server lists the folder's files instead of a page."))

        # structured data
        for prob in schema_results[u]["problems"]:
            issues.append(_issue(prob["code"], u, {"type": prob["type"], "property": prob["property"],
                                                   "_key": prob["type"] + prob["property"] + prob["message"][:40]},
                                 prob["message"], severity=prob["severity"]))

    # duplicates of titles/descriptions
    for t, urls in titles.items():
        if len(urls) > 1:
            for u in urls:
                issues.append(_issue("title_duplicate", u, {"title": by_url[u]["title"], "same_title_on": [x for x in urls if x != u][:20]},
                                     f"Same title as {len(urls) - 1} other page(s)."))
    for d, urls in descs.items():
        if len(urls) > 1:
            for u in urls:
                issues.append(_issue("desc_duplicate", u, {"same_description_on": [x for x in urls if x != u][:20]},
                                     f"Same meta description as {len(urls) - 1} other page(s)."))

    # pages reached only from navigation/footer/sidebar (no links from within content)
    pos_in = defaultdict(set)
    for l in ctx["links"]:
        if l.get("internal") and l.get("tag") in ("a", "area") and l["source"] != l["target"] and l.get("position"):
            pos_in[l["target"]].add(l["position"])
    if any(pos_in.values()):
        for p in html_pages:
            u = p["url"]
            if u == start or not pos_in.get(u):
                continue
            if "content" not in pos_in[u]:
                issues.append(_issue("no_contextual_inlinks", u, {"linked_from_positions": sorted(pos_in[u]), "internal_inlinks": len(inlinks.get(u, []))},
                                     "Linked only from " + ", ".join(sorted(pos_in[u])) + " links; no page links to it from within its content."))

    # broken link sources
    broken_targets = {p["url"]: p.get("status") or p.get("error") for p in pages
                      if p.get("status") is None or (p.get("status") or 0) >= 400}
    broken_ext = {p["url"]: p.get("status") or p.get("error") for p in externals
                  if p.get("status") is None or (p.get("status") or 0) >= 400}
    for src, outs in outlinks.items():
        bt = sorted({(l["target"], str(broken_targets[l["target"]])) for l in outs if l["target"] in broken_targets})
        if bt:
            issues.append(_issue("links_to_broken", src, {"broken_links": [{"url": a, "status": b} for a, b in bt[:25]]},
                                 f"Links to {len(bt)} broken internal URL(s)."))
        be = sorted({(l["target"], str(broken_ext[l["target"]])) for l in outs if l["target"] in broken_ext})
        if be:
            issues.append(_issue("broken_external_link", src, {"broken_links": [{"url": a, "status": b} for a, b in be[:25]]},
                                 f"Links to {len(be)} broken external URL(s)."))

    # sitemap checks
    for su in sitemap:
        p = by_url.get(su)
        if su in blocked_urls:
            issues.append(_issue("sitemap_blocked", su, {}, "Listed in the sitemap but disallowed by robots.txt."))
        if not p:
            continue
        if p.get("status") is None or p["status"] >= 400:
            issues.append(_issue("sitemap_non200", su, {"status": p.get("status"), "error": p.get("error")},
                                 f"Listed in the sitemap but returns {p.get('status') or p.get('error')}."))
        elif p.get("final_url"):
            issues.append(_issue("sitemap_redirect", su, {"redirects_to": p["final_url"]}, f"Listed in the sitemap but redirects to {p['final_url']}."))
        elif p.get("_noindex"):
            issues.append(_issue("sitemap_noindex", su, {}, "Listed in the sitemap but set to noindex."))
        elif p.get("canonicals") and p["canonicals"][0] and p["canonicals"][0] != su:
            issues.append(_issue("sitemap_noncanonical", su, {"canonical": p["canonicals"][0]},
                                 f"Listed in the sitemap but canonicalised to {p['canonicals'][0]}."))
        if ok_html(p) and not inlinks.get(su) and su != start:
            issues.append(_issue("orphan_page", su, {"in_sitemap": True, "internal_inlinks": 0},
                                 "Found only through the sitemap; no crawled page links to it."))
    for sf in ctx.get("sitemap_files", []):
        if sf.get("error") or (sf.get("status") and sf["status"] != 200):
            issues.append(_issue("sitemap_error", sf["url"], {"status": sf.get("status"), "error": sf.get("error")},
                                 f"Sitemap problem: {sf.get('error') or 'HTTP ' + str(sf.get('status'))}."))
    if not ctx.get("sitemap_files"):
        issues.append(_issue("no_sitemap", start, {"checked": ["robots.txt Sitemap: lines", "/sitemap.xml"]},
                             "No XML sitemap was found via robots.txt or /sitemap.xml."))
    if not ctx.get("robots_found"):
        issues.append(_issue("no_robots", start, {}, "/robots.txt was not found."))

    # ---- site-level checks from the guides
    if len(canon_home) >= 2:
        for u in canon_home:
            issues.append(_issue("canonical_to_homepage", u, {"canonical": start, "pages_doing_this": len(canon_home)},
                                 f"Canonicalised to the homepage, like {len(canon_home) - 1} other page(s)."))
    if blocked_res:
        issues.append(_issue("resources_blocked_by_robots", start, {"resources": sorted(blocked_res)[:20], "used_on": blocked_pages[:10],
                                                                    "pages_affected": len(blocked_pages)},
                             f"{len(blocked_res)} script/stylesheet file(s) used by {len(blocked_pages)} page(s) are disallowed in robots.txt."))
    sc = ctx.get("site_checks") or {}
    if sc.get("robots_blocks_root"):
        issues.append(_issue("robots_blocks_site", start, {"robots_txt": "Disallow: / applies to Googlebot"},
                             "robots.txt stops Googlebot from crawling the homepage (and likely the whole site)."))
    if sc.get("ai_crawlers"):  # report search and training crawlers separately (seo-geo skill)
        training = [x["bot"] for x in sc["ai_crawlers"] if x["purpose"] == "training" and not x["allowed"]]
        if training:
            issues.append(_issue("ai_bots_blocked", start, {"blocked_training_crawlers": training, "note": "Training crawlers only: this does not affect citations in AI search."},
                                 "Blocked AI training crawlers: " + ", ".join(training) + ". This is a licensing choice and does not stop AI search from citing you."))
        if sc.get("ai_search_blocked"):
            caps = {x["bot"]: x["controls"] for x in sc["ai_crawlers"]}
            issues.append(_issue("ai_search_bots_blocked", start, {"blocked": [f"{b}: {caps.get(b, '')}" for b in sc["ai_search_blocked"]]},
                                 "robots.txt blocks AI search crawlers, so these products can't cite your pages: " + ", ".join(sc["ai_search_blocked"]) + "."))
    elif sc.get("ai_bots_blocked"):
        issues.append(_issue("ai_bots_blocked", start, {"blocked": sc["ai_bots_blocked"]}, "Blocked AI crawlers: " + ", ".join(sc["ai_bots_blocked"]) + "."))
    uv = sc.get("ua_variation") or {}
    if uv and (uv.get("title_differs") or (uv.get("size_ratio") or 1) > 1.5):
        issues.append(_issue("dynamic_rendering_suspect", start, uv, "Googlebot gets noticeably different HTML from a normal browser on the start page "
                             + ("(different title)." if uv.get("title_differs") else f"({uv['size_ratio']}× size difference).")))
    if sc.get("robots_found") and sc.get("robots_has_sitemap_line") is False:
        issues.append(_issue("robots_no_sitemap_line", start, {}, "robots.txt does not reference a sitemap."))
    mp = sc.get("missing_page_probe") or {}
    if mp.get("status") and 200 <= mp["status"] < 300:
        issues.append(_issue("missing_page_returns_200", start, {"test_url": mp["url"], "status": mp["status"], "ended_at": mp.get("final_url")},
                             f"A made-up address returned {mp['status']}" + (" after a redirect" if mp.get("redirected") else "") + " instead of 404."))
    for v in sc.get("host_variants") or []:
        if not v["first_redirect"] and v["status"] and v["status"] < 400:
            issues.append(_issue("host_variant_not_redirected", start, {"version": v["url"], "status": v["status"], "_key": v["url"]},
                                 f"{v['url']} returns {v['status']} without redirecting to the main site."))
        elif v["first_redirect"] in (302, 307):
            issues.append(_issue("host_variant_temporary", start, {"version": v["url"], "redirect": v["first_redirect"], "_key": v["url"]},
                                 f"{v['url']} uses a {v['first_redirect']} redirect."))
        elif v["first_redirect"] and not v.get("reaches_main_site"):
            issues.append(_issue("host_variant_not_redirected", start, {"version": v["url"], "ends_at": v["final_url"], "_key": v["url"]},
                                 f"{v['url']} redirects somewhere other than the main site."))
    for sf in ctx.get("sitemap_files", []):
        if sf.get("obsolete_tags"):
            issues.append(_issue("sitemap_obsolete_tags", sf["url"], {"tags": sf["obsolete_tags"]}, "Uses " + ", ".join(f"<{t}>" for t in sf["obsolete_tags"]) + "."))
        if (sf.get("urls") or 0) > 50000 or (sf.get("bytes") or 0) > 50 * 1024 * 1024 or (sf.get("news_entries") or 0) > 1000:
            issues.append(_issue("sitemap_too_large", sf["url"], {"urls": sf.get("urls"), "megabytes": round((sf.get("bytes") or 0) / 1048576, 1), "news_entries": sf.get("news_entries")},
                                 "Over a sitemap limit (50,000 URLs, 50 MB uncompressed, or 1,000 news entries); Google may ignore the excess."))
        if start.startswith("https://") and sf.get("http_urls"):
            issues.append(_issue("sitemap_http_urls", sf["url"], {"http_urls": sf["http_urls"]}, f"{sf['http_urls']} URL(s) in the sitemap use http:// on an https site."))
        if sf.get("future_lastmod"):
            issues.append(_issue("sitemap_future_lastmod", sf["url"], {"entries": sf["future_lastmod"]}, f"{sf['future_lastmod']} lastmod date(s) are in the future."))
        if sf.get("deprecated_image_tags"):
            issues.append(_issue("sitemap_deprecated_image_tags", sf["url"], {"tags": sf["deprecated_image_tags"]},
                                 "Uses image sitemap tags Google stopped supporting in 2022: " + ", ".join(sf["deprecated_image_tags"]) + "."))
        if (sf.get("lastmod_count") or 0) >= 20 and sf.get("lastmod_distinct") == 1:
            issues.append(_issue("sitemap_lastmod_uniform", sf["url"], {"entries": sf["lastmod_count"]}, f"All {sf['lastmod_count']} lastmod values are identical."))
    with_q = [p["url"] for p in html_pages if urlparse(p["url"]).query]
    if len(with_q) >= 30 and len(with_q) / max(1, len(html_pages)) >= 0.4:
        issues.append(_issue("param_url_explosion", start, {"parameter_urls": len(with_q), "html_pages": len(html_pages), "examples": with_q[:10]},
                             f"{len(with_q)} of {len(html_pages)} crawled pages are parameter URLs."))
    if len(html_pages) >= 3:
        nov = [p["url"] for p in html_pages if not (p.get("headers") or {}).get("last-modified") and not (p.get("headers") or {}).get("etag")]
        if len(nov) / len(html_pages) >= 0.8:
            issues.append(_issue("no_cache_validators", start, {"pages_without": len(nov), "html_pages": len(html_pages)},
                                 f"{len(nov)} of {len(html_pages)} pages send neither Last-Modified nor ETag."))

    # ---- images: broken and heavy (from the image checks)
    if img_info:
        limit = s["image_kb_max"] * 1024
        for p in html_pages:
            srcs = list(dict.fromkeys(i.get("src") for i in p.get("images", []) if i.get("src")))
            broken = [(u, img_info[u].get("status") or img_info[u].get("error")) for u in srcs
                      if u in img_info and (img_info[u].get("status") is None or img_info[u]["status"] >= 400)]
            heavy = [(u, img_info[u]["bytes"]) for u in srcs if u in img_info and (img_info[u].get("bytes") or 0) > limit]
            if broken:
                issues.append(_issue("broken_image", p["url"], {"images": [f"{u} ({st})" for u, st in broken][:15]},
                                     f"{len(broken)} image(s) on this page don't load."))
            if heavy:
                issues.append(_issue("image_too_large", p["url"], {"limit_kb": s["image_kb_max"], "images": [f"{u} ({b // 1024} KB)" for u, b in sorted(heavy, key=lambda x: -x[1])][:15]},
                                     f"{len(heavy)} image(s) are over {s['image_kb_max']} KB (largest {max(b for _, b in heavy) // 1024} KB)."))

    # ---- technologies: outdated or end-of-life versions, duplicate GA4 tags
    from .techdetect import outdated as tech_outdated
    tech_seen = {}
    for p in html_pages:
        for t in p.get("tech") or []:
            cur = tech_seen.get(t["name"])
            if not cur or (t.get("version") and not cur.get("version")):
                tech_seen[t["name"]] = dict(t, page=p["url"])
        ga4 = next((t for t in p.get("tech") or [] if t["name"] == "Google Analytics 4"), None)
        if ga4 and len(ga4.get("ids") or []) > 1:
            issues.append(_issue("tech_multiple_ga4", p["url"], {"measurement_ids": ga4["ids"]},
                                 f"{len(ga4['ids'])} different GA4 measurement IDs on this page ({', '.join(ga4['ids'])}). Intentional for some setups; otherwise visits may be counted twice or split."))
    for name, t in tech_seen.items():
        w = tech_outdated(t)
        if w:
            issues.append(_issue("tech_outdated", start, {"technology": name, "version": t.get("version"), "seen_on": t["page"], "evidence": t.get("evidence", [])[:3],
                                                          "_key": name}, w))

    # ---- indexable pages missing from the XML sitemap (seo-sitemap skill)
    if ctx.get("sitemap_files") and sitemap and not ctx.get("list_mode"):
        smkeys = {k.rstrip("/") for k in sitemap}
        missing = []
        for p in html_pages:
            robots = " ".join(p.get("meta_robots") or []).lower() + " " + (p.get("headers") or {}).get("x-robots-tag", "").lower()
            canon = (p.get("canonicals") or [None])[0]
            if p.get("final_url") or "noindex" in robots or (canon and canon.rstrip("/") != p["url"].rstrip("/")):
                continue
            if p["url"].rstrip("/") not in smkeys:
                missing.append(p["url"])
        if missing and len(missing) >= max(1, len(html_pages) // 20):
            issues.append(_issue("indexable_not_in_sitemap", start, {"count": len(missing), "examples": missing[:20]},
                                 f"{len(missing)} indexable page(s) found by crawling aren't in your XML sitemap."))
    # ---- agent access (seo-agentic skill)
    challenged = [p["url"] for p in html_pages if p.get("bot_challenge")] + [p["url"] for p in ctx["pages"] if p.get("kind") == "page" and p.get("bot_challenge") and not ok_html(p)]
    for cu in list(dict.fromkeys(challenged))[:200]:
        issues.append(_issue("bot_challenge_page", cu, {"note": "Detected a bot check / CAPTCHA page instead of content."},
                             "This URL showed a bot check or CAPTCHA instead of the page, so search crawlers and AI agents may get nothing."))
    if sc.get("private_disallows"):
        issues.append(_issue("robots_lists_private_paths", start, {"paths": sc["private_disallows"]},
                             "robots.txt lists private-looking paths. robots.txt isn't protection: anyone can read it and user-triggered agents may ignore it."))
    # ---- page type vs keyword intent (seo-sxo skill, heuristic without live search results)
    from .keywords import classify_intent
    for p in html_pages:
        cat = categories.get(p["url"])
        if cat != "blog_article" or not p.get("title"):
            continue
        main_kw = re.split(r"\s[|\-–—:]\s", p["title"])[0].strip()
        it = classify_intent(main_kw)
        if it["intent"] == "transactional" and len(main_kw.split()) <= 6:
            issues.append(_issue("intent_page_type_mismatch", p["url"], {"keyword_from_title": main_kw, "intent": it["intent"], "page_type": "blog article", "why": it["reason"]},
                                 f"“{main_kw}” reads as a booking/buying search, but this page is a blog article; searchers usually expect a service or product page."))

    # ---- AI search (seo-geo skill) and local SEO (seo-local skill)
    from . import geolocal
    for p in html_pages:
        if categories.get(p["url"]) == "blog_article" and not geolocal.page_geo(p)["dated"]:
            issues.append(_issue("article_no_date", p["url"], {"checked": "article:published_time / modified_time, <time datetime>, schema datePublished / dateModified"},
                                 "No publish or update date found on this article."))
    prof = geolocal.local_profile(html_pages, start)
    home_objs = [o for p in html_pages if p["url"].rstrip("/") == start.rstrip("/") for o in geolocal.schema_objects(p)]
    if html_pages and not prof["same_as"]:
        issues.append(_issue("org_sameas_missing", start, {"organization_schema_on_homepage": any(geolocal._types(o) & geolocal.ORG_TYPES for o in home_objs)},
                             "No Organization or LocalBusiness schema with sameAs links to your official profiles."))
    if prof["is_local"]:
        if not prof["local_schema"]:
            issues.append(_issue("localbusiness_schema_missing", start, {"business_type": prof["business_type"], "signals": {
                "phones_on_pages": prof["pages_with_phone"], "maps_link": prof["maps_link"], "opening_hours_text": prof["hours_text"]}},
                "This looks like a local business, but no page has LocalBusiness structured data."))
        else:
            gaps = geolocal.local_schema_gaps(prof["best_local_schema"])
            if gaps:
                issues.append(_issue("localbusiness_schema_incomplete", start, {"missing": gaps, "found_on": prof["local_schema"][0]["url"]},
                                     "LocalBusiness structured data is missing: " + ", ".join(gaps) + "."))
        if prof["visible_phones"] and not prof["tel_links"]:
            issues.append(_issue("phone_not_clickable", start, {"phones": prof["visible_phones"][:5]},
                                 "Phone numbers are shown but none is a tap-to-call (tel:) link."))
        if len(prof["schema_phones"]) > 1:
            issues.append(_issue("nap_phone_inconsistent", start, {"phones_in_structured_data": prof["schema_phones"]},
                                 f"{len(prof['schema_phones'])} different phone numbers in your business structured data."))
        if prof["cities"] and prof["home_title"] and not any(c.lower() in prof["home_title"].lower() for c in prof["cities"]):
            issues.append(_issue("local_title_no_city", start, {"title": prof["home_title"], "service_cities": prof["cities"][:5]},
                                 f"The homepage title doesn't mention your city ({', '.join(prof['cities'][:3])})."))
    if get_text:
        cand = [{"url": p["url"], "title": p.get("title"), "text": get_text(p["url"])} for p in html_pages
                if categories.get(p["url"]) in ("location", "service", "other", "product")][:400]
        for g in geolocal.swappable_groups(cand):
            for u in g["pages"]:
                other = [x for x in g["pages"] if x != u][0]
                issues.append(_issue("location_pages_swappable", u, {"same_as_page": other, "similarity": g["similarity"], "words_that_differ": g["swapped_words"]},
                                     f"Reads almost the same as {other} once the place name is swapped ({int(g['similarity'] * 100)}% identical)."))

    # ---- hreflang extras (page tags, or alternates declared in the XML sitemap)
    sm_hl = ctx.get("sitemap_hreflang") or {}
    for p in html_pages:
        u = p["url"]
        hl = [h for h in p.get("hreflang", []) if h.get("lang")] or sm_hl.get(u, [])
        if len(hl) < 2:
            continue
        src = "page" if p.get("hreflang") else "sitemap"
        protos = {h["href"].split(":", 1)[0].lower() for h in hl if h.get("href", "").startswith(("http://", "https://"))}
        if len(protos) > 1:
            issues.append(_issue("hreflang_mixed_protocol", u, {"declared_in": src, "urls": [f"{h['lang']}: {h['href']}" for h in hl][:10]},
                                 "The hreflang set mixes http:// and https:// URLs."))
        xd = [h for h in hl if h["lang"].lower() == "x-default"]
        if len({h["href"] for h in xd}) > 1:
            issues.append(_issue("hreflang_multiple_x_default", u, {"x_default": [h["href"] for h in xd]}, "More than one x-default in the hreflang set."))
        if not any(h["lang"].lower() == "x-default" for h in hl):
            issues.append(_issue("hreflang_no_x_default", u, {"languages": [h["lang"] for h in hl], "declared_in": src}, "No x-default alternate for visitors whose language doesn't match."))
        if not any(h["href"].rstrip("/") == u.rstrip("/") for h in hl):
            issues.append(_issue("hreflang_no_self", u, {"declared_in": src}, "The hreflang set doesn't include this page itself."))
        bad = []
        for h in hl:
            t = by_url.get(h["href"])
            if t is None:
                continue
            robots = " ".join(t.get("meta_robots") or []).lower()
            if not t.get("status") or t["status"] >= 400:
                bad.append(f"{h['lang']}: {h['href']} returns {t.get('status') or 'an error'}")
            elif t.get("final_url"):
                bad.append(f"{h['lang']}: {h['href']} redirects")
            elif "noindex" in robots:
                bad.append(f"{h['lang']}: {h['href']} is noindex")
        if bad:
            issues.append(_issue("hreflang_target_problem", u, {"targets": bad[:10], "declared_in": src}, f"{len(bad)} hreflang target(s) can't be indexed."))

    # ---- spelling and grammar suspects (English pages)
    ignore = set(ctx.get("spell_ignore") or [])
    word_pages = Counter(w for p in html_pages for w in ((p.get("language_checks") or {}).get("unknown_words") or {}))
    for p in html_pages:
        lc = p.get("language_checks") or {}
        unknown = [w for w in (lc.get("unknown_words") or {}) if word_pages[w] < 3 and w not in ignore]
        if unknown:
            issues.append(_issue("spelling_suspects", p["url"], {"words": unknown[:15], "note": "Words used on 3+ pages are treated as site vocabulary."},
                                 f"{len(unknown)} possible misspelling(s): " + ", ".join(unknown[:6]) + ("…" if len(unknown) > 6 else "") + "."))
        g = (lc.get("repeated") or []) + (lc.get("articles") or [])
        if g:
            issues.append(_issue("grammar_suspects", p["url"], {"repeated_words": lc.get("repeated"), "articles": lc.get("articles")},
                                 "Possible grammar slips: " + ", ".join(f"“{x}”" for x in g[:5]) + "."))

    # ---- PDFs
    for p in [x for x in ctx["pages"] if x.get("kind") == "pdf" and x.get("status") == 200]:
        info = p.get("pdf") or {}
        if info.get("error"):
            continue
        if not (info.get("title") or "").strip():
            issues.append(_issue("pdf_no_title", p["url"], {"pages": info.get("pages")}, "The PDF has no Title in its document properties; Google may show the file name instead."))
        if info.get("words") is not None and info.get("pages") and info["words"] < 20 * min(info["pages"], 5):
            issues.append(_issue("pdf_no_text", p["url"], {"pages": info.get("pages"), "words": info.get("words")}, "Little or no selectable text: probably a scanned image, which search engines can't read."))
        if (p.get("bytes") or 0) > 10 * 1024 * 1024:
            issues.append(_issue("pdf_large", p["url"], {"size_mb": round(p["bytes"] / 1048576, 1)}, f"The PDF is {round(p['bytes'] / 1048576, 1)} MB."))

    # ---- Stage 4/5 site-level checks
    home_p = by_url.get(start)
    if home_p is not None and home_p.get("_noindex"):
        issues.append(_issue("homepage_noindex", start, {"meta_robots": home_p.get("meta_robots"),
                                                         "x_robots_tag": (home_p.get("headers") or {}).get("x-robots-tag")},
                             "The homepage tells Google not to index it."))
    ni = [p["url"] for p in html_pages if p.get("_noindex")]
    if len(html_pages) >= 3 and len(ni) / len(html_pages) >= 0.5:
        issues.append(_issue("site_mostly_noindex", start, {"noindex_pages": len(ni), "html_pages": len(html_pages), "examples": ni[:10]},
                             f"{len(ni)} of {len(html_pages)} pages are noindex. Often a staging setting left on after launch."))
    if home_p is not None and ok_html(home_p):
        cs = home_p.get("contact_signals") or {}
        has_contact_link = any(re.search(r"/(contact|about)", urlparse(l["target"]).path, re.I) for l in outlinks.get(start, []) if l.get("internal"))
        if not any(cs.values()) and not has_contact_link:
            issues.append(_issue("trust_info_missing", start, {"checked": "phone, email, tel:/mailto: links, links to Contact/About"},
                                 "The homepage shows no phone, email or link to a Contact/About page."))

    # ---- security (site level)
    home = by_url.get(start) or (html_pages[0] if html_pages else None)
    if home and home.get("headers") is not None:
        hh = home.get("headers") or {}
        missing = []
        if not hh.get("content-security-policy"):
            missing.append("Content-Security-Policy")
        if (hh.get("x-content-type-options") or "").lower() != "nosniff":
            missing.append("X-Content-Type-Options: nosniff")
        if not hh.get("x-frame-options") and "frame-ancestors" not in (hh.get("content-security-policy") or "").lower():
            missing.append("X-Frame-Options or CSP frame-ancestors")
        if not hh.get("referrer-policy"):
            missing.append("Referrer-Policy")
        if missing:
            issues.append(_issue("security_headers_missing", start, {"missing": missing, "checked_on": home["url"]},
                                 f"Missing on the homepage: {', '.join(missing)}."))
        if start.startswith("https:") and not hh.get("strict-transport-security"):
            issues.append(_issue("hsts_missing", start, {"checked_on": home["url"]}, "No Strict-Transport-Security header on the homepage."))
        disclosed = {k: hh[k] for k in ("server", "x-powered-by") if re.search(r"\d+\.\d+", hh.get(k) or "")}
        if disclosed:
            issues.append(_issue("server_version_disclosed", start, {"headers": disclosed},
                                 "Response headers reveal software versions: " + ", ".join(f"{k}: {v}" for k, v in disclosed.items()) + "."))
    weak = {}
    for p in html_pages:
        for c in (p.get("headers") or {}).get("set-cookie", []) or []:
            name, attrs = c.split(";")[0].strip(), c.lower()
            probs = []
            if start.startswith("https:") and "secure" not in [a.strip() for a in attrs.split(";")]:
                probs.append("no Secure")
            if "httponly" not in attrs:
                probs.append("no HttpOnly")
            if "samesite" not in attrs:
                probs.append("no SameSite")
            if probs:
                weak[name] = probs
    if weak:
        sev = "warning" if any("no Secure" in v for v in weak.values()) else "notice"
        issues.append(_issue("cookie_flags_missing", start, {"cookies": {k: ", ".join(v) for k, v in list(weak.items())[:15]}},
                             f"{len(weak)} cookie(s) set without recommended flags.", severity=sev))
    tls = sc.get("tls") or {}
    if tls.get("valid") is False:
        issues.append(_issue("tls_certificate_invalid", start, {"error": tls.get("error")}, f"The TLS certificate failed validation: {tls.get('error')}."))
    elif tls.get("valid") and tls.get("days_left") is not None and tls["days_left"] <= 21:
        issues.append(_issue("tls_certificate_expiring", start, {"expires": tls["expires"], "days_left": tls["days_left"], "issuer": tls.get("issuer")},
                             f"The certificate expires in {tls['days_left']} day(s) ({tls['expires']})."))
    hp = sc.get("https_probe")
    if start.startswith("http:") and hp is not None:
        home_redirects_to_https = bool(home and (home.get("final_url") or "").startswith("https:"))
        if not hp.get("status"):
            issues.append(_issue("https_missing", start, {"https_error": hp.get("error")}, "The site doesn't work over https."))
        elif not home_redirects_to_https:
            issues.append(_issue("site_served_over_http", start, {"https_status": hp["status"]},
                                 "The site is served over plain http without redirecting to its working https version."))
    for f in sc.get("exposed_files") or []:
        issues.append(_issue("exposed_sensitive_file", start, {"path": f["path"], "what": f["what"], "_key": f["path"]},
                             f"{f['path']} is publicly readable: {f['what']}. (Contents were not stored.)"))

    # trailing slash and parameter duplicates
    by_path = defaultdict(list)
    for p in html_pages:
        pp = urlparse(p["url"])
        by_path[(pp.netloc, pp.path.rstrip("/") or "/")].append(p)
    for (_, path), group in by_path.items():
        if len(group) < 2:
            continue
        no_q = [g for g in group if not urlparse(g["url"]).query]
        if len({urlparse(g["url"]).path for g in no_q}) > 1:
            urls = [g["url"] for g in no_q]
            for u in urls:
                issues.append(_issue("trailing_slash_duplicate", u, {"variants": urls}, "Both slash and no-slash versions return 200."))
        with_q = [g for g in group if urlparse(g["url"]).query]
        if with_q and no_q:
            base = no_q[0]
            for g in with_q:
                canon = (g.get("canonicals") or [None])[0]
                if g.get("text_hash") and g["text_hash"] == base.get("text_hash") and canon != base["url"]:
                    issues.append(_issue("param_duplicate", g["url"], {"duplicate_of": base["url"], "canonical": canon},
                                         f"Same content as {base['url']} without a canonical pointing to it."))

    # exact & near duplicates
    dup_groups = defaultdict(list)
    for p in html_pages:
        if p.get("text_hash") and p.get("word_count", 0) >= 30 and not p.get("_noindex"):
            canon = (p.get("canonicals") or [None])[0]
            if canon and canon != p["url"]:
                continue
            dup_groups[p["text_hash"]].append(p["url"])
    exact = [g for g in dup_groups.values() if len(g) > 1]
    for g in exact:
        for u in g:
            issues.append(_issue("exact_duplicate", u, {"identical_to": [x for x in g if x != u][:20], "similarity": 1.0},
                                 f"Body text is identical to {len(g) - 1} other page(s)."))
    near = _near_duplicates(html_pages, exact, get_text, s["near_dup_threshold"])
    for pair in near:
        for a, b in ((pair["a"], pair["b"]), (pair["b"], pair["a"])):
            issues.append(_issue("near_duplicate", a, {"similar_to": b, "jaccard_similarity": pair["similarity"],
                                                       "_key": b}, f"{int(pair['similarity'] * 100)}% similar to {b} "
                                                                   f"(Jaccard similarity of 3-word shingles)."))

    if ctx.get("list_mode"):  # no links were followed, so structure checks would be misleading
        skip = {"orphan_page", "deep_page", "no_sitemap", "no_robots", "robots_no_sitemap_line", "dead_end", "breadcrumb_missing",
                "canonical_to_homepage", "param_url_explosion", "title_duplicate", "desc_duplicate"}
        issues = [i for i in issues if i["code"] not in skip]

    # scores
    page_scores, site_scores = _score(issues, pages, html_pages, s)
    targets = ctx.get("target_keywords") or []
    if targets and get_text:
        for p in html_pages:
            p["_text_lower"] = (get_text(p["url"]) or "").lower()
    kw = keyword_coverage(html_pages, targets)
    if kw["score"] is not None:
        site_scores["keywords"] = kw["score"]
    site_scores["overall"] = _overall(site_scores, s["category_weights"])

    issues.sort(key=lambda i: (SEVERITY_ORDER[i["severity"]], i["code"], i["url"]))
    return {
        "issues": issues, "page_scores": page_scores, "site_scores": site_scores, "categories": categories,
        "duplicates": {"exact": exact, "near": near}, "schema": schema_results, "keyword_coverage": kw,
        "inlink_counts": {u: len(v) for u, v in inlinks.items()},
        "link_scores": {} if ctx.get("list_mode") else link_scores(pages, ctx["links"]),
        "click_depths": {} if ctx.get("list_mode") else {p["url"]: click_depth.get(p["url"]) for p in pages},
        "blog": blog_inventory(html_pages, categories, inlinks, outlinks, issues, broken_ext),
        "settings": s, "methodology": METHODOLOGY.format(**s["severity_weights"]),
    }


def _near_duplicates(html_pages, exact_groups, get_text, threshold):
    in_exact = {u for g in exact_groups for u in g}
    cands = [p for p in html_pages if p.get("simhash") and p.get("word_count", 0) >= 50 and p["url"] not in in_exact
             and not p.get("_noindex")]
    buckets = defaultdict(list)
    for p in cands:
        h = int(p["simhash"])
        for band in range(4):
            buckets[(band, (h >> (band * 16)) & 0xFFFF)].append(p)
    pairs = set()
    for group in buckets.values():
        group = group[:300]
        for i in range(len(group)):
            for j in range(i + 1, len(group)):
                a, b = group[i], group[j]
                if hamming(int(a["simhash"]), int(b["simhash"])) <= 10:
                    pairs.add(tuple(sorted((a["url"], b["url"]))))
    out, cache = [], {}

    def sh(u):
        if u not in cache:
            cache[u] = shingles(words(get_text(u) if get_text else ""))
        return cache[u]

    for a, b in sorted(pairs)[:2000]:
        sim = jaccard(sh(a), sh(b))
        if sim >= threshold:
            out.append({"a": a, "b": b, "similarity": round(sim, 3)})
    return out


def _score(issues, pages, html_pages, s):
    w = s["severity_weights"]
    html_urls = {p["url"] for p in html_pages}
    all_urls = {p["url"] for p in pages}
    page_pts = defaultdict(lambda: defaultdict(int))
    site_pts = defaultdict(int)
    site_level = SITE_LEVEL_CODES
    for i in issues:
        if i["code"] in site_level:
            site_pts[i["category"]] += w[i["severity"]]
        elif i["url"] in all_urls:
            page_pts[i["url"]][i["category"]] += w[i["severity"]]
    page_scores = {}
    for u in all_urls:
        cats = SCORE_CATEGORIES if u in html_urls else ["technical"]
        sc = {c: max(0, 100 - page_pts[u][c]) for c in cats}
        sc["overall"] = round(sum(sc.values()) / len(sc))
        page_scores[u] = sc
    site = {}
    for c in SCORE_CATEGORIES:
        pool = all_urls if c == "technical" else html_urls
        vals = [page_scores[u][c] for u in pool if c in page_scores[u]]
        site[c] = max(0, round(sum(vals) / len(vals)) - site_pts[c]) if vals else None
    return page_scores, site


def _overall(site_scores, weights):
    tot = wsum = 0
    for c, v in site_scores.items():
        if c != "overall" and v is not None and weights.get(c):
            tot += v * weights[c]
            wsum += weights[c]
    return round(tot / wsum) if wsum else None


def keyword_coverage(html_pages, targets):
    """For each target keyword, find the best-matching page and score its on-page coverage."""
    rows = []
    for kw in targets:
        kwl = kw.strip().lower()
        if not kwl:
            continue
        kw_words = words(kwl)
        best = None
        for p in html_pages:
            title = (p.get("title") or "").lower()
            h1 = " ".join(h["text"] for h in p.get("headings", []) if h["level"] == 1).lower()
            desc = " ".join(p.get("meta_descriptions", [])).lower()
            url = urlparse(p["url"]).path.lower().replace("-", " ").replace("_", " ").replace("/", " ")
            checks = {"title": kwl in title, "h1": kwl in h1, "url": all(w in url for w in kw_words),
                      "meta_description": kwl in desc, "body": kwl in (p.get("_text_lower") or "")}
            score = 30 * checks["title"] + 25 * checks["h1"] + 15 * checks["url"] + 15 * checks["meta_description"] + 15 * checks["body"]
            if best is None or score > best["score"]:
                best = {"keyword": kw, "url": p["url"], "score": score, "checks": checks}
        rows.append(best or {"keyword": kw, "url": None, "score": 0, "checks": {}})
    score = round(sum(r["score"] for r in rows) / len(rows)) if rows else None
    return {"score": score, "keywords": rows}


def _parse_date(v):
    if not v:
        return None
    try:
        return datetime.fromisoformat(str(v).strip().replace("Z", "+00:00")[:25])
    except ValueError:
        m = re.match(r"(\d{4})-(\d{2})-(\d{2})", str(v))
        return datetime(int(m.group(1)), int(m.group(2)), int(m.group(3))) if m else None


def blog_inventory(html_pages, categories, inlinks, outlinks, issues, broken_ext):
    issue_codes = defaultdict(set)
    for i in issues:
        issue_codes[i["url"]].add(i["code"])
    now = datetime.now(timezone.utc)
    out = []
    for p in html_pages:
        if categories.get(p["url"]) != "blog_article":
            continue
        meta = p.get("meta") or {}
        art = {}
        for raw in p.get("jsonld_raw", []):
            try:
                d = json.loads(raw)
            except Exception:
                continue
            for obj in (d if isinstance(d, list) else d.get("@graph", [d]) if isinstance(d, dict) else []):
                if isinstance(obj, dict) and str(obj.get("@type")) in ("Article", "BlogPosting", "NewsArticle"):
                    art = obj
        author = meta.get("author") or meta.get("article:author") or art.get("author")
        if isinstance(author, dict):
            author = author.get("name")
        elif isinstance(author, list):
            author = ", ".join(a.get("name", "") if isinstance(a, dict) else str(a) for a in author)
        published = meta.get("article:published_time") or art.get("datePublished")
        modified = meta.get("article:modified_time") or art.get("dateModified")
        last = _parse_date(modified) or _parse_date(published)
        if last and last.tzinfo is None:
            last = last.replace(tzinfo=timezone.utc)
        age_days = (now - last).days if last else None
        internal_out = [l for l in outlinks.get(p["url"], []) if l.get("internal")]
        imgs = p.get("images", [])
        flags = []
        codes = issue_codes[p["url"]]
        if "thin_content" in codes:
            flags.append("thin content")
        if codes & {"exact_duplicate", "near_duplicate"}:
            flags.append("duplicate/near-duplicate")
        if codes & {"desc_missing", "title_missing"}:
            flags.append("missing metadata")
        if not author:
            flags.append("no author")
        if not published:
            flags.append("no published date")
        if age_days is not None and age_days > 540:
            flags.append(f"not updated in {age_days // 30} months")
        if not imgs:
            flags.append("no images")
        if "img_alt_missing" in codes:
            flags.append("images missing alt")
        if len(internal_out) < 3:
            flags.append("few internal links")
        if not inlinks.get(p["url"]):
            flags.append("no internal links point here")
        if not art:
            flags.append("no Article schema")
        broken_cites = [l["target"] for l in outlinks.get(p["url"], []) if l["target"] in broken_ext]
        if broken_cites:
            flags.append(f"{len(broken_cites)} broken outbound citation(s)")
        out.append({
            "url": p["url"], "title": p.get("title"), "author": author, "published": published, "modified": modified,
            "age_days": age_days, "section": meta.get("article:section") or art.get("articleSection"),
            "tags": p.get("article_tags", []), "word_count": p.get("word_count"), "readability": p.get("readability"),
            "images": len(imgs), "internal_links_out": len(internal_out), "internal_links_in": len(inlinks.get(p["url"], [])),
            "headings": [h for h in p.get("headings", []) if h["level"] <= 3][:30], "has_schema": bool(art),
            "flags": flags, "broken_citations": broken_cites[:10],
        })
    return out
