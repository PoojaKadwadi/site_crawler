"""Extract SEO-relevant data from an HTML document (stdlib HTMLParser, tolerant of bad markup)."""
import hashlib
import re

VOID_TAGS = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "source", "track", "wbr"}
COLLAPSE_RE = re.compile(r"accordion|collapse|tab|modal|dropdown|menu|faq|toggle|offcanvas|drawer|popup|popover|tooltip|sr-only|visually-hidden|screen-reader|skip|mega|submenu|slide|carousel|cookie|consent", re.I)
from html.parser import HTMLParser

SKIP_TEXT_TAGS = {"script", "style", "noscript", "template", "svg", "iframe", "object"}
HEADINGS = {"h1", "h2", "h3", "h4", "h5", "h6"}
WORD_RE = re.compile(r"[^\W_]+(?:['’-][^\W_]+)*", re.UNICODE)


class _Extractor(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.titles, self.descriptions, self.robots, self.canonicals = [], [], [], []
        self.viewport = None
        self.lang = None
        self.base_href = None
        self.charset = None
        self.hreflang, self.headings, self.links, self.images, self.jsonld = [], [], [], [], []
        self.og, self.meta = {}, {}
        self.article_tags, self.microdata = [], set()
        self.text_parts = []
        self.forms = 0
        self.meta_refresh = None
        self.twitter = {}
        self.n_lists = 0
        self.n_tables = 0
        self.paragraphs = []      # word counts of <p> blocks (first 60)
        self._p_depth = 0
        self._p_words = 0
        self.time_values = []
        self._stack = []          # (tag, hidden, collapsed) for open elements
        self.hidden_chars = 0
        self.hidden_samples = []
        self.amphtml = None
        self.is_amp = False
        self.js_redirects = []
        self._script = None
        self._landmarks = []      # (tag, position, depth) for link positions
        self._tagdepth = {}
        self.form_actions = []
        self.has_password = False
        self.js_links = []        # things that look like links but have no crawlable href
        self.buttons = []         # visible button texts (to spot "Load more")
        self.scripts, self.stylesheets = [], []
        self.breadcrumb_nav = False
        self._button = None
        self.inputs_without_label = 0
        self._label_for = set()
        self._input_ids = []
        self._skip = 0
        self._title = None
        self._heading = None
        self._anchor = None
        self._ldjson = None
        self._in_label = 0

    LANDMARK_TAGS = {"nav": "navigation", "header": "header", "footer": "footer", "aside": "sidebar", "main": "content"}

    def _position(self):
        return self._landmarks[-1][1] if self._landmarks else "content"

    def handle_starttag(self, tag, attrs):
        a = {k.lower(): (v if v is not None else "") for k, v in attrs}
        if tag == "html" and ("amp" in a or "\u26a1" in a):
            self.is_amp = True
        if tag not in VOID_TAGS:
            style = (a.get("style") or "").replace(" ", "").lower()
            hid = ("hidden" in a or "display:none" in style or "visibility:hidden" in style or "font-size:0" in style
                   or ("text-indent:-" in style and "9999" in style))
            col = (tag in ("details", "dialog", "template", "noscript", "nav", "select") or a.get("role") in ("tabpanel", "dialog", "menu", "tooltip", "alertdialog")
                   or "aria-expanded" in a or "aria-hidden" in a or "aria-labelledby" in a
                   or bool(COLLAPSE_RE.search(" ".join([a.get("class") or "", a.get("id") or ""]))))
            parent_h = self._stack[-1][1] if self._stack else False
            parent_c = self._stack[-1][2] if self._stack else False
            self._stack.append((tag, parent_h or hid, parent_c or col))
        if tag in ("ul", "ol"):
            self.n_lists += 1
        elif tag == "table":
            self.n_tables += 1
        elif tag == "p":
            self._p_depth += 1
            if self._p_depth == 1:
                self._p_words = 0
        elif tag == "time" and a.get("datetime"):
            self.time_values.append(a["datetime"][:40])
        if tag not in ("br", "img", "input", "meta", "link", "hr", "area", "source", "wbr", "col", "embed", "param", "track", "base"):
            d = self._tagdepth.get(tag, 0) + 1
            self._tagdepth[tag] = d
            pos = self.LANDMARK_TAGS.get(tag)
            if not pos and tag in ("div", "ul", "ol", "section"):
                hint = (a.get("class", "") + " " + a.get("id", "") + " " + a.get("role", "")).lower()
                if "breadcrumb" in hint:
                    pos = "breadcrumb"
                elif re.search(r"\b(nav|navbar|menu|navigation)\b", hint):
                    pos = "navigation"
                elif re.search(r"\b(footer|site-footer)\b|contentinfo", hint):
                    pos = "footer"
                elif re.search(r"\b(sidebar|widget-area|aside)\b|complementary", hint):
                    pos = "sidebar"
            if a.get("role") == "navigation":
                pos = "navigation"
            if pos and len(self._landmarks) < 50:
                self._landmarks.append((tag, pos, d))
        if tag == "script" and not a.get("src") and "ld+json" not in a.get("type", "").lower() and self._script is None:
            self._script = []
        if tag == "html" and a.get("lang"):
            self.lang = a["lang"].strip()
        elif tag == "title" and self._skip == 0 and self._title is None:
            self._title = []
        elif tag == "meta":
            self._meta(a)
        elif tag == "base" and a.get("href") and self.base_href is None:
            self.base_href = a["href"]
        elif tag == "link":
            rel = a.get("rel", "").lower().split()
            if "stylesheet" in rel and a.get("href"):
                self.stylesheets.append(a["href"])
            if "amphtml" in rel and a.get("href"):
                self.amphtml = a["href"]
            if "canonical" in rel:
                self.canonicals.append(a.get("href", ""))
            if "alternate" in rel and a.get("hreflang"):
                self.hreflang.append({"lang": a["hreflang"], "href": a.get("href", "")})
            if ("next" in rel or "prev" in rel) and a.get("href"):
                self.links.append({"href": a["href"], "anchor": f"(rel={'next' if 'next' in rel else 'prev'})",
                                   "rel": "", "tag": "link"})
        elif tag in HEADINGS:
            self._heading = {"level": int(tag[1]), "parts": []}
        elif tag in ("a", "area"):
            if self._anchor is not None:
                self._close_anchor()
            if a.get("href") is None and a.get("onclick"):
                self.js_links.append({"tag": "a", "code": f'<a onclick="{a["onclick"][:80]}">'})
            if a.get("href") is not None:
                self._anchor = {"href": a.get("href", ""), "rel": a.get("rel", "").lower(), "parts": [], "tag": tag, "position": self._position()}
                if tag == "area":
                    self._anchor["parts"].append(a.get("alt", ""))
                    self._close_anchor()
        elif tag == "img":
            src = a.get("src") or a.get("data-src") or ""
            real_src = a.get("src") or ""
            self.images.append({"src": src, "alt": a.get("alt") if "alt" in a else None,
                                "srcset": (a.get("srcset") or "")[:1000],
                                "src_missing": (not real_src or real_src.startswith("data:")) and bool(
                                    a.get("data-src") or a.get("data-lazy") or a.get("data-original") or a.get("data-lazy-src")),
                                "width": a.get("width", ""), "height": a.get("height", ""),
                                "loading": a.get("loading", "")})
            if self._anchor is not None and a.get("alt"):
                self._anchor["parts"].append(a["alt"])
        elif tag in ("iframe", "frame") and a.get("src"):
            self.links.append({"href": a["src"], "anchor": "(frame)", "rel": "", "tag": tag})
        elif tag == "script" and "ld+json" in a.get("type", "").lower():
            self._ldjson = []
        elif tag == "script" and a.get("src"):
            self.scripts.append(a["src"])
        elif tag == "form":
            self.forms += 1
            self.form_actions.append(a.get("action", ""))
        elif tag == "label":
            self._in_label += 1
            if a.get("for"):
                self._label_for.add(a["for"])
        elif tag in ("input", "select", "textarea"):
            itype = a.get("type", "text").lower()
            if itype == "password":
                self.has_password = True
            if itype not in ("hidden", "submit", "button", "reset", "image"):
                labelled = self._in_label or a.get("aria-label") or a.get("aria-labelledby") or a.get("title")
                if not labelled:
                    self._input_ids.append(a.get("id", ""))
        if tag in ("nav", "ol", "ul", "div"):
            label = (a.get("aria-label", "") + " " + a.get("class", "") + " " + a.get("id", "")).lower()
            if "breadcrumb" in label:
                self.breadcrumb_nav = True
        if tag in ("span", "div", "button", "li", "img") and a.get("onclick") and re.search(
                r"location|href|goto|navigate|router|window\.open", a["onclick"], re.I):
            self.js_links.append({"tag": tag, "code": f'<{tag} onclick="{a["onclick"][:80]}">'})
        if tag == "button":
            self._button = []
        if a.get("itemtype"):
            self.microdata.add(a["itemtype"].rstrip("/").rsplit("/", 1)[-1])
        if tag in SKIP_TEXT_TAGS:
            self._skip += 1

    def _meta(self, a):
        name = (a.get("name") or "").lower()
        prop = (a.get("property") or "").lower()
        content = a.get("content", "")
        if a.get("charset"):
            self.charset = a["charset"]
        nm = (a.get("name") or a.get("property") or "").lower()
        if nm.startswith("twitter:") and a.get("content"):
            self.twitter[nm[8:]] = a["content"][:500]
        if (a.get("http-equiv") or "").lower() == "refresh":
            m = re.match(r"\s*(\d+(?:\.\d+)?)\s*(?:[;,]\s*(?:url\s*=\s*)?['\"]?([^'\"]+)['\"]?)?", a.get("content", ""), re.I)
            if m:
                self.meta_refresh = {"delay": float(m.group(1)), "url": (m.group(2) or "").strip()}
        if name == "description":
            self.descriptions.append(content)
        elif name in ("robots", "googlebot"):
            self.robots.append(content)
        elif name == "viewport":
            self.viewport = content
        elif name in ("author", "keywords", "generator"):
            self.meta[name] = content
        if prop.startswith("og:"):
            self.og[prop[3:]] = content
        elif prop in ("article:published_time", "article:modified_time", "article:section", "article:author"):
            self.meta[prop] = content
        elif prop == "article:tag":
            self.article_tags.append(content)

    def handle_endtag(self, tag):
        for k in range(len(self._stack) - 1, max(-1, len(self._stack) - 8), -1):  # tolerate unclosed tags
            if self._stack[k][0] == tag:
                del self._stack[k:]
                break
        if tag == "p" and self._p_depth:
            self._p_depth -= 1
            if self._p_depth == 0 and self._p_words and len(self.paragraphs) < 60:
                self.paragraphs.append(self._p_words)
        d = self._tagdepth.get(tag, 0)
        if self._landmarks and self._landmarks[-1][0] == tag and self._landmarks[-1][2] == d:
            self._landmarks.pop()
        if d:
            self._tagdepth[tag] = d - 1
        if tag == "script" and self._script is not None:
            code = "".join(self._script)
            self._script = None
            for m in re.finditer(r"(?:window\.|document\.|top\.|self\.)?location(?:\.href)?\s*=\s*['\"]([^'\"]+)['\"]|location\.(?:replace|assign)\(\s*['\"]([^'\"]+)['\"]", code):
                self.js_redirects.append(m.group(1) or m.group(2))
        if tag == "button" and self._button is not None:
            self.buttons.append(" ".join("".join(self._button).split())[:60])
            self._button = None
        if tag in SKIP_TEXT_TAGS and self._skip > 0:
            self._skip -= 1
        if tag == "title" and self._title is not None:
            self.titles.append("".join(self._title))
            self._title = None
        elif tag in HEADINGS and self._heading is not None:
            self.headings.append({"level": self._heading["level"],
                                  "text": " ".join("".join(self._heading["parts"]).split())})
            self._heading = None
        elif tag in ("a",) and self._anchor is not None:
            self._close_anchor()
        elif tag == "script" and self._ldjson is not None:
            self.jsonld.append("".join(self._ldjson))
            self._ldjson = None
        elif tag == "label" and self._in_label:
            self._in_label -= 1

    def _close_anchor(self):
        a = self._anchor
        self._anchor = None
        self.links.append({"href": a["href"], "anchor": " ".join(" ".join(a["parts"]).split())[:200],
                           "rel": a["rel"], "tag": a["tag"], "position": a.get("position", "content")})

    def handle_data(self, data):
        if self._stack and self._stack[-1][1] and not self._stack[-1][2] and self._stack[-1][0] not in ("script", "style"):
            t = data.strip()
            if t:
                self.hidden_chars += len(t)
                if len(self.hidden_samples) < 3 and len(t) > 20:
                    self.hidden_samples.append(t[:80])
        if self._p_depth:
            self._p_words += len(data.split())
        if self._script is not None:
            self._script.append(data)
        if self._ldjson is not None:
            self._ldjson.append(data)
            return
        if self._title is not None:
            self._title.append(data)
            return
        if self._skip:
            return
        self.text_parts.append(data)
        if self._button is not None:
            self._button.append(data)
        if self._heading is not None:
            self._heading["parts"].append(data)
        if self._anchor is not None:
            self._anchor["parts"].append(data)

    def finish(self):
        if self._anchor is not None:
            self._close_anchor()
        if self._title is not None:
            self.titles.append("".join(self._title))
        self.inputs_without_label = len([i for i in self._input_ids if not i or i not in self._label_for])


def words(text):
    return WORD_RE.findall((text or "").lower())


def _syllables(word):
    word = word.lower()
    groups = re.findall(r"[aeiouy]+", word)
    n = len(groups)
    if word.endswith("e") and n > 1 and not word.endswith(("le", "ee")):
        n -= 1
    return max(1, n)


def flesch_reading_ease(text):
    """English-only heuristic (Flesch Reading Ease). Higher = easier. None if too little text."""
    sentences = max(1, len(re.findall(r"[.!?]+(?:\s|$)", text)))
    ws = WORD_RE.findall(text)
    if len(ws) < 30:
        return None
    syl = sum(_syllables(w) for w in ws)
    return round(206.835 - 1.015 * (len(ws) / sentences) - 84.6 * (syl / len(ws)), 1)


def shingles(word_list, k=3):
    return {" ".join(word_list[i:i + k]) for i in range(max(0, len(word_list) - k + 1))}


def simhash(word_list, k=3):
    """64-bit SimHash over word k-shingles, for near-duplicate candidate detection."""
    sh = shingles(word_list, k)
    if not sh:
        return 0
    v = [0] * 64
    for s in sh:
        h = int.from_bytes(hashlib.blake2b(s.encode("utf-8"), digest_size=8).digest(), "big")
        for i in range(64):
            v[i] += 1 if (h >> i) & 1 else -1
    out = 0
    for i in range(64):
        if v[i] > 0:
            out |= (1 << i)
    return out


def hamming(a, b):
    return bin(a ^ b).count("1")


def jaccard(a, b):
    if not a and not b:
        return 1.0
    return len(a & b) / max(1, len(a | b))


def extract(html):
    p = _Extractor()
    try:
        p.feed(html)
        p.close()
    except Exception:
        pass
    p.finish()
    text = " ".join(" ".join(p.text_parts).split())
    wl = words(text)
    paragraphs = len(re.findall(r"<p[\s>]", html, re.I))
    return {
        "titles": [" ".join(t.split()) for t in p.titles],
        "meta_descriptions": [" ".join(d.split()) for d in p.descriptions],
        "meta_robots": [r.lower() for r in p.robots],
        "viewport": p.viewport,
        "lang": p.lang,
        "charset": p.charset,
        "base_href": p.base_href,
        "canonicals_raw": p.canonicals,
        "hreflang": p.hreflang,
        "headings": p.headings,
        "links_raw": p.links,
        "images_raw": p.images,
        "jsonld_raw": p.jsonld,
        "microdata": sorted(p.microdata),
        "og": p.og,
        "meta": p.meta,
        "article_tags": p.article_tags,
        "forms": p.forms,
        "js_links": p.js_links[:30],
        "form_actions": p.form_actions[:20],
        "meta_refresh": p.meta_refresh,
        "twitter": p.twitter,
        "structure": {"lists": p.n_lists, "tables": p.n_tables, "paragraph_words": p.paragraphs, "time_values": p.time_values[:10]},
        "hidden_text": {"chars": p.hidden_chars, "samples": p.hidden_samples},
        "amphtml": p.amphtml,
        "is_amp": p.is_amp,
        "js_redirects": p.js_redirects[:5],
        "has_password": p.has_password,
        "buttons": p.buttons[:40],
        "scripts": p.scripts[:60],
        "stylesheets": p.stylesheets[:40],
        "breadcrumb_nav": p.breadcrumb_nav,
        "app_shell": len(wl) < 50 and bool(re.search(r'id=["\'](root|app|__next|__nuxt|svelte)["\']', html[:30000])),
        "inputs_without_label": p.inputs_without_label,
        "text": text,
        "word_count": len(wl),
        "paragraphs": paragraphs,
        "readability": flesch_reading_ease(text),
        "text_hash": hashlib.sha1(" ".join(wl).encode("utf-8")).hexdigest() if wl else "",
        "simhash": simhash(wl),
    }
