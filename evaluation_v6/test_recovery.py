"""Exercise the interruption boundary on public, scripted data only."""

import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from evaluation_v6 import harness as h
from evaluation_v6 import recover
from evaluation_v6.test_v6 import candidate, fake


class Recovery(unittest.TestCase):
    def test_checkpoint(self):
        with tempfile.TemporaryDirectory() as folder:
            d = Path(folder)
            qs = [
                f"Callable type: function\nSignature: demo{i}(arg)" for i in range(192)
            ]
            sealed = json.dumps({"cases": [{"question": q} for q in qs]}).encode()
            (d / "questions.json").write_text(json.dumps(qs))
            (d / "sealed.json").write_bytes(sealed)
            data = list(h.collect(qs, candidate, "0.40.21", fake))
            prefix = b"".join(json.dumps(r).encode() + b"\n" for r in data[:443])
            (d / "responses.jsonl").write_bytes(prefix)
            with (
                patch.multiple(
                    recover,
                    PREFIX=h.prior.sha(prefix),
                    SEAL=h.prior.sha(sealed),
                    frozen_system=lambda _: candidate,
                ),
                patch.object(h.prior, "identity", return_value="0.40.21"),
                patch.object(recover, "call", side_effect=fake) as invoke,
            ):
                recover.resume(d)
                recover.resume(d)
                self.assertEqual(invoke.call_count, 324)
                self.assertEqual(prefix, (d / "responses.jsonl").read_bytes())
                rows = list(
                    map(
                        json.loads,
                        (d / "recovered/responses.jsonl").read_bytes().splitlines(),
                    )
                )
                self.assertEqual(rows[443]["failure"], "cancelled_HTTP_500")
                self.assertEqual(rows[444:], data[444:])
                (d / "recovered/pending").touch()
                with self.assertRaises(ValueError):
                    recover.resume(d)
                self.assertEqual(invoke.call_count, 324)

    def test_mismatch(self):
        questions = ["public"]
        row = next(h.collect(questions, candidate, "fixture", fake))
        for key in [
            "freeze",
            "arm",
            "question_hash",
            "system_hash",
            "version",
            "digest",
        ]:
            with self.assertRaises(ValueError):
                recover.validate(
                    [{**row, key: "wrong"}],
                    list(h.schedule(1)),
                    questions,
                    candidate,
                    "fixture",
                )
