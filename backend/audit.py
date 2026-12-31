"""Post-selection checks. Never use the reserved split to generate a proposal."""
import ast
from collections import Counter
from dataclasses import replace
from time import monotonic

from .engine import Policy, optimize
from .suite import check_suite


def twins(case):
    """An optional keyword must preserve the answer. Making it required must change it."""
    if case.reserved:
        raise ValueError("Only development cases may generate twins")
    kind, signature = case.question.split("\nSignature: ", 1)
    node = ast.parse("def " + signature + ": pass").body[0]
    args = node.args
    used = {a.arg for a in ast.walk(args) if isinstance(a, ast.arg)}
    name = "revision"
    while name in used:
        name += "_"
    args.kwonlyargs.append(ast.arg(arg=name))
    args.kw_defaults.append(ast.Constant(value=None))
    def render():
        return kind + "\nSignature: " + node.name + "(" + ast.unparse(args) + ")"
    same = replace(case, key=case.key + "/optional", question=render())
    args.kw_defaults[-1] = None
    answer = name if case.answer == "(none)" else case.answer + ", " + name
    changed = replace(case, key=case.key + "/required", question=render(), answer=answer)
    return same, changed


def classify(expected, actual):
    if actual == expected:
        return "pass"
    def names(text):
        return [] if text == "(none)" else [s.strip() for s in text.split(",")]
    a, b = names(expected), names(actual)
    if a == b:
        return "format"
    if Counter(a) == Counter(b):
        return "order"
    if not Counter(a) - Counter(b):
        return "extra"
    if not Counter(b) - Counter(a):
        return "missing"
    return "other"


def autopsy(result):
    rows = result["candidates"]
    report = []
    for row in rows:
        hits = {e["key"] for e in row["evidence"] if e["passed"]}
        diffs = []
        for i in row["parents"]:
            parent = rows[i]
            previous = {e["key"] for e in parent["evidence"] if e["passed"]}
            diffs.append(dict(parent=i, fixed=sorted(hits-previous), broken=sorted(previous-hits),
                              changed_fields=[k for k,v in row["policy"].items()
                                              if parent["policy"][k] != v]))
        errors = Counter(classify(e["expected"], e["actual"]) for e in row["evidence"]
                         if not e["passed"])
        report.append(dict(id=row["id"], comparisons=diffs, errors=dict(errors)))
    return report


def run_audit(cases, chat, *, pairs=0, budget=96, rounds=3, emit=lambda e: None,
              equal=lambda a, b: a == b, prior=()):
    start = monotonic()
    dev, hold, _ = check_suite(cases)
    if type(pairs) is not int or not 0 <= pairs <= len(dev):
        raise ValueError("Invalid pair count")
    # Interleave families so small runs still cover distinct source groups.
    groups = {}
    for c in dev:
        groups.setdefault(c.family, []).append(c)
    ordered = [group[i] for i in range(len(dev)) for group in groups.values() if i < len(group)]
    tests = [(c, *twins(c)) for c in ordered[:pairs]]
    def progress(event):
        emit({**event, "budget": budget})
    result = optimize(cases, chat, budget=budget-4*pairs, rounds=rounds, equal=equal, emit=progress, prior=prior)
    result["budget"] = budget
    rows = result["candidates"]
    winner = rows[result["selected"]]
    result["autopsy"] = autopsy(result)
    report = []
    for original, same, changed in tests:
        record = {"source": original.key, "family": original.family}
        for label, row in [("baseline", rows[0]), ("selected", winner)]:
            original_pass = next(e["passed"] for e in row["evidence"] if e["key"] == original.key)
            outcomes = []
            for case in (same, changed):
                result["calls"] += 1
                stage = "stress_" + label
                progress(dict(stage=stage, calls=result["calls"], completed=len(rows)))
                actual = chat(Policy(**row["policy"]).instructions(), case.question, stage)
                if type(actual) is not str or not actual.strip():
                    raise ValueError("Empty stress response")
                outcomes.append(dict(key=case.key, question=case.question, actual=actual.strip(),
                                     expected=case.answer, passed=equal(actual.strip(), case.answer)))
            record[label] = dict(original=original_pass, twins=outcomes,
                                 passed=original_pass and all(t["passed"] for t in outcomes))
        report.append(record)
    result["stress"] = dict(pairs=pairs, evidence=report,
                            **{key: sum(r[key]["passed"] for r in report) for key in ("baseline","selected")},
                            losses=[x["key"] for r in report for x,y in
                                    zip(r["baseline"]["twins"], r["selected"]["twins"])
                                    if x["passed"] and not y["passed"]])
    result["elapsed_seconds"] = round(monotonic()-start, 3)
    return result
