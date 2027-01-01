"""Score frozen outputs offline. Hosted mode sends aggregate spans only."""

import argparse
import csv
import hashlib
import json
import random
from pathlib import Path
from statistics import mean, median

from backend.contracts import verify
from backend.provider import signature_text
from evaluation.cases import build
from evaluation.engineering import audit
from evaluation.experiment import tracing
from evaluation.freeze import ARCHIVED_LOCK as LOCK, sha
from evolve import fi_equal
from study import cost


def fingerprint(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True).encode()).hexdigest()


def compact(path, output):
    # Retain the original model text including malformed JSON. No gold labels.
    with output.open("w", newline="") as f:
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow(["seed", "policy", "case", "input", "output", "ms", "response"])
        questions = {c["key"]: c["question"] for c in build()[0]}
        ids = set()
        for r in map(json.loads, path.read_text().splitlines()):
            if r["id"] in ids or r["question"] != questions[r["case"]]:
                raise ValueError("Duplicate or mismatched source")
            ids.add(r["id"])
            writer.writerow(
                [
                    r["seed"],
                    "+".join(r["genes"]),
                    r["case"],
                    r["input"],
                    r["output"],
                    r["ms"],
                    r.get("raw", r["actual"]),
                ]
            )


def read(path, lock, labels):
    wanted = {
        (t["seed"], "+".join(t["genes"]), k) for t in lock["trials"] for k in labels
    }
    rows = {}
    with path.open(newline="") as f:
        for r in csv.DictReader(f):
            key = (int(r["seed"]), r["policy"], r["case"])
            if key not in wanted or key in rows:
                raise ValueError("Duplicate or unexpected trial")
            actual = (
                signature_text(r["response"])
                if "schema" in r["policy"].split("+")
                else r["response"]
            )
            expected = labels[key[-1]]["expected"]
            ok = fi_equal(actual, expected)
            if ok != (actual == expected):
                raise ValueError("Future AGI Equals disagrees with exact match")
            stats = {k: int(r[k]) for k in ("input", "output", "ms")}
            if min(stats.values()) < 0:
                raise ValueError("Invalid telemetry")
            rows[key] = dict(actual=actual, ok=ok, **stats)
    if rows.keys() != wanted:
        raise ValueError("Incomplete trial matrix")
    return rows


def bootstrap(values):
    rng = random.Random(20270101)
    draws = sorted(
        sum(rng.choices(values, k=len(values))) / len(values) for _ in range(5000)
    )
    return [round(draws[i] * 100, 3) for i in (124, 4874)]


def summarize(arm, trials, rows, labels, questions):
    paired = {}
    dev = {
        k: sum(t["development"][k] for t in trials) for k in ("calls", "tokens", "ms")
    }
    for t in trials:
        s = t["seed"]
        for k in labels:
            paired[s, k] = rows[s, "+".join(t["genes"]), k], rows[s, "", k]
    n = len(paired)
    data = [a for a, b in paired.values()]
    hits = sum(a["ok"] for a in data)
    before = sum(b["ok"] for a, b in paired.values())
    losses = [
        f"{s}:{k}" for (s, k), (a, b) in paired.items() if b["ok"] and not a["ok"]
    ]
    roots = sorted({v["root"] for v in labels.values()})
    blocks = [
        [p for (s, k), p in paired.items() if labels[k]["root"] == root]
        for root in roots
    ]
    slices = {}
    for field in ("domain", "difficulty", "variant"):
        slices[field] = {}
        for tag in sorted({v[field] for v in labels.values()}):
            group = [
                a["ok"] for (s, k), (a, b) in paired.items() if labels[k][field] == tag
            ]
            slices[field][tag] = [sum(group), len(group)]
    per_seed = {}
    for t in trials:
        s = t["seed"]
        subset = [a for (seed, k), (a, b) in paired.items() if seed == s]
        per_seed[s] = dict(correct=sum(a["ok"] for a in subset), **cost(subset))
    test = cost(data)
    test.update(
        median_ms=median(a["ms"] for a in data),
        input=sum(a["input"] for a in data),
        output=sum(a["output"] for a in data),
    )
    return {
        "arm": arm,
        "correct": hits,
        "total": n,
        "accuracy_pct": 100 * hits / n,
        "accuracy_ci95": bootstrap(
            [mean(a["ok"] for a, b in block) for block in blocks]
        ),
        "delta_pp": 100 * (hits - before) / n,
        "relative_gain_pct": 100 * (hits - before) / before if before else None,
        "paired_delta_ci95_pp": bootstrap(
            [mean(a["ok"] - b["ok"] for a, b in block) for block in blocks]
        ),
        "regressions": losses,
        "regression_pct": 100 * len(losses) / before if before else None,
        "fixes": hits - before + len(losses),
        "net_correct_per_100_dev_calls": 100 * (hits - before) / dev["calls"],
        "triplet_passes": sum(
            all(
                paired[t["seed"], r + suffix][0]["ok"]
                for suffix in ("", "/optional", "/required")
            )
            for t in trials
            for r in roots
        ),
        "triplets": len(roots) * len(trials),
        "assisted_correct": sum(
            verify(questions[k], a["actual"]) == labels[k]["expected"]
            for (s, k), (a, b) in paired.items()
        ),
        "development": dev,
        "inference": test,
        "by_seed": per_seed,
        "slices": slices,
    }


def evaluate(path, hosted=False, transfer=None):
    cases, labels = build()
    questions = {c["key"]: c["question"] for c in cases}
    lock = json.loads(LOCK.read_text())
    report = {
        "official": False,
        "model": lock["model"],
        "digest": lock["digest"],
        "lock_sha256": sha(LOCK),
        "responses_sha256": sha(path),
        "suite_sha256": fingerprint([cases, labels]),
        "engineering": audit(),
        "strategies": {},
        "parser_only_correct": sum(
            verify(q, "") == labels[k]["expected"] for k, q in questions.items()
        ),
        "cases": len(labels),
    }
    if transfer:
        identity = json.loads(transfer.read_text())
        if identity["digest"] == lock["digest"]:
            raise ValueError("Transfer requires different model weights")
        report.update(model=identity["model"], digest=identity["digest"], transfer=True)
    rows = read(path, lock, labels)
    report["physical_inference"] = cost(list(rows.values()))
    version = "frozen-" + report["responses_sha256"][:16]
    provider, tracer, sink = tracing(hosted, version)
    with tracer.start_as_current_span("darwin.independent.evaluation") as root:
        for k in ("model", "digest", "lock_sha256", "suite_sha256", "responses_sha256"):
            root.set_attribute(k, report[k])
        for arm in dict.fromkeys(t["arm"] for t in lock["trials"]):
            with tracer.start_as_current_span("evaluate." + arm) as span:
                trials = [t for t in lock["trials"] if t["arm"] == arm]
                result = summarize(arm, trials, rows, labels, questions)
                report["strategies"][arm] = result
                for k in (
                    "correct",
                    "total",
                    "accuracy_pct",
                    "regression_pct",
                    "delta_pp",
                    "triplet_passes",
                    "assisted_correct",
                ):
                    if result[k] is not None:
                        span.set_attribute("eval." + k, result[k])
                for k, v in result["inference"].items():
                    span.set_attribute("inference." + k, v)
    if not provider.force_flush() or len(sink.get_finished_spans()) != 7:
        raise RuntimeError("Incomplete trace")
    report["trace"] = {
        "version": version,
        "mode": "hosted export attempted; dashboard unverified"
        if hosted
        else "local only",
        "spans": [
            {
                "name": s.name,
                "trace_id": f"{s.context.trace_id:032x}",
                "span_id": f"{s.context.span_id:016x}",
                "parent": f"{s.parent.span_id:016x}" if s.parent else None,
                "attributes": dict(s.attributes),
            }
            for s in sink.get_finished_spans()
        ],
    }
    provider.shutdown()
    return report


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("csv", type=Path)
    p.add_argument("output", type=Path)
    p.add_argument("--from-log", type=Path)
    p.add_argument("--hosted", action="store_true")
    p.add_argument("--transfer-manifest", type=Path)
    args = p.parse_args()
    if args.from_log:
        compact(args.from_log, args.csv)
    report = evaluate(args.csv, args.hosted, args.transfer_manifest)
    args.output.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n")
    for name, r in report["strategies"].items():
        print(
            name,
            r["correct"],
            r["total"],
            r["paired_delta_ci95_pp"],
            len(r["regressions"]),
            r["inference"],
            r["development"],
        )
