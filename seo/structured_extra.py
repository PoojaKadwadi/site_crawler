"""Microdata and RDFa (schema.org) parsed into JSON-LD-equivalent objects, so they're validated with the same rules
as JSON-LD. Uses the browser-accurate DOM from custom.py."""
import json

from .custom import Node, parse

URL_ATTR = {"a": "href", "link": "href", "area": "href", "img": "src", "audio": "src", "video": "src", "source": "src",
            "iframe": "src", "embed": "src", "track": "src", "object": "data"}


def _type_name(t):
    t = (t or "").split()[0] if t else ""
    return t.rstrip("/").rsplit("/", 1)[-1].split(":")[-1] if t else "Thing"


def _value(n, content_attr="content"):
    if content_attr in n.attrs:
        return n.attrs[content_attr]
    if n.tag in URL_ATTR and URL_ATTR[n.tag] in n.attrs:
        return n.attrs[URL_ATTR[n.tag]]
    if n.tag == "time" and "datetime" in n.attrs:
        return n.attrs["datetime"]
    if n.tag in ("data", "meter") and "value" in n.attrs:
        return n.attrs["value"]
    return n.text()


def _add(obj, key, val):
    if key in obj:
        obj[key] = obj[key] if isinstance(obj[key], list) else [obj[key]]
        obj[key].append(val)
    else:
        obj[key] = val


def _children(n):
    return [c for c in n.children if isinstance(c, Node)]


def _microdata_item(n):
    obj = {"@type": _type_name(n.attrs.get("itemtype"))}
    if n.attrs.get("itemid"):
        obj["@id"] = n.attrs["itemid"]

    def walk(node):
        for c in _children(node):
            prop = c.attrs.get("itemprop")
            if prop:
                val = _microdata_item(c) if "itemscope" in c.attrs else _value(c)
                for p in prop.split():
                    _add(obj, p, val)
            if "itemscope" not in c.attrs:
                walk(c)
    walk(n)
    return obj


def microdata(root):
    out = []

    def find(node, inside):
        for c in _children(node):
            if "itemscope" in c.attrs and not c.attrs.get("itemprop"):
                out.append(_microdata_item(c))
                find(c, True)
            else:
                find(c, inside)
    find(root, False)
    return out


def _rdfa_item(n):
    obj = {"@type": _type_name(n.attrs.get("typeof"))}
    if n.attrs.get("resource"):
        obj["@id"] = n.attrs["resource"]

    def walk(node):
        for c in _children(node):
            prop = c.attrs.get("property")
            if prop:
                val = _rdfa_item(c) if "typeof" in c.attrs else _value(c)
                for p in prop.split():
                    _add(obj, p.split(":")[-1].rsplit("/", 1)[-1], val)
            if "typeof" not in c.attrs:
                walk(c)
    walk(n)
    return obj


def rdfa(root):
    out = []

    def find(node):
        for c in _children(node):
            if "typeof" in c.attrs and not c.attrs.get("property"):
                out.append(_rdfa_item(c))
            find(c)
    find(root)
    return out


def as_jsonld_blocks(html, root=None):
    """Returns {"microdata": [json strings], "rdfa": [json strings]} with @context set to schema.org."""
    root = root or parse(html)
    md = [dict({"@context": "https://schema.org"}, **o) for o in microdata(root)]
    rd = [dict({"@context": "https://schema.org"}, **o) for o in rdfa(root)]
    return {"microdata": [json.dumps(o, ensure_ascii=False) for o in md][:20], "rdfa": [json.dumps(o, ensure_ascii=False) for o in rd][:20]}
