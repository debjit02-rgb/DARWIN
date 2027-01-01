"""Aggregate scoring only. Never forward this output to policy search."""

import hashlib
import json
import statistics
import sys
from pathlib import Path

from blind import COMMIT, LOCK, digest, verify
from paired import interval


def score(folder):
    cpu = folder / "cpu"
    policy = verify(cpu)
    from backend.paired import choose, predict

    from backend.contracts import compare
    from backend.engine import Policy
    from backend.provider import signature_text

    if digest(folder / "sealed.json") != COMMIT:
        raise ValueError("Suite changed")
    bundle = json.loads((folder / "sealed.json").read_bytes())
    cases = bundle["cases"]
    log = cpu / "responses.jsonl"
    data = {}
    for line in log.read_text().splitlines():
        row = json.loads(line)
        key = (row["index"], row["arm"])
        if (
            key in data
            or row["answer"] != signature_text(row["raw"])
            or row["question_hash"]
            != hashlib.sha256(cases[key[0]]["question"].encode()).hexdigest()
        ):
            raise ValueError("Duplicate, mispaired or misparsed")
        data[key] = row
    if len(data) != 360:
        raise ValueError("Incomplete")
    result = {
        "official": False,
        "engine": LOCK["engine"],
        "policy": LOCK["policy"],
        "suite": COMMIT,
        "responses_sha256": digest(log),
        "n": len(cases),
        "physical_calls": len(data),
        "arms": {},
    }
    base = [data[i, "baseline"] for i in range(len(cases))]
    cand = [data[i, "candidate"] for i in range(len(cases))]
    fallback = []
    for a, b in zip(base, cand, strict=True):
        trigger = b["answer"] == "(none)"
        f = {"answer": choose(a["answer"], b["answer"]), "extra": int(trigger)}
        for key in ["input", "output", "ms", "elapsed_ms"]:
            f[key] = b[key] + trigger * a[key]
        fallback.append(f)

    def hits(rows):
        return [
            int(r["answer"] == c["expected"]) for r, c in zip(rows, cases, strict=True)
        ]

    def ci(xs):
        return interval(
            [
                statistics.mean(
                    x for x, c in zip(xs, cases, strict=True) if c["root"] == i
                )
                for i in sorted({c["root"] for c in cases})
            ]
        )

    ref = hits(base)
    for arm, rows in [("baseline", base), ("candidate", cand), ("fallback", fallback)]:
        ok = hits(rows)
        diff = [x - y for x, y in zip(ok, ref, strict=True)]
        slices = {}
        for x, c in zip(ok, cases, strict=True):
            for key in [
                c["domain"],
                c["variant"],
                "bound"
                if c["question"].startswith("Callable type: bound")
                else "function",
                "adversarial" if c["domain"] == "stress" else "real_api",
            ]:
                v = slices.setdefault(key, [0, 0])
                v[0] += x
                v[1] += 1
        result["arms"][arm] = {
            "correct": sum(ok),
            "accuracy": statistics.mean(ok),
            "ci95": ci(ok),
            "delta_ci95": ci(diff),
            "fixes": diff.count(1),
            "regressions": diff.count(-1),
            "regression_rate": diff.count(-1) / sum(ref) if sum(ref) else None,
            "invalid": sum(x["answer"] == "[invalid response]" for x in rows),
            "slices": slices,
            "bound_losses": sum(
                d == -1 and c["question"].startswith("Callable type: bound")
                for d, c in zip(diff, cases, strict=True)
            ),
            "at_output_limit": sum(
                r["output"] == 42 for r in (base if arm == "baseline" else cand)
            )
            if arm != "fallback"
            else None,
            "calls": len(rows) + sum(r.get("extra", 0) for r in rows),
            "median_ms": statistics.median(r["elapsed_ms"] for r in rows),
            **{
                k: sum(r[k] for r in rows)
                for k in ("input", "output", "elapsed_ms", "ms")
            },
        }
    result["fallback_change_count"] = sum(
        a["answer"] != b["answer"] for a, b in zip(cand, fallback, strict=True)
    )
    changes = [x - y for x, y in zip(hits(fallback), hits(cand), strict=True)]
    result["fallback_vs_candidate"] = {
        "fixes": changes.count(1),
        "losses": changes.count(-1),
        "ci95": ci(changes),
    }
    for row in data.values():
        if not (
            0 < row["input"] <= 2048
            and 0 <= row["output"] <= 42
            and row["elapsed_ms"] >= 0
        ):
            raise ValueError("Telemetry outside limits")
    for a, b, f in zip(base, cand, fallback, strict=True):
        replies = iter([b["answer"], a["answer"]])
        decision = predict(
            lambda *_, it=replies: next(it),
            Policy(**policy["candidate"]["policy"]),
            "replay",
        )
        if (decision.answer, decision.calls) != (f["answer"], 1 + f["extra"]):
            raise ValueError("Fallback replay mismatch")
    edits = bundle["compatibility"]
    correct = 0
    for e in edits:
        (row,) = compare(e["old"], e["new"], {"caller.py": e["caller"]}, e["symbol"])
        correct += row["status"] == e["expected"]
    result["deterministic_binding"] = {"correct": correct, "total": len(edits)}
    return result


if __name__ == "__main__":
    print(json.dumps(score(Path(sys.argv[1]).resolve()), indent=2))
