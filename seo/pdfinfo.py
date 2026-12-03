"""PDF details for SEO: title, author, page count, extractable text (words) and links.
Uses pypdf when installed (pip install pypdf); otherwise a basic built-in reader that finds the title, page count and links."""
import io
import re


def read_pdf(data):
    if not data or not data.startswith(b"%PDF"):
        return {"error": "Not a PDF file"}
    try:
        import pypdf
    except ImportError:
        pypdf = None
    if pypdf:
        try:
            r = pypdf.PdfReader(io.BytesIO(data))
            meta = r.metadata or {}
            text, links = [], []
            for i, page in enumerate(r.pages[:200]):
                if i < 60:
                    try:
                        text.append(page.extract_text() or "")
                    except Exception:
                        pass
                for annot in (page.get("/Annots") or [])[:200]:
                    try:
                        a = annot.get_object().get("/A")
                        if a and a.get("/URI"):
                            links.append(str(a["/URI"]))
                    except Exception:
                        continue
            words = len(re.findall(r"\w+", " ".join(text)))
            return {"engine": "pypdf", "title": str(meta.get("/Title") or "").strip()[:300], "author": str(meta.get("/Author") or "").strip()[:200],
                    "pages": len(r.pages), "words": words, "links": list(dict.fromkeys(links))[:300], "encrypted": bool(r.is_encrypted)}
        except Exception as e:
            basic = _basic(data)
            basic["note"] = f"pypdf couldn't read it fully ({type(e).__name__}); basic details only"
            return basic
    return _basic(data)


def _pdf_string(raw):
    """Decode a PDF literal string: \\ddd octal, \\n \\r \\t \\b \\f, escaped ( ) \\, and UTF-16BE with BOM."""
    out, i = bytearray(), 0
    esc = {b"n": b"\n", b"r": b"\r", b"t": b"\t", b"b": b"\b", b"f": b"\f", b"(": b"(", b")": b")", b"\\": b"\\"}
    while i < len(raw):
        c = raw[i:i + 1]
        if c == b"\\" and i + 1 < len(raw):
            nxt = raw[i + 1:i + 2]
            m = re.match(rb"[0-7]{1,3}", raw[i + 1:i + 4])
            if m:
                out.append(int(m.group(0), 8) & 0xFF)
                i += 1 + len(m.group(0))
                continue
            out += esc.get(nxt, nxt)
            i += 2
            continue
        out += c
        i += 1
    b = bytes(out)
    return b[2:].decode("utf-16-be", "ignore") if b.startswith(b"\xfe\xff") else b.decode("latin-1", "ignore")


def _basic(data):
    head = data[:4_000_000]
    title = ""
    m = re.search(rb"/Title\s*\((.*?)(?<!\\)\)", head, re.S)
    if m:
        title = _pdf_string(m.group(1))
    pages = len(re.findall(rb"/Type\s*/Page(?![a-zA-Z])", head))
    links = [_pdf_string(u) for u in re.findall(rb"/URI\s*\((.*?)(?<!\\)\)", head)]
    return {"engine": "basic", "title": title.strip()[:300], "author": "", "pages": pages, "words": None,
            "links": list(dict.fromkeys(links))[:300], "note": "Install pypdf (pip install pypdf) for text and word counts."}
