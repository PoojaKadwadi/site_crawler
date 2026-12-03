"""URL normalisation, scope and classification helpers."""
import os
import re
from urllib.parse import parse_qsl, quote, urldefrag, urlencode, urljoin, urlparse, urlunparse

TRACKING_PARAMS = {
    "fbclid", "gclid", "dclid", "msclkid", "mc_cid", "mc_eid", "_ga", "_gl", "yclid", "igshid",
    "ref_src", "srsltid",
}
SESSION_PARAMS = {"sessionid", "session_id", "sid", "phpsessid", "jsessionid", "aspsessionid", "cfid", "cftoken"}

SKIP_EXTENSIONS = {
    ".jpg", ".jpeg", ".png", ".gif", ".webp", ".svg", ".ico", ".bmp", ".tif", ".tiff", ".avif",
    ".mp4", ".mp3", ".webm", ".mov", ".avi", ".wav", ".ogg", ".m4a", ".flac",
    ".pdf", ".zip", ".rar", ".7z", ".gz", ".tar", ".tgz", ".dmg", ".exe", ".msi", ".apk", ".iso",
    ".css", ".js", ".mjs", ".json", ".xml", ".txt", ".csv", ".rss", ".atom",
    ".xls", ".xlsx", ".doc", ".docx", ".ppt", ".pptx", ".odt",
    ".woff", ".woff2", ".ttf", ".eot", ".otf",
}
IMAGE_EXT = {".jpg", ".jpeg", ".png", ".gif", ".webp", ".svg", ".ico", ".bmp", ".avif", ".tif", ".tiff"}
DOC_EXT = {".pdf", ".doc", ".docx", ".xls", ".xlsx", ".ppt", ".pptx", ".odt", ".csv", ".txt"}


def normalize_url(url, base=None, param_mode="strip_tracking"):
    """Canonical absolute http(s) URL or None.

    param_mode: 'keep' | 'strip_tracking' (utm_*, click ids, session ids) | 'strip_all'
    """
    try:
        url = (url or "").strip()
        if base:
            url = urljoin(base, url)
        url, _ = urldefrag(url)
        p = urlparse(url)
        scheme = p.scheme.lower()
        if scheme not in ("http", "https"):
            return None
        host = (p.hostname or "").lower().rstrip(".")
        if not host:
            return None
        port = p.port
    except ValueError:
        return None
    netloc = f"[{host}]" if ":" in host else host
    if port and not ((scheme == "http" and port == 80) or (scheme == "https" and port == 443)):
        netloc += f":{port}"
    path = quote(p.path or "/", safe="/%:@!$&'()*+,;=-._~")
    params = p.params
    if params.lower().startswith("jsessionid"):
        params = ""
    if param_mode == "strip_all":
        query = ""
    else:
        pairs = parse_qsl(p.query, keep_blank_values=True)
        if param_mode != "keep":
            pairs = [(k, v) for k, v in pairs if not is_tracking_param(k)]
        query = urlencode(sorted(pairs), doseq=True)
    return urlunparse((scheme, netloc, path, params, query, ""))


_HOST_RE = re.compile(r"^(?=.{1,253}$)([a-z0-9]([a-z0-9-]{0,61}[a-z0-9])?)(\.[a-z0-9]([a-z0-9-]{0,61}[a-z0-9])?)*$", re.I)


def valid_host(host):
    """True for DNS names (incl. IDN punycode), IPv4 and IPv6 literals."""
    host = (host or "").strip("[]")
    if not host:
        return False
    if ":" in host:
        try:
            import ipaddress
            ipaddress.IPv6Address(host)
            return True
        except ValueError:
            return False
    try:
        host = host.encode("idna").decode("ascii")
    except UnicodeError:
        return False
    return bool(_HOST_RE.match(host))


def is_tracking_param(name):
    n = name.lower()
    return n.startswith("utm_") or n in TRACKING_PARAMS or n in SESSION_PARAMS


def site_key(host):
    host = (host or "").lower()
    return host[4:] if host.startswith("www.") else host


def dedup_key(url):
    """Same page regardless of http/https and www."""
    p = urlparse(url)
    return urlunparse(("", site_key(p.netloc), p.path, p.params, p.query, ""))


def extension(url):
    return os.path.splitext(urlparse(url).path)[1].lower()


def has_skip_extension(url):
    return extension(url) in SKIP_EXTENSIONS


def asset_type(url):
    ext = extension(url)
    if ext in IMAGE_EXT:
        return "image"
    if ext in DOC_EXT:
        return "document"
    if ext in (".css",):
        return "stylesheet"
    if ext in (".js", ".mjs"):
        return "script"
    return "other"


def url_depth(url):
    return len([s for s in urlparse(url).path.split("/") if s])


def url_structure_problems(url):
    """Observations about the URL string itself (not ranking errors)."""
    p = urlparse(url)
    probs = []
    if re.search(r"[A-Z]", p.path):
        probs.append("contains uppercase letters")
    if "_" in p.path:
        probs.append("uses underscores instead of hyphens")
    if "%20" in p.path:
        probs.append("contains encoded spaces")
    if len(url) > 115:
        probs.append(f"is long ({len(url)} characters)")
    if "//" in p.path:
        probs.append("contains a double slash")
    return probs
