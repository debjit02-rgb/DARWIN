"""Public checks only."""

import unittest

from evaluation_v6 import adapter
from evaluation_v6.recount import failures
from evaluation_v6.stability import fixtures


class Frozen(unittest.TestCase):
    def test_wrong_revision(self):
        with self.assertRaises(ValueError):
            adapter.verified_system("0" * 40)

    def test_route(self):
        system = adapter.verified_system(adapter.REV)
        for q, _ in fixtures():
            original = adapter.prior.system(q, "original")
            self.assertEqual(system(q, "control"), original)
            self.assertEqual(
                system(q, "candidate") == original,
                q.startswith(adapter.prior.v4.FUNCTION),
            )

    def test_tags(self):
        q, a = list(fixtures())[1]
        case = {"question": q, "expected": a}
        row = {"raw": "self, id, flags", "failure": None}
        self.assertEqual(
            set(failures(case, row)),
            {
                "missing_required",
                "missing_keyword_only",
                "extra_name",
                "included_default",
                "included_receiver",
            },
        )
        self.assertEqual(failures(case, dict(row, raw="id, id")), ["invalid_format"])
        self.assertEqual(failures(case, dict(row, raw="group, id")), ["ordering"])
