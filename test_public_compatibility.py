"""Run with the public settings in a separate process from private Django tests."""

import os
from unittest.mock import patch

from django.test import Client, SimpleTestCase, override_settings

from backend.public_report import REPORT
from backend.public_wsgi import application  # noqa: F401
from tools.check_public import API, UI


@override_settings(
    ALLOWED_HOSTS=[API.split("//")[1]], ROOT_URLCONF="backend.public_urls"
)
@patch.dict(os.environ, DARWIN_UI_ORIGIN=UI)
class AmplifyContract(SimpleTestCase):
    def test_bundled_task_shapes(self):
        client = Client(HTTP_HOST=API.split("//")[1], HTTP_ORIGIN=UI)
        for task in ("source", "release"):
            for limit in (64, 128, 256):
                with self.subTest(task=task, limit=limit):
                    response = client.post(
                        "/run",
                        {"task": task, "limit": limit, "use_fi": False},
                        content_type="application/json",
                    )
                    self.assertEqual(response.status_code, 200)
                    self.assertEqual(response["Access-Control-Allow-Origin"], UI)
                    body = response.json()
                    self.assertEqual((body["task"], body["budget"]), (task, limit))
                    self.assertLessEqual(body["calls"], limit)
                    self.assertTrue(body["candidates"][body["selected"]]["eligible"])
                    for candidate in body["candidates"]:
                        self.assertEqual(len(candidate["answers"]), body["size"])

    def test_browser_read_contract(self):
        client = Client(HTTP_HOST=API.split("//")[1])
        for origin in (UI, "null", UI + "/", UI + ".invalid", ""):
            with self.subTest(origin=origin):
                r = client.get("/evidence/v1", HTTP_ORIGIN=origin)
                self.assertIn("Origin", r["Vary"])
                self.assertFalse(r.cookies)
                self.assertNotIn("Access-Control-Allow-Credentials", r)
                if origin == UI:
                    self.assertEqual(r.status_code, 200)
                    self.assertEqual(r.json(), REPORT)
                    self.assertEqual(r["Access-Control-Allow-Origin"], UI)
                    self.assertIn("max-age=300", r["Cache-Control"])
                else:
                    self.assertEqual(r.status_code, 403)
                    self.assertNotIn("Access-Control-Allow-Origin", r)
                    self.assertIn("no-store", r["Cache-Control"])

    def test_judge_bundle_matches_api(self):
        import json
        from pathlib import Path
        snapshot = Path(__file__).parent / "ui/src/evidence-v1.json"
        self.assertEqual(json.loads(snapshot.read_text()), REPORT)
