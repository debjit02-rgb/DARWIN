import json
import unittest
from tools.route_v4 import ROOT, BOUND, FUNCTION, manifest, review, system

F = FUNCTION + "f(self, cls)"
B = BOUND + "f(obj, /, *, x)"


class RoutingTests(unittest.TestCase):
    def test_frozen(self):
        self.assertEqual((ROOT / "policy-v4.json").read_text(),
                         json.dumps(manifest(), indent=2) + "\n")

    def test_route(self):
        v3 = json.loads((ROOT / "policy-v3.json").read_text())
        for q in (F, F + B, "unknown", B, B.replace("obj", "cls")):
            self.assertEqual(system(q, "control"), v3["control"])
            self.assertEqual(system(q, "candidate"),
                             v3["candidate" if q.startswith(BOUND) else "control"])
        with self.assertRaises(ValueError):
            system(F, "invalid")

    def test_veto(self):
        stable, gain = (F, True, True), (B, False, True)
        self.assertTrue(review([stable, gain])["passes_regression_check"])
        for rows in ([], [gain], [stable, (B, False, False)],
                     [(F, True, False), gain], [(F, False, True), gain],
                     [stable, gain, (BOUND + "g(r)", True, False)]):
            self.assertFalse(review(rows)["passes_regression_check"])

    def test_reject_incomplete_or_duplicate(self):
        for rows in ([(F, None, True)], [(F, True, True)] * 2, [("?", True, False)]):
            with self.assertRaises(ValueError):
                review(rows)
