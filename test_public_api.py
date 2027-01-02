"""Run separately from the private Django suite."""
import os
from unittest.mock import patch

from django.test import Client, SimpleTestCase, override_settings
from backend.public_wsgi import application
from backend.public_runs import _recent


@override_settings(ALLOWED_HOSTS=["testserver"], ROOT_URLCONF="backend.public_urls")
class PublicAPITests(SimpleTestCase):
    origin = "https://main.demo.amplifyapp.com"

    def setUp(self):
        self.client = Client(enforce_csrf_checks=True, HTTP_ORIGIN=self.origin)
        p = patch.dict(os.environ, DARWIN_UI_ORIGIN=self.origin)
        p.start()
        self.addCleanup(p.stop)
        self.addCleanup(_recent.clear)

    def post(self, **opts):
        return self.client.post("/run", {"task": "release", "limit": 64, **opts},
                                content_type="application/json")

    def test_public_only(self):
        self.assertEqual(self.client.get("/healthz").json()["service"], "darwin-public")
        for path in ("/api/health", "/api/snapshot", "/api/runs", "/manage.py"):
            self.assertEqual(self.client.get(path).status_code, 404)
        self.assertEqual(self.client.get("/run").status_code, 405)

    def test_cors(self):
        pre = self.client.options("/run", HTTP_ACCESS_CONTROL_REQUEST_METHOD="POST",
                                  HTTP_ACCESS_CONTROL_REQUEST_HEADERS="content-type")
        self.assertEqual(pre.status_code, 204)
        self.assertEqual(pre["Access-Control-Allow-Headers"], "Content-Type")
        for task in ("source", "release"):
            res = self.post(task=task)
            self.assertEqual(res.status_code, 200)
            self.assertEqual(res.json()["task"], task)
            self.assertLessEqual(res.json()["calls"], 64)
            for response in (res, pre):
                self.assertEqual(response["Access-Control-Allow-Origin"], self.origin)
                self.assertNotIn("Access-Control-Allow-Credentials", response)
                self.assertFalse(response.cookies)

    def test_no_other_sites_or_custom_code(self):
        for origin in ("null", "", self.origin + ".invalid", "https://another.amplifyapp.com"):
            res = self.client.post("/run", HTTP_ORIGIN=origin)
            self.assertEqual(res.status_code, 403)
            self.assertNotIn("Access-Control-Allow-Origin", res)
        for bad in (dict(limit=63), dict(use_fi=True), dict(code="anything")):
            self.assertEqual(self.post(**bad).status_code, 400)
        with patch.dict(os.environ, DARWIN_UI_ORIGIN=""):
            self.assertEqual(self.post().status_code, 403)


@override_settings(ALLOWED_HOSTS=["testserver"], ROOT_URLCONF="backend.public_urls")
class PublicEvidenceTests(SimpleTestCase):
    @patch.dict(os.environ, DARWIN_UI_ORIGIN="https://demo.amplify.app")
    def test_read_only(self):
        path = "/evidence/v1"
        for kwargs in ({}, {"HTTP_ORIGIN":"https://other.amplify.app"}):
            response = Client().get(path, **kwargs)
            self.assertEqual(response.status_code,403)
            self.assertNotIn("Access-Control-Allow-Origin",response)
        client = Client(HTTP_ORIGIN="https://demo.amplify.app")
        self.assertEqual(client.post(path).status_code,405)
        self.assertEqual(client.head(path).content,b"")
        response = client.get(path)
        self.assertEqual(response.status_code,200)
        self.assertEqual(response["Access-Control-Allow-Origin"],"https://demo.amplify.app")
        self.assertFalse(response.cookies)
        self.assertIn("Origin",response["Vary"])
        self.assertEqual(response.json()["version"],1)
        self.assertEqual(response.json()["mode"],"recorded")
        for field in ("question","answer","actual","raw","prompt","system","case","secret","api_key"):
            self.assertNotIn(('"'+field+'":').encode(),response.content)
