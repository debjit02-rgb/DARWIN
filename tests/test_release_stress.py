"""Public fixtures only. No model calls in tests."""
from copy import deepcopy
from dataclasses import replace
from io import BytesIO
import json
from pathlib import Path
from unittest import TestCase
from zipfile import ZipFile

from django.test import TestCase as DatabaseTest
from backend.engine import optimize, Policy
from backend.memory import complete
from backend.models import Run
from backend.release import decide, stability
from backend.suite import Example, check_suite, signature_suite
from tests.test_audit import oracle
from tools.release_tasks import TASKS, DIGEST, MODEL


class PublicTasks(TestCase):
    def test_local_receipt(self):
        path = Path(__file__).resolve().parents[1] / "evidence/release-public-tasks.json"
        data = json.loads(path.read_text())
        self.assertEqual((data["model"], data["digest"]), (MODEL, DIGEST))
        expected = {(t, i, arm): answer for t, (_, _, cases) in TASKS.items()
                    for i, (_, answer) in enumerate(cases) for arm in ("base", "explicit")}
        for row in data["rows"]:
            answer = expected.pop((row["task"], row["case"], row["arm"]))
            self.assertEqual(row["passed"], row["answer"] == answer)
            self.assertGreater(row["tokens"]["output"], 0)
        self.assertFalse(expected)

    def test_simulated_domain_rotations(self):
        for domain in TASKS:
            cases = [Example(f"{t}/{i}", t, q, a, reserved=t != domain)
                     for t, (_, _, rows) in TASKS.items() for i, (q, a) in enumerate(rows)]
            dev, hold, _ = check_suite(cases)
            for duplicate in (dev[0], replace(dev[0], key="other", question="  "+dev[0].question.upper())):
                with self.assertRaises(ValueError):
                    check_suite(cases + [duplicate])
            answers = {c.question: c.answer for c in cases}
            for adaptive, cap, used in [(False, 37, 37), (True, 32, 27), (True, 33, 33)]:
                trace = []
                def chat(system, prompt, stage):
                    trace.append(stage)
                    if stage == "proposal":
                        for c in hold:
                            self.assertNotIn(c.question, prompt)
                        return json.dumps({"guidance": ["risky", "safe"][trace.count(stage)-1]})
                    if system.startswith("safe") or (stage == "baseline" and prompt == dev[0].question):
                        return answers[prompt]
                    return "incorrect"
                r = optimize(cases, chat, budget=cap, rounds=2, adaptive=adaptive)
                self.assertEqual((len(trace), r["calls"], r["allocation"]["unused"]), (used, used, cap-used))
                self.assertEqual(trace[-20:], ["reserved_baseline"]*10 + ["reserved_selected"]*10)
                self.assertTrue(all(len(c["evidence"]) == 5 for c in r["candidates"]))
                self.assertEqual(r["reserved"]["selected"], 0 if cap == 32 else 10)
                self.assertNotEqual(decide(r)["action"], "accept")  # no domain probes
                if adaptive:
                    self.assertEqual(r["allocation"]["skipped"], 4)


def simulate(mode, miss=None):
    """Public signature probes exercise the real ranking and release path."""
    cases = signature_suite()
    dev, hold, _ = check_suite(cases)
    proposals = iter(["runner", "winner"])
    seen = []
    def chat(system, prompt, stage):
        seen.append((stage, system.splitlines()[0]))
        if stage == "proposal":
            return json.dumps({"guidance": next(proposals)})
        if stage.startswith("reserved"):
            if stage == "reserved_baseline":
                ok = mode == "loss" and prompt == hold[0].question
            else:
                ok = (mode == "robust" or mode == "loss" and prompt != hold[0].question
                      or mode == "single" and prompt == hold[0].question)
        else:
            ok = (system.startswith("winner") and prompt != miss or
                  system.startswith("runner") and prompt == dev[0].question)
        return oracle(prompt) if ok else "incorrect"
    result = optimize(cases, chat, budget=74, rounds=2, probes=dev[:1])
    return result, seen


class Exports(DatabaseTest):
    def check_exports(self, run, action):
        path = f"/api/runs/{run.pk}"
        original = deepcopy(run.result)
        detail = self.client.get(path).json()["result"]
        self.assertEqual(detail["release"]["action"], action)
        self.assertEqual(detail["selected"], 2)
        policy = self.client.get(path + "/policy").json()
        chosen = Policy() if action == "rollback" else Policy(guidance="winner")
        self.assertEqual(policy["policy"], vars(chosen))
        self.assertEqual(policy["system"], chosen.instructions())
        self.assertEqual(policy["release_action"], action)
        response = self.client.get(path + "/agent.zip")
        self.assertEqual(response.status_code, 409 if action == "rollback" else 200)
        if response.status_code == 200:
            with ZipFile(BytesIO(response.content)) as archive:
                self.assertIsNone(archive.testzip())
                self.assertEqual(json.loads(archive.read("policy.json")), policy)
                for row in original["reserved"]["after"]:
                    self.assertNotIn(row["key"].encode(), archive.read("policy.json"))
        run.refresh_from_db()
        self.assertEqual(run.result, original)

    def test_frozen_winner_and_legacy(self):
        for mode in ("robust", "single", "tie", "loss"):
            r, seen = simulate(mode)
            self.assertEqual(len(seen), r["calls"])
            self.assertEqual(r["calls"], 74)
            self.assertEqual(seen[-14:], [("reserved_baseline", Policy().instructions())]*7 +
                             [("reserved_selected", "winner")]*7)
            self.assertEqual([c["passed"] for c in r["candidates"]], [0, 1, 18])
            if mode == "loss":
                self.assertGreater(r["reserved"]["selected"], r["reserved"]["baseline"])
                self.assertIn("Reserved regressions", decide(r)["reasons"])
            action = "accept" if mode == "robust" else "rollback"
            reserved = deepcopy(r["reserved"])
            run = Run.objects.create(config={"model": MODEL, "scorer": "exact"})
            complete(run, r)
            self.assertEqual(r["reserved"], reserved)
            self.check_exports(run, action)
            del run.result["release"]
            run.result.pop("allocation")
            run.save()
            self.check_exports(run, action)

    def test_memory_recurrence(self):
        dev, _, _ = check_suite(signature_suite())
        for miss in (None, dev[-1].question, None):
            r, _ = simulate("robust", miss)
            run = Run.objects.create(config={"model": MODEL, "scorer": "exact"})
            complete(run, r)
            self.assertEqual(r["memory"]["recurrences"], [dev[-1].key] if miss else [])
            self.assertTrue(r["release"]["stability"]["stable"])
            self.check_exports(run, "rollback" if miss else "accept")
        self.assertEqual(r["memory"]["recoveries"], [dev[-1].key])

    def test_malformed_pairs(self):
        clean = simulate("robust")[0]["reserved"]
        for field, value in (("family", "different"), ("passed", 1), ("key", "")):
            bad = deepcopy(clean)
            bad["after"][0][field] = value
            self.assertFalse(stability(bad)["stable"])
        for field in ("before", "after"):
            bad = deepcopy(clean)
            bad[field].pop()
            self.assertFalse(stability(bad)["stable"])

    def test_legacy_missing_losses_fails_closed(self):
        r, _ = simulate("robust")
        del r["reserved"]["losses"]
        self.assertFalse(stability(r["reserved"])["stable"])
        run = Run.objects.create(config={"model": MODEL}, result=r, status="completed")
        self.client.raise_request_exception = False
        for suffix, expected in (("", 200), ("/policy", 200), ("/agent.zip", 409)):
            with self.subTest(suffix=suffix):
                response = self.client.get(f"/api/runs/{run.pk}" + suffix)
                self.assertEqual(response.status_code, expected)
                if suffix == "/policy":
                    self.assertEqual(response.json()["policy"], vars(Policy()))

    def test_stale_acceptance_cannot_authorize_invalid_pairs(self):
        r, _ = simulate("robust")
        r["release"] = decide(r)
        self.assertEqual(r["release"]["action"], "accept")
        r["reserved"]["after"][1] = r["reserved"]["after"][0]
        self.assertFalse(stability(r["reserved"])["stable"])
        run = Run.objects.create(config={"model": MODEL}, result=r, status="completed")
        path = f"/api/runs/{run.pk}"
        with self.subTest(export="zip"):
            self.assertEqual(self.client.get(path + "/agent.zip").status_code, 409)
        with self.subTest(export="json"):
            self.assertEqual(self.client.get(path + "/policy").json()["policy"], vars(Policy()))
        run.refresh_from_db()
        self.assertEqual(run.result, r)
