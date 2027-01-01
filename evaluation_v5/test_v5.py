import unittest

from evaluation_v5.dev import BOUND, CASES, SHORT
from evaluation_v5.run import ARMS, DIGEST, POLICY, check, sha, system, v4, v5
from evaluation_v5.score import compare, omissions, verify


class Regression(unittest.TestCase):
    def test_policy(self):
        check()
        self.assertEqual(SHORT, v5.PROMPT)
        for q, _ in CASES:
            self.assertEqual(system(BOUND + q, "v5"), SHORT)
            self.assertEqual(len({system(v4.FUNCTION + q, a) for a in ARMS}), 1)

    def test_ledger(self):
        q = BOUND + CASES[0][0]
        cases = [{"question": q}]
        rows = [
            {
                "index": 0,
                "arm": a,
                "digest": DIGEST,
                "policy": POLICY,
                "version": "fixture",
                "question_hash": sha(q.encode()),
                "system_hash": sha(system(q, a).encode()),
                "input": 1,
                "output": 2,
                "ms": 10,
            }
            for a in ARMS
        ]
        self.assertEqual(len(verify(cases, rows)), 3)
        for bad in [rows[:-1], rows[:1] * 3, [*rows[:2], {**rows[2], "policy": "bad"}]]:
            with self.assertRaises(ValueError):
                verify(cases, bad)

    def test_scoring(self):
        cases = [
            {
                "question": h + CASES[0][0],
                "expected": ans,
                "variant": "required",
                "root": i,
            }
            for i, (h, ans) in enumerate(
                [(BOUND, "id, group"), (v4.FUNCTION, "self, id, group")]
            )
        ]
        pairs = {
            (i, a): {"raw": c["expected"], "failure": None}
            for i, c in enumerate(cases)
            for a in ARMS
        }
        pairs[0, "original"]["raw"] = "id"
        self.assertEqual(omissions(cases, pairs, "original")["missing_added_kw"], 1)
        self.assertTrue(
            compare(cases, pairs, "original")["review"]["passes_regression_check"]
        )
        pairs[0, "v5"]["failure"] = "incomplete"
        pairs[1, "v5"]["raw"] += " "
        result = compare(cases, pairs, "v4")
        self.assertEqual(result["ordinary_raw_drift"], 1)
        self.assertEqual(result["scores"]["all"]["losses"], 1)
        self.assertFalse(result["review"]["passes_regression_check"])
