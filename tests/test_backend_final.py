from copy import deepcopy
from itertools import product
from unittest import TestCase

from django.test import TestCase as DatabaseTest

from backend.engine import Policy
from backend.bundle import archive, manifest
from backend.models import Run
from backend.release import stability
from tests.test_release_stress import simulate


class Sensitivity(TestCase):
    def test_leave_one_family_out(self):
        families = ["a", "a", "b", "c"]
        for states in product(range(4), repeat=4):

            def rows(mask, states=states):
                return [
                    {"key": str(i), "family": families[i], "passed": bool(v & mask)}
                    for i, v in enumerate(states)
                ]

            left, right = rows(1), rows(2)
            losses = [str(i) for i, v in enumerate(states) if v == 1]
            change = [int(b["passed"]) - int(a["passed"]) for a, b in zip(left, right)]
            worst = min(
                sum(v for v, f in zip(change, families) if f != drop)
                for drop in set(families)
            )
            result = stability(
                {
                    "before": left,
                    "after": right[::-1],
                    "total": 4,
                    "losses": losses,
                    "baseline": sum(a["passed"] for a in left),
                    "selected": sum(b["passed"] for b in right),
                }
            )
            self.assertEqual(result["worst_remaining_gain"], worst)
            self.assertEqual(result["stable"], worst > 0 and not losses)


class DamagedExports(DatabaseTest):
    def test_approval_requires_matching_observations(self):
        clean, _ = simulate("robust")
        run = Run.objects.create(
            status="completed",
            config={"model": "qwen2.5:7b-instruct", "budget": 74},
            result=clean,
        )
        path = f"/api/runs/{run.pk}"
        self.assertEqual(self.client.get(path + "/agent.zip").status_code, 200)
        self.assertTrue(archive(run))
        self.assertEqual(manifest(run)["release_action"], "accept")
        for keys, value in [
            (("calls",), 75),
            (("budget",), 75),
            (("candidates", 2, "eligible"), False),
            (("candidates", 2, "dropped_gains"), ["lost"]),
            (("candidates", 2, "passed"), 0),
            (("candidates", 2, "evidence"), []),
            (("reserved", "after", 0, "actual"), "contradiction"),
            (("stress", "evidence", 0, "selected", "twins"), []),
        ]:
            with self.subTest(keys=keys):
                damaged = deepcopy(clean)
                obj = damaged
                for k in keys[:-1]:
                    obj = obj[k]
                obj[keys[-1]] = value
                run.result = damaged
                run.save()
                self.assertEqual(manifest(run)["policy"], vars(Policy()))
                self.assertEqual(manifest(run)["release_action"], "rollback")
                with self.assertRaises(ValueError):
                    archive(run)
                detail = self.client.get(path).json()
                self.assertEqual(detail["result"]["release"]["effective"], 0)
                self.assertTrue(detail["export_blockers"])
                self.assertEqual(self.client.get(path + "/agent.zip").status_code, 409)
                policy = self.client.get(path + "/policy").json()
                self.assertEqual(policy["policy"], vars(Policy()))
                self.assertEqual(policy["system"], Policy().instructions())
                run.refresh_from_db()
                self.assertEqual(run.result, damaged)


class Comparison(TestCase):
    def test_order_and_replay(self):
        import json
        from pathlib import Path
        from tempfile import TemporaryDirectory

        from tools.compare_repairs import ARMS, SEEDS, execute, schedule, summarize
        from tools.repair_review import LEDGER

        order = list(schedule())
        for slot in range(3):
            self.assertEqual({arm for _, arm in order[slot::3]}, set(ARMS))
        self.assertEqual(set(order), set(product(SEEDS, ARMS)))
        with TemporaryDirectory() as folder:
            for saved in json.loads(LEDGER.with_suffix(".json").read_text()):
                seed, enabled = saved["seed"], saved["enabled"]
                path = Path(folder) / "trial"
                path.write_text(
                    "".join(
                        line
                        for line in LEDGER.read_text().splitlines(True)
                        if json.loads(line)["key"][:2] == [seed, enabled]
                    )
                )
                actual = execute(seed, "existing" if enabled else "off", path, False)
                self.assertEqual(actual, saved)
                self.assertEqual(summarize(actual)["calls"], 44)
                self.assertEqual(summarize(actual)["successful"], 0)
