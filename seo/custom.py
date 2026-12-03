"""Custom search and extraction (like Screaming Frog's Custom Search / Custom Extraction).

Rule types:
  contains       page (HTML or visible text) contains the text            -> found yes/no, count
  not_contains   page does NOT contain the text                           -> found yes/no
  regex          extract regex matches (first group if present)           -> values
  css            extract with a CSS selector; append " @attr" for an attribute, otherwise element text
  xpath          extract with an XPath expression (common subset, see compile_xpath)

Supported CSS: tag, *, #id, .class, [attr], [attr=v], [attr^=v], [attr$=v], [attr*=v], compound selectors
(a.btn[href]), descendant (div p) and child (ul > li) combinators, and comma-separated groups.
Pure standard library: a small DOM is built with html.parser.
"""
import re
from html.parser import HTMLParser

VOID = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "param", "source", "track", "wbr"}
MAX_VALUES = 10
MAX_RULES = 20


class Node:
    __slots__ = ("tag", "attrs", "children", "parent", "text_parts")

    def __init__(self, tag, attrs, parent):
        self.tag, self.attrs, self.parent = tag, attrs, parent
        self.children, self.text_parts = [], []

    def text(self):
        out = []
        stack = [self]
        while stack:
            n = stack.pop()
            if isinstance(n, str):
                out.append(n)
            elif n.tag not in ("script", "style", "noscript", "template"):
                stack.extend(reversed(n.children))
        return " ".join(" ".join(out).split())

    def iter(self):
        stack = [self]
        while stack:
            n = stack.pop()
            if isinstance(n, Node):
                yield n
                stack.extend(reversed(n.children))


# Elements that implicitly close an open <p> (per the HTML parsing rules browsers follow)
CLOSES_P = {"p", "div", "ul", "ol", "dl", "table", "h1", "h2", "h3", "h4", "h5", "h6", "section", "article", "aside", "header",
            "footer", "nav", "form", "blockquote", "pre", "hr", "main", "figure", "address", "details", "fieldset"}
SELF_CLOSING_SIBLINGS = {"li": {"ul", "ol"}, "dt": {"dl"}, "dd": {"dl"}, "option": {"select", "datalist"},
                         "tr": {"table", "tbody", "thead", "tfoot"}, "td": {"tr"}, "th": {"tr"}}


class _Builder(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.root = Node("#root", {}, None)
        self.cur = self.root

    def _close_implied(self, tag):
        if tag in CLOSES_P:
            n = self.cur
            while n is not self.root and n.tag not in ("button", "td", "th", "li"):
                if n.tag == "p":
                    self.cur = n.parent
                    break
                n = n.parent
        if tag in SELF_CLOSING_SIBLINGS:
            n, stop = self.cur, SELF_CLOSING_SIBLINGS[tag]
            while n is not self.root and n.tag not in stop:
                if n.tag == tag or (tag in ("td", "th") and n.tag in ("td", "th")) or (tag in ("dt", "dd") and n.tag in ("dt", "dd")):
                    self.cur = n.parent
                    break
                n = n.parent

    def handle_starttag(self, tag, attrs):
        self._close_implied(tag)
        n = Node(tag, {k.lower(): (v or "") for k, v in attrs}, self.cur)
        self.cur.children.append(n)
        if tag not in VOID:
            self.cur = n

    def handle_startendtag(self, tag, attrs):
        self.cur.children.append(Node(tag, {k.lower(): (v or "") for k, v in attrs}, self.cur))

    def handle_endtag(self, tag):
        n = self.cur
        while n is not self.root and n.tag != tag:
            n = n.parent
        if n is not self.root:
            self.cur = n.parent  # close this element (and any unclosed children)

    def handle_data(self, data):
        self.cur.children.append(data)


def parse(html):
    b = _Builder()
    try:
        b.feed(html)
        b.close()
    except Exception:
        pass
    return b.root


_ATTR = re.compile(r'\[\s*([\w:-]+)\s*(?:([\^$*]?=)\s*(?:"([^"]*)"|\'([^\']*)\'|([^\]\s]+)))?\s*\]')
_SIMPLE = re.compile(r"^([a-zA-Z][\w-]*|\*)?((?:[#.][\w-]+|\[[^\]]+\])*)$")


class SelectorError(ValueError):
    pass


def _compile_compound(tok):
    m = _SIMPLE.match(tok)
    if not m:
        raise SelectorError(f"Unsupported selector part: {tok}")
    tag = (m.group(1) or "*").lower()
    rest = m.group(2) or ""
    ids = re.findall(r"#([\w-]+)", re.sub(r"\[[^\]]*\]", "", rest))
    classes = re.findall(r"\.([\w-]+)", re.sub(r"\[[^\]]*\]", "", rest))
    attrs = []
    for a in _ATTR.finditer(rest):
        attrs.append((a.group(1).lower(), a.group(2), a.group(3) if a.group(3) is not None else a.group(4) if a.group(4) is not None else a.group(5)))

    def match(n):
        if tag != "*" and n.tag != tag:
            return False
        if ids and n.attrs.get("id") not in ids:
            return False
        if classes:
            have = set(n.attrs.get("class", "").split())
            if not all(c in have for c in classes):
                return False
        for name, op, val in attrs:
            if name not in n.attrs:
                return False
            v = n.attrs[name]
            if op == "=" and v != val or op == "^=" and not v.startswith(val) or op == "$=" and not v.endswith(val) \
                    or op == "*=" and val not in v:
                return False
        return True
    return match


def compile_selector(selector):
    """Returns a list of (steps) per comma group; steps = [(combinator, matcher)] from left to right."""
    groups = []
    for part in selector.split(","):
        part = re.sub(r"\s*>\s*", " > ", part.strip())
        if not part:
            continue
        toks = part.split()
        steps, comb = [], " "
        for t in toks:
            if t == ">":
                comb = ">"
                continue
            steps.append((comb, _compile_compound(t)))
            comb = " "
        if not steps:
            raise SelectorError("Empty selector")
        groups.append(steps)
    if not groups:
        raise SelectorError("Empty selector")
    return groups


def _matches(node, steps):
    """Right-to-left matching of a compiled selector against node."""
    comb, m = steps[-1]
    if not m(node):
        return False
    if len(steps) == 1:
        return True
    rest = steps[:-1]
    p = node.parent
    if comb == ">":
        return p is not None and p.tag != "#root" and _matches(p, rest)
    while p is not None and p.tag != "#root":
        if _matches(p, rest):
            return True
        p = p.parent
    return False


def select(root, selector):
    groups = compile_selector(selector)
    return [n for n in root.iter() if n.tag != "#root" and any(_matches(n, g) for g in groups)]


def validate_rules(rules):
    """Normalise and validate user rules; raises ValueError with a clear message."""
    out = []
    for i, r in enumerate((rules or [])[:MAX_RULES]):
        name = str(r.get("name") or f"Rule {i + 1}").strip()[:60]
        typ = r.get("type")
        pat = str(r.get("pattern") or "")
        if typ not in ("contains", "not_contains", "regex", "css", "xpath"):
            raise ValueError(f"{name}: type must be contains, not_contains, regex, css or xpath")
        if not pat.strip():
            raise ValueError(f"{name}: pattern is empty")
        where = r.get("where") if r.get("where") in ("html", "text") else ("text" if typ in ("contains", "not_contains") else "html")
        if typ in ("css", "xpath"):
            where = "html"
        if typ == "regex":
            try:
                re.compile(pat)
            except re.error as e:
                raise ValueError(f"{name}: invalid regex ({e})")
        if typ == "css":
            sel = pat.split(" @")[0]
            compile_selector(sel)  # raises SelectorError (a ValueError)
        if typ == "xpath":
            try:
                compile_xpath(pat)
            except XPathError as e:
                raise ValueError(f"{name}: {e}")
        out.append({"name": name, "type": typ, "pattern": pat, "where": where, "case_sensitive": bool(r.get("case_sensitive"))})
    return out


def run_rules(rules, html, text):
    if not rules:
        return {}
    results, root = {}, None
    for r in rules:
        hay = html if r["where"] == "html" else text
        if r["type"] in ("contains", "not_contains"):
            if r["case_sensitive"]:
                n = hay.count(r["pattern"])
            else:
                n = hay.lower().count(r["pattern"].lower())
            found = n > 0
            results[r["name"]] = {"type": r["type"], "match": found if r["type"] == "contains" else not found, "count": n}
        elif r["type"] == "regex":
            flags = 0 if r["case_sensitive"] else re.I
            vals = []
            for m in re.finditer(r["pattern"], hay, flags):
                vals.append((m.group(1) if m.groups() else m.group(0)).strip()[:200])
                if len(vals) >= MAX_VALUES:
                    break
            results[r["name"]] = {"type": "regex", "match": bool(vals), "values": vals}
        elif r["type"] == "xpath":
            if root is None:
                root = parse(html)
            vals = xpath_values(root, r["pattern"])
            results[r["name"]] = {"type": "xpath", "match": bool(vals), "values": vals}
        else:
            if root is None:
                root = parse(html)
            sel, _, attr = r["pattern"].partition(" @")
            vals = []
            for n in select(root, sel):
                v = n.attrs.get(attr.strip().lower(), "") if attr else n.text()
                if v:
                    vals.append(v[:200])
                if len(vals) >= MAX_VALUES:
                    break
            results[r["name"]] = {"type": "css", "match": bool(vals), "values": vals}
    return results



# ---------------------------------------------------------------- XPath (common subset)
class XPathError(ValueError):
    pass


_PRED = [
    (re.compile(r"^(\d+)$"), lambda m: ("index", int(m.group(1)))),
    (re.compile(r"^last\(\)$"), lambda m: ("last", None)),
    (re.compile(r"^@([\w:-]+)$"), lambda m: ("has", m.group(1).lower())),
    (re.compile(r"^@([\w:-]+)\s*=\s*(['\"])(.*)\2$"), lambda m: ("eq", (m.group(1).lower(), m.group(3)))),
    (re.compile(r"^@([\w:-]+)\s*!=\s*(['\"])(.*)\2$"), lambda m: ("ne", (m.group(1).lower(), m.group(3)))),
    (re.compile(r"^contains\(\s*@([\w:-]+)\s*,\s*(['\"])(.*)\2\s*\)$"), lambda m: ("contains", (m.group(1).lower(), m.group(3)))),
    (re.compile(r"^starts-with\(\s*@([\w:-]+)\s*,\s*(['\"])(.*)\2\s*\)$"), lambda m: ("starts", (m.group(1).lower(), m.group(3)))),
    (re.compile(r"^(?:text\(\)|normalize-space\(\)|\.)\s*=\s*(['\"])(.*)\1$"), lambda m: ("text_eq", m.group(2))),
    (re.compile(r"^contains\(\s*(?:text\(\)|normalize-space\(\)|\.)\s*,\s*(['\"])(.*)\1\s*\)$"), lambda m: ("text_contains", m.group(2))),
]


def _split_steps(path):
    """Split '//a/b[@x="/"]' into [('//','a'), ('/','b[@x="/"]')] respecting brackets and quotes."""
    steps, i, n = [], 0, len(path)
    while i < n:
        if path.startswith("//", i):
            axis, i = "//", i + 2
        elif path[i] == "/":
            axis, i = "/", i + 1
        else:
            axis = "/" if steps else "rel"
        buf, depth, quote = [], 0, None
        while i < n:
            ch = path[i]
            if quote:
                if ch == quote:
                    quote = None
            elif ch in "'\"":
                quote = ch
            elif ch == "[":
                depth += 1
            elif ch == "]":
                depth -= 1
            elif ch == "/" and depth == 0:
                break
            buf.append(ch)
            i += 1
        if quote or depth:
            raise XPathError("Unbalanced brackets or quotes")
        step = "".join(buf).strip()
        if not step:
            raise XPathError("Empty step in path")
        steps.append((axis, step))
    return steps


def _parse_step(step):
    m = re.match(r"^(\*|\.\.|\.|[a-zA-Z][\w-]*|@[\w:-]+|text\(\))((?:\[.*\])*)$", step)
    if not m:
        raise XPathError(f"Unsupported step: {step}")
    test, rest = m.group(1), m.group(2)
    preds, depth, cur = [], 0, []
    for ch in rest:
        if ch == "[" and depth == 0:
            depth, cur = 1, []
            continue
        if ch == "[":
            depth += 1
        elif ch == "]":
            depth -= 1
            if depth == 0:
                p = "".join(cur).strip()
                for rx, mk in _PRED:
                    mm = rx.match(p)
                    if mm:
                        preds.append(mk(mm))
                        break
                else:
                    raise XPathError(f"Unsupported condition: [{p}]")
                continue
        cur.append(ch)
    return test.lower() if not test.startswith("@") else test, preds


def compile_xpath(expr):
    paths = []
    for part in _split_union(expr):
        steps = [(axis,) + _parse_step(st) for axis, st in _split_steps(part.strip())]
        for k, (_, test, _) in enumerate(steps[:-1]):
            if test.startswith("@") or test == "text()":
                raise XPathError("@attribute and text() can only be the last step")
        paths.append(steps)
    if not paths:
        raise XPathError("Empty XPath")
    return paths


def _split_union(expr):
    parts, buf, depth, quote = [], [], 0, None
    for ch in expr:
        if quote:
            if ch == quote:
                quote = None
        elif ch in "'\"":
            quote = ch
        elif ch == "[":
            depth += 1
        elif ch == "]":
            depth -= 1
        elif ch == "|" and depth == 0:
            parts.append("".join(buf)); buf = []
            continue
        buf.append(ch)
    parts.append("".join(buf))
    return [p for p in parts if p.strip()]


def _children(n):
    return [c for c in n.children if isinstance(c, Node)]


def _descendants(n):
    out = []
    for c in _children(n):
        out.append(c)
        out.extend(_descendants(c))
    return out


def _own_text(n):
    return " ".join(" ".join(c for c in n.children if isinstance(c, str)).split())


def _apply_preds(nodes, preds):
    for kind, arg in preds:
        if kind == "index":
            nodes = nodes[arg - 1:arg] if 0 < arg <= len(nodes) else []
        elif kind == "last":
            nodes = nodes[-1:]
        elif kind == "has":
            nodes = [x for x in nodes if arg in x.attrs]
        elif kind == "eq":
            nodes = [x for x in nodes if x.attrs.get(arg[0]) == arg[1]]
        elif kind == "ne":
            nodes = [x for x in nodes if arg[0] in x.attrs and x.attrs[arg[0]] != arg[1]]
        elif kind == "contains":
            nodes = [x for x in nodes if arg[1] in x.attrs.get(arg[0], "")]
        elif kind == "starts":
            nodes = [x for x in nodes if x.attrs.get(arg[0], "").startswith(arg[1])]
        elif kind == "text_eq":
            nodes = [x for x in nodes if x.text() == " ".join(arg.split())]
        elif kind == "text_contains":
            nodes = [x for x in nodes if arg in x.text()]
    return nodes


def xpath_values(root, expr, limit=MAX_VALUES):
    out = []
    for steps in compile_xpath(expr):
        ctx = [root]
        final = None
        for idx, (axis, test, preds) in enumerate(steps):
            if test.startswith("@") or test == "text()":
                final = test
                if axis == "//":
                    ctx = list(dict.fromkeys(d for c in ctx for d in [c] + _descendants(c)))
                break
            nxt = []
            for c in ctx:
                if test == ".":
                    cand = [c]
                elif test == "..":
                    cand = [c.parent] if c.parent is not None else []
                else:
                    pool = _descendants(c) if axis == "//" else _children(c)
                    cand = [x for x in pool if test == "*" or x.tag == test]
                # positional predicates apply per parent (XPath semantics for child steps)
                nxt.extend(_apply_preds(cand, preds) if axis != "//" else cand)
            if axis == "//" and preds:
                groups = {}
                for x in nxt:
                    groups.setdefault(id(x.parent), []).append(x)
                nxt = [y for g in groups.values() for y in _apply_preds(g, preds)]
            ctx = list(dict.fromkeys(nxt))
        for n in ctx:
            if n.tag == "#root" and final is None:
                continue
            if final and final.startswith("@"):
                v = n.attrs.get(final[1:].lower()) if isinstance(n, Node) else None
            elif final == "text()":
                v = _own_text(n)
            else:
                v = n.text()
            if v:
                out.append(v[:200])
            if len(out) >= limit:
                return out
    return out
