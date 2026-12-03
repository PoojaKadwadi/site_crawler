"""Custom segments: user-defined groups of pages (e.g. Blog, Products, Services) used to filter and compare reports.

A segment matches when all (or any) of its rules match. Pages get the first matching segment, in order.
Fields: url, path, title, category, status, indexable, custom:<rule name> (custom search/extraction match).
Operators: contains, not_contains, starts_with, equals, regex, gt, lt (numbers).
"""
import re
from urllib.parse import urlparse

FIELDS = ("url", "path", "title", "category", "status", "indexable", "word_count", "depth")
OPS = ("contains", "not_contains", "starts_with", "equals", "regex", "gt", "lt")
OTHER = "Other"


def validate(segments):
    out = []
    for i, s in enumerate((segments or [])[:30]):
        name = str(s.get("name") or "").strip()[:40]
        if not name or name == OTHER:
            raise ValueError(f"Segment {i + 1}: give it a name (not '{OTHER}')")
        rules = []
        for r in (s.get("rules") or [])[:10]:
            field, op, val = str(r.get("field") or "path"), str(r.get("op") or "contains"), str(r.get("value") or "")
            if not (field in FIELDS or field.startswith("custom:")):
                raise ValueError(f"{name}: unknown field {field}")
            if op not in OPS:
                raise ValueError(f"{name}: unknown operator {op}")
            if op == "regex":
                try:
                    re.compile(val)
                except re.error as e:
                    raise ValueError(f"{name}: invalid regex ({e})")
            if op in ("gt", "lt"):
                try:
                    float(val)
                except ValueError:
                    raise ValueError(f"{name}: '{op}' needs a number")
            rules.append({"field": field, "op": op, "value": val})
        if not rules:
            raise ValueError(f"{name}: add at least one rule")
        out.append({"name": name, "match": "any" if s.get("match") == "any" else "all", "rules": rules,
                    "color": str(s.get("color") or "")[:16]})
    names = [s["name"] for s in out]
    if len(set(names)) != len(names):
        raise ValueError("Segment names must be unique")
    return out


def _value(page, field):
    d = page.get("data") or {}
    if field == "url":
        return page["url"]
    if field == "path":
        p = urlparse(page["url"])
        return p.path + (("?" + p.query) if p.query else "")
    if field == "title":
        return page.get("title") or d.get("title") or ""
    if field == "category":
        return page.get("category") or ""
    if field == "status":
        return page.get("status")
    if field == "word_count":
        return page.get("word_count") or d.get("word_count") or 0
    if field == "depth":
        return page.get("depth")
    if field == "indexable":
        robots = " ".join(d.get("meta_robots") or []).lower() + " " + (d.get("headers") or {}).get("x-robots-tag", "").lower()
        canon = (d.get("canonicals") or [None])[0]
        ok = page.get("status") and 200 <= page["status"] < 300 and "noindex" not in robots and (not canon or canon.rstrip("/") == page["url"].rstrip("/"))
        return "yes" if ok else "no"
    if field.startswith("custom:"):
        c = (d.get("custom") or {}).get(field[7:]) or {}
        return "yes" if c.get("match") else "no"
    return ""


def _rule(page, r):
    v = _value(page, r["field"])
    op, want = r["op"], r["value"]
    if op in ("gt", "lt"):
        try:
            x = float(v or 0)
        except (TypeError, ValueError):
            return False
        return x > float(want) if op == "gt" else x < float(want)
    s = "" if v is None else str(v)
    if op == "contains":
        return want.lower() in s.lower()
    if op == "not_contains":
        return want.lower() not in s.lower()
    if op == "starts_with":
        return s.lower().startswith(want.lower())
    if op == "equals":
        return s.lower() == want.lower()
    if op == "regex":
        return bool(re.search(want, s, re.I))
    return False


def assign(page, segments):
    for s in segments or []:
        hits = [_rule(page, r) for r in s["rules"]]
        if (all(hits) if s["match"] == "all" else any(hits)):
            return s["name"]
    return OTHER
