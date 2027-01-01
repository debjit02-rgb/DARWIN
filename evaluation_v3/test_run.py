import json
import os
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from evaluation_v3 import native, run, score


class Protocol(unittest.TestCase):
    def setUp(self):
        self.items = [
            {
                "question": str(i),
                "expected": "x",
                "domain": "test",
                "variant": "original",
                "root": i,
            }
            for i in range(3)
        ]
        self.rows = [
            {
                "arm": arm,
                "index": i,
                "digest": run.DIGEST,
                "policy": run.POLICY,
                "version": "fake",
                "input": 10,
                "output": 3,
                "ms": 5,
                "failure": False,
                "answer": a,
                "question_hash": run.sha(str(i).encode()),
            }
            for arm, answers in zip(
                run.ARMS, [["x", "y", "x"], ["x", "x", "x,"]], strict=True
            )
            for i, a in enumerate(answers)
        ]

    def test_accounting(self):
        r = score.summarize(self.items, self.rows)["arms"]["candidate"]
        self.assertEqual(
            (r["correct"], r["fixes"], r["regressions"], r["invalid_or_failed"]),
            (2, 1, 1, 1),
        )
        self.assertEqual(r["regression_rate"], 0.5)
        self.assertEqual(r["delta"], 0)

    def test_fail_closed(self):
        for rows in [
            self.rows[:-1],
            self.rows + [self.rows[0]],
            [dict(self.rows[0], digest="smaller")] + self.rows[1:],
            [dict(self.rows[0], question_hash="bad")] + self.rows[1:],
        ]:
            with self.assertRaises(ValueError):
                score.summarize(self.items, rows)

    def test_identity(self):
        with (
            patch.object(
                run,
                "request",
                return_value={"models": [{"name": run.MODEL, "digest": "wrong"}]},
            ),
            self.assertRaises(ValueError),
        ):
            run.identity()

    def test_policy_gate(self):
        with TemporaryDirectory() as tmp:
            p = Path(tmp)
            (p / "policy.json").write_text("{}")
            with self.assertRaisesRegex(ValueError, "policy"):
                run.split(p)
            self.assertFalse((p / "questions.json").exists())

    def test_payload_and_truncation(self):
        with patch.object(
            run,
            "request",
            return_value={
                "model": run.MODEL,
                "done": True,
                "done_reason": "length",
                "message": {"content": "  x  "},
                "prompt_eval_count": 42,
                "eval_count": 100,
            },
        ) as req:
            for system in ["A", "B"]:
                result = run.call(system, "q")
                self.assertTrue(result["failure"])
                self.assertEqual(result["answer"], "x")
                body = req.call_args.args[1]
                self.assertEqual(body["options"], run.OPTIONS)
                self.assertEqual(
                    body["messages"],
                    [
                        {"role": "system", "content": system},
                        {"role": "user", "content": "q"},
                    ],
                )
                self.assertNotIn("format", body)

    def test_native(self):
        with patch.dict(os.environ, {}, clear=True), self.assertRaises(ValueError):
            native.submit()
        rows = json.loads(Path("research/v3/native.json").read_text())["results"]
        self.assertEqual([r["value"] for r in rows], ["Passed", "Failed"])
        self.assertEqual(len({r["eval_id"] for r in rows}), 2)
