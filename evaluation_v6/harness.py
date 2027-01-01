"""Matched four-arm evaluation. No V6 prompt is supplied by this branch."""

import json
import math
import os
import random
import sys
from collections import defaultdict
from itertools import permutations
from pathlib import Path

from evaluation_v4.score import summarize, usage
from evaluation_v5 import run as prior
from evaluation_v5.score import omissions
from evaluation_v6.adapter import REV
from evaluation_v6.adapter import verified_system as frozen_system
from evaluation_v6.local import call

ARMS = (*prior.ARMS, "v6")
FREEZE = REV


def schedule(n):
    rng = random.Random(20270106)
    ids = list(range(n))
    rng.shuffle(ids)
    orders = list(permutations(ARMS))
    for i, k in enumerate(ids):
        if i % len(orders) == 0:
            rng.shuffle(orders)
        for arm in orders[i % len(orders)]:
            yield k, arm


def prompt(q, a, candidate):
    return candidate(q, "candidate") if a == "v6" else prior.system(q, a)


def collect(questions, candidate, version, invoke=call):
    for i, a in schedule(len(questions)):
        q = questions[i]
        yield {
            **invoke(q, prompt(q, a, candidate), version),
            "index": i,
            "arm": a,
            "freeze": FREEZE,
        }


def compare(cases, pairs, base):
    groups = defaultdict(list)
    triples = []
    drift = 0
    for i, c in enumerate(cases):
        q = c["question"]
        kind = "bound" if q.startswith(prior.v4.BOUND) else "function"
        a, b = pairs[i, base], pairs[i, "v6"]
        drift += kind == "function" and a["raw"] != b["raw"]
        ok = [not r["failure"] and r["raw"].strip() == c["expected"] for r in (a, b)]
        triples.append((q, *ok))
        for g in ("all", kind, c["variant"]):
            groups[g].append((c["root"], *ok))
    return {
        "review": prior.v4.review(triples),
        "ordinary_raw_drift": drift,
        "scores": {g: summarize(items) for g, items in groups.items()},
    }


def score(cases, rows, candidate):
    pairs = {}
    for (i, a), r in zip(schedule(len(cases)), rows, strict=True):
        q = cases[i]["question"]
        if (
            (i, a) != (r["index"], r["arm"])
            or r["freeze"] != FREEZE
            or r["digest"] != prior.DIGEST
            or r["question_hash"] != prior.sha(q.encode())
            or r["system_hash"] != prior.sha(prompt(q, a, candidate).encode())
        ):
            raise ValueError("Ledger mismatch")
        if not math.isfinite(r["ms"]) or r["ms"] < 0:
            raise ValueError("Bad latency")
        for key in ("input", "output"):
            if r["failure"] and r[key] is None:
                continue
            if type(r[key]) is not int or r[key] < 0:
                raise ValueError("Bad usage")
        pairs[i, a] = r
    if len({r["version"] for r in rows}) != 1:
        raise ValueError("Mixed runtime")
    comparisons = {a: compare(cases, pairs, a) for a in prior.ARMS}
    return {
        "official": False,
        "freeze": FREEZE,
        "digest": prior.DIGEST,
        "options": prior.OPTIONS,
        "ollama": rows[0]["version"],
        "gate": all(
            x["review"]["passes_regression_check"] for x in comparisons.values()
        ),
        "v6_vs": comparisons,
        "arms": {
            a: {
                **usage([r for r in rows if r["arm"] == a]),
                **omissions(cases, pairs, a),
            }
            for a in ARMS
        },
    }


def private(action, verified_system=None):
    if FREEZE is None or verified_system is None:
        raise SystemExit(
            "Blocked pending primary-account V6 commit and verified adapter"
        )
    prior.check()

    candidate = verified_system(FREEZE)
    d = Path(os.environ.get("DARWIN_V6_PRIVATE", "evaluation_v6/.private"))
    path = d / "responses.jsonl"
    if action == "infer":
        version = prior.identity()
        qs = json.loads((d / "questions.json").read_bytes())
        if (
            len(qs) != 192
            or len(set(qs)) != 192
            or not all(isinstance(q, str) for q in qs)
        ):
            raise ValueError("Bad questions")
        with path.open("x") as f:
            for row in collect(qs, candidate, version):
                print(json.dumps(row), file=f, flush=True)
        if prior.identity() != version:
            raise ValueError("Runtime changed")
    elif action == "score":
        blob = (d / "sealed.json").read_bytes()
        digest = prior.sha(blob)
        if digest != Path("research/v6/commitment.sha256").read_text().strip():
            raise ValueError("Wrong commitment")
        ledger = path.read_bytes()
        report = score(
            json.loads(blob)["cases"],
            list(map(json.loads, ledger.splitlines())),
            candidate,
        )
        print(
            json.dumps(
                {**report, "commitment": digest, "ledger_sha256": prior.sha(ledger)},
                indent=2,
            )
        )
    else:
        raise ValueError("Expected infer or score")


if __name__ == "__main__":
    os.umask(0o077)
    private(sys.argv[1], frozen_system)
