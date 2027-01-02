"""Matched, retrospective factorial replay. No private data or model requests."""
import gzip
import hashlib
import json
from collections import Counter
from dataclasses import replace
from itertools import product

from backend.engine import optimize
from backend.suite import Example
from tools.public_transfer import ARCHIVE

# Full policy coverage across all three seeds is required.
POLICIES = ("basic", "defaults", "schema", "defaults+schema", "defaults+empty",
            "defaults+schema+syntax", "defaults+empty+syntax")
ARMS = ("fixed", "failures", "successes", "memory", "adaptive", "both")


def grid(data):
    cases, predictions = {}, {}
    for trial in data["study"]:
        if trial["arm"] != "darwin":
            continue
        for key in trial["baseline"]:
            row = data["evidence"][key]
            name = row["case"]
            case = Example(name, name.split("/")[0], row["question"], row["expected"])
            if cases.setdefault(name, case) != case:
                raise ValueError("Case drift")
    if len(cases) != 18:
        raise ValueError("Incomplete development roster")
    for row in data["evidence"].values():
        key = row["case"]
        genes = "+".join(row["genes"])
        if key not in cases or genes not in ("", *POLICIES):
            continue
        k = (row["seed"], genes, key)
        if (k in predictions or row["question"] != cases[key].question
                or row["expected"] != cases[key].answer
                or row["passed"] is not (row["actual"] == row["expected"])):
            raise ValueError("Unpaired or duplicate prediction")
        predictions[k] = row
    if set(predictions) != set(product((11, 23, 41), ("", *POLICIES), cases)):
        raise ValueError("Incomplete policy grid")
    return list(cases.values()), predictions


def history(dev, rows):
    def hits(name):
        return {c.key for c in dev if rows[11, name, c.key]["passed"]}
    base = hits("")
    return [dict(fix=dict(guidance=p, verify=False), repairs=len(hits(p)-base),
                 regressions=len(base-hits(p))) for p in POLICIES]


def run(cases, rows, seed, order, arm):
    prior = history([c for c in cases if not c.reserved], rows) if arm not in ("fixed", "adaptive") else []
    if arm == "failures":
        prior = [r for r in prior if r["regressions"]]
    if arm == "successes":
        prior = [r for r in prior if r["repairs"] and not r["regressions"]]
    names = {c.question: c.key for c in cases}
    proposals = iter(order)
    totals = Counter()

    def chat(system, prompt, stage):
        if stage == "proposal":
            totals["proposal_slots"] += 1
            return json.dumps(dict(guidance=next(proposals)))
        name = system.splitlines()[0] if stage in ("candidate", "reserved_selected") else ""
        if stage == "reserved_selected" and name not in POLICIES:
            name = ""
        row = rows[seed, name, names[prompt]]
        totals["prediction_slots"] += 1
        totals["prediction_tokens"] += row["input"] + row["output"]
        return row["actual"]

    n = sum(not c.reserved for c in cases)
    cap = n + 2 * (n + 1) + 2 * (len(cases)-n)
    result = optimize(cases, chat, rounds=len(order), budget=cap, prior=prior,
                      adaptive=arm in ("adaptive", "both"))
    winner = result["candidates"][result["selected"]]
    reserved = result["reserved"]
    if winner["losses"] or winner["parent_losses"] or result["calls"] > cap:
        raise ValueError("Development gate or cap violation")
    if totals["proposal_slots"] + totals["prediction_slots"] != result["calls"]:
        raise ValueError("Invalid accounting")
    return dict(totals, cap=cap, calls=result["calls"], baseline=reserved["baseline"],
                selected=reserved["selected"], losses=len(reserved["losses"]),
                cases=reserved["total"], skipped=result["allocation"]["skipped"],
                changed=int(bool(winner["id"])))


def replay():
    raw = ARCHIVE.read_bytes()
    cases, rows = grid(json.loads(gzip.decompress(raw)))
    trials = []
    for seed, family, rotation in product((23, 41), sorted({c.family for c in cases}), range(len(POLICIES))):
        split = [replace(c, reserved=c.family == family) for c in cases]
        order = POLICIES[rotation:] + POLICIES[:rotation]
        arms = {a: run(split, rows, seed, order, a) for a in ARMS}
        trials.append(dict(seed=seed, family=family, rotation=rotation, arms=arms))
    totals = {a: dict(sum((Counter(t["arms"][a]) for t in trials), Counter())) for a in ARMS}
    for arm in ARMS:
        for k in trials[0]["arms"][arm]:
            totals[arm].setdefault(k, 0)
    cost = len(cases)*(len(POLICIES)+1)
    folds = len({c.family for c in cases})
    for arm, counts in totals.items():
        build = 0 if arm in ("fixed", "adaptive") else cost
        counts["with_shared_history"] = counts["calls"] + build
        counts["with_independent_fold_history"] = counts["calls"] + build*(folds-1)
    return dict(official=False, archive_sha256=hashlib.sha256(raw).hexdigest(),
                matched_trials=len(trials), totals=totals,
                prior_prediction_cost=cost, new_model_calls=0)


if __name__ == "__main__":
    print(json.dumps(replay(), indent=2, sort_keys=True))
