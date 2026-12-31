from unittest.mock import patch
from django.test import TestCase, override_settings
from backend.management.commands.worker import process_one
from backend.cloud import configured_model, FreeModel
from backend.models import Run

GATE = ["backend.access.WorkspaceGate", "django.middleware.csrf.CsrfViewMiddleware"]
HOST_ENV = {"DARWIN_ACCESS_KEY": "A"*32, "DATABASE_URL":"postgresql://example.invalid/db",
            "OPENROUTER_API_KEY":"test", "DARWIN_FREE_MODEL":"owner/test:free"}


@override_settings(PUBLIC=True,MIDDLEWARE=GATE)
class HostedTests(TestCase):
    @patch.dict("os.environ", {"DARWIN_ACCESS_KEY":""})
    def test_disabled(self):
        self.assertEqual(self.client.get("/api/health").status_code,503)

    @patch.dict("os.environ", HOST_ENV)
    def test_key(self):
        self.assertEqual(self.client.get("/api/runs").status_code,401)
        self.client.defaults["HTTP_AUTHORIZATION"] = "Bearer " + "A"*32
        self.assertEqual(self.client.get("/api/health").json()["models"],["owner/test:free"])
        self.assertEqual(self.client.post("/api/runs",{},content_type="application/json").status_code,400)
        with patch.dict("os.environ",{"DARWIN_FREE_MODEL":"owner/paid"}):
            self.assertIsNone(configured_model())
            with self.assertRaises(ValueError):
                FreeModel("owner/paid")

    @patch.dict("os.environ", HOST_ENV)
    @patch("backend.cloud.FreeModel.__call__",side_effect=lambda s,p,t: '{"guidance":"Improve order"}' if t=="proposal" else "(none)")
    def test_hosted_trial(self,chat):
        self.client.defaults["HTTP_AUTHORIZATION"]="Bearer " + "A"*32
        payload=dict(model="owner/test:free",budget=19,rounds=1,pairs=1)
        def start():
            return self.client.post("/api/runs",payload,content_type="application/json")
        self.assertEqual(start().status_code,202)
        self.assertEqual(start().status_code,409)
        self.assertTrue(process_one())
        run=Run.objects.get()
        self.assertEqual(run.status,"completed",run.error)
        self.assertEqual(run.result["calls"],19)
        self.assertEqual(chat.call_count,19)
        self.assertNotIn("OPENROUTER_API_KEY",str(run.result))
