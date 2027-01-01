import ast
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock

from evaluation_v6.test_v6 import candidate, fake
from evaluation_v7.fixtures import DEV, VALIDATION, cases
from evaluation_v7.harness import collect
from evaluation_v7.private import ARMS, run
from evaluation_v7.score import score
from study import oracle


class Public(unittest.TestCase):
    def test_fixtures(self):
        seen = set()
        names = set()
        for pool in (DEV, VALIDATION):
            for c in cases(pool):
                q = c["question"]
                args = ast.dump(
                    ast.parse("def " + q.split("Signature: ")[1] + ": pass")
                    .body[0]
                    .args
                )
                self.assertNotIn(args, seen)
                seen.add(args)
                if c["variant"] == "original":
                    self.assertNotIn(c["root"], names)
                    names.add(c["root"])
                self.assertEqual(oracle(q), c["expected"])

    def test_lock(self):
        for action in ("infer", "score"):
            with self.assertRaises(SystemExit):
                run(action, Path("missing"))

    def test_recovery(self):
        qs = [c["question"] for c in cases(VALIDATION)]
        with tempfile.TemporaryDirectory() as tmp:
            d = Path(tmp)
            invoke = Mock(side_effect=fake)

            def resume():
                collect(d, qs, "fixture", ARMS, candidate, invoke)

            resume()
            ledger = d / "responses.jsonl"
            data = ledger.read_bytes()
            ledger.write_bytes(b"".join(data.splitlines(keepends=True)[:11]))
            invoke.reset_mock()
            resume()
            resume()
            self.assertEqual(ledger.read_bytes(), data)
            self.assertEqual(invoke.call_count, len(qs) * 3 - 11)
            (d / "pending").touch()
            with self.assertRaises(ValueError):
                resume()
            (d / "pending").unlink()
            ledger.write_bytes(data.replace(b"fixture", b"changed", 1))
            with self.assertRaises(ValueError):
                resume()

    def test_gate(self):
        items = cases(VALIDATION)
        with tempfile.TemporaryDirectory() as tmp:
            d = Path(tmp)
            collect(d, [c["question"] for c in items], "fixture", ARMS, candidate, fake)
            rows = list(
                map(json.loads, (d / "responses.jsonl").read_bytes().splitlines())
            )
            for r in rows:
                r["raw"] = (
                    items[r["index"]]["expected"]
                    if r["arm"] == "v7" or items[r["index"]]["kind"] == "function"
                    else "wrong"
                )
            self.assertTrue(score(items, rows, ARMS, candidate)["gate"])
            next(r for r in rows if r["arm"] == "v7" and r["index"] == 0)["raw"] = (
                "wrong"
            )
            self.assertFalse(score(items, rows, ARMS, candidate)["gate"])
            with self.assertRaises(ValueError):
                score(items, rows[:-1], ARMS, candidate)
