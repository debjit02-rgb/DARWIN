from copy import deepcopy
from operator import eq
from unittest import TestCase

from tools.replay_release import compare


class ReplayTests(TestCase):
    def setUp(self):
        self.trial = dict(seed=11, genes=["schema"])
        self.rows = {
            "a": dict(id="a", seed=11, genes=[], case="case", question="q",
                      actual="x", expected="x", passed=True),
            "b": dict(id="b", seed=11, genes=["schema"], case="case", question="q",
                      actual="y", expected="x", passed=False),
        }

    def test_detects_loss(self):
        result = compare(self.rows, self.trial, ["a"], ["b"], 1, eq)
        self.assertEqual(result["losses"], 1)

    def test_refuses_mismatched_replay(self):
        for field, value in dict(seed=22, id="c", case="other", genes=[],
                                 question="z", expected="z", passed=True).items():
            with self.subTest(field=field), self.assertRaises(ValueError):
                rows = deepcopy(self.rows)
                rows["b"][field] = value
                compare(rows, self.trial, ["a"], ["b"], 1, eq)
