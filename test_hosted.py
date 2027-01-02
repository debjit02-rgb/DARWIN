import io
import json
import unittest
from unittest.mock import patch

import hosted
from backend import public_runs


class RenderTests(unittest.TestCase):
    def setUp(self):
        self.addCleanup(public_runs._recent.clear)
        self.host = 'example.onrender.com'

    def request(self, method="POST", path="/run", data=None, **extra):
        body = json.dumps(data).encode()
        env = {"REQUEST_METHOD": method, "PATH_INFO": path,
               "HTTP_ORIGIN": "https://" + self.host, "CONTENT_TYPE": "application/json",
               "CONTENT_LENGTH": str(len(body)), "wsgi.input": io.BytesIO(body), **extra}
        response = []
        with patch.dict("os.environ", {"RENDER_EXTERNAL_HOSTNAME": self.host}):
            result = hosted.app(env, lambda status, headers: response.append((status, headers)))
        self.assertEqual(len(response), 1)
        return int(response[0][0].split()[0]), b"".join(result)

    def test_health_revision(self):
        for revision in ("a" * 40, "private", "x" * 40, ""):
            with patch.dict("os.environ", {"RENDER_GIT_COMMIT": revision}):
                status = json.loads(self.request("GET", "/healthz")[1])
                self.assertEqual(status.get("revision"), revision if revision == "a"*40 else None)

    def test_page(self):
        self.assertIn(b'data-runtime="render"', self.request("GET", "/")[1])
        self.assertNotIn(b'data-runtime="render"', hosted.Path("DARWIN.html").read_bytes())
        self.assertEqual(self.request("HEAD", "/"), (200, b""))
        self.assertEqual(self.request("GET", "/healthz")[0], 200)
        for path in ("/classic", "/.env", "/workbench.py", "/run"):
            self.assertEqual(self.request("GET", path)[0], 404)

    def test_runs(self):
        for task in ("source", "release"):
            for limit in (64, 128, 256):
                code, body = self.request(data=dict(task=task, limit=limit, use_fi=False))
                self.assertEqual(code, 200)
                run = json.loads(body)
                self.assertEqual(run["task"], task)
                self.assertLessEqual(run["calls"], limit)
                self.assertEqual(run["scorer"], "Exact match")
                self.assertNotIn(b'"source":', body)

    def test_inputs(self):
        good = dict(task="source", limit=64)
        for bad in (None, [], dict(good, limit=True), dict(good, limit=64.0),
                    dict(good, task="other"), dict(good, use_fi=True), dict(good, code="x")):
            self.assertEqual(self.request(data=bad)[0], 400)
        self.assertEqual(self.request(data=good, CONTENT_LENGTH="513")[0], 400)
        self.assertEqual(self.request(data=good, CONTENT_TYPE="text/plain")[0], 415)
        self.assertEqual(self.request(data=good, HTTP_ORIGIN="https://other.invalid")[0], 403)

    def test_limit(self):
        with patch.object(public_runs, "monotonic", return_value=12):
            for _ in range(90):
                self.assertTrue(public_runs.admit())
            self.assertEqual(self.request(data=dict(task="release", limit=64))[0], 429)
        with patch.object(public_runs, "monotonic", return_value=73):
            self.assertTrue(public_runs.admit())
