import hashlib
import html
import ipaddress
import json
import os
import re
import smtplib
import ssl
import time
from collections import deque
from datetime import datetime, timezone
from email.message import EmailMessage
from threading import Lock

from flask import Flask, abort, render_template, request, send_from_directory

app = Flask(__name__, static_folder=None, template_folder="site")
app.config["MAX_CONTENT_LENGTH"] = 24576
MAILBOX = "soporte@pmsconsulting.cl"
ORIGINS = {"https://gcphotel.net", "https://www.gcphotel.net"}
THEMES = ("enterprise", "premium", "connected")
PAGES = {"/": "enterprise", **{f"/{t}/": t for t in THEMES}}
FIELDS = {
    "first": ("First Name", 60, "text"),
    "last": ("Last Name", 60, "text"),
    "email": ("Business Email", 254, "email"),
    "company": ("Hotel / Company Name", 140, "text"),
    "job": ("Job Title", 100, "text"),
    "country": ("Country", 80, "text"),
    "phone": ("Phone Number", 32, "tel"),
    "properties": ("Number of Properties", 5, "number"),
}
MODULES = ("Guest Transportation", "Guest SMS", "Guest Letters", "Guest Folios",
           "Template Studio", "Guest Area", "Full GCP Platform")
REQUIRED = {"first", "last", "email", "company", "message"}


@app.after_request
def headers(response):
    response.headers["Content-Security-Policy"] = (
        "default-src 'self'; frame-ancestors 'none'; object-src 'none'; "
        "base-uri 'none'; form-action 'self'")
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    response.headers["Cache-Control"] = ("public, max-age=86400" if
        request.path.startswith("/assets/") and response.status_code == 200
        else "no-store" if request.path.startswith("/api/") else "no-cache")
    return response


@app.get("/")
@app.get("/<theme>/")
def home(theme="enterprise"):
    if theme not in THEMES:
        abort(404)
    return render_template("index.html", theme=theme, Title=theme.title(),
        robots="index,follow" if request.path == "/" else "noindex,follow",
        themes=THEMES, modules=MODULES, fields=FIELDS, required=REQUIRED)


@app.get("/<filename>")
def files(filename):
    if filename not in {"site.css", "contact.css", "site.js", "gcp-logo.svg"}:
        abort(404)
    return send_from_directory("site", filename)


@app.get("/assets/screenshots/<name>.webp")
def image(name):
    return send_from_directory("site/assets/screenshots", name + ".webp")


def validate(raw):
    if not isinstance(raw, dict) or raw.keys() - (FIELDS.keys() | {"message", "website", "page", "modules"}):
        abort(400)
    page, modules = raw.get("page"), raw.get("modules", [])
    if not isinstance(page, str) or page not in PAGES or raw.get("website", "") != "":
        abort(400)
    if not isinstance(modules, list) or len(modules) > len(MODULES) or any(m not in MODULES for m in modules):
        abort(400)
    values = {}
    for key, (_, limit, _) in {**FIELDS, "message": ("", 4000, "")}.items():
        value = raw.get(key, "")
        if not isinstance(value, str) or len(value) > limit:
            abort(400)
        if key == "message":
            value = value.replace("\r\n", "\n")
        if any(not ch.isprintable() and not (key == "message" and ch == "\n") for ch in value):
            abort(400)
        values[key] = value.strip()
    if not all(values[k] for k in REQUIRED):
        abort(400)
    addr = values["email"]
    if not re.fullmatch(r"[A-Za-z0-9_+%'-]+(?:\.[A-Za-z0-9_+%'-]+)*@(?:[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?\.)+[A-Za-z]{2,63}", addr) or len(addr.split("@")[0]) > 64:
        abort(400)
    if values["phone"] and not re.fullmatch(r"(?=(?:\D*\d){5})[0-9 +().-]+", values["phone"]):
        abort(400)
    if values["properties"] and not re.fullmatch("[1-9][0-9]{0,4}", values["properties"]):
        abort(400)
    return values, [m for m in MODULES if m in modules], page


def compose(values, modules, page, source):
    msg = EmailMessage()
    msg["From"] = msg["To"] = MAILBOX
    msg["Reply-To"] = values["email"]
    msg["Subject"] = "GCP Website — New Customer Inquiry"
    stamp = datetime.now(timezone.utc).strftime("%B %d, %Y — %I:%M %p UTC")
    sections = [
        ("GCP WEBSITE — NEW CUSTOMER INQUIRY", ["Submitted: " + stamp]),
        ("CUSTOMER INFORMATION", [f"{label}: {values[key] or 'Not provided'}"
                                   for key, (label, _, _) in FIELDS.items()]),
        ("INTERESTED MODULES", ["• " + m for m in modules] or ["Not provided"]),
        ("MESSAGE", [values["message"]]),
        ("WEBSITE INFORMATION", ["Website Experience: " + PAGES[page].title(),
                                 "Source Page: " + page, "Source: " + source]),
    ]
    msg.set_content("\n\n".join(title + "\n" + "\n".join(lines) for title, lines in sections))
    content = "".join('<h2 style="font-size:16px;color:#00688C">' + title +
        "</h2>" + html.escape("\n".join(lines)).replace("\n", "<br>") for title, lines in sections)
    msg.add_alternative('<div style="font:15px/1.6 Arial;color:#30364C">' + content + "</div>", subtype="html")
    return msg


def deliver(msg):
    password = os.environ["WEBSITE_SMTP_PASSWORD"]
    smtp = smtplib.SMTP("smtp.gmail.com", 587, timeout=8)
    try:
        smtp.ehlo()
        smtp.starttls(context=ssl.create_default_context())
        smtp.ehlo()
        smtp.login(MAILBOX, password)
        if smtp.send_message(msg, from_addr=MAILBOX, to_addrs=[MAILBOX]):
            raise RuntimeError("Rejected")
    finally:
        smtp.close()


# One process per instance. Only anonymous digests and timestamps live in memory.
attempts = deque()
pending = {}
lock = Lock()


def reserve(values, modules):
    # Use the address appended at the edge, never the first user-supplied entry.
    address = request.headers.get("X-Forwarded-For", "").split(",")[-1].strip()
    try:
        client = ipaddress.ip_address(address)
        key = hashlib.sha256(client.packed).digest()
    except ValueError:
        key = b"unknown"
    fingerprint = hashlib.sha256(json.dumps([values, modules]).casefold().encode()).digest()
    with lock:
        now = time.monotonic()
        while attempts and attempts[0][0] <= now - 3600:
            attempts.popleft()
        for item in list(pending):
            if pending[item] <= now:
                del pending[item]
        if fingerprint in pending:
            abort(409)
        if (len(attempts) >= 30 or sum(t > now-60 for t, _ in attempts) >= 8
                or sum(k == key and t > now-600 for t, k in attempts) >= 5):
            abort(429)
        attempts.append((now, key))
        pending[fingerprint] = now + 600
    return fingerprint


@app.post("/api/contact")
def contact():
    origin = request.headers.get("Origin")
    if origin not in ORIGINS or request.mimetype != "application/json":
        abort(403)
    values, modules, page = validate(request.get_json())
    fingerprint = reserve(values, modules)
    try:
        deliver(compose(values, modules, page, origin[8:]))
    except Exception:
        with lock:
            pending.pop(fingerprint, None)
        return {"accepted": False}, 503
    return {"accepted": True}


if __name__ == "__main__":
    from waitress import serve
    serve(app, host="0.0.0.0", port=int(os.getenv("PORT", "8080")), threads=8,
          max_request_body_size=24576, clear_untrusted_proxy_headers=False)
