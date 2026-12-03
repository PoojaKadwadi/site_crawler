"""SEO knowledge library: storage, seeding, full-text search, grounded answers, document import,
versioning, review workflow and documentation-update monitoring.

Answers are extractive: they are assembled from stored, approved knowledge chunks and always list their
sources. No language model is used, so nothing is generated beyond what the stored sources say.
"""
import csv
import hashlib
import io
import json
import re
import time
import xml.etree.ElementTree as ET
import zipfile
from html.parser import HTMLParser
from urllib.parse import urlparse

from . import knowledge_seed as seed
from .knowledge_primer import PRIMER
from .rules import RULES, rule_for

KB_SCHEMA = """
CREATE TABLE IF NOT EXISTS seo_categories(id INTEGER PRIMARY KEY, slug TEXT UNIQUE, name TEXT, sort INTEGER);
CREATE TABLE IF NOT EXISTS seo_subcategories(id INTEGER PRIMARY KEY, category_id INTEGER, name TEXT, UNIQUE(category_id, name));
CREATE TABLE IF NOT EXISTS seo_sources(id INTEGER PRIMARY KEY, key TEXT UNIQUE, name TEXT, url TEXT, publisher TEXT, tier INTEGER,
  license TEXT, notes TEXT DEFAULT '');
CREATE TABLE IF NOT EXISTS seo_knowledge_documents(id INTEGER PRIMARY KEY, source_id INTEGER, title TEXT, publisher TEXT, url TEXT,
  category TEXT, doc_type TEXT, published TEXT, last_updated TEXT, imported_at REAL, last_verified TEXT, version INTEGER DEFAULT 1,
  source_status TEXT DEFAULT 'ok', license TEXT, approval TEXT DEFAULT 'pending', origin TEXT, content_hash TEXT,
  needs_review INTEGER DEFAULT 0, review_note TEXT DEFAULT '');
CREATE INDEX IF NOT EXISTS seo_docs_url ON seo_knowledge_documents(url);
CREATE TABLE IF NOT EXISTS seo_knowledge_chunks(id INTEGER PRIMARY KEY, document_id INTEGER, position INTEGER, heading TEXT,
  parent_heading TEXT, content TEXT, basis TEXT, concepts TEXT DEFAULT '[]', rule_codes TEXT DEFAULT '[]', content_hash TEXT,
  duplicate_of INTEGER, source_url TEXT, location TEXT);
CREATE INDEX IF NOT EXISTS seo_chunks_doc ON seo_knowledge_chunks(document_id);
CREATE INDEX IF NOT EXISTS seo_chunks_hash ON seo_knowledge_chunks(content_hash);
CREATE TABLE IF NOT EXISTS seo_knowledge_versions(id INTEGER PRIMARY KEY, document_id INTEGER, version INTEGER, content_hash TEXT,
  snapshot TEXT, created_at REAL, change_summary TEXT, status TEXT DEFAULT 'archived', meta TEXT DEFAULT '{}');
CREATE TABLE IF NOT EXISTS seo_import_jobs(id INTEGER PRIMARY KEY, kind TEXT, target TEXT, status TEXT, message TEXT,
  started_at REAL, finished_at REAL, document_id INTEGER);
CREATE TABLE IF NOT EXISTS seo_rules(code TEXT PRIMARY KEY, data TEXT, version TEXT, last_reviewed TEXT);
CREATE TABLE IF NOT EXISTS seo_algorithm_updates(id INTEGER PRIMARY KEY, name TEXT UNIQUE, status TEXT, summary TEXT, source_url TEXT,
  last_verified TEXT);
CREATE TABLE IF NOT EXISTS seo_source_changes(id INTEGER PRIMARY KEY, feed_url TEXT, guid TEXT UNIQUE, title TEXT, link TEXT,
  published TEXT, summary TEXT, detected_at REAL, matched_document_id INTEGER, status TEXT DEFAULT 'new');
CREATE TABLE IF NOT EXISTS seo_knowledge_reviews(id INTEGER PRIMARY KEY, document_id INTEGER, action TEXT, note TEXT, at REAL);
"""
FTS_SCHEMA = "CREATE VIRTUAL TABLE IF NOT EXISTS seo_chunks_fts USING fts5(chunk_id UNINDEXED, title, heading, content, concepts, tokenize='porter unicode61')"
UPDATES_FEED = "https://developers.google.com/search/updates/search_docs_updates.rss"
MAX_CHUNK = 2400

QUESTION_STOP = set("""a an the is are was were be been do does did how what why when where which who whom whose can could should would
will shall may might must i me my we our you your it its of to in on for with by from at as about into and or not no
this that these those there their they them if then than so such very just also much many more most some any vs
difference between explain tell need want get make use""".split())

ANSWER_NOTE = ("Answer assembled from stored knowledge (extractive, no AI generation). Read the cited sources for full "
               "context; official guidance and SiteCrawler heuristics are labelled.")


def _hash(text):
    return hashlib.sha1(re.sub(r"\s+", " ", (text or "").strip().lower()).encode("utf-8")).hexdigest()


def _j(v):
    """The DB layer already decodes JSON columns; accept either form."""
    return json.loads(v) if isinstance(v, str) else v


def _dumps(v):
    return json.dumps(v, ensure_ascii=False)


class Knowledge:
    def __init__(self, db, catalog):
        self.db = db
        self.catalog = catalog
        with db.lock:
            db.conn.executescript(KB_SCHEMA)
            try:
                db.conn.execute(FTS_SCHEMA)
                self.fts = True
            except Exception:
                self.fts = False  # SQLite built without FTS5: fall back to LIKE search
            db.conn.commit()
        if (db.get_setting("kb_seed_version", 0) or 0) < seed.SEED_VERSION:
            self.seed()

    # ------------------------------------------------------------------ seeding
    def seed(self):
        now = time.time()
        with self.db.transaction() as c:
            for i, (slug, name, subs) in enumerate(seed.TAXONOMY):
                c.execute("INSERT INTO seo_categories(slug, name, sort) VALUES(?,?,?) ON CONFLICT(slug) DO UPDATE SET name=excluded.name, sort=excluded.sort",
                          (slug, name, i))
                cid = c.execute("SELECT id FROM seo_categories WHERE slug=?", (slug,)).fetchone()[0]
                for s in subs:
                    c.execute("INSERT OR IGNORE INTO seo_subcategories(category_id, name) VALUES(?,?)", (cid, s))
            for key, name, url, pub, tier, lic in seed.SOURCES:
                c.execute("INSERT INTO seo_sources(key, name, url, publisher, tier, license) VALUES(?,?,?,?,?,?) "
                          "ON CONFLICT(key) DO UPDATE SET name=excluded.name, url=excluded.url, publisher=excluded.publisher, "
                          "tier=excluded.tier, license=excluded.license", (key, name, url, pub, tier, lic))
            for name, status, summary in seed.RANKING_SYSTEMS:
                c.execute("INSERT INTO seo_algorithm_updates(name, status, summary, source_url, last_verified) VALUES(?,?,?,?,?) "
                          "ON CONFLICT(name) DO UPDATE SET status=excluded.status, summary=excluded.summary, last_verified=excluded.last_verified",
                          (name, status, summary, dict((s[0], s[2]) for s in seed.SOURCES)["gsc_ranking_systems"], seed.VERIFIED_ON))
            for code in self.catalog:
                r = rule_for(code, self.catalog)
                c.execute("INSERT OR REPLACE INTO seo_rules(code, data, version, last_reviewed) VALUES(?,?,?,?)",
                          (code, _dumps(r), r["version"], r["last_reviewed"]))
        src = {s[0]: s for s in seed.SOURCES}
        for d in seed.PRIMARY_DOCS:
            key, name, url, pub, tier, lic = src[d["key"]]
            sections = [{"heading": h, "parent": p, "content": t, "basis": b, "concepts": cons} for h, p, b, cons, t in d["sections"]]
            self._store_document(dict(title=name, publisher=pub, url=url, category=d["category"], doc_type=d["doc_type"],
                                      last_updated=d["last_updated"], last_verified=seed.VERIFIED_ON, license=lic,
                                      approval="approved", origin="seed", source_key=key), sections,
                                 change_summary=f"Seed summary (SiteCrawler seed v{seed.SEED_VERSION})")
        # primer articles, one document per taxonomy category
        names = {slug: name for slug, name, _ in seed.TAXONOMY}
        by_cat = {}
        for cat, heading, basis, concepts, refs, text in PRIMER:
            urls = [seed.R[r] for r in refs if r in seed.R]
            by_cat.setdefault(cat, []).append({"heading": heading, "parent": names[cat], "basis": basis, "concepts": concepts,
                                               "content": text + (" References: " + " ; ".join(urls) if urls else "")})
        for cat, sections in by_cat.items():
            self._store_document(dict(title=f"SiteCrawler primer: {names[cat]}", publisher="SiteCrawler (summaries citing official sources)",
                                      url=f"sitecrawler://primer/{cat}", category=cat, doc_type="primer", last_updated=seed.VERIFIED_ON,
                                      last_verified=seed.VERIFIED_ON, license="Internal", approval="approved", origin="seed",
                                      source_key="sitecrawler"), sections, change_summary="Primer")
        # the user's own stage guides (knowledge/guides/*.md)
        import os
        gdir = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "knowledge", "guides")
        src_by_key = {x[0]: x for x in seed.SOURCES}
        for fname, key, cat, dated in seed.USER_GUIDES:
            path = os.path.join(gdir, f"{fname}.md")
            if not os.path.isfile(path):
                continue
            with open(path, encoding="utf-8", errors="replace") as fh:
                meta, sections = parse_text_document(fh.read(), markdown=True)
            for sec in sections:
                sec["basis"] = "expert_opinion"
                sec["concepts"] = [fname]
            _, title, url, pub, _, lic = src_by_key[key]
            self._store_document(dict(title=title, publisher=pub, url=url, category=cat, doc_type="user_guide", last_updated=dated,
                                      last_verified=seed.VERIFIED_ON, license=lic, approval="approved", origin="seed", source_key=key),
                                 sections, change_summary="Your stage guide (converted from PDF)")
        # rules as searchable knowledge
        rule_sections = []
        for code in self.catalog:
            r = rule_for(code, self.catalog)
            rule_sections.append({"heading": r["name"], "parent": seed.TAXONOMY_NAMES.get(r.get("kb_category"), r["category"]),
                                  "basis": r.get("basis", "heuristic"), "concepts": [code, r.get("kb_category", "")], "rule_codes": [code],
                                  "content": f"{r.get('why', '')} How SiteCrawler detects it: {r.get('detection', '')} Fix: {r['recommendation']} "
                                             f"Verify: {r.get('verify', '')}"})
        self._store_document(dict(title="SiteCrawler check catalogue", publisher="SiteCrawler", url="sitecrawler://rules",
                                  category="measurement", doc_type="rule_catalogue", last_updated=seed.VERIFIED_ON,
                                  last_verified=seed.VERIFIED_ON, license="Internal", approval="approved", origin="seed",
                                  source_key="sitecrawler"), rule_sections, change_summary="Rule catalogue")
        self.db.set_setting("kb_seed_version", seed.SEED_VERSION)

    # ------------------------------------------------------------------ storage & versioning
    def _store_document(self, meta, sections, change_summary=""):
        """Insert or version a document.

        Returns (document_id, outcome): created | updated | unchanged | pending_revision.
        An approved document is never overwritten by an unreviewed import: the new content is kept as a
        pending revision and only replaces the active content when a reviewer approves it.
        """
        sections = [s for s in sections if (s.get("content") or "").strip()]
        if not sections:
            raise ValueError("No meaningful content was found to import")
        content_hash = _hash("\n".join(f"{s['heading']}\n{s['content']}" for s in sections))
        existing = None
        if meta.get("url"):
            existing = self.db.one("SELECT * FROM seo_knowledge_documents WHERE rtrim(url,'/')=rtrim(?,'/') ORDER BY id LIMIT 1", (meta["url"],))
        now = time.time()
        snapshot = _dumps([{k: s.get(k) for k in ("heading", "parent", "content", "basis", "concepts", "rule_codes", "location")} for s in sections])
        if existing and existing["content_hash"] == content_hash:
            self.db.execute("UPDATE seo_knowledge_documents SET last_verified=?, source_status='ok' WHERE id=?",
                            (meta.get("last_verified") or time.strftime("%Y-%m-%d"), existing["id"]))
            return existing["id"], "unchanged"
        if existing and existing["approval"] == "approved" and meta.get("origin") != "seed":
            pending = self.db.scalar("SELECT id FROM seo_knowledge_versions WHERE document_id=? AND status='pending' AND content_hash=?",
                                     (existing["id"], content_hash))
            if not pending:
                self.db.execute("UPDATE seo_knowledge_versions SET status='superseded' WHERE document_id=? AND status='pending'", (existing["id"],))
                self.db.execute("INSERT INTO seo_knowledge_versions(document_id, version, content_hash, snapshot, created_at, change_summary, status, meta) "
                                "VALUES(?,?,?,?,?,?,?,?)", (existing["id"], (existing["version"] or 1) + 1, content_hash, snapshot, now,
                                                           change_summary or "Imported revision", "pending", _dumps(meta)))
            self.db.execute("UPDATE seo_knowledge_documents SET needs_review=1, review_note=? WHERE id=?",
                            ("New content imported; approve to replace the current version", existing["id"]))
            return existing["id"], "pending_revision"
        source_id = self.db.scalar("SELECT id FROM seo_sources WHERE key=?", (meta.get("source_key"),)) if meta.get("source_key") else None
        with self.db.transaction() as c:
            if existing:
                doc_id, version = existing["id"], (existing["version"] or 1) + 1
                approval = "approved" if meta.get("origin") == "seed" else "pending"
                c.execute("UPDATE seo_knowledge_versions SET status='archived' WHERE document_id=? AND status='active'", (doc_id,))
                c.execute("UPDATE seo_knowledge_documents SET title=?, publisher=?, category=?, doc_type=?, last_updated=?, last_verified=?, "
                          "license=?, version=?, content_hash=?, approval=?, imported_at=?, needs_review=?, source_status='ok', review_note=? WHERE id=?",
                          (meta["title"], meta.get("publisher"), meta.get("category"), meta.get("doc_type"), meta.get("last_updated"),
                           meta.get("last_verified"), meta.get("license"), version, content_hash, approval, now,
                           0 if approval == "approved" else 1, change_summary, doc_id))
                outcome = "updated"
            else:
                version = 1
                c.execute("INSERT INTO seo_knowledge_documents(source_id, title, publisher, url, category, doc_type, last_updated, imported_at, "
                          "last_verified, version, license, approval, origin, content_hash, needs_review) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                          (source_id, meta["title"], meta.get("publisher"), meta.get("url"), meta.get("category"), meta.get("doc_type"),
                           meta.get("last_updated"), now, meta.get("last_verified"), 1, meta.get("license"), meta.get("approval", "pending"),
                           meta.get("origin", "import"), content_hash, 0 if meta.get("approval") == "approved" else 1))
                doc_id = c.execute("SELECT last_insert_rowid()").fetchone()[0]
                outcome = "created"
            c.execute("INSERT INTO seo_knowledge_versions(document_id, version, content_hash, snapshot, created_at, change_summary, status, meta) "
                      "VALUES(?,?,?,?,?,?,?,?)", (doc_id, version, content_hash, snapshot, now, change_summary, "active", _dumps(meta)))
            self._write_chunks(c, doc_id, meta, sections)
        return doc_id, outcome

    def _write_chunks(self, c, doc_id, meta, sections):
        self._delete_chunks(c, doc_id)
        for i, s in enumerate(sections):
            h = _hash(s["content"])
            dup = c.execute("SELECT id FROM seo_knowledge_chunks WHERE content_hash=? AND document_id!=? LIMIT 1", (h, doc_id)).fetchone()
            c.execute("INSERT INTO seo_knowledge_chunks(document_id, position, heading, parent_heading, content, basis, concepts, rule_codes, "
                      "content_hash, duplicate_of, source_url, location) VALUES(?,?,?,?,?,?,?,?,?,?,?,?)",
                      (doc_id, i, s["heading"], s.get("parent"), s["content"], s.get("basis") or "unclassified",
                       _dumps(s.get("concepts") or []), _dumps(s.get("rule_codes") or []), h, dup[0] if dup else None,
                       meta.get("url"), s.get("location") or f"section {i + 1}: {s['heading']}"))
            cid = c.execute("SELECT last_insert_rowid()").fetchone()[0]
            if self.fts:
                c.execute("INSERT INTO seo_chunks_fts(chunk_id, title, heading, content, concepts) VALUES(?,?,?,?,?)",
                          (cid, meta["title"], f"{s.get('parent') or ''} {s['heading']}", s["content"], " ".join(s.get("concepts") or [])))

    def _apply_pending(self, doc_id):
        rev = self.db.one("SELECT * FROM seo_knowledge_versions WHERE document_id=? AND status='pending' ORDER BY id DESC LIMIT 1", (doc_id,))
        if not rev:
            return False
        sections = rev["snapshot"] if isinstance(rev["snapshot"], list) else json.loads(rev["snapshot"])
        meta = rev["meta"] if isinstance(rev["meta"], dict) else json.loads(rev["meta"] or "{}")
        doc = self.db.one("SELECT * FROM seo_knowledge_documents WHERE id=?", (doc_id,))
        meta = {**{"title": doc["title"], "url": doc["url"]}, **meta}
        with self.db.transaction() as c:
            c.execute("UPDATE seo_knowledge_versions SET status='archived' WHERE document_id=? AND status='active'", (doc_id,))
            c.execute("UPDATE seo_knowledge_versions SET status='active' WHERE id=?", (rev["id"],))
            c.execute("UPDATE seo_knowledge_documents SET version=?, content_hash=?, title=?, last_updated=COALESCE(?, last_updated), "
                      "last_verified=?, imported_at=? WHERE id=?", (rev["version"], rev["content_hash"], meta["title"], meta.get("last_updated"),
                                                                   time.strftime("%Y-%m-%d"), time.time(), doc_id))
            self._write_chunks(c, doc_id, meta, sections)
        return True

    def _delete_chunks(self, c, doc_id):
        if self.fts:
            for (cid,) in c.execute("SELECT id FROM seo_knowledge_chunks WHERE document_id=?", (doc_id,)).fetchall():
                c.execute("DELETE FROM seo_chunks_fts WHERE chunk_id=?", (cid,))
        c.execute("DELETE FROM seo_knowledge_chunks WHERE document_id=?", (doc_id,))

    # ------------------------------------------------------------------ review workflow
    def review(self, doc_id, action, note=""):
        if action not in ("approve", "reject", "mark_outdated", "verified"):
            raise ValueError("action must be approve, reject, mark_outdated or verified")
        doc = self.db.one("SELECT id FROM seo_knowledge_documents WHERE id=?", (doc_id,))
        if not doc:
            raise KeyError("Document not found")
        if action == "approve":
            self._apply_pending(doc_id)
        if action == "reject":
            self.db.execute("UPDATE seo_knowledge_versions SET status='rejected' WHERE document_id=? AND status='pending'", (doc_id,))
            if self.db.scalar("SELECT approval FROM seo_knowledge_documents WHERE id=?", (doc_id,)) == "approved":
                self.db.execute("UPDATE seo_knowledge_documents SET needs_review=0, review_note=? WHERE id=?", (note or "Revision rejected", doc_id))
                self.db.execute("INSERT INTO seo_knowledge_reviews(document_id, action, note, at) VALUES(?,?,?,?)", (doc_id, "reject_revision", note, time.time()))
                return self.document(doc_id)
        sets = {"approve": "approval='approved', needs_review=0", "reject": "approval='rejected', needs_review=0",
                "mark_outdated": "needs_review=1", "verified": "needs_review=0"}[action]
        extra = ", last_verified=?" if action in ("approve", "verified") else ""
        args = [time.strftime("%Y-%m-%d")] if extra else []
        self.db.execute(f"UPDATE seo_knowledge_documents SET {sets}{extra}, review_note=? WHERE id=?", args + [note, doc_id])
        self.db.execute("INSERT INTO seo_knowledge_reviews(document_id, action, note, at) VALUES(?,?,?,?)", (doc_id, action, note, time.time()))
        return self.document(doc_id)

    def delete_document(self, doc_id):
        doc = self.db.one("SELECT origin FROM seo_knowledge_documents WHERE id=?", (doc_id,))
        if not doc:
            raise KeyError("Document not found")
        if doc["origin"] == "seed":
            raise ValueError("Seed documents can't be deleted; reject them instead")
        with self.db.transaction() as c:
            self._delete_chunks(c, doc_id)
            c.execute("DELETE FROM seo_knowledge_documents WHERE id=?", (doc_id,))

    # ------------------------------------------------------------------ reads
    def overview(self):
        cats = self.db.query("SELECT c.id, c.slug, c.name, (SELECT COUNT(*) FROM seo_subcategories s WHERE s.category_id=c.id) subs, "
                             "(SELECT COUNT(*) FROM seo_knowledge_documents d WHERE d.category=c.slug) docs FROM seo_categories c ORDER BY sort")
        counts = {r["approval"]: r["n"] for r in self.db.query("SELECT approval, COUNT(*) n FROM seo_knowledge_documents GROUP BY approval")}
        return {"categories": cats, "documents_by_approval": counts,
                "chunks": self.db.scalar("SELECT COUNT(*) FROM seo_knowledge_chunks"),
                "duplicates": self.db.scalar("SELECT COUNT(*) FROM seo_knowledge_chunks WHERE duplicate_of IS NOT NULL"),
                "needs_review": self.db.scalar("SELECT COUNT(*) FROM seo_knowledge_documents WHERE needs_review=1"),
                "failed_imports": self.db.scalar("SELECT COUNT(*) FROM seo_import_jobs WHERE status='failed'"),
                "rules": self.db.scalar("SELECT COUNT(*) FROM seo_rules"), "fts": self.fts,
                "basis_labels": seed.BASIS, "source_tiers": seed.SOURCE_TIERS}

    def category(self, slug):
        c = self.db.one("SELECT * FROM seo_categories WHERE slug=?", (slug,))
        if not c:
            raise KeyError("Category not found")
        c["subcategories"] = [r["name"] for r in self.db.query("SELECT name FROM seo_subcategories WHERE category_id=? ORDER BY id", (c["id"],))]
        c["documents"] = self.db.query("SELECT id, title, publisher, url, approval, version, last_verified FROM seo_knowledge_documents WHERE category=?", (slug,))
        c["rules"] = [_j(r["data"]) for r in self.db.query("SELECT data FROM seo_rules") if _j(r["data"]).get("kb_category") == slug]
        return c

    def documents(self, f):
        where, args = ["1=1"], []
        if f.get("approval"):
            where.append("d.approval=?"); args.append(f["approval"])
        if f.get("needs_review"):
            where.append("d.needs_review=1")
        if f.get("category"):
            where.append("d.category=?"); args.append(f["category"])
        return self.db.query(f"SELECT d.id, d.title, d.publisher, d.url, d.category, d.doc_type, d.last_updated, d.last_verified, d.version, "
                             f"d.approval, d.origin, d.license, d.needs_review, d.review_note, d.imported_at, s.tier, "
                             f"(SELECT COUNT(*) FROM seo_knowledge_chunks k WHERE k.document_id=d.id) chunks, "
                             f"(SELECT COUNT(*) FROM seo_knowledge_chunks k WHERE k.document_id=d.id AND k.duplicate_of IS NOT NULL) duplicate_chunks "
                             f"FROM seo_knowledge_documents d LEFT JOIN seo_sources s ON s.id=d.source_id WHERE {' AND '.join(where)} "
                             f"ORDER BY COALESCE(s.tier, 9), d.title", args)

    def document(self, doc_id):
        d = self.db.one("SELECT d.*, s.tier, s.name source_name FROM seo_knowledge_documents d LEFT JOIN seo_sources s ON s.id=d.source_id WHERE d.id=?", (doc_id,))
        if not d:
            raise KeyError("Document not found")
        d["chunks"] = self.db.query("SELECT id, position, heading, parent_heading, content, basis, concepts, duplicate_of, location "
                                    "FROM seo_knowledge_chunks WHERE document_id=? ORDER BY position", (doc_id,))
        for ch in d["chunks"]:
            ch["concepts"] = _j(ch["concepts"] or "[]")
        d["versions"] = self.db.query("SELECT id, version, content_hash, created_at, change_summary, status FROM seo_knowledge_versions WHERE document_id=? ORDER BY id DESC", (doc_id,))
        d["pending_revision"] = next((v for v in d["versions"] if v["status"] == "pending"), None)
        d["reviews"] = self.db.query("SELECT action, note, at FROM seo_knowledge_reviews WHERE document_id=? ORDER BY id DESC", (doc_id,))
        return d

    def rules(self):
        return [_j(r["data"]) for r in self.db.query("SELECT data FROM seo_rules ORDER BY code")]

    def rule(self, code):
        r = self.db.one("SELECT data FROM seo_rules WHERE code=?", (code,))
        if not r:
            raise KeyError("Rule not found")
        rule = _j(r["data"])
        q = f"{rule['name']} {' '.join(w for w in re.findall(r'[a-z]+', code) if len(w) > 2)}"
        rule["related_knowledge"] = [h for h in self.search(q, limit=6, exclude_doc_type="rule_catalogue")][:4]
        links = []
        for gs in rule.get("guide_sections", []):
            doc = self.db.one("SELECT id, title FROM seo_knowledge_documents WHERE url=?", (f"sitecrawler://guide/{gs['guide']}",))
            if not doc:
                continue
            ch = self.db.one("SELECT id, heading, content FROM seo_knowledge_chunks WHERE document_id=? AND heading LIKE ? ORDER BY position LIMIT 1",
                             (doc["id"], gs["section"].replace("%", "") + "%"))
            if not ch:  # a Part heading with no text of its own: use its first subsection
                ch = self.db.one("SELECT id, heading, content FROM seo_knowledge_chunks WHERE document_id=? AND parent_heading LIKE ? "
                                 "ORDER BY position LIMIT 1", (doc["id"], gs["section"].replace("%", "") + "%"))
                if ch:
                    ch = dict(ch, heading=f"{gs['section']} › {ch['heading']}")
            links.append({"guide": doc["title"], "document_id": doc["id"], "section": ch["heading"] if ch else gs["section"],
                          "excerpt": (ch["content"][:600] if ch else None), "found": bool(ch)})
        rule["guide_links"] = links
        return rule

    def ranking_systems(self):
        return self.db.query("SELECT name, status, summary, source_url, last_verified FROM seo_algorithm_updates "
                             "ORDER BY CASE WHEN status='current' THEN 0 WHEN status='limited use' THEN 1 ELSE 2 END, name")

    def sources(self):
        return self.db.query("SELECT * FROM seo_sources ORDER BY tier, name")

    def import_jobs(self, limit=200):
        return self.db.query("SELECT * FROM seo_import_jobs ORDER BY id DESC LIMIT ?", (limit,))

    # ------------------------------------------------------------------ search & answers
    ACRONYMS = [
        (r"\be[-‑ ]?e[-‑ ]?a[-‑ ]?t\b|\beeat\b", "eeat experience expertise authoritativeness trustworthiness"),
        (r"\bcwv\b", "core web vitals"), (r"\bssr\b", "ssr server rendering"), (r"\bcsr\b", "csr client rendering"),
        (r"\bssg\b", "ssg static generation"), (r"\bnap\b", "nap name address phone"), (r"\bgbp\b", "google business profile"),
        (r"\bgsc\b", "search console"), (r"\bserp\b", "serp results page"), (r"\blcp\b", "lcp largest contentful paint"),
        (r"\binp\b", "inp interaction next paint"), (r"\bcls\b", "cls cumulative layout shift"), (r"\bymyl\b", "ymyl money life"),
    ]

    @classmethod
    def _terms(cls, question):
        q = (question or "").lower()
        for rx, rep in cls.ACRONYMS:
            q = re.sub(rx, f" {rep} ", q)
        words = re.findall(r"[a-z0-9]+", q)
        return [w for w in words if w not in QUESTION_STOP and len(w) > 1][:12]

    def search(self, question, limit=10, include_unreviewed=False, exclude_doc_type=None):
        terms = self._terms(question)
        if not terms:
            return []
        approval = "" if include_unreviewed else "AND d.approval='approved'"
        excl = "AND d.doc_type != ?" if exclude_doc_type else ""
        args_tail = [exclude_doc_type] if exclude_doc_type else []
        if self.fts:
            match = " OR ".join(f'"{t}"*' if len(t) > 3 else f'"{t}"' for t in terms)
            rows = self.db.query(
                f"SELECT k.id, k.heading, k.parent_heading, k.content, k.basis, k.location, d.id doc_id, d.title, d.url, d.publisher, "
                f"d.approval, d.last_verified, d.doc_type, COALESCE(s.tier, 5) tier, bm25(seo_chunks_fts, 0, 2.0, 4.0, 1.0, 3.0) score "
                f"FROM seo_chunks_fts f JOIN seo_knowledge_chunks k ON k.id=f.chunk_id JOIN seo_knowledge_documents d ON d.id=k.document_id "
                f"LEFT JOIN seo_sources s ON s.id=d.source_id WHERE seo_chunks_fts MATCH ? {approval} {excl} AND d.approval!='rejected' "
                f"ORDER BY score LIMIT ?", [match] + args_tail + [limit * 3])
        else:
            like = " OR ".join(["k.content LIKE ? OR k.heading LIKE ?"] * len(terms))
            rows = self.db.query(
                f"SELECT k.id, k.heading, k.parent_heading, k.content, k.basis, k.location, d.id doc_id, d.title, d.url, d.publisher, "
                f"d.approval, d.last_verified, d.doc_type, COALESCE(s.tier, 5) tier, 0 score FROM seo_knowledge_chunks k "
                f"JOIN seo_knowledge_documents d ON d.id=k.document_id LEFT JOIN seo_sources s ON s.id=d.source_id "
                f"WHERE ({like}) {approval} {excl} AND d.approval!='rejected' LIMIT ?",
                [x for t in terms for x in (f"%{t}%", f"%{t}%")] + args_tail + [limit * 3])
        for r in rows:
            text = f"{r['heading']} {r['content']}".lower()
            coverage = sum(1 for t in terms if t in text) / len(terms)
            r["relevance"] = round(coverage * 100)
            # official sources rank above heuristics when relevance is similar
            r["_rank"] = (r["score"] or 0) - coverage * 6 + (r["tier"] - 1) * 0.6 + (0.5 if r["doc_type"] == "rule_catalogue" else 0)
        rows = [r for r in rows if r["relevance"] >= 34] or rows[:3]
        rows.sort(key=lambda r: r["_rank"])
        seen, out = set(), []
        for r in rows:
            if r["id"] in seen:
                continue
            seen.add(r["id"])
            r.pop("_rank", None)
            r["basis_label"] = seed.BASIS.get(r["basis"], r["basis"])
            r["tier_label"] = seed.SOURCE_TIERS.get(r["tier"], "")
            out.append(r)
        return out[:limit]

    def ask(self, question, include_unreviewed=False):
        hits = self.search(question, limit=8, include_unreviewed=include_unreviewed)
        if not hits:
            return {"question": question, "answer": None, "points": [], "sources": [], "note": ANSWER_NOTE,
                    "message": "No stored knowledge matches this question. Import a relevant document from the Import tab."}
        terms = self._terms(question)
        points, sources, used = [], {}, 0
        for h in hits[:5]:
            sents = re.split(r"(?<=[.!?])\s+", h["content"])
            scored = sorted(((sum(1 for t in terms if t in s.lower()), i, s) for i, s in enumerate(sents)), key=lambda x: (-x[0], x[1]))
            best = sorted([x for x in scored[:3] if x[0] > 0] or scored[:1], key=lambda x: x[1])
            text = " ".join(s for _, _, s in best).strip()
            if not text or any(text == p["text"] for p in points):
                continue
            n = sources.setdefault(h["doc_id"], {"n": len(sources) + 1, "title": h["title"], "url": h["url"], "publisher": h["publisher"],
                                                 "tier": h["tier_label"], "last_verified": h["last_verified"], "approval": h["approval"]})["n"]
            points.append({"text": text, "source": n, "heading": h["heading"], "basis": h["basis_label"], "chunk_id": h["id"],
                           "unreviewed": h["approval"] != "approved"})
            used += 1
            if used >= 4:
                break
        rules = [h for h in self.search(question, limit=4) if h["doc_type"] == "rule_catalogue"]
        top = max((h["relevance"] for h in hits), default=0)
        confidence = "good match" if top >= 67 else "partial match"
        return {"question": question, "points": points, "confidence": confidence,
                "message": None if top >= 67 else "Only partial matches were found in stored knowledge. Import a relevant official document for a fuller answer.", "sources": sorted(sources.values(), key=lambda s: s["n"]),
                "related_checks": [{"heading": r["heading"], "chunk_id": r["id"]} for r in rules], "note": ANSWER_NOTE}

    # ------------------------------------------------------------------ importing
    def _job(self, kind, target):
        return self.db.execute("INSERT INTO seo_import_jobs(kind, target, status, started_at) VALUES(?,?,?,?)",
                               (kind, target[:500], "running", time.time()))

    def _finish(self, job, status, message, doc_id=None):
        self.db.execute("UPDATE seo_import_jobs SET status=?, message=?, finished_at=?, document_id=? WHERE id=?",
                        (status, message[:1000], time.time(), doc_id, job))

    def import_url(self, url, fetcher, category=None):
        job = self._job("url", url)
        try:
            res = fetcher.fetch(url, read="any")
            if res["status"] != 200 or not res["body"]:
                raise ValueError(f"Could not retrieve the document: {res['status'] or res['error']}")
            from .http import decode_body
            ctype = res["content_type"].lower()
            text = decode_body(res["body"], res["content_type"])
            if "html" in ctype or text.lstrip()[:15].lower().startswith(("<!doctype", "<html")):
                meta, sections = parse_html_document(text, res["final_url"])
            elif "json" in ctype:
                meta, sections = parse_json_document(text)
            else:
                meta, sections = parse_text_document(text, markdown=url.lower().endswith((".md", ".markdown")))
            meta.setdefault("title", url)
            meta.update(url=res["final_url"] if res["final_url"] else url, origin="import", approval="pending",
                        last_verified=time.strftime("%Y-%m-%d"))
            meta["category"] = category or guess_category(meta["title"] + " " + " ".join(s["heading"] for s in sections))
            src = self.db.one("SELECT key, publisher, license FROM seo_sources WHERE ? LIKE '%' || url || '%' OR url LIKE ? ORDER BY tier LIMIT 1",
                              (meta["url"], meta["url"].rstrip("/") + "%"))
            if src:
                meta.setdefault("publisher", src["publisher"])
                meta["source_key"] = src["key"]
                if not meta.get("license"):
                    meta["license"] = src["license"]
            meta.setdefault("publisher", urlparse(meta["url"]).netloc)
            doc_id, outcome = self._store_document(meta, sections, change_summary=f"Imported from {meta['url']}")
            msg = {"created": f"Imported {len(sections)} sections (pending review)", "updated": f"New version with {len(sections)} sections (pending review)",
                   "unchanged": "Content unchanged since last import; marked as verified",
                   "pending_revision": f"{len(sections)} sections stored as a pending revision; the approved version stays active until you approve"}[outcome]
            self._finish(job, "done", msg, doc_id)
            return {"job_id": job, "document_id": doc_id, "outcome": outcome, "sections": len(sections), "message": msg}
        except Exception as e:
            self._finish(job, "failed", f"{type(e).__name__}: {e}")
            self.db.execute("UPDATE seo_knowledge_documents SET source_status='failed' WHERE url=?", (url,))
            raise ValueError(f"Import failed: {e}")

    def import_file(self, filename, data, category=None):
        """data: bytes. Supports .html .htm .md .txt .json .csv .docx; .pdf if pypdf is installed."""
        job = self._job("file", filename)
        try:
            ext = filename.lower().rsplit(".", 1)[-1] if "." in filename else "txt"
            if ext in ("html", "htm"):
                meta, sections = parse_html_document(data.decode("utf-8", "replace"), "")
            elif ext in ("md", "markdown"):
                meta, sections = parse_text_document(data.decode("utf-8", "replace"), markdown=True)
            elif ext == "txt":
                meta, sections = parse_text_document(data.decode("utf-8", "replace"))
            elif ext == "json":
                meta, sections = parse_json_document(data.decode("utf-8", "replace"))
            elif ext == "csv":
                meta, sections = parse_csv_document(data.decode("utf-8-sig", "replace"))
            elif ext == "docx":
                meta, sections = parse_docx(data)
            elif ext == "pdf":
                meta, sections = parse_pdf(data)
            else:
                raise ValueError(f"Unsupported file type .{ext}")
            meta.setdefault("title", filename)
            meta.update(url=f"file://{filename}", origin="import", approval="pending", last_verified=time.strftime("%Y-%m-%d"),
                        publisher=meta.get("publisher") or "Uploaded file")
            meta["category"] = category or guess_category(meta["title"] + " " + " ".join(s["heading"] for s in sections))
            doc_id, outcome = self._store_document(meta, sections, change_summary=f"Uploaded {filename}")
            msg = f"{outcome}: {len(sections)} sections (pending review)"
            self._finish(job, "done", msg, doc_id)
            return {"job_id": job, "document_id": doc_id, "outcome": outcome, "sections": len(sections), "message": msg}
        except Exception as e:
            self._finish(job, "failed", f"{type(e).__name__}: {e}")
            raise ValueError(f"Import failed: {e}")

    def add_manual(self, body):
        title = (body.get("title") or "").strip()
        content = (body.get("content") or "").strip()
        if not title or not content:
            raise ValueError("Title and content are required")
        job = self._job("manual", title)
        basis = body.get("basis") if body.get("basis") in seed.BASIS else "expert_opinion"
        meta, sections = parse_text_document(content, markdown=True)
        for s in sections:
            s["basis"] = basis
        meta.update(title=title, url=body.get("url") or f"manual://{_hash(title)[:12]}", origin="manual", approval="pending",
                    publisher=body.get("publisher") or "Manual entry", category=body.get("category") or guess_category(title + " " + content),
                    last_verified=time.strftime("%Y-%m-%d"), license=body.get("license") or "")
        doc_id, outcome = self._store_document(meta, sections, change_summary="Manual entry")
        self._finish(job, "done", f"{outcome} (pending review)", doc_id)
        return self.document(doc_id)

    # ------------------------------------------------------------------ documentation update monitoring
    def check_updates(self, fetcher, feed_url=UPDATES_FEED):
        job = self._job("feed", feed_url)
        try:
            res = fetcher.fetch(feed_url, read="any")
            if res["status"] != 200 or not res["body"]:
                raise ValueError(f"Feed not reachable: {res['status'] or res['error']}")
            items = parse_feed(res["body"])
            docs = self.db.query("SELECT id, url, title FROM seo_knowledge_documents WHERE url LIKE 'http%'")
            new = matched = 0
            for it in items:
                if self.db.scalar("SELECT 1 FROM seo_source_changes WHERE guid=?", (it["guid"],)):
                    continue
                hay = f"{it['link']} {it['summary']} {it['title']}".lower()
                hit = None
                for d in docs:
                    path = urlparse(d["url"]).path.rstrip("/").lower()
                    if path and len(path) > 8 and path in hay:
                        hit = d
                        break
                self.db.execute("INSERT INTO seo_source_changes(feed_url, guid, title, link, published, summary, detected_at, matched_document_id) "
                                "VALUES(?,?,?,?,?,?,?,?)", (feed_url, it["guid"], it["title"], it["link"], it["published"],
                                                              it["summary"][:2000], time.time(), hit["id"] if hit else None))
                new += 1
                if hit:
                    matched += 1
                    self.db.execute("UPDATE seo_knowledge_documents SET needs_review=1, review_note=? WHERE id=?",
                                    (f"Documentation update: {it['title']} ({it['published']})", hit["id"]))
            msg = f"{len(items)} feed items, {new} new, {matched} matched stored documents (flagged for review)"
            self._finish(job, "done", msg)
            self.db.set_setting("kb_last_feed_check", time.time())
            return {"items": len(items), "new": new, "matched": matched, "message": msg}
        except Exception as e:
            self._finish(job, "failed", f"{type(e).__name__}: {e}")
            raise ValueError(f"Update check failed: {e}")

    def changes(self):
        return self.db.query("SELECT c.*, d.title doc_title FROM seo_source_changes c LEFT JOIN seo_knowledge_documents d "
                             "ON d.id=c.matched_document_id ORDER BY c.id DESC LIMIT 200")

    def mark_change(self, change_id, status):
        self.db.execute("UPDATE seo_source_changes SET status=? WHERE id=?", (status, change_id))


# ====================================================================== parsing helpers
TAXONOMY_WORDS = {slug: set(re.findall(r"[a-z]+", (name + " " + " ".join(subs)).lower())) - QUESTION_STOP
                  for slug, name, subs in seed.TAXONOMY}
seed.TAXONOMY_NAMES = {slug: name for slug, name, _ in seed.TAXONOMY}


def guess_category(text):
    words = re.findall(r"[a-z]+", text.lower())
    scores = {slug: sum(1 for w in words if w in vocab) for slug, vocab in TAXONOMY_WORDS.items()}
    best = max(scores, key=scores.get)
    return best if scores[best] > 0 else "fundamentals"


class _DocParser(HTMLParser):
    SKIP = {"script", "style", "noscript", "template", "svg", "nav", "header", "footer", "aside", "form", "button", "select"}
    BLOCK = {"p", "li", "td", "th", "dd", "dt", "pre", "blockquote", "figcaption"}

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.blocks, self.title, self.meta = [], "", {}
        self._skip, self._in_title, self._buf, self._tag = 0, False, [], None
        self._main_depth = 0
        self.has_main = False

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag in ("main", "article") or a.get("role") == "main":
            self.has_main = True
        if tag == "title":
            self._in_title = True
        if tag == "meta" and a.get("name", "").lower() == "description":
            self.meta["description"] = a.get("content", "")
        if tag in self.SKIP:
            self._skip += 1
        if tag in ("h1", "h2", "h3", "h4") or tag in self.BLOCK:
            self._flush()
            self._tag = tag

    def handle_endtag(self, tag):
        if tag == "title":
            self._in_title = False
        if tag in self.SKIP and self._skip:
            self._skip -= 1
        if tag in ("h1", "h2", "h3", "h4") or tag in self.BLOCK:
            self._flush()

    def handle_data(self, data):
        if self._in_title:
            self.title += data
        elif not self._skip:
            self._buf.append(data)

    def _flush(self):
        text = " ".join(" ".join(self._buf).split())
        if text:
            self.blocks.append((self._tag or "p", text))
        self._buf, self._tag = [], None


def _sections_from_blocks(blocks, base_url=""):
    """Group blocks under their headings, keeping parent headings so meaning is preserved."""
    sections, stack, cur = [], {}, None
    for tag, text in blocks:
        if tag in ("h1", "h2", "h3", "h4"):
            lvl = int(tag[1])
            stack = {k: v for k, v in stack.items() if k < lvl}
            parent = stack[max(stack)] if stack else None
            stack[lvl] = text
            cur = {"heading": text[:200], "parent": parent, "parts": []}
            sections.append(cur)
        else:
            if cur is None:
                cur = {"heading": "Introduction", "parent": None, "parts": []}
                sections.append(cur)
            cur["parts"].append(("• " if tag == "li" else "") + text)
    out = []
    for s in sections:
        body = "\n".join(s["parts"]).strip()
        if len(body) < 15:
            continue
        # split very long sections at paragraph boundaries, keeping the heading on each part
        parts, buf = [], ""
        for para in body.split("\n"):
            if buf and len(buf) + len(para) > MAX_CHUNK:
                parts.append(buf)
                buf = ""
            buf = (buf + "\n" + para).strip()
        if buf:
            parts.append(buf)
        for i, p in enumerate(parts):
            heading = s["heading"] if len(parts) == 1 else f"{s['heading']} (part {i + 1})"
            anchor = re.sub(r"[^a-z0-9]+", "-", s["heading"].lower()).strip("-")
            out.append({"heading": heading, "parent": s["parent"], "content": p, "basis": "unclassified",
                        "concepts": [], "location": f"{base_url}#{anchor}" if base_url else f"section: {s['heading']}"})
    return out


def parse_html_document(html, url):
    p = _DocParser()
    p.feed(html)
    p._flush()
    blocks = p.blocks
    if not p.has_main:
        pass
    else:
        # restrict to blocks from the first heading of the main area: re-parse only <main>/<article> content
        m = re.search(r"<(main|article)\b[^>]*>(.*)</\1>", html, re.S | re.I)
        if m:
            p2 = _DocParser()
            p2.feed(m.group(2))
            p2._flush()
            if len(p2.blocks) >= 3:
                blocks = p2.blocks
    meta = {"title": " ".join(p.title.split())[:300] or url}
    m = re.search(r"Last updated (\d{4}-\d{2}-\d{2})", html)
    if m:
        meta["last_updated"] = m.group(1)
    if re.search(r"Creative Commons Attribution 4\.0", html):
        meta["license"] = "CC BY 4.0"
    sections = _sections_from_blocks(blocks, url)
    # drop boilerplate chunks (feedback widgets, licence footers)
    sections = [s for s in sections if not re.match(r"^(send feedback|except as otherwise noted)", s["content"].lower())]
    return meta, sections


def parse_text_document(text, markdown=False):
    blocks = []
    for line in text.splitlines():
        line = line.rstrip()
        if not line.strip():
            continue
        m = re.match(r"^(#{1,4})\s+(.*)", line) if markdown else None
        if m:
            blocks.append((f"h{len(m.group(1))}", m.group(2).strip()))
        elif re.match(r"^\s*[-*]\s+", line):
            blocks.append(("li", re.sub(r"^\s*[-*]\s+", "", line)))
        else:
            blocks.append(("p", line.strip()))
    meta = {}
    if blocks and blocks[0][0] == "h1":
        meta["title"] = blocks[0][1]
    return meta, _sections_from_blocks(blocks)


def parse_json_document(text):
    data = json.loads(text)
    meta = {}
    if isinstance(data, dict):
        meta["title"] = data.get("title")
        items = data.get("sections") or data.get("items") or [data]
    else:
        items = data
    sections = []
    for i, it in enumerate(items):
        if not isinstance(it, dict):
            continue
        content = it.get("content") or it.get("text") or it.get("body") or ""
        if content:
            sections.append({"heading": it.get("heading") or it.get("title") or f"Item {i + 1}", "parent": it.get("parent"),
                             "content": str(content), "basis": it.get("basis") or "unclassified",
                             "concepts": it.get("concepts") or []})
    return {k: v for k, v in meta.items() if v}, sections


def parse_csv_document(text):
    rows = list(csv.DictReader(io.StringIO(text)))
    sections = []
    for i, r in enumerate(rows):
        low = {k.lower().strip(): v for k, v in r.items() if k}
        content = low.get("content") or low.get("text") or low.get("body") or ""
        if content:
            sections.append({"heading": low.get("heading") or low.get("title") or f"Row {i + 1}", "parent": low.get("parent"),
                             "content": content, "basis": low.get("basis") or "unclassified",
                             "concepts": [c.strip() for c in (low.get("concepts") or "").split(";") if c.strip()]})
    return {}, sections


def parse_docx(data):
    ns = {"w": "http://schemas.openxmlformats.org/wordprocessingml/2006/main"}
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        root = ET.fromstring(z.read("word/document.xml"))
    blocks = []
    for p in root.iter(f"{{{ns['w']}}}p"):
        text = "".join(t.text or "" for t in p.iter(f"{{{ns['w']}}}t")).strip()
        if not text:
            continue
        style = p.find("w:pPr/w:pStyle", ns)
        sval = style.get(f"{{{ns['w']}}}val", "") if style is not None else ""
        m = re.match(r"(?i)heading(\d)", sval)
        if m and int(m.group(1)) <= 4:
            blocks.append((f"h{m.group(1)}", text))
        elif sval.lower() == "title":
            blocks.append(("h1", text))
        else:
            blocks.append(("li" if p.find("w:pPr/w:numPr", ns) is not None else "p", text))
    meta = {"title": blocks[0][1]} if blocks and blocks[0][0] == "h1" else {}
    return meta, _sections_from_blocks(blocks)


def parse_pdf(data):
    try:
        from pypdf import PdfReader
    except ImportError:
        raise ValueError("PDF import needs the free pypdf package: pip install pypdf")
    reader = PdfReader(io.BytesIO(data))
    blocks = []
    for i, page in enumerate(reader.pages):
        text = page.extract_text() or ""
        blocks.append(("h2", f"Page {i + 1}"))
        blocks += [("p", para.strip()) for para in re.split(r"\n\s*\n", text) if para.strip()]
    return {}, _sections_from_blocks(blocks)


def parse_feed(data):
    root = ET.fromstring(data)
    items = []
    for it in root.iter():
        tag = it.tag.split("}")[-1]
        if tag not in ("item", "entry"):
            continue
        def g(name):
            for ch in it:
                if ch.tag.split("}")[-1] == name:
                    if name == "link" and ch.get("href"):
                        return ch.get("href")
                    return (ch.text or "").strip()
            return ""
        link = g("link")
        summary = re.sub(r"<[^>]+>", " ", g("description") or g("summary") or g("content"))
        items.append({"guid": g("guid") or g("id") or link or g("title"), "title": g("title"), "link": link,
                      "published": g("pubDate") or g("updated") or g("published"), "summary": " ".join(summary.split())})
    return items
