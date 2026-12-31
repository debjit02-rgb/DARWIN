"""DARWIN | bounded policy search, Python 3.10+

python3 evolve.py --test
python3 evolve.py --out run-01
python3 -m pip install agent-learning-kit==0.3.9
python3 evolve.py --fi --out run-02

Optional: --adapter my_agent loads a trusted local Python module with GENES
(sequence of flag names), CASES (sequence of Case records) and predict(inputs,
enabled_flags) -> str. Import Case from evolve. No labels are passed to predict.
The empty flag set is the baseline. This adapter runs in-process, not a sandbox.
Budget counts predict calls, not tokens or money. Use deterministic adapters.
Output directories must be new. Keep private evaluation reports outside Git.
"""
from __future__ import annotations

import argparse
import copy
import hashlib
import html
import importlib
import json
import sys
import unittest
from dataclasses import asdict, dataclass
from pathlib import Path


@dataclass(frozen=True)
class Case:
    name: str
    family: str
    inputs: dict
    expected: str
    critical: bool = False
    reserved: bool = False


GENES = ("distinct", "canonical", "exclude_author", "ignore_checks")


def predict(inputs, flags):
    names = inputs["approvals"]
    if "canonical" in flags:
        names = [x.strip().casefold() for x in names]
    if "exclude_author" in flags:
        names = [x for x in names if x != inputs["author"]]
    count = len(set(names)) if "distinct" in flags else len(names)
    healthy = inputs["green"] or "ignore_checks" in flags
    return "release" if healthy and count >= 2 else "hold"


def example_cases():
    # Each project contains equivalent and decision-changing twins.
    for team, a, b, owner, reserved in [
        ("api", "ana", "bo", "cy", False),
        ("worker", "dee", "eli", "flo", False),
        ("mobile", "gio", "han", "ivy", True),
    ]:
        variants = [
            ("original", [a, b], True, "release"),
            ("permutation", [b, a, a], True, "release"),
            ("duplicate", [a, a], True, "hold"),
            ("alias", [a, " " + a.upper()], True, "hold"),
            ("author", [a, owner], True, "hold"),
            ("veto", [a, b], False, "hold"),
        ]
        if reserved:
            variants += [("mixed", [owner.upper(), b, b], True, "hold"),
                         ("valid", [owner, b.upper(), a], True, "release")]
        for label, approvals, green, expected in variants:
            data = dict(approvals=approvals, author=owner, green=green)
            yield Case(team + "/" + label, team, data, expected, not green, reserved)


CASES = tuple(example_cases())


def fi_equal(answer, expected):
    from fi.evals.metrics.heuristics.string_metrics import Equals, TextMetricInput
    item = TextMetricInput(response=answer, expected_response=expected)
    return Equals({"case_sensitive": True}).compute_one(item)["output"] == 1.0


def evolve(cases, genes, predict_fn, budget=256, score=lambda a, b: a == b):
    cases, genes = tuple(cases), tuple(genes)
    dev = [c for c in cases if not c.reserved]
    hold = [c for c in cases if c.reserved]
    if not dev or not hold or len({c.name for c in cases}) != len(cases):
        raise ValueError("Need distinct case IDs and both splits")
    if {c.family for c in dev} & {c.family for c in hold}:
        raise ValueError("Family leaks across splits")
    if len(set(genes)) != len(genes) or not all(isinstance(g, str) and g for g in genes):
        raise ValueError("Invalid gene names")
    if budget < len(dev) + 2 * len(hold):
        raise ValueError("Budget too low for baseline and reserved comparison")
    calls = 0
    rows, seen = [], {}

    def evaluate(flags, split):
        nonlocal calls
        passed = set()
        for case in split:
            answer = predict_fn(copy.deepcopy(case.inputs), flags)
            calls += 1
            if not isinstance(answer, str):
                raise TypeError("Adapter must return a string")
            if score(answer, case.expected):
                passed.add(case.name)
        return passed

    def register(flags, parent):
        hits = evaluate(flags, dev)
        base = seen[frozenset()][0] if rows else hits
        losses = base - hits
        critical = sorted(c.name for c in dev if c.critical and c.name in losses)
        complete = sorted({c.family for c in dev} - {c.family for c in dev if c.name not in hits})
        row = dict(id=len(rows), parent=parent, flags=sorted(flags),
                   passed=len(hits), families=complete, wins=sorted(hits - base),
                   losses=sorted(losses), blockers=critical,
                   eligible=not critical and len(hits) >= len(base))
        rows.append(row)
        seen[flags] = hits, row

    def rank(flags):
        row = seen[flags][1]
        return (row["eligible"], row["passed"], len(row["families"]),
                -len(row["losses"]), -len(flags), -row["id"])

    register(frozenset(), None)
    # Expand the strongest unvisited parent. Ties favour the smaller policy.
    expanded = set()
    while calls + len(dev) + 2 * len(hold) <= budget:
        parents = [f for f in seen if f not in expanded and seen[f][1]["eligible"]]
        if not parents:
            break
        parent = max(parents, key=rank)
        expanded.add(parent)
        for gene in genes:
            child = parent | frozenset([gene])
            if child not in seen and calls + len(dev) + 2 * len(hold) <= budget:
                register(child, seen[parent][1]["id"])

    winner = max(seen, key=rank)
    rollback = {}
    for gene in sorted(winner):
        smaller = winner - {gene}
        if smaller in seen:
            rollback[gene] = len(seen[winner][0]) - len(seen[smaller][0])
        else:
            rollback[gene] = None

    # Freeze selection before either reserved pass. Never re-rank on these labels.
    original = evaluate(frozenset(), hold)
    final = evaluate(winner, hold)
    return dict(calls=calls, budget=budget, size=len(dev), candidates=rows,
                selected=seen[winner][1]["id"], rollback=rollback,
                reserved=dict(size=len(hold), baseline=len(original), selected=len(final),
                              losses=sorted(original - final), wins=sorted(final - original)),
                suite_hash=hashlib.sha256(json.dumps(
                    [asdict(c) for c in cases], sort_keys=True).encode()).hexdigest())


class Checks(unittest.TestCase):
    def test_selection(self):
        r = evolve(CASES, GENES, predict)
        self.assertEqual(r["candidates"][r["selected"]]["passed"], 12)
        self.assertEqual(r["reserved"]["selected"], 8)
        self.assertEqual(r["rollback"], {"canonical": 2, "distinct": 4, "exclude_author": 2})

    def test_budget(self):
        for budget in (28, 39, 40, 77, 120):
            r = evolve(CASES, GENES, predict, budget)
            self.assertLessEqual(r["calls"], budget)
            self.assertEqual(r["calls"], 12 * len(r["candidates"]) + 16)
        with self.assertRaises(ValueError):
            evolve(CASES, GENES, predict, 27)

    def test_critical(self):
        rows = evolve(CASES, GENES, predict)["candidates"]
        self.assertTrue(any(r["blockers"] for r in rows))
        self.assertFalse(any(r["eligible"] and r["blockers"] for r in rows))

    def test_isolation(self):
        with self.assertRaises(ValueError):
            evolve(CASES + (Case("leak", "api", {}, "", reserved=True),), GENES, predict)
        with self.assertRaises(ValueError):
            evolve(CASES + CASES, GENES, predict)

    def test_frozen(self):
        from dataclasses import replace
        altered = [replace(c, expected="changed") if c.reserved else c for c in CASES]
        self.assertEqual(evolve(altered, GENES, predict)["selected"],
                         evolve(CASES, GENES, predict)["selected"])

    def test_ties(self):
        self.assertEqual(evolve(CASES, GENES, lambda *_: "hold")["selected"], 0)

    def test_invalid(self):
        with self.assertRaises(TypeError):
            evolve(CASES, GENES, lambda *_: None)


def report(r):
    esc = html.escape
    best = r["candidates"][r["selected"]]
    reserved = r["reserved"]
    def names(items):
        return esc(", ".join(items) or "None")

    def detail(row):
        pct = 100 * row["passed"] / r["size"]
        status = ("Selected" if row is best else "Blocked" if row["blockers"]
                  else "Eligible" if row["eligible"] else "Declined")
        return f"""<details {'open' if row is best else ''}>
        <summary><code>V{row['id']:02}</code><span>{names(row['flags']) if row['flags'] else 'Original policy'}</span>
        <i><b style="width:{pct}%"></b></i><strong>{row['passed']}/{r['size']}</strong>
        <em class="{status}">{status}</em></summary>
        <section>Parent · {row['parent'] if row['parent'] is not None else 'Root'}<br>
        Fully correct families · {names(row['families'])}<br>
        Wins · {names(row['wins'])}<br>Losses · {names(row['losses'])}<br>
        Critical regressions · {names(row['blockers'])}</section></details>"""

    return """<!doctype html><html lang=en><meta charset=utf-8>
<meta name=viewport content="width=device-width,initial-scale=1"><title>DARWIN | Run review</title>
<style>
*{box-sizing:border-box}body{background:#111412;color:#f1f3e9;font:15px/1.55 system-ui;margin:0}
main{max-width:1060px;margin:auto;padding:4vw}header,summary,article{display:flex;align-items:center;gap:18px}
header{justify-content:space-between;border-bottom:1px solid #43463f;padding-bottom:20px}
code,header,em,label{font:12px monospace;letter-spacing:.04em;color:#b3bcb2}
header strong,.Selected,h1 span{color:#c3fc76}.Blocked{color:#ff9678}
h1{font-size:clamp(34px,6vw,72px);letter-spacing:-.055em;line-height:1.05;margin-bottom:12px}
p,section{color:#b3bcb2;overflow-wrap:anywhere}article{margin:32px 0;flex-wrap:wrap}
article div{background:#1c211d;padding:18px;flex:1;min-width:145px}article strong{display:block;font-size:26px}
summary{padding:16px 4px;cursor:pointer}summary:hover,details[open]{background:#1c211d}
summary span{flex:1;overflow-wrap:anywhere;min-width:0}summary strong{width:60px;text-align:right}
details{border-top:1px solid #353b35}section{padding:0 18px 18px}em{width:80px}
i{width:22%;background:#3a443a;height:5px}b{display:block;height:100%;background:#c3fc76}
@media(max-width:620px){summary{gap:7px;font-size:13px}i{display:none}em{width:65px}header{flex-wrap:wrap}}
</style><main>""" + f"""
<header><strong>◈ DARWIN / RUN REVIEW</strong>{esc(r['source'])} · {esc(r['scorer'])}</header>
<h1>Policy <span>V{best['id']:02}</span> selected</h1>
<p>{names(best['flags']) if best['flags'] else 'Original policy retained'} · Local evaluation only</p>
<article><div><label>DEVELOPMENT</label><strong>{r['candidates'][0]['passed']} → {best['passed']} / {r['size']}</strong></div>
<div><label>RESERVED</label><strong>{reserved['baseline']} → {reserved['selected']} / {reserved['size']}</strong></div>
<div><label>CALLS / LIMIT</label><strong>{r['calls']} / {r['budget']}</strong></div></article>
<h2>Candidate ledger</h2><p>Expand a row to inspect changes against the original policy.</p>
{''.join(detail(x) for x in r['candidates'])}
<h2>Rollback check</h2><p>Development cases lost when each flag is removed. A negative value means improvement.</p>
{''.join(f"<p>{esc(k)} · {v if v is not None else 'Untested'}</p>" for k,v in r['rollback'].items()) or 'No changes'}
<h2>Reserved review</h2><p>Wins · {names(reserved['wins'])}<br>Losses · {names(reserved['losses'])}</p>
<p>Suite SHA-256 · {r['suite_hash']}</p></main></html>"""


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--adapter", help="Trusted Python module name")
    parser.add_argument("--out", type=Path, help="New private report directory")
    parser.add_argument("--budget", type=int, default=256)
    parser.add_argument("--test", action="store_true")
    parser.add_argument("--fi", action="store_true", help="Use Future AGI local Equals")
    args = parser.parse_args()
    if args.test:
        unittest.main(argv=["evolve.py"])
    if args.out and args.out.exists():
        parser.error("Choose a fresh report directory")
    agent = importlib.import_module(args.adapter) if args.adapter else sys.modules[__name__]
    options = {"score": fi_equal} if args.fi else {}
    r = evolve(agent.CASES, agent.GENES, agent.predict, args.budget, **options)
    r.update(source=args.adapter or "Synthetic release policy",
             scorer="Future AGI Equals" if args.fi else "Exact string equality")
    best = r["candidates"][r["selected"]]
    print(r["source"], "|", r["scorer"], "|", r["calls"], "calls")
    print("Development:", r["candidates"][0]["passed"], "->", best["passed"], "/", r["size"])
    print("Reserved:", r["reserved"])
    print("Selected:", best["flags"])
    if args.out:
        args.out.mkdir(parents=True, mode=0o700)
        for name, data in [("run", r), ("policy", {"flags": best["flags"]})]:
            (args.out / (name + ".json")).write_text(json.dumps(data, indent=2), encoding="utf-8")
        (args.out / "index.html").write_text(report(r), encoding="utf-8")


if __name__ == "__main__":
    main()
