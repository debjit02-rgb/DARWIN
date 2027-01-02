import json
import unittest

from backend.engine import optimize
from backend.suite import Example
from backend.bundle import blockers
from tests.test_engine import CASES


class IncumbentTests(unittest.TestCase):
    def test_repair_cannot_be_traded_for_two_new_wins(self):
        cases = [Example(k, "dev", k, "pass") for k in "abce"] + [CASES[-1]]
        policies = iter(["first", "trade", "complete"])

        def chat(system, prompt, stage):
            if stage == "proposal":
                data = json.loads(prompt)
                if data["iteration"] == 3:
                    self.assertEqual(data["parents"][0]["guidance"], "first")
                    self.assertEqual(data["avoid_repeating"][-1]["broken"], ["b"])
                return json.dumps({"guidance": next(policies)})
            hits = {"first": "ab", "trade": "ace", "complete": "abce"}.get(system.splitlines()[0], "a")
            return "pass" if prompt in hits else "fail"

        result = optimize(cases, chat)
        trade = result["candidates"][2]
        self.assertEqual(trade["losses"], [])
        self.assertEqual(trade["parent_losses"], ["b"])
        self.assertFalse(trade["eligible"])
        self.assertEqual(result["selected"], 3)
        self.assertIn("Incumbent regressions", blockers(dict(result, selected=2)))

    def test_new_loss_supersedes_old_repair(self):
        good = dict(fix=dict(guidance="Check defaults", verify=False), repairs=1, regressions=0)
        bad = dict(good, regressions=1)
        def chat(system, question, stage):
            return json.dumps(good["fix"]) if stage == "proposal" else "yes"
        blocked = optimize(CASES, chat, prior=[good, bad], rounds=1)
        retry = optimize(CASES, chat, prior=[bad, good], rounds=1)
        self.assertEqual(blocked["calls"], 6)
        self.assertEqual(retry["calls"], 9)
        self.assertEqual(blocked["mutation_memory"]["saved_calls"], 3)
        self.assertEqual(blocked["selected"], 0)
