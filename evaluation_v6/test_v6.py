"""Public fixtures with scripted responses. No private data or model calls."""

import unittest
from collections import Counter

from evaluation_v6 import harness as h
from evaluation_v6.stability import fixtures


def candidate(q, arm):
    return (
        "fixture" if q.startswith(h.prior.v4.BOUND) else h.prior.system(q, "original")
    )


def fake(q, p, version):
    return {
        "raw": "id, group" if p == "fixture" else "self, id, group",
        "ms": 1,
        "input": 2,
        "output": 3,
        "failure": None,
        "digest": h.prior.DIGEST,
        "question_hash": h.prior.sha(q.encode()),
        "system_hash": h.prior.sha(p.encode()),
        "version": version,
    }


class Public(unittest.TestCase):
    def setUp(self):
        self.cases = [
            {"root": i, "variant": "required", "question": q, "expected": a}
            for i, (q, a) in enumerate(list(fixtures())[:2])
        ]
        self.rows = list(
            h.collect([c["question"] for c in self.cases], candidate, "fixture", fake)
        )

    def test_locked(self):
        for action in ("infer", "score"):
            with self.assertRaises(SystemExit):
                h.private(action)

    def test_balance(self):
        schedule = list(h.schedule(192))
        self.assertEqual(len(set(schedule)), 768)
        orders = Counter(
            tuple(a for i, a in schedule[j : j + 4]) for j in range(0, 768, 4)
        )
        self.assertEqual(len(orders), 24)
        self.assertEqual(set(orders.values()), {8})

    def test_gain(self):
        r = h.score(self.cases, self.rows, candidate)
        self.assertTrue(r["gate"])
        for result in r["v6_vs"].values():
            self.assertEqual(result["scores"]["all"]["fixes"], 1)
            self.assertEqual(result["scores"]["all"]["paired_ci95"], [0, 1])
        self.assertEqual(r["arms"]["v6"]["input_tokens"], 4)

    def test_single_comparator_loss(self):
        for r in self.rows:
            if r["index"] == 0 and r["arm"] != "v4":
                r["raw"] = "bad!"
        report = h.score(self.cases, self.rows, candidate)
        self.assertFalse(report["gate"])
        self.assertEqual(report["arms"]["v6"]["invalid"], 1)
        self.assertEqual(report["v6_vs"]["v4"]["scores"]["all"]["losses"], 1)

    def test_tamper(self):
        for rows in (
            self.rows[:-1],
            self.rows[::-1],
            [*self.rows[:-1], {**self.rows[-1], "system_hash": "bad"}],
        ):
            with self.assertRaises(ValueError):
                h.score(self.cases, rows, candidate)
