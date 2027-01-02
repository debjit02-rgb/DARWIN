"""Offline negative tests for the production check."""
import json
import unittest

from tools.check_public import UI, API, check


class CheckTests(unittest.TestCase):
    def request(self, url, method, headers, data):
        if url == UI + "/":
            page = (f'<html data-runtime="amplify" data-api="{API}">'
                    '<script src="/assets/app.js"></script>'
                    '<script id="recordings">{"demo":true,"runs":[1,2,3,4,5,6]}</script>')
            return 200, {}, page.encode()
        if url == UI + "/assets/app.js":
            return 200, {"Content-Type": "text/javascript"}, b"app()"
        if url == API + "/healthz":
            return 200, {}, b'{"status":"ok","service":"darwin-public","revision":"abc"}'
        if url == API + "/api/health":
            return 404, {}, b""
        self.assertEqual(url, API + "/run")
        if headers["Origin"] != UI:
            return 403, {}, b""
        cors = {"Access-Control-Allow-Origin": UI, "Content-Type": "application/json"}
        if method == "OPTIONS":
            cors.update({"Access-Control-Allow-Methods": "POST",
                         "Access-Control-Allow-Headers": "Content-Type"})
            return 204, cors, b""
        task = json.loads(data)["task"]
        result = dict(task=task, budget=64, calls=48, selected=0,
                      candidates=[dict(eligible=True)], scorer="Exact match")
        return 200, cors, json.dumps(result).encode()

    def test_success(self):
        self.assertEqual(check(self.request, "abc")["calls"], {"source": 48, "release": 48})

    def test_stale(self):
        with self.assertRaisesRegex(ValueError, "revision"):
            check(self.request, "def")

    def test_healthy_but_broken(self):
        for target in ("asset", "cors", "source", "private"):
            def broken(url, method, headers, data):
                status, h, body = self.request(url, method, headers, data)
                if target == "asset" and url.endswith(".js"):
                    h["Content-Type"] = "text/html"
                if target == "cors" and method == "OPTIONS":
                    h.clear()
                if target == "source" and data and json.loads(data)["task"] == "source":
                    body = body.replace(b'"eligible": true', b'"eligible": false')
                if target == "private" and status == 404:
                    status = 200
                return status, h, body
            with self.subTest(target=target), self.assertRaises(ValueError):
                check(broken)
