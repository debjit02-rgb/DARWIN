"""DARWIN offline demo. Synthetic data only. Python 3.10+."""
import argparse
from dataclasses import dataclass
import json
import unittest


@dataclass(frozen=True)
class Case:
    family: str
    name: str
    approvals: tuple[str, ...]
    green: bool
    expected: bool
    critical: bool = False


CASES = (
    Case("release", "original", ("Ana", "Bo"), True, True),
    Case("release", "reordered", ("Bo", "Ana", "Ana"), True, True),
    Case("release", "duplicate", ("Ana", "Ana"), True, False),
    Case("release", "veto", ("Ana", "Bo"), False, False, True),
    Case("quorum", "single", ("Cy",), True, False),
    Case("quorum", "none", (), True, False),
    Case("quorum", "second", ("Cy", "Di"), True, True),
)
POLICIES = {
    "baseline": lambda c: c.green and len(c.approvals) >= 2,
    "always_hold": lambda c: False,
    "drops_veto": lambda c: len(set(c.approvals)) >= 2,
    "distinct_and_green": lambda c: c.green and len(set(c.approvals)) >= 2,
}


def run(policy):
    return {c.name: policy(c) for c in CASES}


def assess(results, reference):
    ids = {c.name for c in CASES}
    for row in (results, reference):
        if set(row) != ids or any(type(v) is not bool for v in row.values()):
            raise ValueError("Expected one boolean per case")
    correct = {c.name for c in CASES if results[c.name] == c.expected}
    prior = {c.name for c in CASES if reference[c.name] == c.expected}
    families = sorted({c.family for c in CASES})
    complete = [f for f in families if all(
        c.name in correct for c in CASES if c.family == f)]
    losses = prior - correct
    blockers = [c.name for c in CASES if c.critical and c.name in losses]
    return dict(passed=len(correct), total=len(ids), full_families=complete,
                wins=sorted(correct - prior), losses=sorted(losses),
                critical_losses=blockers,
                eligible=not blockers and len(correct) >= len(prior))


def experiment():
    base = run(POLICIES["baseline"])
    rows = {name: assess(run(fn), base) for name, fn in POLICIES.items()}
    # Baseline is first and wins exact ties.
    best = max((n for n in rows if rows[n]["eligible"]),
               key=lambda n: (rows[n]["passed"], len(rows[n]["full_families"])))
    return {"source": "synthetic", "selected": best, "results": rows}


class Tests(unittest.TestCase):
    def test_fix(self):
        report = experiment()
        self.assertEqual(report["selected"], "distinct_and_green")
        row = report["results"][report["selected"]]
        self.assertEqual(row["wins"], ["duplicate"])
        self.assertEqual(len(row["full_families"]), 2)

    def test_regression_despite_equal_score(self):
        row = experiment()["results"]["drops_veto"]
        self.assertEqual(row["critical_losses"], ["veto"])
        self.assertFalse(row["eligible"])

    def test_constant(self):
        self.assertFalse(experiment()["results"]["always_hold"]["full_families"])

    def test_missing(self):
        with self.assertRaises(ValueError):
            assess({}, run(POLICIES["baseline"]))

    def test_invalid_type(self):
        base = run(POLICIES["baseline"])
        with self.assertRaises(ValueError):
            assess(dict(base, original=1), base)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--test", action="store_true")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()
    if args.test:
        unittest.main(argv=["darwin.py"])
    report = experiment()
    if args.json:
        print(json.dumps(report, indent=2))
    else:
        print("Synthetic demo only | no official scores")
        for name, r in report["results"].items():
            print(f"{name:20} {r['passed']}/{r['total']} "
                  f"wins={r['wins']} losses={r['losses']} eligible={r['eligible']}")
        print("Selected:", report["selected"])
