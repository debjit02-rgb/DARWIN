from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
from urllib.error import HTTPError

from django.core.management import CommandError, call_command
from django.test import TestCase, override_settings

from backend.management.commands.worker import process_one
from backend.models import CaseHistory, Run
from tests.test_host import GATE, HOST_ENV


class Recovery(TestCase):
    def test_roundtrip_and_refuse_overwrite(self):
        run = Run.objects.create(config={}, status="completed", result={"selected": 0})
        CaseHistory.objects.create(
            last_run=run, suite="a", model="m", scorer="exact", key="b", passes=3
        )
        with TemporaryDirectory() as d:
            path = Path(d) / "backup.snapshot"
            call_command("snapshot", "save", str(path))
            self.assertEqual(path.stat().st_mode & 0o077, 0)
            with self.assertRaises(CommandError):
                call_command("snapshot", "load", str(path))
            CaseHistory.objects.all().delete()
            Run.objects.all().delete()
            call_command("snapshot", "load", str(path))
            self.assertEqual(CaseHistory.objects.get().last_run.pk, run.pk)
            self.assertEqual(Run.objects.get().created, run.created)
            self.assertEqual(CaseHistory.objects.get().passes, 3)

    def test_busy_backup_denied(self):
        Run.objects.create(config={})
        with TemporaryDirectory() as d, self.assertRaises(CommandError):
            call_command("snapshot", "save", str(Path(d) / "busy.snapshot"))

    @patch(
        "backend.management.commands.worker.FreeModel",
        side_effect=HTTPError("", 429, "private", {}, None),
    )
    def test_no_quota_replay(self, model):
        Run.objects.create(config={"model": "mock", "cloud": True})
        self.assertTrue(process_one())
        self.assertFalse(process_one())
        self.assertEqual(model.call_count, 1)
        self.assertIn("quota", Run.objects.get().error)
        self.assertNotIn("private", Run.objects.get().error)

    @override_settings(PUBLIC=True, MIDDLEWARE=GATE)
    @patch.dict("os.environ", HOST_ENV)
    def test_restart_safe_throttle(self):
        for i in range(4):
            Run.objects.create(config={"cloud": True}, status="failed")
        r = self.client.post(
            "/api/runs",
            dict(model="gemini-3.1-flash-lite", budget=19, rounds=1, pairs=1),
            content_type="application/json",
            HTTP_AUTHORIZATION="Bearer " + "A" * 32,
        )
        self.assertEqual(r.status_code, 429)
        self.assertEqual(Run.objects.count(), 4)
