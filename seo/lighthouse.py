"""Local speed test: Google Lighthouse run on this computer. No API key, no quota.

Requirements: Node.js 18+ (nodejs.org) and a Chromium browser (Google Chrome, Microsoft Edge, or the Chromium
installed by Playwright). Lighthouse is installed once into <app>/tools via npm.

Security: node.exe is executed directly with an argument list (never through a shell, npm.cmd or npx.cmd), so a
URL can't inject commands; URLs are normalised to http(s) first and can't start with '-'.
"""
import json
import os
import re
import shutil
import subprocess
import sys
import threading

from .urls import normalize_url

APP_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TOOLS_DIR = os.path.join(APP_DIR, "tools")
LH_CLI = os.path.join(TOOLS_DIR, "node_modules", "lighthouse", "cli", "index.js")
LH_VERSION = "12"
_run_lock = threading.Lock()
_install = {"state": "idle", "log": "", "error": ""}
_chrome_cache = {}


def _node():
    return shutil.which("node") or shutil.which("node.exe")


def node_version():
    n = _node()
    if not n:
        return None
    try:
        out = subprocess.run([n, "--version"], capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=15).stdout.strip()
        m = re.match(r"v(\d+)\.(\d+)", out)
        return (int(m.group(1)), int(m.group(2)), out) if m else None
    except (OSError, subprocess.SubprocessError):
        return None


def _npm_cli():
    """npm's JavaScript entry point next to node, so npm can run via node.exe (no npm.cmd)."""
    n = _node()
    if not n:
        return None
    base = os.path.dirname(os.path.realpath(n))
    for cand in (os.path.join(base, "node_modules", "npm", "bin", "npm-cli.js"),
                 os.path.join(base, "..", "lib", "node_modules", "npm", "bin", "npm-cli.js"),
                 os.path.join(base, "..", "node_modules", "npm", "bin", "npm-cli.js")):
        if os.path.isfile(cand):
            return os.path.normpath(cand)
    return None


def chrome_path():
    if "path" in _chrome_cache:
        return _chrome_cache["path"]
    found = os.environ.get("CHROME_PATH") if os.environ.get("CHROME_PATH") and os.path.isfile(os.environ["CHROME_PATH"]) else None
    if not found:
        pf = [os.environ.get(k, "") for k in ("PROGRAMFILES", "PROGRAMFILES(X86)", "LOCALAPPDATA")]
        cands = [os.path.join(p, *rest) for p in pf if p for rest in
                 (("Google", "Chrome", "Application", "chrome.exe"), ("Microsoft", "Edge", "Application", "msedge.exe"))]
        cands += ["/Applications/Google Chrome.app/Contents/MacOS/Google Chrome", "/usr/bin/google-chrome", "/usr/bin/chromium",
                  "/usr/bin/chromium-browser"]
        found = next((c for c in cands if os.path.isfile(c)), None)
    if not found:
        try:  # the Chromium that Playwright installed
            from playwright.sync_api import sync_playwright
            with sync_playwright() as p:
                ep = p.chromium.executable_path
                found = ep if ep and os.path.isfile(ep) else None
        except Exception:
            found = None
    _chrome_cache["path"] = found
    return found


AXE_VERSION = "4"


def axe_path():
    p = os.path.join(TOOLS_DIR, "node_modules", "axe-core", "axe.min.js")
    return p if os.path.isfile(p) else None


def axe_version():
    try:
        with open(os.path.join(TOOLS_DIR, "node_modules", "axe-core", "package.json"), encoding="utf-8") as f:
            return json.load(f).get("version")
    except (OSError, ValueError):
        return None


def dictionary_version():
    try:
        with open(os.path.join(TOOLS_DIR, "node_modules", "an-array-of-english-words", "package.json"), encoding="utf-8") as f:
            return json.load(f).get("version")
    except (OSError, ValueError):
        return None


def installed_version():
    pkg = os.path.join(TOOLS_DIR, "node_modules", "lighthouse", "package.json")
    try:
        with open(pkg, encoding="utf-8") as f:
            return json.load(f).get("version")
    except (OSError, ValueError):
        return None


def status():
    nv = node_version()
    lv = installed_version()
    ch = chrome_path()
    problems = []
    if not nv:
        problems.append("Node.js isn't installed. Install the LTS version from nodejs.org, then restart SiteCrawler.")
    elif nv[0] < 18:
        problems.append(f"Node.js {nv[2]} is too old; Lighthouse needs version 18 or newer.")
    if nv and (not lv or not axe_version()):
        problems.append("Lighthouse / axe-core aren't installed yet. Click 'Install local speed test'.")
    if not ch:
        problems.append("No Chrome/Edge/Chromium browser found. Install Google Chrome, or run: python -m playwright install chromium")
    return {"ready": bool(nv and nv[0] >= 18 and lv and ch), "node": nv[2] if nv else None, "lighthouse": lv, "axe": axe_version(), "dictionary": dictionary_version(),
            "chrome": ch, "problems": problems, "install": dict(_install)}


def install_async():
    """npm install lighthouse into <app>/tools, run via node.exe + npm-cli.js in a background thread."""
    if _install["state"] == "running":
        return status()
    nv, npm = node_version(), _npm_cli()
    if not nv or nv[0] < 18:
        raise ValueError("Install Node.js 18 or newer from nodejs.org first, then restart SiteCrawler.")
    if not npm:
        raise ValueError("Node.js was found but npm wasn't. Reinstall Node.js from nodejs.org (npm is included).")
    os.makedirs(TOOLS_DIR, exist_ok=True)
    pkg = os.path.join(TOOLS_DIR, "package.json")
    if not os.path.isfile(pkg):
        with open(pkg, "w", encoding="utf-8") as f:
            json.dump({"name": "sitecrawler-tools", "private": True}, f)
    _install.update(state="running", log="Downloading Lighthouse (about 1–2 minutes)…", error="")

    def run():
        try:
            r = subprocess.run([_node(), npm, "install", "--no-audit", "--no-fund", "--loglevel=error", f"lighthouse@{LH_VERSION}", f"axe-core@{AXE_VERSION}", "an-array-of-english-words@2"],
                               cwd=TOOLS_DIR, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=900)
            if r.returncode == 0 and installed_version():
                _install.update(state="done", log=f"Lighthouse {installed_version()}, axe-core {axe_version()} and the English word list installed.")
            else:
                _install.update(state="failed", error=(r.stderr or r.stdout or "npm install failed")[-800:])
        except Exception as e:
            _install.update(state="failed", error=f"{type(e).__name__}: {e}")
    threading.Thread(target=run, daemon=True).start()
    return status()


def run_local(url, strategy="mobile", timeout=240):
    """Run Lighthouse and return the parsed result in the same shape as the PageSpeed parser."""
    from .pagespeed import parse_result
    st = status()
    if not st["ready"]:
        return {"error": " ".join(st["problems"]) or "The local speed test isn't ready.", "url": url, "strategy": strategy, "engine": "local"}
    n = normalize_url(url, param_mode="keep")
    if not n or n.startswith("-"):
        return {"error": "Enter a full http(s) URL.", "url": url, "strategy": strategy, "engine": "local"}
    args = [_node(), LH_CLI, n, "--output=json", "--output-path=stdout", "--quiet", "--max-wait-for-load=45000",
            "--only-categories=performance,accessibility,best-practices,seo",
            "--chrome-flags=--headless=new --no-sandbox --disable-gpu --disable-dev-shm-usage"]
    if strategy == "desktop":
        args.append("--preset=desktop")
    env = dict(os.environ, CHROME_PATH=st["chrome"])
    with _run_lock:  # one test at a time: parallel Chrome runs distort timings
        try:
            r = subprocess.run(args, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=timeout, env=env, cwd=TOOLS_DIR)
        except subprocess.TimeoutExpired:
            return {"error": f"The speed test took longer than {timeout} seconds and was stopped.", "url": url, "strategy": strategy, "engine": "local"}
        except OSError as e:
            return {"error": f"Couldn't start Lighthouse: {e}", "url": url, "strategy": strategy, "engine": "local"}
    stdout = r.stdout or ""
    try:
        lhr = json.loads(stdout[stdout.index("{"):]) if "{" in stdout else None
    except ValueError:
        lhr = None
    if not lhr or "categories" not in lhr:
        err = (r.stderr or "").strip().splitlines()
        return {"error": "Lighthouse couldn't test this page. " + (err[-1][:300] if err else f"Exit code {r.returncode}"),
                "url": url, "strategy": strategy, "engine": "local"}
    if lhr.get("runtimeError", {}).get("code") not in (None, "NO_ERROR"):
        return {"error": f"Lighthouse: {lhr['runtimeError'].get('message', lhr['runtimeError'].get('code'))}", "url": url,
                "strategy": strategy, "engine": "local"}
    out = parse_result({"lighthouseResult": lhr}, url, strategy)
    out.update(engine="local", source=f"Lighthouse {lhr.get('lighthouseVersion', '')} run on this computer (lab data only)",
               field_url=None, field_origin=None)
    return out
