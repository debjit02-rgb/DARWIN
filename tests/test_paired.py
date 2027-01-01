import json
import unittest
from unittest.mock import Mock

from backend.engine import Policy, optimize
from backend.paired import choose, predict
from tests.test_engine import CASES


class PairedTests(unittest.TestCase):
    def test_abstention_only(self):
        self.assertEqual(choose("a, b", "(none)"), "a, b")
        self.assertEqual(choose("a, b", "a"), "a")
        for invalid in ("a,a", "a, a", "None", "def", "[invalid response]", "a b", ""):
            self.assertEqual(choose(invalid, "(none)"), "(none)")

    def test_lazy_calls_and_no_labels(self):
        chat = Mock(side_effect=["abc", "(none)", "xyz"])
        policy = Policy("Check arguments")
        self.assertEqual(predict(chat, policy, "q").calls, 1)
        result = predict(chat, policy, "q")
        self.assertEqual((result.answer, result.calls, result.fallback), ("xyz", 2, True))
        self.assertEqual(chat.call_count, 3)
        self.assertEqual(chat.call_args.args, (Policy().instructions(), "q", "inference"))

    def test_prefer_safe_parent_over_higher_regressing_score(self):
        parents = []
        def chat(system, prompt, stage):
            if stage == "proposal":
                parents.append(json.loads(prompt)["parents"][0]["guidance"])
                return json.dumps(dict(guidance="risky" if len(parents)==1 else "next"))
            return "yes" if (prompt == "hard") != system.startswith("risky") else "no"
        result = optimize(CASES, chat, rounds=2)
        self.assertEqual(result["candidates"][1]["losses"], ["b"])
        self.assertEqual(parents, ["", ""])
