import gzip
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase

from backend.benchmark import import_pairs
from study import (
    ARMS,
    CAP,
    SEEDS,
    Gates,
    check_suite,
    decision,
    oracle,
    search,
    signature_suite,
    variations,
)


class StudyTests(TestCase):
    def test_every_twin(self):
        dev, hold, _ = check_suite(signature_suite())
        for c in dev:
            v = variations(c)
            self.assertEqual(len({t.key for t in v}), 6)
            self.assertEqual(v[0].answer, c.answer)
            self.assertNotEqual(v[1].answer, c.answer)
            self.assertTrue(all(oracle(t.question) == t.answer for t in v))
        with self.assertRaises(ValueError):
            variations(hold[0])

    def test_adapter(self):
        with TemporaryDirectory() as d:
            a, b = Path(d) / "a", Path(d) / "b"
            good = dict(id="one", family="dev", passed=True, critical=True)
            a.write_text(json.dumps(good))
            b.write_text(json.dumps({**good, "passed": False}))
            report = import_pairs(a, b)
            self.assertFalse(report["official"])
            self.assertEqual(report["critical"], ["one"])
            for malformed in [
                a.read_text() + "\n" + a.read_text(),
                "{}",
                json.dumps({**good, "passed": 1}),
                json.dumps({**good, "family": "other"}),
            ]:
                b.write_text(malformed)
                with self.assertRaises(ValueError):
                    import_pairs(a, b)

    def test_protected_gates(self):
        row = dict(
            case="a",
            passed=True,
            critical=True,
            ms=2,
            input=2,
            output=1,
            genes=["verify"],
        )
        fail = {**row, "passed": False}
        s = dict(
            baseline=[fail],
            chosen=[row],
            before=[row],
            after=[row],
            genes=["verify"],
            stress=[[row], [row]],
            ledger=[row],
        )
        self.assertEqual(decision(s, [s] * 3), [])
        self.assertIn("insufficient repeatability", decision(s, [s]))
        self.assertIn("token budget", decision(s, [s] * 3, Gates(max_tokens=1)))
        self.assertIn("latency budget", decision(s, [s] * 3, Gates(max_ms=1)))
        broken = dict(
            s, baseline=[row], chosen=[fail], after=[fail], stress=[[row], [fail]]
        )
        self.assertTrue(
            {"critical regression", "reserved regression", "incomplete twin coverage"}
            <= set(decision(broken, [broken] * 3))
        )

    def test_no_holdout_request_and_screening(self):
        class Fake:
            def ask(self, seed, genes, c):
                if c.reserved:
                    raise AssertionError("Leak")
                return dict(
                    case=c.key,
                    passed=c.critical and not genes,
                    critical=c.critical,
                    expected=c.answer,
                    actual="x",
                    question=c.question,
                    family=c.family,
                    input=1,
                    output=1,
                    ms=1,
                    genes=genes,
                )

        dev, _, _ = check_suite(signature_suite())
        r = search(Fake(), dev, 11, "darwin")
        self.assertTrue(r["saved"] > 0)
        self.assertEqual(len(r["history"]), 2)
        self.assertNotEqual(r["history"][0]["genes"], r["history"][1]["genes"])
        self.assertFalse(r["genes"])

    def test_replay(self):
        f = Path(__file__).resolve().parents[1] / "evidence/paired.json.gz"
        data = json.loads(gzip.decompress(f.read_bytes()))
        self.assertEqual(len(data["study"]), len(SEEDS) * len(ARMS))
        self.assertTrue(
            all(
                r["passed"] == (r["actual"] == r["expected"])
                for r in data["evidence"].values()
            )
        )
        for rows in [data["study"], data["pilot"]]:
            for s in rows:
                self.assertLessEqual(len(s["ledger"]), CAP)
                self.assertTrue(set(s["ledger"]) <= data["evidence"].keys())
                self.assertEqual(len(s["after"]), 7)
                self.assertEqual(len(s["chosen"]), 18)
        for metric in data["table"]:
            group = [t for t in data["study"] if t["arm"] == metric["arm"]]
            self.assertEqual(sum(len(t["ledger"]) for t in group), metric["calls"])
            for key, field in [("dev", "chosen"), ("hold", "after")]:
                total = sum(
                    data["evidence"][i]["passed"] for t in group for i in t[field]
                )
                self.assertAlmostEqual(metric[key], total / len(group), places=2)
