import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from tools import route_v4 as v4, route_v5 as v5, route_v6 as v6


class V6Tests(unittest.TestCase):
    def test_only_bound_instruction_changes(self):
        before, after = v5.manifest(), v6.verified_policy()
        self.assertEqual(after["version"], 6)
        self.assertEqual(
            {key for key in before if before[key] != after[key]},
            {"candidate", "parent_sha256", "version"},
        )
        self.assertEqual(after["settings"]["requests_per_case_per_arm"], 1)
        self.assertFalse(after["parser"] or after["fallback"])

    def test_header_only(self):
        for sig in ["f(obj, /, *, key, mode=None)", "m(cls, *x, retry=False, cb)",
                    "g(self, a: str, b=(1, 2), *, c: int)", "h(ctx, **options)"]:
            bound = v4.BOUND + sig
            self.assertEqual(v6.system(bound, "candidate"), v6.PROMPT)
            self.assertEqual(v6.system(bound, "control"), v4.system(bound, "control"))
            for q in (v4.FUNCTION + sig, " " + bound, bound.lower(), "", "x" + bound):
                for arm in ("control", "candidate"):
                    self.assertEqual(v6.system(q, arm), v4.system(q, "control"))

    def test_bad_inputs(self):
        for args in [(None, "candidate"), ("q", "v6"), ("q", None)]:
            with self.assertRaises(ValueError):
                v6.system(*args)

    def test_reject_modified_files(self):
        for changed in ("policy-v5.json", "policy-v6.json"):
            with tempfile.TemporaryDirectory() as d:
                for name in ("policy-v5.json", "policy-v6.json"):
                    data = (v4.ROOT / name).read_bytes()
                    (Path(d) / name).write_bytes(data + (b" " if name == changed else b""))
                with patch.object(v4, "ROOT", Path(d)), self.assertRaises(ValueError):
                    v6.system(v4.BOUND + "f(obj)", "candidate")

    def test_loss_veto(self):
        self.assertIs(v6.review, v4.review)
        rows = [(v4.FUNCTION + "a(x)", True, True),
                (v4.BOUND + "b(obj, *, required)", False, True)]
        self.assertTrue(v6.review(rows)["passes_regression_check"])
        for row in [(v4.FUNCTION + "c()", False, True),
                    (v4.BOUND + "d(cls, key=None)", True, False)]:
            self.assertFalse(v6.review([*rows, row])["passes_regression_check"])
