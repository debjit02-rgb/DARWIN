import json
from unittest.mock import patch

from django.test import TestCase
from backend.audit import run_audit
from backend.bundle import blockers
from backend.management.commands.worker import process_one
from backend.memory import mutation_history
from backend.models import Run
from backend.suite import check_suite, signature_suite
from tests.test_audit import oracle


class ProbeMemoryTests(TestCase):
    config = dict(model="qwen3:8b", rounds=1, budget=55, scorer="exact", pairs=1)

    def simulate(self, broken):
        history = []
        def chat(system, prompt, stage):
            history.append((stage, prompt))
            if stage == "proposal":
                return '{"guidance":"Review individual defaults"}'
            if stage in broken and "revision" in prompt:
                return "unseen_private_output"
            return oracle(prompt)
        run = Run.objects.create(config=self.config, status="queued")
        with patch("backend.provider.Ollama.__call__", side_effect=chat):
            self.assertTrue(process_one())
        run.refresh_from_db()
        self.assertEqual(run.status, "completed", run.error)
        return run.result, history

    def test_rejected_challenger_teaches_next_proposal(self):
        self.simulate({"stress_selected"})
        result, history = self.simulate(set())
        prompt = next(p for stage,p in history if stage == "proposal")
        errors = json.loads(prompt)["recent_probe_errors"]
        self.assertEqual(errors, {"candidate:optional:other": 1, "candidate:required:other": 1})
        self.assertNotIn("unseen_private_output", prompt)
        self.assertNotIn("revision", prompt)
        self.assertNotIn("DARWIN/run", prompt)
        self.assertNotIn("reserved", prompt)
        self.assertEqual(result["mutation_memory"]["saved_calls"], 18)
        self.assertEqual(result["selected"], 0)

    def test_retest_saves_one_proposal_and_rechecks_every_split(self):
        first, _ = self.simulate({"stress_baseline"})
        second, history = self.simulate({"stress_baseline"})
        self.assertEqual(first["selected"], 1)
        self.assertEqual(second["selected"], 1)
        self.assertEqual(second["calls"], 54)
        self.assertEqual(second["mutation_memory"]["saved_calls"], 1)
        # A probe-only win with tied reserved scores remains diagnostic.
        self.assertEqual(blockers(second), ["Gain depends on one family or is absent"])
        self.assertEqual(second["release"]["effective"], 0)
        self.assertNotIn("proposal", [s for s,_ in history])
        self.assertEqual(sum(s == "reserved_selected" for s,_ in history), 7)
        self.assertEqual(sum(s == "stress_selected" for s,_ in history), 2)
        failed, _ = self.simulate({"stress_selected"})
        self.assertEqual(failed["selected"], 0)
        self.assertTrue(blockers(failed))
        _, retry = self.simulate(set())
        self.assertIn("proposal", [s for s,_ in retry])

    def test_different_probe_coverage_does_not_reuse_tie(self):
        self.simulate({"stress_baseline"})
        cases = signature_suite()
        prior = mutation_history(self.config, check_suite(cases)[2])
        def chat(system, prompt, stage):
            if stage == "proposal":
                self.assertNotIn("recent_probe_errors", prompt)
                return '{"guidance":"Review individual defaults"}'
            return oracle(prompt)
        report = run_audit(cases, chat, prior=prior, rounds=1, pairs=2, budget=59)
        self.assertEqual(report["calls"], 59)
        self.assertFalse(report["mutation_memory"]["retested"])
        self.assertEqual(report["rejected"], [])
