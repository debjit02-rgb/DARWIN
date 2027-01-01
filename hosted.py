"""Public WSGI entry point. The developer workbench stays loopback-only."""
import json
import os
from http import HTTPStatus
from pathlib import Path

from backend.public_runs import evaluate

PAGE = Path(__file__).with_name("DARWIN.html").read_bytes().replace(
    b'<html lang="en">', b'<html lang="en" data-runtime="render">', 1)
if b'data-runtime="render"' not in PAGE:
    raise RuntimeError("Missing DARWIN runtime marker")


def app(env, start_response):
    method, path = env["REQUEST_METHOD"], env["PATH_INFO"]

    def reply(code, data):
        page = isinstance(data, bytes)
        body = data if page else json.dumps(data, separators=(",", ":")).encode()
        headers = [
            ("Content-Type", ("text/html" if page else "application/json") + "; charset=utf-8"),
            ("Content-Length", str(len(body))),
            ("Cache-Control", "no-store"),
            ("X-Content-Type-Options", "nosniff"),
            ("X-Frame-Options", "DENY"),
            ("Referrer-Policy", "no-referrer"),
            ("Content-Security-Policy", "default-src 'none'; script-src 'unsafe-inline'; "
             "style-src 'unsafe-inline'; font-src data:; img-src data:; connect-src 'self'; "
             "base-uri 'none'; frame-ancestors 'none'; form-action 'self'"),
        ]
        if code == 429:
            headers.append(("Retry-After", "60"))
        start_response(f"{code} {HTTPStatus(code).phrase}", headers)
        return [] if method == "HEAD" else [body]

    if path.startswith("/api/"):
        if not os.environ.get("RENDER_EXTERNAL_HOSTNAME"):
            return reply(503, {"error":"Use the local Django server for private runs."})
        from backend.wsgi import application
        return application(env, start_response)
    if method in ("GET", "HEAD"):
        if path == "/healthz":
            status = {"status": "ok"}
            revision = os.environ.get("RENDER_GIT_COMMIT", "")
            if len(revision) == 40 and all(c in "0123456789abcdef" for c in revision):
                status["revision"] = revision
            return reply(200, status)
        if path in ("/", "/DARWIN.html"):
            return reply(200, PAGE)
    if path != "/run" or method != "POST":
        return reply(404, {"error": "Unknown route"})

    hostname = os.environ.get("RENDER_EXTERNAL_HOSTNAME")
    if not hostname or env.get("HTTP_ORIGIN") != "https://" + hostname:
        return reply(403, {"error": "Open the lab on its Render domain."})
    return reply(*evaluate(env, env["wsgi.input"].read))
