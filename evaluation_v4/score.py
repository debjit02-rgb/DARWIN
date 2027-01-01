"""Offline exact scoring. Only aggregates leave the private directory."""

import json
import math
import sys
from collections import defaultdict
from pathlib import Path
from statistics import mean, median

from evaluation_v2.paired import interval
from evaluation_v3.score import valid
from evaluation_v4.run import (
    ARMS,
    COMMIT,
    DIGEST,
    MODEL,
    OPTIONS,
    POLICY,
    REV,
    frozen,
    sha,
)


def verify(cases, rows, route):
    pairs = {}
    if len(rows) != 2 * len(cases) or len({r["version"] for r in rows}) != 1:
        raise ValueError("Incomplete ledger or mixed runtime")
    for r in rows:
        i, arm = r["index"], r["arm"]
        if (
            type(i) != int
            or not 0 <= i < len(cases)
            or arm not in ARMS
            or (i, arm) in pairs
        ):
            raise ValueError("Unexpected or duplicate call")
        q = cases[i]["question"]
        if (
            r["digest"] != DIGEST
            or r["policy"] != POLICY
            or r["question_hash"] != sha(q.encode())
            or r["system_hash"] != sha(route.system(q, arm).encode())
        ):
            raise ValueError("Call mismatch")
        if not math.isfinite(r["ms"]) or r["ms"] < 0:
            raise ValueError("Invalid timing")
        for k in ("input", "output"):
            if r[k] is None and r["failure"]:
                continue
            if type(r[k]) != int or r[k] < 0:
                raise ValueError("Invalid usage")
        pairs[i, arm] = r
    return pairs


def summarize(items):
    blocks = defaultdict(list)
    for root, before, after in items:
        blocks[root].append((before, after, int(after) - int(before)))

    def ci(k):
        return [
            round(v, 6)
            for v in interval([mean(t[k] for t in b) for b in blocks.values()])
        ]

    a = sum(x for _, x, y in items)
    b = sum(y for _, x, y in items)
    losses = sum(x and not y for _, x, y in items)
    n = len(items)
    return {
        "n": n,
        "roots": len(blocks),
        "control": a,
        "candidate": b,
        "control_accuracy": a / n,
        "candidate_accuracy": b / n,
        "control_ci95": ci(0),
        "candidate_ci95": ci(1),
        "fixes": b - a + losses,
        "losses": losses,
        "regression_rate": losses / a if a else None,
        "delta": (b - a) / n,
        "paired_ci95": ci(2),
    }


def usage(rows):
    ms = sorted(r["ms"] for r in rows)
    return {
        "calls": len(rows),
        "failures": sum(bool(r["failure"]) for r in rows),
        "invalid": sum(not valid(r["raw"].strip()) for r in rows),
        "input_tokens": sum(r["input"] or 0 for r in rows),
        "output_tokens": sum(r["output"] or 0 for r in rows),
        "missing_usage": sum(None in (r["input"], r["output"]) for r in rows),
        "total_ms": round(sum(ms), 2),
        "median_ms": round(median(ms), 2),
        "p95_ms": round(ms[math.ceil(0.95 * len(ms)) - 1], 2),
    }


def score(d):
    route = frozen(d)
    blob = (d / "sealed.json").read_bytes()
    if sha(blob) != COMMIT:
        raise ValueError("Commitment mismatch")
    cases = json.loads(blob)["cases"]
    ledger = (d / "responses.jsonl").read_bytes()
    rows = list(map(json.loads, ledger.splitlines()))
    pairs = verify(cases, rows, route)
    triples = []
    groups = defaultdict(list)
    differences = defaultdict(int)
    for i, c in enumerate(cases):
        q = c["question"]
        kind = "bound" if q.startswith(route.BOUND) else "function"
        a, b = [pairs[i, arm] for arm in ARMS]
        differences[kind] += a["raw"] != b["raw"]
        ok = [not r["failure"] and r["raw"].strip() == c["expected"] for r in (a, b)]
        triples.append((q, *ok))
        for g in (
            "all",
            kind,
            c["variant"],
            "stress" if c["domain"] == "stress" else "stdlib",
        ):
            groups[g].append((c["root"], *ok))
    return {
        "official": False,
        "revision": REV,
        "policy_sha256": POLICY,
        "commitment": COMMIT,
        "ledger_sha256": sha(ledger),
        "model": MODEL,
        "digest": DIGEST,
        "options": OPTIONS,
        "ollama": rows[0]["version"],
        "review": route.review(triples),
        "raw_differences": differences,
        "usage": {arm: usage([r for r in rows if r["arm"] == arm]) for arm in ARMS},
        "scores": {g: summarize(items) for g, items in groups.items()},
    }


if __name__ == "__main__":
    print(json.dumps(score(Path(sys.argv[1]).resolve()), indent=2))
