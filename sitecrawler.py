#!/usr/bin/env python3
"""SiteCrawler: website crawler and SEO audit platform (local, free, no dependencies).

  python sitecrawler.py                    open the web app at http://127.0.0.1:8765
  python sitecrawler.py https://site.com   crawl + audit from the terminal, write a report folder
  python sitecrawler.py --help             all options
"""
import argparse
import os
import sys
import threading
import time
import webbrowser

if sys.version_info < (3, 9):
    sys.exit("SiteCrawler needs Python 3.9 or newer.")
import sqlite3  # noqa: E402
if sqlite3.sqlite_version_info < (3, 30):
    sys.exit(f"SiteCrawler needs SQLite 3.30+ (yours: {sqlite3.sqlite_version}). Install a newer Python from python.org.")

from seo.db import DB
from seo.reports import build_report
from seo.server import serve
from seo.service import Service
from seo.urls import normalize_url, site_key
from urllib.parse import urlparse

HERE = os.path.dirname(os.path.abspath(__file__))


def main():
    ap = argparse.ArgumentParser(description="Website crawler and SEO audit. Run with no URL to open the web app.")
    ap.add_argument("url", nargs="?", help="Website to crawl and audit, e.g. https://example.com")
    ap.add_argument("--port", type=int, default=int(os.environ.get("PORT") or 8765), help="Web app port (default: $PORT if set, else 8765)")
    ap.add_argument("--host", default="127.0.0.1", help="Address to listen on (default 127.0.0.1; 0.0.0.0 only behind a reverse proxy in server mode)")
    ap.add_argument("--hash-password", action="store_true", help="Print a password hash for SITECRAWLER_PASSWORD_HASH and exit")
    ap.add_argument("--no-browser", action="store_true", help="Don't open the browser automatically")
    ap.add_argument("--db", default=os.path.join(HERE, "data", "sitecrawler.db"), help="Database file")
    ap.add_argument("--max-pages", type=int, default=5000)
    ap.add_argument("--max-depth", type=int, default=50)
    ap.add_argument("--workers", type=int, default=8)
    ap.add_argument("--delay", type=float, default=0.0)
    ap.add_argument("--timeout", type=float, default=15)
    ap.add_argument("--ignore-robots", action="store_true", help="Ignore robots.txt (only for sites you own)")
    ap.add_argument("--no-sitemap", action="store_true")
    ap.add_argument("--include-subdomains", action="store_true")
    ap.add_argument("--check-external", action="store_true")
    ap.add_argument("--render-js", action="store_true", help="Render pages with Playwright (if installed)")
    ap.add_argument("--allow-private", action="store_true", help="Allow crawling localhost/private IPs (e.g. a dev site)")
    ap.add_argument("--insecure", action="store_true", help="Skip TLS certificate verification")
    ap.add_argument("-o", "--output", help="Report folder for CLI mode (default report-<domain>)")
    ap.add_argument("--list", metavar="FILE", help="List mode: check only the URLs in FILE (one per line)")
    ap.add_argument("--fail-on-critical", type=int, metavar="N", help="Exit with code 2 if there are more than N critical issues (for CI)")
    ap.add_argument("--fail-on-warning", type=int, metavar="N", help="Exit with code 2 if there are more than N warnings (for CI)")
    ap.add_argument("--fail-below-score", type=int, metavar="S", help="Exit with code 2 if the overall score is below S (for CI)")
    args = ap.parse_args()

    if args.hash_password:
        import getpass
        from seo.auth import hash_password
        pw = getpass.getpass("New password (12+ characters): ")
        if len(pw) < 12 or pw != getpass.getpass("Repeat it: "):
            sys.exit("Passwords must match and be at least 12 characters.")
        print(hash_password(pw))
        return

    from seo.auth import ServerMode
    mode = ServerMode()  # exits with a clear message if server mode is misconfigured
    if args.host not in ("127.0.0.1", "localhost", "::1") and not mode.enabled:
        sys.exit("Refusing to listen on a public address without server mode. Set SITECRAWLER_PUBLIC_URL and SITECRAWLER_PASSWORD (see DEPLOY.md).")

    db = DB(args.db)
    svc = Service(db)

    if not args.url:
        server = serve(svc, args.port, args.host)
        svc.start_scheduler()
        url = mode.public_url if mode.enabled else f"http://127.0.0.1:{args.port}"
        print(f"SiteCrawler running at {url}" + (f" (server mode, listening on {args.host}:{args.port}, login required)" if mode.enabled else "")
              + f"  (Ctrl+C to stop)\nData: {os.path.abspath(args.db)}", flush=True)
        if not args.no_browser and not mode.enabled:
            threading.Timer(0.8, lambda: webbrowser.open(url)).start()
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            print("\nStopping...")
            for c in list(svc.running.values()):
                c.stop()
            server.server_close()
        return

    target = args.url if "://" in args.url else "https://" + args.url
    norm = normalize_url(target)
    if not norm:
        sys.exit(f"Not a valid URL: {args.url}")
    host = site_key(urlparse(norm).hostname)
    existing = [p for p in svc.list_projects() if site_key(urlparse(p["url"]).hostname) == host]
    project = existing[0] if existing else svc.create_project({"url": norm, "name": host})
    cfg = {"max_pages": args.max_pages, "max_depth": args.max_depth, "workers": args.workers, "delay": args.delay,
           "timeout": args.timeout, "respect_robots": not args.ignore_robots, "use_sitemaps": not args.no_sitemap,
           "include_subdomains": args.include_subdomains, "check_external": args.check_external,
           "render_js": args.render_js, "verify_ssl": not args.insecure}
    if args.list:
        with open(args.list, encoding="utf-8") as fh:
            urls = [ln.strip() for ln in fh if ln.strip() and not ln.startswith("#")]
        cid = svc.start_crawl(project["id"], {"extra_urls": urls}, kind="list", allow_private=args.allow_private or None)
    else:
        cid = svc.start_crawl(project["id"], cfg, allow_private=args.allow_private or None)
    print(f"Project #{project['id']} ({project['name']}), crawl #{cid}")
    last = 0
    try:
        while cid in svc.running or db.scalar("SELECT state FROM crawls WHERE id=?", (cid,)) in ("running", "analyzing"):
            c = svc.running.get(cid)
            if c:
                logs = c.logs[last:]
                last += len(logs)
                for l in logs:
                    print(l)
                s = c.stats()
                print(f"\r  {s['crawled']} crawled, {s['queued']} queued, {s['broken']} broken   ", end="", flush=True)
            time.sleep(1)
    except KeyboardInterrupt:
        print("\nStopping crawl, then analysing what was collected...")
        svc.stop_crawl(cid)
        while cid in svc.running:
            time.sleep(0.5)
    crawl = svc.crawl(cid)
    print("\n" + (crawl.get("log") or "").splitlines()[-1] if crawl.get("log") else "")
    out = args.output or f"report-{host}"
    os.makedirs(out, exist_ok=True)
    with open(os.path.join(out, "report.html"), "w", encoding="utf-8") as f:
        f.write(build_report(svc, cid))
    for what in (("redirects",) if args.list else ("pages", "issues", "links", "external")):
        with open(os.path.join(out, f"{what}.csv"), "w", encoding="utf-8", newline="") as f:
            f.write(svc.export_csv(cid, what))
    with open(os.path.join(out, "crawl.json"), "w", encoding="utf-8") as f:
        f.write(svc.export_json(cid))
    sc = crawl.get("scores") or {}
    meta = crawl.get("meta") or {}
    print(f"\nOverall health: {sc.get('overall')}  |  " + "  ".join(f"{k}: {v}" for k, v in sc.items() if k != "overall" and v is not None))
    print(f"Findings: {meta.get('issue_counts')}")
    print(f"Report: {os.path.abspath(os.path.join(out, 'report.html'))}")
    print("Open the web app (python sitecrawler.py) to browse issues, keywords and history for this project.")
    counts = meta.get("issue_counts") or {}
    failures = []
    if args.fail_on_critical is not None and counts.get("critical", 0) > args.fail_on_critical:
        failures.append(f"{counts.get('critical', 0)} critical issues (allowed {args.fail_on_critical})")
    if args.fail_on_warning is not None and counts.get("warning", 0) > args.fail_on_warning:
        failures.append(f"{counts.get('warning', 0)} warnings (allowed {args.fail_on_warning})")
    if args.fail_below_score is not None and (sc.get("overall") or 0) < args.fail_below_score:
        failures.append(f"overall score {sc.get('overall')} (minimum {args.fail_below_score})")
    if failures:
        print("CI CHECK FAILED: " + "; ".join(failures))
        sys.exit(2)
    if crawl.get("state") == "failed":
        sys.exit(1)


if __name__ == "__main__":
    main()
