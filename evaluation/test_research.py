import copy
import json
import os
import subprocess
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from backend.suite import signature_suite
from contract_study import fresh
from evaluation.cases import build
from evaluation.compare import compare
from evaluation.engineering import audit
from evaluation.experiment import tracing
from evaluation.freeze import LOCK, freeze
from evaluation.predict import run
from evaluation.report import bootstrap, evaluate, read
from study import variations

CSV = Path("research/responses.csv")
RESULT = Path("research/independent.json")


class Research(unittest.TestCase):
    def test_lock(self):
        self.assertEqual(freeze(), json.loads(LOCK.read_text()))

    def test_isolation(self):
        previous = list(signature_suite()) + list(fresh())
        old = {c.question for c in previous}
        old.update(
            v.question for c in previous if not c.reserved for v in variations(c)
        )
        # repair extends study.RULES at import. Keep that mutation out of this process.
        old.update(
            json.loads(
                subprocess.check_output(
                    [
                        sys.executable,
                        "-B",
                        "-c",
                        "import repair,json;print(json.dumps([c.question for c in repair.independent()]))",
                    ]
                )
            )
        )
        q, l = build()
        self.assertEqual(len(l), 108)
        self.assertFalse(old & {c["question"] for c in q})
        self.assertTrue(all(set(c) == {"key", "question"} for c in q))
        for v in l.values():
            base = v["root"]
            self.assertEqual(l[base]["expected"], l[base + "/optional"]["expected"])
            self.assertNotEqual(l[base]["expected"], l[base + "/required"]["expected"])

    def test_no_labels(self):
        with TemporaryDirectory() as d:
            q, _ = build()
            q[0]["expected"] = "leak"
            (Path(d) / "questions.json").write_text(json.dumps(q))
            with self.assertRaisesRegex(ValueError, "inputs"):
                run(Path(d))

    def test_binding(self):
        cases = audit()
        self.assertEqual(len(cases), 12)
        for r in cases:
            self.assertEqual(r["expected"], r["status"])

    def test_incomplete_or_duplicate(self):
        _, labels = build()
        with TemporaryDirectory() as d:
            p = Path(d) / "broken"
            lines = CSV.read_text().splitlines(keepends=True)
            for subset in (lines[:1], lines[:2] + lines[1:2]):
                p.write_text("".join(subset))
                with self.assertRaises(ValueError):
                    read(p, json.loads(LOCK.read_text()), labels)

    def test_hosted_guard(self):
        with (
            patch.dict(os.environ, {}, clear=True),
            patch("evaluation.experiment.register") as register,
        ):
            with self.assertRaises(ValueError):
                tracing(True, "blocked")
            register.assert_not_called()

    def test_paired(self):
        self.assertEqual(bootstrap([0] * 36), [0, 0])
        a = json.loads(RESULT.read_text())
        with self.assertRaises(ValueError):
            compare(a, a)
        b = copy.deepcopy(a)
        b["digest"] = "synthetic test double"
        self.assertEqual(compare(a, b)["right_minus_left"]["control"]["delta_pp"], 0)
        b["suite_sha256"] = "mismatch"
        with self.assertRaises(ValueError):
            compare(a, b)

    def test_replay(self):
        with patch("socket.socket.connect", side_effect=AssertionError("offline only")):
            got = evaluate(CSV)
        self.assertEqual(got["physical_inference"]["calls"], 432)
        spans = got["trace"]["spans"]
        self.assertEqual(len({s["trace_id"] for s in spans}), 1)
        self.assertTrue(all(s["parent"] == spans[-1]["span_id"] for s in spans[:-1]))
        want = json.loads(RESULT.read_text())
        for report in (got, want):
            for span in report["trace"]["spans"]:
                for k in ("trace_id", "span_id", "parent"):
                    del span[k]
        self.assertEqual(json.loads(json.dumps(got)), want)
