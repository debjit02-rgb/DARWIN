"""Entirely synthetic counts. No inference or access to evaluation files."""
import json
import unittest

from tools import check_v6_report as audit


def pair(n, roots, fixes, losses):
    control = n // 2
    candidate = control + fixes - losses
    return dict(n=n, roots=roots, control=control, candidate=candidate,
                fixes=fixes, losses=losses, control_accuracy=control/n,
                candidate_accuracy=candidate/n, delta=(candidate-control)/n,
                regression_rate=losses/control)


def comparison(loss=0):
    scores = {
        "all": pair(192, 64, 2 + loss, loss),
        "function": pair(96, 32, 0, 0),
        "bound": pair(96, 32, 2 + loss, loss),
        "original": pair(64, 64, 0, 0),
        "optional": pair(64, 64, 0, 0),
        "required": pair(64, 64, 2 + loss, loss),
    }
    groups = {k: {v: scores[k][v] for v in ("n", "fixes", "losses")}
              for k in ("function", "bound")}
    review = dict(groups=groups, passes_regression_check=not loss)
    return dict(scores=scores, ordinary_raw_drift=0, review=review)


def fixture():
    return dict(official=False, freeze=audit.REVISION, ledger_sha256="1"*64,
                commitment=audit.COMMITMENT, digest=audit.DIGEST, ollama="0.40.21",
                options=audit.OPTIONS.copy(), gate=True,
                v6_vs={k: comparison() for k in audit.CONTROLS},
                arms={k: dict(calls=192, failures=0, missing_usage=0)
                      for k in (*audit.CONTROLS, "v6")})


class AggregateTests(unittest.TestCase):
    def test_raw_drift_alone_does_not_veto(self):
        report = fixture()
        report["v6_vs"]["original"]["ordinary_raw_drift"] = 1
        result = audit.check(report)
        self.assertTrue(result["gate"])
        self.assertEqual(len(result["warnings"]), 1)

    def test_one_comparator_loss_despite_net_gain(self):
        report = fixture()
        report["v6_vs"]["v5"] = comparison(1)
        with self.assertRaisesRegex(ValueError, "overall verdict"):
            audit.check(report)
        report["gate"] = False
        self.assertEqual(audit.check(report)["vetoes"], ["v5: regressions"])
        report["v6_vs"]["v5"]["review"]["passes_regression_check"] = True
        with self.assertRaisesRegex(ValueError, "v5 verdict"):
            audit.check(report)

    def test_function_change_veto(self):
        report = fixture()
        case = report["v6_vs"]["v4"]
        for name in ("function", "bound"):
            case["scores"][name] = pair(96, 32, 1, 0)
            case["review"]["groups"][name]["fixes"] = 1
        case["ordinary_raw_drift"] = 1
        with self.assertRaisesRegex(ValueError, "V6 totals"):
            audit.check(report)
        report["gate"] = case["review"]["passes_regression_check"] = False
        report["v6_vs"] = dict.fromkeys(audit.CONTROLS, case)
        self.assertEqual(audit.check(report)["vetoes"],
                         [k + ": ordinary correctness changed" for k in audit.CONTROLS])

    def test_incomplete_and_inconsistent(self):
        for mutate in (
            lambda r: r.pop("commitment"),
            lambda r: r.update(official=True),
            lambda r: r.update(freeze="different"),
            lambda r: r["options"].update(temperature=False),
            lambda r: r["arms"]["v6"].update(calls=133),
            lambda r: r["arms"]["v4"].update(failures=190),
            lambda r: r["v6_vs"].pop("v5"),
            lambda r: r["v6_vs"]["v5"]["scores"]["bound"].update(roots=31),
            lambda r: r["v6_vs"]["v5"]["scores"]["all"].update(delta=0),
            lambda r: r["v6_vs"]["v4"]["scores"].update(optional=pair(64, 64, 1, 0)),
            lambda r: r["v6_vs"]["v4"]["scores"]["all"].update(losses=-1),
        ):
            report = fixture()
            mutate(report)
            with self.subTest(change=mutate), self.assertRaises(ValueError):
                audit.check(report)

    def test_duplicate_keys(self):
        with self.assertRaises(ValueError):
            json.loads('{"gate": false, "gate": true}', object_pairs_hook=audit.unique_fields)
