"""Private offline scoring. Standard output contains aggregate data only."""

import ast
import json
import math
import sys
from collections import defaultdict
from pathlib import Path

from evaluation_v4.score import summarize, usage
from evaluation_v5.run import (
    ARMS,
    COMMIT,
    DIGEST,
    MODEL,
    OPTIONS,
    POLICY,
    REV,
    check,
    sha,
    system,
    v4,
    v5,
)


def verify(cases, rows):
    if len(rows) != len(ARMS) * len(cases) or len({r["version"] for r in rows}) != 1:
        raise ValueError("Incomplete or mixed runtime")
    pairs = {}
    for r in rows:
        i, a = r["index"], r["arm"]
        if (
            type(i) != int
            or not 0 <= i < len(cases)
            or a not in ARMS
            or (i, a) in pairs
        ):
            raise ValueError("Bad or duplicate call")
        q = cases[i]["question"]
        if (
            r["digest"] != DIGEST
            or r["policy"] != POLICY
            or r["question_hash"] != sha(q.encode())
            or r["system_hash"] != sha(system(q, a).encode())
        ):
            raise ValueError("Wrong model, policy or input")
        if not math.isfinite(r["ms"]) or r["ms"] < 0:
            raise ValueError("Bad latency")
        for k in ("input", "output"):
            if r[k] is None and r["failure"]:
                continue
            if type(r[k]) != int or r[k] < 0:
                raise ValueError("Bad usage")
        pairs[i, a] = r
    return pairs


def compare(cases, pairs, base):
    groups = defaultdict(list)
    triples = []
    drift = 0
    for i, c in enumerate(cases):
        q = c["question"]
        kind = "bound" if q.startswith(v4.BOUND) else "function"
        a, b = pairs[i, base], pairs[i, "v5"]
        drift += kind == "function" and a["raw"] != b["raw"]
        ok = [not r["failure"] and r["raw"].strip() == c["expected"] for r in (a, b)]
        triples.append((q, *ok))
        for g in ("all", kind, c["variant"]):
            groups[g].append((c["root"], *ok))
    return {
        "review": v5.review(triples),
        "ordinary_raw_drift": drift,
        "scores": {g: summarize(items) for g, items in groups.items()},
    }


def omissions(cases, pairs, arm):
    # Diagnostic only. Never change a prediction or its exact-match score.
    total = missed = added = added_missed = 0
    for i, c in enumerate(cases):
        args = (
            ast.parse("def " + c["question"].split("\nSignature: ")[1] + ": pass")
            .body[0]
            .args
        )
        required = [
            p.arg for p, d in zip(args.kwonlyargs, args.kw_defaults) if d is None
        ]
        names = pairs[i, arm]["raw"].strip().split(", ")
        total += len(required)
        missed += sum(k not in names for k in required)
        if c["variant"] == "required":
            added += 1
            added_missed += required[-1] not in names
    return {
        "required_kw": total,
        "missing_kw": missed,
        "added_kw": added,
        "missing_added_kw": added_missed,
    }


def score(d):
    check()
    blob = (d / "sealed.json").read_bytes()
    if sha(blob) != COMMIT:
        raise ValueError("Wrong holdout")
    cases = json.loads(blob)["cases"]
    ledger = (d / "responses.jsonl").read_bytes()
    rows = list(map(json.loads, ledger.splitlines()))
    pairs = verify(cases, rows)
    comparisons = {a: compare(cases, pairs, a) for a in ARMS[:-1]}
    return {
        "official": False,
        "same_account_development": True,
        "revision": REV,
        "policy_sha256": POLICY,
        "commitment": COMMIT,
        "ledger_sha256": sha(ledger),
        "model": MODEL,
        "digest": DIGEST,
        "options": OPTIONS,
        "ollama": rows[0]["version"],
        "gate": all(
            c["review"]["passes_regression_check"] for c in comparisons.values()
        ),
        "v5_vs": comparisons,
        "arms": {
            a: {
                **usage([r for r in rows if r["arm"] == a]),
                **omissions(cases, pairs, a),
            }
            for a in ARMS
        },
    }


if __name__ == "__main__":
    print(json.dumps(score(Path(sys.argv[1])), indent=2))
