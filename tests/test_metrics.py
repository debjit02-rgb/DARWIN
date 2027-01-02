from copy import deepcopy
import gzip
import json
from unittest import TestCase

from backend.metrics import paired, run_metrics
from backend.public_report import REPORT
from backend.release import decide
from tests.test_release_stress import simulate
from tools.evidence_report import OUTPUT, ROOT, build, controls, render, trials


class MetricsTests(TestCase):
    def test_report_integrity(self):
        self.assertEqual(build(), REPORT)
        self.assertEqual(OUTPUT.read_text(), render())
        self.assertFalse(REPORT["official"])
        self.assertEqual(len(REPORT["trials"]),18)
        self.assertEqual(len(REPORT["sources"]),6)
        self.assertEqual(REPORT["replay"]["arms"][-1]["savings_pct"],7.21)
        self.assertEqual([t["scores"]["gain_pp"] for t in REPORT["domains"]],[40,0,-40])
        self.assertEqual([t["observed"] for t in REPORT["future_agi"]["native_controls"]],["Passed","Failed"])
        self.assertEqual([t["reserved"]["candidate"] for t in REPORT["future_agi"]["local_equals_demos"]],[8,7])
        with gzip.open(ROOT/"evidence/paired.json.gz") as f:
            source = json.load(f)
        for row in source["table"]:
            arm = [t for t in REPORT["trials"] if t["arm"] == row["arm"]]
            for a, b in (("logical_calls","calls"), ("ledger_ms","ms"), ("tokens","tokens")):
                self.assertEqual(sum(r[a] for r in arm),row[b])
            self.assertEqual(sum(r[s]["regressions"] for r in arm for s in ("development","reserved")),
                             row["regressions"])
        source["study"].pop()
        with self.assertRaises(ValueError):
            trials(source)

    def test_reject_inconsistent_controls_and_pairs(self):
        sample = json.loads((ROOT/"evidence/native-controls.json").read_text())
        sample["results"][1]["value"] = "Passed"
        with self.assertRaises(ValueError):
            controls(sample)
        item = {"key":"a","passed":True}
        for second in ([],[item,item],[dict(item,key="b")],[dict(item,passed=1)]):
            with self.assertRaises(ValueError):
                paired([item],second)

    def test_rollback_preserves_diagnostic_counts(self):
        result, _ = simulate("loss")
        result["release"] = decide(result)
        before = deepcopy(result)
        data = run_metrics(result)
        self.assertEqual(data["effective"],0)
        self.assertEqual(data["reserved"]["regressions"],1)
        self.assertIsNone(data["tokens"])
        self.assertEqual(result,before)
        result["reserved"]["after"].clear()
        self.assertIsNone(run_metrics(result))
