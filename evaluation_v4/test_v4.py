import unittest
from types import SimpleNamespace

from evaluation_v4.run import ARMS, DIGEST, POLICY, sha
from evaluation_v4.score import summarize, usage, verify


class Checks(unittest.TestCase):
    def test_pairing(self):
        s = summarize([(0, True, False), (0, False, True), (1, True, True)])
        self.assertEqual((s["fixes"], s["losses"], s["regression_rate"]), (1, 1, 0.5))
        self.assertEqual(s["paired_ci95"], [0, 0])

    def test_usage(self):
        r = {"raw": "a, a", "failure": None, "input": 5, "output": 3, "ms": 20}
        self.assertEqual(usage([r])["invalid"], 1)
        self.assertEqual(
            usage([{**r, "failure": "timeout", "input": None}])["missing_usage"], 1
        )

    def test_ledger(self):
        route = SimpleNamespace(system=lambda q, arm: arm)
        cases = [{"question": "example"}]
        rows = [
            {
                "index": 0,
                "arm": a,
                "digest": DIGEST,
                "policy": POLICY,
                "version": "test",
                "question_hash": sha(b"example"),
                "system_hash": sha(a.encode()),
                "input": 2,
                "output": 1,
                "ms": 1,
            }
            for a in ARMS
        ]
        self.assertEqual(len(verify(cases, rows, route)), 2)
        for bad in [
            rows[:1],
            rows[:1] * 2,
            [rows[0], {**rows[1], "system_hash": "wrong"}],
        ]:
            with self.assertRaises(ValueError):
                verify(cases, bad, route)
