import unittest
from pathlib import Path
from unittest.mock import patch

from evaluation_v5.run import v5
from evaluation_v7.adapter import verified
from evaluation_v7.private import run
from evaluation_v7.public import inventory


class ScreenTests(unittest.TestCase):
    def test_scope(self):
        router = verified()
        for split, group in inventory().items():
            routes = []
            for c in group:
                q = c["question"]
                changed = router(q, "candidate") != v5.system(q, "candidate")
                self.assertEqual(changed, c["kind"] == "bound" and "=" in q)
                routes.append((c["kind"], changed))
            # The frozen validation inventory has no unchanged bound methods.
            counts = tuple(
                routes.count(key)
                for key in (("function", False), ("bound", True), ("bound", False))
            )
            self.assertEqual(
                counts, {"dev": (36, 32, 4), "validation": (12, 12, 0)}[split]
            )

    def test_veto_blocks_before_holdout(self):
        with (
            patch("evaluation_v7.public.public", return_value=([], {})),
            patch(
                "tools.screen_v7.screen", return_value={"ready_for_blind_test": False}
            ),
        ):
            for action in ("infer", "score"):
                with self.assertRaisesRegex(SystemExit, "veto"):
                    run(action, Path("missing"), lambda _: None)
