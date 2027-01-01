import json
import unittest

from tools import route_v4 as v4
from tools import route_v5 as v5


class RouteTests(unittest.TestCase):
    def test_frozen(self):
        self.assertEqual(
            json.loads((v4.ROOT / "policy-v5.json").read_bytes()), v5.manifest()
        )

    def test_route(self):
        q = v4.BOUND + "f(ctx, *parts, key)"
        for text in [v4.FUNCTION + "g(self)", " " + q, q.lower()]:
            self.assertEqual(v5.system(text, "candidate"), v4.system(text, "control"))
        self.assertEqual(v5.system(q, "candidate"), v5.PROMPT)
        self.assertEqual(v5.system(q, "control"), v4.system(q, "control"))
        with self.assertRaises(ValueError):
            v5.system(q, "other")

    def test_gate(self):
        clean = [(v4.FUNCTION + "a", True, True), (v4.BOUND + "b", False, True)]
        self.assertTrue(v5.review(clean)["passes_regression_check"])
        for row in [(v4.BOUND + "c", True, False), (v4.FUNCTION + "d", False, True)]:
            self.assertFalse(v5.review([*clean, row])["passes_regression_check"])
