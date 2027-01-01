"""Offline paired scoring and overlapping error tags."""

import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

from evaluation_v4.score import summarize, usage
from evaluation_v6.recount import failures
from evaluation_v7.harness import (
    CONTROLS,
    DEV,
    REV,
    cases,
    prior,
    schedule,
    verified_system,
    verify,
)


def score(items, rows, arms=CONTROLS, candidate=None):
    plan = list(schedule(len(items), arms))
    if not items or len(rows) != len(plan):
        raise ValueError("Incomplete comparison")
    verify(rows, plan, [c["question"] for c in items], rows[0]["version"], candidate)
    pairs = {(r["index"], r["arm"]): r for r in rows}
    ok = {
        (i, a): not r["failure"] and r["raw"].strip() == items[i]["expected"]
        for (i, a), r in pairs.items()
    }
    metrics = {}
    for a in arms:
        by_type = {}
        for kind in ("function", "bound"):
            ids = [i for i, c in enumerate(items) if c["kind"] == kind]
            tags = Counter(
                t for i in ids if not ok[i, a] for t in failures(items[i], pairs[i, a])
            )
            by_type[kind] = {
                **usage([pairs[i, a] for i in ids]),
                "correct": sum(ok[i, a] for i in ids),
                "overlapping_errors": dict(tags),
            }
        metrics[a] = {
            **usage([pairs[i, a] for i in range(len(items))]),
            "by_type": by_type,
        }
    comparisons = {}
    target = arms[-1]
    for base in arms[:-1]:
        groups = defaultdict(list)
        triples = []
        drift = 0
        for i, c in enumerate(items):
            before, after = ok[i, base], ok[i, target]
            triples.append((c["question"], before, after))
            drift += (
                c["kind"] == "function"
                and pairs[i, base]["raw"] != pairs[i, target]["raw"]
            )
            for g in ("all", c["kind"], c["variant"]):
                groups[g].append((c["root"], before, after))
        comparisons[base] = {
            "scores": {g: summarize(x) for g, x in groups.items()},
            "ordinary_raw_drift": drift,
            "review": prior.v4.review(triples),
        }
    return {
        "official": False,
        "mode": "prompt-only",
        "model": prior.MODEL,
        "digest": prior.DIGEST,
        "options": prior.OPTIONS,
        "ollama": rows[0]["version"],
        "target": target,
        "arms": metrics,
        "versus": comparisons,
        "gate": all(
            v["review"]["passes_regression_check"] for v in comparisons.values()
        ),
    }


if __name__ == "__main__":
    verified_system(REV)
    ledger = (Path(sys.argv[1]) / "responses.jsonl").read_bytes()
    report = score(cases(DEV), list(map(json.loads, ledger.splitlines())))
    print(
        json.dumps(
            {
                **report,
                "split": "public development",
                "ledger_sha256": prior.sha(ledger),
                "controls_revision": REV,
            },
            indent=2,
        )
    )
