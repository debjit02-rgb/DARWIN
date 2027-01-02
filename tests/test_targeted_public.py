"""Recount public responses without calling the optimizer or model."""

import json
from pathlib import Path
from unittest import TestCase

from tools.repair_review import CASES
from tools.targeted_public import MODES, PIN

DATA = Path(__file__).resolve().parents[1] / "evidence/targeted-public"


def hits(rows, cases):
    return {
        case.key
        for row, case in zip(rows, cases, strict=True)
        if row["text"] == case.answer
    }


class PublicReceipts(TestCase):
    def test_recount(self):
        report = json.loads((DATA / "results.json").read_text())
        self.assertEqual(report["revision"], PIN)
        expected = {(seed, arm) for seed in (23, 41, 67) for arm in MODES}
        prefixes = {}
        mismatches = []
        for item in report["results"]:
            t, m, arm = item["trial"], item["metrics"], item["arm"]
            seed = t["seed"]
            expected.remove((seed, arm))
            calls = [
                json.loads(line)
                for line in (DATA / f"{seed}-{arm}.ndjson").read_text().splitlines()
            ]
            self.assertEqual(len(calls), t["calls"])
            self.assertLessEqual(len(calls), 44)
            for c in calls:
                self.assertEqual(c["key"][:2], [seed, MODES[arm]])
            prefix = [(c["key"][2:], c["text"]) for c in calls[:21]]
            reference = prefixes.setdefault(seed, prefix)
            self.assertEqual(item["prefix_matched"], reference == prefix)
            if reference != prefix:
                mismatches.append(
                    (
                        seed,
                        arm,
                        next(
                            i
                            for i, pair in enumerate(
                                zip(reference, prefix, strict=True)
                            )
                            if pair[0] != pair[1]
                        ),
                    )
                )
            for k in ("input", "output", "seconds"):
                self.assertEqual(round(sum(c[k] for c in calls), 4), t[k])
            self.assertEqual(t["input"] + t["output"], m["tokens"])
            predictions = [c for c in calls if c["key"][2] in ("baseline", "candidate")]
            self.assertEqual(len(predictions), 30)
            base, first, last = scores = [
                hits(predictions[i : i + 10], CASES[:10]) for i in (0, 10, 20)
            ]
            self.assertEqual(list(map(len, scores)), t["scores"])
            self.assertEqual([sorted(base - s) for s in scores], t["regressions"])
            self.assertEqual([sorted(s - base) for s in scores], t["gains"])
            self.assertEqual(len(scores[t["selected"]]), m["development_correct"])
            self.assertEqual(len(scores[t["effective"]]), m["effective_correct"])
            if t["attempts"]:
                self.assertEqual(len((base - first) & last), m["restored"])
                self.assertEqual(len((first - base) & last), m["retained_gains"])
                self.assertEqual(sorted((base & first) - last), m["new_losses"])
            before, after = [
                hits([c for c in calls if c["key"][2] == stage], CASES[10:])
                for stage in ("reserved_baseline", "reserved_selected")
            ]
            self.assertEqual([len(before), len(after)], t["reserved"])
            self.assertEqual(sorted(before - after), sorted(t["reserved_losses"]))
            self.assertEqual(
                len(after if t["effective"] else before), m["effective_reserved"]
            )
            if t["reasons"]:
                self.assertEqual(t["effective"], 0)
            stress = [c["text"] for c in calls if c["key"][2] == "stress_selected"]
            self.assertEqual(
                t["action"] == "accept",
                stress == ["crate", "crate, revision"]
                and bool(after & {"spin_skein", "dye_swatch"})
                and bool(after & {"focus_lens", "clear_prism"})
                and not before,
            )
        self.assertFalse(expected)
        # Regression test for the observed failed pairing, never discard this trial.
        self.assertEqual(mismatches, [(41, "off", 10)])
