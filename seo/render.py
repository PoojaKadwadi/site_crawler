"""Optional JavaScript rendering with Playwright (pip install playwright && playwright install chromium).

Playwright's sync API objects belong to the thread that created them, so a single dedicated
thread owns the browser and serves render requests from a queue.
"""
import queue
import threading
from concurrent.futures import Future

_lock = threading.Lock()


def playwright_status():
    try:
        import playwright.sync_api  # noqa: F401
        return True, "installed"
    except Exception:
        return False, "Playwright not installed. Run: pip install playwright && playwright install chromium"


class Renderer:
    def __init__(self):
        self._q = queue.Queue()
        self._ready = Future()
        self._t = threading.Thread(target=self._loop, daemon=True)
        self._t.start()
        self._ready.result(timeout=60)  # raises if the browser could not start

    def _loop(self):
        try:
            from playwright.sync_api import sync_playwright
            pw = sync_playwright().start()
            browser = pw.chromium.launch(headless=True, args=["--disable-dev-shm-usage"])  # small /dev/shm on hosted containers
        except Exception as e:
            self._ready.set_exception(RuntimeError(f"Could not start Chromium: {e}"))
            return
        self._ready.set_result(True)
        while True:
            item = self._q.get()
            if item is None:
                break
            url, mobile, timeout, fut, auth, extras = item
            extras = extras or {}
            ctx = None
            try:
                ctx = browser.new_context(
                    viewport={"width": 390, "height": 844} if mobile else {"width": 1366, "height": 900},
                    is_mobile=mobile, bypass_csp=bool(extras.get("axe_js") or extras.get("custom_js")))
                page = ctx.new_page()
                if auth:
                    if auth.get("cookies"):
                        try:
                            ctx.add_cookies(auth["cookies"])
                        except Exception:
                            pass
                    if auth.get("headers"):
                        from urllib.parse import urlparse as _up

                        def in_scope(u, a=auth):
                            h = (_up(u).hostname or "").lower()
                            h = h[4:] if h.startswith("www.") else h
                            return h == a["root_key"] or (a["subdomains"] and h.endswith("." + a["root_key"]))

                        def add_headers(route, request, a=auth):
                            if in_scope(request.url):  # never send credentials to third-party hosts
                                route.continue_(headers={**request.headers, **a["headers"]})
                            else:
                                route.continue_()
                        page.route("**/*", add_headers)
                diag = {"console_errors": [], "page_errors": [], "failed_requests": []}
                page.on("console", lambda m: m.type == "error" and len(diag["console_errors"]) < 30
                        and diag["console_errors"].append(m.text[:300]))
                page.on("pageerror", lambda e: len(diag["page_errors"]) < 30 and diag["page_errors"].append(str(e)[:300]))
                page.on("requestfailed", lambda r: len(diag["failed_requests"]) < 30 and diag["failed_requests"].append(
                    f"{r.method} {r.url[:200]} ({r.failure or 'failed'})"))
                resp = page.goto(url, wait_until="networkidle", timeout=int(timeout * 1000))
                diag["status"] = resp.status if resp else None
                diag["final_url"] = page.url
                diag["html"] = page.content()
                _extras(page, extras, diag)
                fut.set_result(diag)
            except Exception as e:
                fut.set_exception(e)
            finally:
                if ctx:
                    try:
                        ctx.close()
                    except Exception:
                        pass
        try:
            browser.close()
            pw.stop()
        except Exception:
            pass

    def render(self, url, mobile=False, timeout=20, auth=None, extras=None):
        """Returns {html, status, final_url, console_errors, page_errors, failed_requests} plus optional
        axe, mobile, custom_js and screenshot results (see _extras)."""
        fut = Future()
        self._q.put((url, mobile, max(5, float(timeout)), fut, auth, extras))
        return fut.result(timeout=float(timeout) + 90)

    def close(self):
        self._q.put(None)


def get_renderer():
    ok, why = playwright_status()
    if not ok:
        return None, why
    try:
        return Renderer(), ""
    except Exception as e:
        return None, str(e)


def render_check(url, mobile=False, timeout=20):
    """One-off comparison of raw vs rendered HTML for a single URL."""
    from .extract import extract
    from .http import Fetcher, decode_body
    r, why = get_renderer()
    if not r:
        return {"available": False, "error": why}
    try:
        raw = Fetcher(timeout=timeout).fetch(url, read="html")
        raw_html = decode_body(raw["body"], raw["content_type"]) if raw["body"] else ""
        diag = r.render(url, mobile=mobile, timeout=timeout)
    finally:
        r.close()
    a, b = extract(raw_html), extract(diag["html"])
    ra, rb = {l["href"] for l in a["links_raw"]}, {l["href"] for l in b["links_raw"]}
    return {
        "available": True, "url": url, "status": raw["status"],
        "raw": {"title": a["titles"][:1], "words": a["word_count"], "links": len(ra), "h1": [h["text"] for h in a["headings"] if h["level"] == 1]},
        "rendered": {"title": b["titles"][:1], "words": b["word_count"], "links": len(rb), "h1": [h["text"] for h in b["headings"] if h["level"] == 1]},
        "links_only_after_render": sorted(rb - ra)[:100],
        "words_only_after_render_sample": [w for w in dict.fromkeys(b["text"].lower().split())
                                           if w not in set(a["text"].lower().split())][:40],
        "js_dependent": b["word_count"] > a["word_count"] * 1.5 + 50 or len(rb - ra) > 3,
        "metadata_differences": metadata_diff(a, b),
        "console_errors": diag["console_errors"], "page_errors": diag["page_errors"], "failed_requests": diag["failed_requests"],
        "note": "Rendered with Playwright/Chromium. This is an independent browser, not Google's renderer.",
    }


def metadata_diff(raw, rendered):
    """Compare SEO metadata in raw HTML vs rendered DOM (extract() outputs)."""
    def pick(d):
        return {"title": (d["titles"] or [""])[0], "description": (d["meta_descriptions"] or [""])[0],
                "canonical": (d["canonicals_raw"] or [""])[0], "robots": ", ".join(d["meta_robots"]),
                "h1": " | ".join(h["text"] for h in d["headings"] if h["level"] == 1)}
    a, b = pick(raw), pick(rendered)
    return {k: {"raw": a[k], "rendered": b[k]} for k in a if (a[k] or "").strip() != (b[k] or "").strip()}



MOBILE_CHECK_JS = """() => {
  const vw = window.innerWidth;
  const sw = Math.max(document.documentElement.scrollWidth, document.body ? document.body.scrollWidth : 0);
  const visible = e => { const r = e.getBoundingClientRect(); return r.width > 0 && r.height > 0 && getComputedStyle(e).visibility !== 'hidden'; };
  const texts = [...document.querySelectorAll('p,li,td,dd,blockquote,span,a,label')].filter(e => visible(e) && (e.innerText || '').trim().length > 3).slice(0, 600);
  const small = texts.filter(e => parseFloat(getComputedStyle(e).fontSize) < 12);
  const inText = e => { const p = e.closest('p,li,td,dd,blockquote'); return p && p !== e && (p.innerText || '').length > (e.innerText || '').length + 10; };
  const targets = [...document.querySelectorAll('a[href],button,input:not([type=hidden]),select,textarea,[role=button]')].filter(visible).slice(0, 500);
  const tiny = targets.filter(e => { const r = e.getBoundingClientRect(); return (r.width < 24 || r.height < 24) && !inText(e); });
  const label = e => (e.innerText || e.value || e.getAttribute('aria-label') || e.getAttribute('href') || e.tagName).trim().slice(0, 50);
  const vh = window.innerHeight;
  const overlays = [...document.querySelectorAll('body *')].filter(e => { const cs = getComputedStyle(e);
    if (!['fixed', 'sticky'].includes(cs.position) || cs.display === 'none' || cs.visibility === 'hidden' || parseFloat(cs.opacity) < 0.3) return false;
    const r = e.getBoundingClientRect(); const w = Math.max(0, Math.min(r.right, vw) - Math.max(r.left, 0)), hh = Math.max(0, Math.min(r.bottom, vh) - Math.max(r.top, 0));
    return w * hh >= 0.4 * vw * vh; }).slice(0, 3);
  const overlay_samples = overlays.map(e => ((e.innerText || '').trim().replace(/\s+/g, ' ').slice(0, 80)) || e.tagName);
  return {viewport: vw, scroll_width: sw, horizontal_scroll: sw > vw + 5, interstitial: overlays.length > 0, interstitial_samples: overlay_samples, text_elements: texts.length, small_text: small.length,
          small_text_samples: small.slice(0, 5).map(e => (e.innerText || '').trim().slice(0, 60)),
          targets: targets.length, small_targets: tiny.length, small_target_samples: tiny.slice(0, 5).map(label)};
}"""

AXE_RUN_JS = """async () => {
  const r = await axe.run(document, {runOnly: {type: 'tag', values: ['wcag2a', 'wcag2aa', 'wcag21a', 'wcag21aa', 'wcag22aa']}, resultTypes: ['violations']});
  return r.violations.map(v => ({id: v.id, impact: v.impact, help: v.help, help_url: v.helpUrl, nodes: v.nodes.length,
                                 targets: v.nodes.slice(0, 3).map(n => [].concat(n.target).join(' ').slice(0, 120))}));
}"""


def _extras(page, extras, diag):
    """Optional in-browser checks. Each is isolated so a failure never breaks the page's crawl."""
    if extras.get("tech_js"):
        try:
            diag["js_tech"] = page.evaluate(extras["tech_js"])
        except Exception:
            pass
    if extras.get("mobile_checks"):
        try:
            diag["mobile"] = page.evaluate(MOBILE_CHECK_JS)
        except Exception as e:
            diag["mobile"] = {"error": str(e)[:200]}
    if extras.get("axe_js"):
        try:
            page.add_script_tag(content=extras["axe_js"])
            diag["axe"] = page.evaluate(AXE_RUN_JS)
        except Exception as e:
            diag["axe_error"] = str(e)[:200]
    for snip in extras.get("custom_js") or []:
        diag.setdefault("custom_js", {})
        try:
            code = snip["code"]
            val = page.evaluate("async () => { const run = async () => { " + code + " }; "
                                "return await Promise.race([run(), new Promise((_, rej) => setTimeout(() => rej(new Error('timed out after 5s')), 5000))]); }")
            if isinstance(val, (dict, list)):
                import json as _json
                vals = [_json.dumps(v, ensure_ascii=False)[:300] for v in (val if isinstance(val, list) else [val])][:10]
            elif val is None or val is False or val == "":
                vals = []
            else:
                vals = [str(val)[:300]]
            diag["custom_js"][snip["name"]] = {"type": "js", "match": bool(vals) and val is not False, "values": vals}
        except Exception as e:
            diag["custom_js"][snip["name"]] = {"type": "js", "match": False, "values": [], "error": str(e)[:200]}
    if extras.get("screenshot_path"):
        try:
            import os as _os
            _os.makedirs(_os.path.dirname(extras["screenshot_path"]), exist_ok=True)
            page.screenshot(path=extras["screenshot_path"], type="jpeg", quality=60, full_page=False)
            diag["screenshot"] = True
        except Exception as e:
            diag["screenshot_error"] = str(e)[:200]
