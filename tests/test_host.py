from unittest.mock import patch
from django.test import TestCase, override_settings
from backend.management.commands.worker import process_one
from backend.cloud import configured_model, FreeModel
from backend.models import Run

GATE = ["backend.access.WorkspaceGate", "django.middleware.csrf.CsrfViewMiddleware"]
HOST_ENV = {"DARWIN_ACCESS_KEY": "A"*32, "DATABASE_URL":"postgresql://example.invalid/db",
            "GEMINI_API_KEY":"test", "DARWIN_GEMINI_FREE_TIER":"confirmed"}


@override_settings(PUBLIC=True,MIDDLEWARE=GATE)
class HostedTests(TestCase):
    @patch.dict("os.environ", {"DARWIN_ACCESS_KEY":""})
    def test_disabled(self):
        self.assertEqual(self.client.get("/api/health").status_code,503)

    @patch.dict("os.environ", HOST_ENV)
    def test_key(self):
        self.assertEqual(self.client.get("/api/runs").status_code,401)
        self.client.defaults["HTTP_AUTHORIZATION"] = "Bearer " + "A"*32
        self.assertEqual(self.client.get("/api/health").json()["models"],["gemini-3.1-flash-lite"])
        self.assertEqual(self.client.post("/api/runs",{},content_type="application/json").status_code,400)
        with patch.dict("os.environ",{"DARWIN_GEMINI_FREE_TIER":"owner/paid"}):
            self.assertIsNone(configured_model())
            with self.assertRaises(ValueError):
                FreeModel("owner/paid")

    @patch.dict("os.environ", HOST_ENV)
    @patch("backend.cloud.FreeModel.__call__",side_effect=lambda s,p,t: '{"guidance":"Improve order"}' if t=="proposal" else "(none)")
    def test_hosted_trial(self,chat):
        self.client.defaults["HTTP_AUTHORIZATION"]="Bearer " + "A"*32
        payload=dict(model="gemini-3.1-flash-lite",budget=19,rounds=1,pairs=1)
        def start():
            return self.client.post("/api/runs",payload,content_type="application/json")
        self.assertEqual(start().status_code,202)
        self.assertEqual(start().status_code,409)
        self.assertTrue(process_one())
        run=Run.objects.get()
        self.assertEqual(run.status,"completed",run.error)
        self.assertEqual(run.result["calls"],19)
        self.assertEqual(chat.call_count,19)
        self.assertNotIn("GEMINI_API_KEY",str(run.result))

    @patch.dict("os.environ",HOST_ENV)
    @patch("backend.cloud.build_opener")
    def test_gemini_transport(self,opener):
        response=opener.return_value.open.return_value.__enter__.return_value
        response.read.return_value=b'{"choices":[{"finish_reason":"stop","message":{"content":"ok"}}]}'
        self.assertEqual(FreeModel(configured_model())("system","input","proposal"),"ok")
        request=opener.return_value.open.call_args.args[0]
        self.assertEqual(request.full_url,"https://generativelanguage.googleapis.com/v1beta/openai/chat/completions")
        self.assertEqual(request.get_header("Authorization"),"Bearer test")
        self.assertIn(b"gemini-3.1-flash-lite",request.data)

    def test_expire_only_interrupted_hosted_runs(self):
        from datetime import timedelta
        from django.utils import timezone
        from backend.management.commands.worker import expire_interrupted
        stale = Run.objects.create(status="running", config={"cloud": True})
        local = Run.objects.create(status="running", config={})
        fresh = Run.objects.create(status="running", config={"cloud": True})
        Run.objects.filter(pk__in=[local.pk, stale.pk]).update(
            updated=timezone.now()-timedelta(minutes=4))
        self.assertEqual(expire_interrupted(), 1)
        stale.refresh_from_db()
        self.assertEqual(stale.status, "failed")
        self.assertEqual(Run.objects.filter(status="running").count(), 2)
        self.assertEqual(expire_interrupted(), 0)
