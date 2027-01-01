"""Public checks on the Jan 1 aggregate report. No holdout or model needed."""

import json
import unittest
from pathlib import Path
from unittest.mock import patch

from integration.futureagi.blind_summary import export


class FrozenStudy(unittest.TestCase):
    def test_accounting(self):
        result = json.loads(Path("research/v2/qwen.json").read_text())
        self.assertEqual(
            result["suite"], Path("research/v2/commitment.sha256").read_text().strip()
        )
        self.assertEqual(result["physical_calls"], 360)
        self.assertFalse(result["official"])
        for k in ("engine", "policy"):
            self.assertEqual(
                result[k],
                json.loads(Path("evaluation_v2/cpu-lock.json").read_text())[k],
            )
        base, chosen, extra = [
            result["arms"][a] for a in ("baseline", "candidate", "fallback")
        ]
        self.assertEqual(base["calls"], 180)
        self.assertEqual(chosen["calls"], 180)
        for arm in (base, chosen, extra):
            self.assertEqual(
                arm["correct"], base["correct"] + arm["fixes"] - arm["regressions"]
            )
            self.assertEqual(arm["accuracy"], arm["correct"] / 180)
            for subset in [
                ("bound", "function"),
                ("real_api", "adversarial"),
                ("original", "optional", "mandatory"),
            ]:
                self.assertEqual(
                    sum(arm["slices"][k][0] for k in subset), arm["correct"]
                )
                self.assertEqual(sum(arm["slices"][k][1] for k in subset), 180)
        diff = result["fallback_vs_candidate"]
        self.assertEqual(
            extra["correct"], chosen["correct"] + diff["fixes"] - diff["losses"]
        )
        self.assertGreaterEqual(extra["calls"] - 180, result["fallback_change_count"])
        for field in ("input", "output", "elapsed_ms"):
            self.assertGreaterEqual(extra[field], chosen[field])

    def test_local_export(self):
        with patch("socket.socket.connect", side_effect=AssertionError("offline")):
            self.assertRegex(export(), "^[a-f0-9]{32}$")
        with patch.dict("os.environ", {}, clear=True), self.assertRaises(ValueError):
            export(True)
