"""SQLite persistence (stdlib). One shared connection guarded by a lock; WAL mode for concurrent reads."""
import json
import os
import sqlite3
import threading
import time

SCHEMA_VERSION = 4

SCHEMA = """
CREATE TABLE IF NOT EXISTS meta(key TEXT PRIMARY KEY, value TEXT);
CREATE TABLE IF NOT EXISTS settings(key TEXT PRIMARY KEY, value TEXT);
CREATE TABLE IF NOT EXISTS projects(
  id INTEGER PRIMARY KEY, name TEXT NOT NULL, url TEXT NOT NULL, description TEXT DEFAULT '',
  country TEXT DEFAULT '', city TEXT DEFAULT '', language TEXT DEFAULT '', search_engine TEXT DEFAULT 'google',
  industry TEXT DEFAULT '', competitors TEXT DEFAULT '[]', keywords TEXT DEFAULT '[]', brand_terms TEXT DEFAULT '[]',
  crawl_config TEXT DEFAULT '{}', schedule TEXT DEFAULT 'none', alert_config TEXT DEFAULT '{}',
  ownership_confirmed INTEGER DEFAULT 0, created_at REAL, last_scheduled_at REAL);
CREATE TABLE IF NOT EXISTS crawls(
  id INTEGER PRIMARY KEY, project_id INTEGER NOT NULL, kind TEXT DEFAULT 'site', target_url TEXT,
  started_at REAL, finished_at REAL, state TEXT, config TEXT, stats TEXT, scores TEXT, meta TEXT, log TEXT,
  trigger TEXT DEFAULT 'manual');
CREATE INDEX IF NOT EXISTS crawls_project ON crawls(project_id, id);
CREATE TABLE IF NOT EXISTS pages(
  id INTEGER PRIMARY KEY, crawl_id INTEGER NOT NULL, url TEXT NOT NULL, kind TEXT, status INTEGER, depth INTEGER,
  category TEXT, title TEXT, word_count INTEGER, response_ms INTEGER, inlinks INTEGER DEFAULT 0,
  in_sitemap INTEGER DEFAULT 0, score INTEGER, scores TEXT, schema_result TEXT, data TEXT, text TEXT);
CREATE INDEX IF NOT EXISTS pages_crawl ON pages(crawl_id, kind);
CREATE UNIQUE INDEX IF NOT EXISTS pages_crawl_url ON pages(crawl_id, url, kind);
CREATE TABLE IF NOT EXISTS links(
  crawl_id INTEGER NOT NULL, source TEXT, target TEXT, anchor TEXT, nofollow INTEGER, internal INTEGER, tag TEXT);
CREATE INDEX IF NOT EXISTS links_crawl_target ON links(crawl_id, target);
CREATE INDEX IF NOT EXISTS links_crawl_source ON links(crawl_id, source);
CREATE TABLE IF NOT EXISTS issues(
  id INTEGER PRIMARY KEY, project_id INTEGER NOT NULL, fingerprint TEXT NOT NULL, url TEXT, category TEXT, code TEXT,
  name TEXT, description TEXT, severity TEXT, evidence TEXT, fix TEXT, first_detected REAL, last_detected REAL,
  first_crawl_id INTEGER, last_crawl_id INTEGER, status TEXT DEFAULT 'open', assignee TEXT DEFAULT '',
  notes TEXT DEFAULT '', history TEXT DEFAULT '[]', UNIQUE(project_id, fingerprint));
CREATE INDEX IF NOT EXISTS issues_project ON issues(project_id, status, severity);
CREATE TABLE IF NOT EXISTS page_overrides(project_id INTEGER, url TEXT, category TEXT, PRIMARY KEY(project_id, url));
CREATE TABLE IF NOT EXISTS keywords(
  id INTEGER PRIMARY KEY, project_id INTEGER NOT NULL, keyword TEXT NOT NULL, source TEXT, intent TEXT,
  intent_reason TEXT, types TEXT DEFAULT '[]', search_volume INTEGER, volume_source TEXT, cpc REAL,
  difficulty REAL, mapped_url TEXT, cluster TEXT, tags TEXT DEFAULT '[]', list_name TEXT DEFAULT '',
  favorite INTEGER DEFAULT 0, created_at REAL, updated_at REAL, history TEXT DEFAULT '[]',
  UNIQUE(project_id, keyword));
CREATE TABLE IF NOT EXISTS pagespeed(
  id INTEGER PRIMARY KEY, project_id INTEGER, url TEXT, strategy TEXT, fetched_at REAL, data TEXT);
CREATE TABLE IF NOT EXISTS alerts(
  id INTEGER PRIMARY KEY, project_id INTEGER, crawl_id INTEGER, type TEXT, severity TEXT, message TEXT,
  data TEXT, created_at REAL, read INTEGER DEFAULT 0);
CREATE TABLE IF NOT EXISTS audit_log(id INTEGER PRIMARY KEY, at REAL, action TEXT, detail TEXT);
"""

JSON_FIELDS = {"competitors", "keywords", "brand_terms", "crawl_config", "alert_config", "config", "stats", "scores",
               "meta", "data", "evidence", "history", "types", "tags", "schema_result"}


class DB:
    def __init__(self, path):
        os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
        self.path = path
        self.conn = sqlite3.connect(path, check_same_thread=False, timeout=30)
        self.conn.row_factory = sqlite3.Row
        self.lock = threading.RLock()
        with self.lock:
            self.conn.execute("PRAGMA journal_mode=WAL")
            self.conn.execute("PRAGMA synchronous=NORMAL")
            self.conn.execute("PRAGMA foreign_keys=ON")
            self.conn.executescript(SCHEMA)
            cols = {r[1] for r in self.conn.execute("PRAGMA table_info(pages)")}
            if "link_score" not in cols:  # migration: added with Link Score
                self.conn.execute("ALTER TABLE pages ADD COLUMN link_score INTEGER")
            if "segment" not in cols:  # migration: custom segments
                self.conn.execute("ALTER TABLE pages ADD COLUMN segment TEXT")
            for col in ("html_gz", "rendered_gz"):  # migration: stored source for "view source"
                if col not in cols:
                    self.conn.execute(f"ALTER TABLE pages ADD COLUMN {col} BLOB")
            lcols = {r[1] for r in self.conn.execute("PRAGMA table_info(links)")}
            if "position" not in lcols:  # migration: link position (navigation / content / footer…)
                self.conn.execute("ALTER TABLE links ADD COLUMN position TEXT")
            self.conn.execute("INSERT OR REPLACE INTO meta(key, value) VALUES('schema_version', ?)", (str(SCHEMA_VERSION),))
            self.conn.commit()

    @staticmethod
    def _row(r):
        if r is None:
            return None
        d = dict(r)
        for k in JSON_FIELDS & d.keys():
            if isinstance(d[k], str):
                try:
                    d[k] = json.loads(d[k])
                except ValueError:
                    pass
        return d

    def query(self, sql, args=()):
        with self.lock:
            return [self._row(r) for r in self.conn.execute(sql, args).fetchall()]

    def one(self, sql, args=()):
        with self.lock:
            return self._row(self.conn.execute(sql, args).fetchone())

    def scalar(self, sql, args=()):
        with self.lock:
            r = self.conn.execute(sql, args).fetchone()
            return r[0] if r else None

    def execute(self, sql, args=()):
        with self.lock:
            cur = self.conn.execute(sql, args)
            self.conn.commit()
            return cur.lastrowid

    def executemany(self, sql, rows):
        with self.lock:
            self.conn.executemany(sql, rows)
            self.conn.commit()

    def transaction(self):
        return _Tx(self)

    def log(self, action, detail=""):
        self.execute("INSERT INTO audit_log(at, action, detail) VALUES(?,?,?)", (time.time(), action, detail[:2000]))

    # settings
    def get_setting(self, key, default=None):
        v = self.scalar("SELECT value FROM settings WHERE key=?", (key,))
        return json.loads(v) if v is not None else default

    def set_setting(self, key, value):
        self.execute("INSERT OR REPLACE INTO settings(key, value) VALUES(?,?)", (key, json.dumps(value)))


class _Tx:
    def __init__(self, db):
        self.db = db

    def __enter__(self):
        self.db.lock.acquire()
        self.db.conn.execute("BEGIN")
        return self.db.conn

    def __exit__(self, exc_type, *a):
        try:
            if exc_type:
                self.db.conn.rollback()
            else:
                self.db.conn.commit()
        finally:
            self.db.lock.release()


def dumps(v):
    return json.dumps(v, ensure_ascii=False, default=str)
