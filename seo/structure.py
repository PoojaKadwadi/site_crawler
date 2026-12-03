"""Site structure data for visualisations: crawl tree (how the crawler found each page), directory tree (URL folders)
and a link graph (internal links between pages, for force-directed diagrams)."""
from collections import defaultdict
from urllib.parse import urlparse


def _nodes(svc, cid, limit):
    rows = svc.db.query("SELECT url, status, depth, category, link_score, inlinks, segment, title, json_extract(data,'$.referrer') ref, "
                        "json_extract(data,'$.final_url') fin FROM pages WHERE crawl_id=? AND kind='page' ORDER BY depth, id LIMIT ?", (cid, limit))
    return [dict(r) for r in rows]


def crawl_tree(svc, cid, limit=800):
    nodes = _nodes(svc, cid, limit)
    urls = {n["url"] for n in nodes}
    start = (svc.crawl(cid).get("meta") or {}).get("start_url")
    root = start if start in urls else (nodes[0]["url"] if nodes else None)
    for n in nodes:
        ref = n.pop("ref")
        n.pop("fin", None)
        if n["url"] == root:
            n["parent"], n["via"] = None, None
        elif ref in urls and ref != n["url"]:
            n["parent"], n["via"] = ref, None
        else:  # found through the sitemap, a manual list, or a redirect: shown under the homepage
            n["parent"] = root
            n["via"] = "sitemap" if ref == "(sitemap)" else "list" if ref and "list" in ref else "redirect or other"
    return {"nodes": nodes, "truncated": len(nodes) >= limit}


def link_graph(svc, cid, limit=400):
    nodes = _nodes(svc, cid, limit)
    for n in nodes:
        n.pop("ref", None); n.pop("fin", None)
    urls = {n["url"] for n in nodes}
    edges = svc.db.query("SELECT DISTINCT source, target FROM links WHERE crawl_id=? AND internal=1 AND tag IN ('a','area') AND source != target",
                         (cid,))
    edges = [{"s": e["source"], "t": e["target"]} for e in edges if e["source"] in urls and e["target"] in urls]
    return {"nodes": nodes, "edges": edges[:6000], "truncated": len(nodes) >= limit}


def directory_tree(svc, cid):
    rows = svc.db.query("SELECT url, status FROM pages WHERE crawl_id=? AND kind='page'", (cid,))
    root = {"name": "/", "path": "/", "pages": 0, "ok": 0, "redirect": 0, "error": 0, "children": {}}
    for r in rows:
        p = urlparse(r["url"])
        parts = [x for x in p.path.split("/") if x]
        node = root
        path = ""
        for part in parts[:-1] if parts and not p.path.endswith("/") else parts:
            path += "/" + part
            node = node["children"].setdefault(part, {"name": part, "path": path + "/", "pages": 0, "ok": 0, "redirect": 0, "error": 0, "children": {}})
        st = r["status"] or 0
        bucket = "ok" if 200 <= st < 300 else "redirect" if 300 <= st < 400 else "error"
        n = root
        n["pages"] += 1; n[bucket] += 1
        for part in (parts[:-1] if parts and not p.path.endswith("/") else parts):
            n = n["children"][part]
            n["pages"] += 1; n[bucket] += 1

    def finish(n):
        kids = sorted(n["children"].values(), key=lambda c: -c["pages"])
        n["children"] = [finish(c) for c in kids]
        return n
    return finish(root)
