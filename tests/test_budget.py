"""Run via manage.py test tests. No model, cloud, or private data required."""
from itertools import product
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

from django.test import TestCase as DatabaseTest
from backend.engine import optimize
from backend.management.commands.worker import process_one
from backend.memory import mutation_history
from backend.models import Run
from tests.test_engine import CASES
from tests.test_audit import oracle
from tools.budget_study import replay
from tools.public_transfer import report

ROOT = Path(__file__).resolve().parents[1] / "evidence"


class AllocationTests(TestCase):
    def test_exhaustive_three_case_selection(self):
        for masks in product(range(8), repeat=3):
            def run(adaptive):
                proposals = iter(['{"guidance":"one"}', '{"guidance":"two"}'])
                def chat(system, question, stage):
                    if stage == "proposal":
                        return next(proposals)
                    if stage.startswith("reserved"):
                        return "SECRET"
                    mask = masks[{"one": 1, "two": 2}.get(system.splitlines()[0], 0)]
                    return "yes" if mask & (1 << ["plain","hard","harder"].index(question)) else "no"
                return optimize(CASES, chat, rounds=2, budget=13, adaptive=adaptive)
            fixed, adaptive = run(False), run(True)
            a, b = [r["candidates"][r["selected"]] for r in (fixed, adaptive)]
            self.assertEqual(a["policy"], b["policy"], masks)
            self.assertEqual(adaptive["calls"] + adaptive["allocation"]["skipped"], 13)
            self.assertEqual(adaptive["reserved"], fixed["reserved"])
            self.assertTrue(all(len(c["evidence"]) == 3 for c in adaptive["candidates"]))

    def test_reinvest_only_with_full_budget(self):
        def chat(system, question, stage):
            if stage == "proposal":
                return json.dumps({"guidance": "bad" if json.loads(question)["iteration"] == 1 else "good"})
            if stage.startswith("reserved"):
                return "SECRET"
            return "yes" if system.startswith("good") or (stage=="baseline" and question=="plain") else "no"
        for cap, selected in [(10, 0), (11, 1)]:
            result = optimize(CASES, chat, rounds=2, budget=cap, adaptive=True)
            self.assertEqual(result["selected"], selected)
            self.assertLessEqual(result["calls"], cap)
            self.assertEqual(result["reserved"]["selected"], 1)

    def test_replays_match_committed_receipts(self):
        self.assertEqual(replay(), json.loads((ROOT/"budget-study.json").read_text()))
        self.assertEqual(report(ROOT/"transfer-public.ndjson"),
                         json.loads((ROOT/"transfer-public.json").read_text()))

    def test_history_controls_and_cost(self):
        totals = replay()["totals"]
        for key in ("calls", "selected", "losses"):
            self.assertEqual(totals["successes"][key], totals["fixed"][key])
            self.assertEqual(totals["failures"][key], totals["memory"][key])
        self.assertLess(totals["both"]["with_independent_fold_history"], totals["fixed"]["calls"])

    def test_missing_or_duplicate_transfer_record(self):
        rows = (ROOT/"transfer-public.ndjson").read_text().splitlines()
        with TemporaryDirectory() as folder:
            path = Path(folder)/"incomplete"
            for corrupt in [rows[:-1], rows[:-1]+rows[:1]]:
                path.write_text("\n".join(corrupt))
                with self.assertRaises(ValueError):
                    report(path)


class WorkerBudgetTests(DatabaseTest):
    def test_opt_in_and_stopped_history(self):
        def fake(system, prompt, stage):
            if stage == "proposal":
                return '{"guidance":"risky"}'
            return "wrong" if stage == "candidate" else oracle(prompt)
        def submit(value):
            return self.client.post("/api/runs",dict(rounds=1, pairs=1, budget=55,
                                    adaptive=value),content_type="application/json")
        self.assertEqual(submit("false").status_code, 400)
        self.assertEqual(submit(True).status_code, 202)
        with patch("backend.provider.Ollama.__call__", side_effect=fake):
            process_one()
        run = Run.objects.get()
        self.assertEqual(run.status, "completed", run.error)
        self.assertEqual(run.result["calls"], 38)
        self.assertEqual(run.result["allocation"]["skipped"], 17)
        self.assertEqual(len(run.result["reserved"]["after"]), 7)
        self.assertEqual(run.result["stress"]["pairs"], 1)
        lessons = mutation_history(run.config, run.result["suite_hash"])
        self.assertEqual(len(lessons), 1)
        self.assertEqual(lessons[0]["evaluations"], 1)
        self.assertTrue(lessons[0]["partial"])
