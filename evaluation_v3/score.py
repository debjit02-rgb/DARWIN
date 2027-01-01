"""Private labels enter only this offline scoring step."""

import json
import keyword
import statistics
import sys
from pathlib import Path

from evaluation_v2.paired import interval
from evaluation_v3.run import (
    ARMS,
    COMMIT,
    DIGEST,
    MODEL,
    OPTIONS,
    POLICY,
    REV,
    cases,
    sha,
)


def valid(a):
    names = a.split(", ")
    return a == "(none)" or (
        len(names) == len(set(names))
        and all(n.isidentifier() and not keyword.iskeyword(n) for n in names)
    )


def summarize(items, rows):
    pairs = {}
    versions = set()
    for r in rows:
        k = r["index"]
        arm = r["arm"]
        if (
            type(k) is not int
            or not 0 <= k < len(items)
            or arm not in ARMS
            or (arm, k) in pairs
        ):
            raise ValueError("Unexpected or duplicate result")
        if (
            r["digest"] != DIGEST
            or r["policy"] != POLICY
            or r["question_hash"] != sha(items[k]["question"].encode())
        ):
            raise ValueError("Input or policy mismatch")
        if not (0 < r["input"] <= 4096 and 0 <= r["output"] <= 100 and r["ms"] >= 0):
            raise ValueError("Invalid telemetry")
        versions.add(r["version"])
        pairs[arm, k] = r
    if len(pairs) != 2 * len(items) or len(versions) != 1:
        raise ValueError("Incomplete or mixed runtime")
    roots = sorted({c["root"] for c in items})

    def ci(vals):
        return interval(
            [
                statistics.mean(
                    x for x, c in zip(vals, items, strict=True) if c["root"] == root
                )
                for root in roots
            ]
        )

    report = {
        "official": False,
        "parser": False,
        "fallback": False,
        "model": MODEL,
        "digest": DIGEST,
        "version": versions.pop(),
        "policy_commit": REV,
        "policy_sha256": POLICY,
        "suite_sha256": COMMIT,
        "options": OPTIONS,
        "cases": len(items),
        "roots": len(roots),
        "arms": {},
    }
    for arm in ARMS:
        data = [pairs[arm, i] for i in range(len(items))]
        hit = [
            int(
                not r["failure"] and valid(r["answer"]) and r["answer"] == c["expected"]
            )
            for r, c in zip(data, items, strict=True)
        ]
        if arm == "control":
            ref = hit
        delta = [x - y for x, y in zip(hit, ref, strict=True)]
        slices = {}
        for c, x, d in zip(items, hit, delta, strict=True):
            for group in (
                c["variant"],
                "stress" if c["domain"] == "stress" else "real_api",
                "bound"
                if c["question"].startswith("Callable type: bound")
                else "function",
            ):
                s = slices.setdefault(
                    group, {"n": 0, "correct": 0, "losses": 0, "fixes": 0}
                )
                s["n"] += 1
                s["correct"] += x
                s["losses"] += d < 0
                s["fixes"] += d > 0
        report["arms"][arm] = {
            "correct": sum(hit),
            "accuracy": statistics.mean(hit),
            "ci95": ci(hit),
            "fixes": delta.count(1),
            "regressions": delta.count(-1),
            "regression_rate": delta.count(-1) / sum(ref) if sum(ref) else None,
            "delta": statistics.mean(delta),
            "delta_ci95": ci(delta),
            "calls": len(data),
            "slices": slices,
            "invalid_or_failed": sum(
                r["failure"] or not valid(r["answer"]) for r in data
            ),
            "incomplete_or_empty": sum(r["failure"] for r in data),
            "median_ms": statistics.median(r["ms"] for r in data),
            "p95_ms": statistics.quantiles(
                [r["ms"] for r in data], n=100, method="inclusive"
            )[94],
            **{k: sum(r[k] for r in data) for k in ("input", "output", "ms")},
        }
    return report


if __name__ == "__main__":
    folder = Path(sys.argv[1])
    raw = (folder / "responses.jsonl").read_bytes()
    r = summarize(cases(folder), map(json.loads, raw.splitlines()))
    r["log_sha256"] = sha(raw)
    print(json.dumps(r, indent=2))
