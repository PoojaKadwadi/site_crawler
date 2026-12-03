"""Email via SMTP (standard library). Works with Gmail (app password), Outlook/Microsoft 365, Zoho or any SMTP host.

Security: the password is only sent over TLS (STARTTLS or SSL). Plain, unencrypted SMTP is allowed only to a server on
this computer (localhost). Addresses are validated so they can't inject extra headers. The password is stored in
SiteCrawler's local database and is never returned to the browser."""
import re
import smtplib
import ssl
from email.message import EmailMessage
from email.utils import formatdate, make_msgid

EMAIL_RE = re.compile(r"^[^@\s<>,;\"\r\n]+@[^@\s<>,;\"\r\n]+\.[^@\s<>,;\"\r\n]+$")
LOCAL_HOSTS = {"localhost", "127.0.0.1", "::1"}


class MailError(ValueError):
    pass


def parse_addresses(v):
    items = [x.strip() for x in re.split(r"[,;\n]", v or "") if x.strip()]
    bad = [x for x in items if not EMAIL_RE.match(x)]
    if bad:
        raise MailError("Not a valid email address: " + ", ".join(bad[:3]))
    return items[:20]


def validate_settings(cfg):
    host = (cfg.get("host") or "").strip()
    if not host or re.search(r"[\s/]", host):
        raise MailError("Enter the SMTP server name, e.g. smtp.gmail.com")
    sec = cfg.get("security") or "starttls"
    if sec not in ("starttls", "ssl", "none"):
        raise MailError("Security must be STARTTLS, SSL or none")
    if sec == "none" and host.lower() not in LOCAL_HOSTS:
        raise MailError("Unencrypted SMTP is only allowed to a mail server on this computer. Use STARTTLS (port 587) or SSL (port 465).")
    port = int(cfg.get("port") or (465 if sec == "ssl" else 587 if sec == "starttls" else 25))
    if not 1 <= port <= 65535:
        raise MailError("Port must be between 1 and 65535")
    sender = (cfg.get("from_addr") or cfg.get("username") or "").strip()
    if not EMAIL_RE.match(sender):
        raise MailError("Enter the From address")
    return {"host": host, "port": port, "security": sec, "username": (cfg.get("username") or "").strip(),
            "password": cfg.get("password") or "", "from_addr": sender, "default_to": cfg.get("default_to") or ""}


def send(cfg, to, subject, text, html=None, attachments=()):
    cfg = validate_settings(cfg)
    rcpts = parse_addresses(to if isinstance(to, str) else ", ".join(to))
    if not rcpts:
        raise MailError("Add at least one recipient")
    msg = EmailMessage()
    msg["From"] = cfg["from_addr"]
    msg["To"] = ", ".join(rcpts)
    msg["Subject"] = re.sub(r"[\r\n]+", " ", subject)[:200]
    msg["Date"] = formatdate(localtime=True)
    msg["Message-ID"] = make_msgid(domain="sitecrawler.local")
    msg.set_content(text)
    if html:
        msg.add_alternative(html, subtype="html")
    for name, data, mime in attachments:
        maintype, _, subtype = mime.partition("/")
        msg.add_attachment(data, maintype=maintype, subtype=subtype or "octet-stream", filename=name)
    ctx = ssl.create_default_context()
    try:
        if cfg["security"] == "ssl":
            server = smtplib.SMTP_SSL(cfg["host"], cfg["port"], timeout=25, context=ctx)
        else:
            server = smtplib.SMTP(cfg["host"], cfg["port"], timeout=25)
        with server:
            server.ehlo()
            if cfg["security"] == "starttls":
                server.starttls(context=ctx)
                server.ehlo()
            if cfg["username"] and cfg["password"]:
                server.login(cfg["username"], cfg["password"])
            server.send_message(msg)
    except smtplib.SMTPAuthenticationError:
        raise MailError("The mail server rejected the username or password. For Gmail, use an app password (Google Account → Security → App passwords).")
    except (smtplib.SMTPException, OSError, ssl.SSLError) as e:
        raise MailError(f"Couldn't send email: {type(e).__name__}: {e}")
    return {"to": rcpts}
