import json
from unittest import TestCase
from unittest.mock import patch

from django.test import TestCase as DatabaseTest
from backend.engine import optimize
from backend.management.commands.worker import process_one
from backend.models import Run
from backend.targeted import diagnose, RULES
from tests.test_audit import oracle
from tests.test_engine import CASES


class TargetedTests(TestCase):
    def test_diagnostics(self):
        q = "Callable type: bound method\nSignature: submit(obj, x, *, key, limit=1)"
        for expected, actual, category in [
            ("(none)", "none", "empty"), ("x, key", "x,key", "format"),
            ("x, key", "key, x", "order"), ("x, key", "obj, x, key", "receiver"),
            ("x, key", "submit, x, key", "callable"), ("x, key", "x", "keyword"),
            ("x, key", "x, key, limit", "extra"), ("x, key", "key", "missing"),
            ("x, key", "wrong, key", "other"),
        ]:
            with self.subTest(actual=actual):
                self.assertEqual(diagnose(q, expected, actual), category)

    def trial(self, cap=12, adaptive=False, preserve=True, rule="mutant", gain=True):
        stages = []
        def chat(system, prompt, stage):
            stages.append(stage)
            if stage.startswith("reserved"):
                return "SECRET"
            if stage == "proposal":
                return json.dumps(dict(guidance=rule, verify=True))
            if stage == "baseline":
                return "yes" if prompt == "plain" else "no"
            if RULES["missing"] in system:
                self.assertNotIn("SECRET", system)
                self.assertNotIn("hidden", system)
                return "no" if not preserve and prompt=="hard" else "yes"
            return "yes" if gain and prompt=="hard" else "(none)"
        result = optimize(CASES, chat, repair="targeted", adaptive=adaptive, rounds=2, budget=cap)
        self.assertEqual(stages.count("proposal"), 1)
        self.assertEqual(stages[-2:], ["reserved_baseline","reserved_selected"])
        self.assertEqual(result["calls"], len(stages))
        self.assertLessEqual(len(stages), cap)
        return result

    def test_keep_gains_and_settings(self):
        result = self.trial()
        self.assertEqual(result["selected"], 2)
        self.assertEqual(result["calls"], 12)
        self.assertEqual(result["candidates"][2]["policy"],
                         dict(guidance="mutant "+RULES["missing"], verify=True))
        rejected = self.trial(preserve=False)
        self.assertEqual(rejected["selected"], 0)
        self.assertEqual(rejected["candidates"][2]["dropped_gains"], ["b"])

    def test_clean_anchor_and_partial(self):
        for result in [self.trial(gain=False), self.trial(cap=10, adaptive=True)]:
            self.assertEqual(result["repair"]["attempts"][0]["anchor"], "incumbent")
            self.assertEqual(result["candidates"][-1]["policy"],
                             dict(guidance=RULES["missing"],verify=False))

    def test_never_truncate_or_overrun(self):
        self.assertEqual(self.trial(cap=11)["repair"]["deferred"], "call_limit")
        r = self.trial(rule="x"*700)
        self.assertEqual(r["repair"]["attempts"][0]["outcome"], "invalid")
        self.assertEqual(r["selected"], 0)


class WorkerTests(DatabaseTest):
    def test_targeted_worker_with_veto(self):
        def submit(value):
            return self.client.post("/api/runs", dict(repair=value, rounds=2, budget=73, pairs=1),
                                    content_type="application/json")
        for value in ("false", 1, {}, None):
            self.assertEqual(submit(value).status_code,400)
        self.assertEqual(submit("targeted").status_code,202)
        def chat(system, question, stage):
            if stage == "proposal":
                return '{"guidance":"short"}'
            if stage == "reserved_selected":
                return "wrong"
            if stage == "baseline" and "run(policy)" not in question:
                return "wrong"
            if stage == "candidate" and system.startswith("short\n") and "run(policy)" in question:
                return "(none)"
            return oracle(question)
        with patch("backend.provider.Ollama.__call__",side_effect=chat) as provider:
            process_one()
        run = Run.objects.get()
        self.assertEqual(run.status, "completed", run.error)
        self.assertEqual(provider.call_count, 73)
        self.assertEqual(run.result["repair"]["attempts"][0]["category"], "missing")
        self.assertEqual(run.result["selected"], 2)
        self.assertEqual(run.result["release"]["action"], "rollback")
        self.assertEqual(self.client.get(f"/api/runs/{run.pk}/agent.zip").status_code, 409)
