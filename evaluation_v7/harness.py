"""Prompt-only local runs. A pending marker requires manual reconciliation."""

import fcntl
import json
import math
import os
import random
import sys
from itertools import permutations
from pathlib import Path

from evaluation_v6.adapter import REV, prior, verified_system
from evaluation_v6.local import call
from evaluation_v7.adapter import V7
from evaluation_v7.fixtures import DEV, cases

CONTROLS = ("original", "v5")


def schedule(n, arms):
    rng = random.Random(20270107)
    ids = list(range(n))
    rng.shuffle(ids)
    orders = list(permutations(arms))
    for j, i in enumerate(ids):
        if j % len(orders) == 0:
            rng.shuffle(orders)
        for a in orders[j % len(orders)]:
            yield i, a


def system(q, a, candidate):
    return candidate(q, "candidate") if a == "v7" else prior.system(q, a)


def collect(d, questions, version, arms=CONTROLS, candidate=None, invoke=call):
    if "v7" in arms and invoke is call and (V7 is None or candidate is None):
        raise SystemExit("Frozen V7 adapter required")
    if len(set(questions)) != len(questions):
        raise ValueError("Duplicate questions")
    plan = list(schedule(len(questions), arms))
    d.mkdir(mode=0o700, parents=True, exist_ok=True)
    marker = d / "pending"
    with (d / "responses.jsonl").open("a+b") as f:
        fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
        f.seek(0)
        data = f.read()
        if marker.exists() or (data and not data.endswith(b"\n")):
            raise ValueError(
                "Pending request or partial ledger. Reconcile before resuming."
            )
        rows = list(map(json.loads, data.splitlines()))
        verify(rows, plan, questions, version, candidate)
        for n, (i, a) in enumerate(plan[len(rows) :], len(rows)):
            q = questions[i]
            p = system(q, a, candidate)
            with marker.open("x") as m:
                print(n, file=m)
                m.flush()
                os.fsync(m.fileno())
            r = invoke(q, p, version)
            r.update(index=i, arm=a, freeze=V7 if "v7" in arms else REV)
            f.write(json.dumps(r).encode() + b"\n")
            f.flush()
            os.fsync(f.fileno())
            marker.unlink()
            if r["failure"]:
                raise RuntimeError(
                    "Failed call recorded. Check provider before resuming."
                )


def verify(rows, plan, questions, version, candidate):
    if len(rows) > len(plan):
        raise ValueError("Unexpected trailing calls")
    arms = {a for _, a in plan}
    for r, (i, a) in zip(rows, plan):
        q = questions[i]
        if not math.isfinite(r["ms"]) or r["ms"] < 0 or not isinstance(r["raw"], str):
            raise ValueError("Bad response")
        for key in ("input", "output"):
            if r[key] is None and r["failure"]:
                continue
            if type(r[key]) != int or r[key] < 0:
                raise ValueError("Bad usage")
        if (
            (r["index"], r["arm"]) != (i, a)
            or r["freeze"] != (V7 if "v7" in arms else REV)
            or r["version"] != version
            or r["digest"] != prior.DIGEST
            or r["question_hash"] != prior.sha(q.encode())
            or r["system_hash"] != prior.sha(system(q, a, candidate).encode())
        ):
            raise ValueError("Wrong schedule, model or input")


def run(mode, d):
    if mode != "dev":
        raise SystemExit("Private inference locked pending verified V7 revision")
    verified_system(REV)
    version = prior.identity()
    collect(d, [c["question"] for c in cases(DEV)], version)
    if prior.identity() != version:
        raise ValueError("Runtime changed")


if __name__ == "__main__":
    os.umask(0o077)
    run(sys.argv[1], Path(sys.argv[2]))
