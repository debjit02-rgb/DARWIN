"""Check the signed-out DARWIN demo using public requests only."""
import argparse
import json
import re
from urllib.error import HTTPError
from urllib.request import Request, urlopen

UI = "https://darwin-agent-lab.amplify.app"
API = "https://darwin-agent-api.vercel.app"


def fetch(url, method, headers, data):
    try:
        response = urlopen(Request(url, data, headers, method=method), timeout=20)
    except HTTPError as error:
        response = error
    with response:
        if response.url != url:
            raise ValueError("unexpected redirect")
        return response.status, dict(response.headers.items()), response.read()


def require(ok, message):
    if not ok:
        raise ValueError(message)


def check(request=fetch, revision=None):
    def call(url, method="GET", status=200, origin=None, task=None):
        headers = {"Origin": origin} if origin else {}
        data = None
        if method == "OPTIONS":
            headers.update({"Access-Control-Request-Method": "POST",
                            "Access-Control-Request-Headers": "content-type"})
        if task:
            headers["Content-Type"] = "application/json"
            data = json.dumps(dict(task=task, limit=64, use_fi=False)).encode()
        code, raw, body = request(url, method, headers, data)
        require(code == status, f"{method} {url} {task or ''} returned {code}, expected {status}")
        h = {k.lower(): v for k, v in raw.items()}
        if origin == UI:
            require(h.get("access-control-allow-origin") == UI, "missing Amplify origin")
        elif origin:
            require("access-control-allow-origin" not in h, "foreign origin allowed")
        return h, body

    page = call(UI + "/")[1].decode()
    require(f'data-runtime="amplify" data-api="{API}"' in page, "wrong public API")
    marker = re.search(r'id="recordings">(.*?)</script>', page, re.S)
    require(marker, "recordings missing")
    archive = json.loads(marker[1])
    require(archive["demo"] and len(archive["runs"]) == 6, "incomplete archive")
    assets = set(re.findall(r'(?:src|href)="(/assets/[^"]+\.(?:js|css))"', page))
    require(any(a.endswith(".js") for a in assets), "no JS bundle")
    for asset in sorted(assets):
        headers, body = call(UI + asset)
        mime = "javascript" if asset.endswith(".js") else "text/css"
        require(body and mime in headers.get("content-type", ""), "bad asset " + asset)

    health = json.loads(call(API + "/healthz")[1])
    require(health["status"] == "ok" and health["service"] == "darwin-public", "wrong service")
    if revision:
        require(health.get("revision") == revision, "wrong revision")
    call(API + "/api/health", status=404)
    url = API + "/run"
    call(url, "POST", 403, "https://example.invalid", "source")
    cors, _ = call(url, "OPTIONS", 204, UI)
    require("POST" in cors.get("access-control-allow-methods", "").split(", ")
            and "content-type" in cors.get("access-control-allow-headers", "").lower().split(", "),
            "preflight blocks JSON POST")
    counts = {}
    for task in ("release", "source"):
        headers, body = call(url, "POST", 200, UI, task)
        require("application/json" in headers.get("content-type", ""), "wrong response type")
        run = json.loads(body)
        index = run["selected"]
        require(run["task"] == task and run["budget"] == 64 and run["scorer"] == "Exact match"
                and type(run["calls"]) is int and 0 < run["calls"] <= 64
                and type(index) is int and 0 <= index < len(run["candidates"])
                and run["candidates"][index]["eligible"] is True, "invalid run for " + task)
        counts[task] = run["calls"]
    return dict(revision=health.get("revision"), recordings=len(archive["runs"]), calls=counts)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--revision", help="expected full Vercel commit SHA")
    try:
        print(json.dumps(check(revision=parser.parse_args().revision)))
    except (OSError, ValueError, LookupError, TypeError) as error:
        raise SystemExit(f"Public check failed: {error}")
