"""Resume this specific interrupted run in a new directory, never retry a pending call."""

import json
import math
import os
from pathlib import Path

from evaluation_v6.harness import FREEZE, call, frozen_system, prior, prompt, schedule

PREFIX = "45666399b92368647eef9e24ace3fc88814246163b16a0c695707cc607ce1e72"
SEAL = "9ab51d775be738c91e0cf9dedad59eff4e89c6dfab37ce1a9f2fe7e402c8beaa"


def validate(rows, plan, questions, router, version):
    if len(rows) > len(plan):
        raise ValueError("Unexpected trailing calls")
    for r, (i, a) in zip(rows, plan):
        q = questions[i]
        if (
            (r["index"], r["arm"]) != (i, a)
            or r["freeze"] != FREEZE
            or r["version"] != version
            or r["digest"] != prior.DIGEST
            or r["question_hash"] != prior.sha(q.encode())
            or r["system_hash"] != prior.sha(prompt(q, a, router).encode())
            or not isinstance(r["raw"], str)
            or not math.isfinite(r["ms"])
            or r["ms"] < 0
        ):
            raise ValueError("Checkpoint mismatch")
        for k in ("input", "output"):
            if r[k] is None and r["failure"]:
                continue
            if type(r[k]) != int or r[k] < 0:
                raise ValueError("Invalid usage")


def resume(d):
    router = frozen_system(FREEZE)
    version = prior.identity()
    original = (d / "responses.jsonl").read_bytes()
    sealed = (d / "sealed.json").read_bytes()
    if (
        version != "0.40.21"
        or prior.sha(original) != PREFIX
        or prior.sha(sealed) != SEAL
    ):
        raise ValueError("Unexpected runtime or source")
    qs = json.loads((d / "questions.json").read_bytes())
    if qs != [c["question"] for c in json.loads(sealed)["cases"]]:
        raise ValueError("Question mismatch")
    plan = list(schedule(len(qs)))
    rows = list(map(json.loads, original.splitlines()))
    validate(rows, plan, qs, router, version)
    out = d / "recovered"
    ledger = out / "responses.jsonl"
    pending = out / "pending"
    if not out.exists():
        out.mkdir(mode=0o700)
        (out / "sealed.json").symlink_to(d / "sealed.json")
        # Server log: 443 HTTP 200 responses, then HTTP 500 and cancellation.
        i, a = plan[443]
        if len(rows) != 443 or a != "v5":
            raise ValueError("Unexpected interruption boundary")
        q = qs[i]
        failed = {
            "index": i,
            "arm": a,
            "freeze": FREEZE,
            "version": version,
            "digest": prior.DIGEST,
            "question_hash": prior.sha(q.encode()),
            "system_hash": prior.sha(prompt(q, a, router).encode()),
            "failure": "cancelled_HTTP_500",
            "raw": "",
            "input": None,
            "output": None,
            "ms": 166.47,
            "source": "Ollama server log, schedule-derived identity and server duration",
        }
        with ledger.open("xb") as f:
            f.write(original + json.dumps(failed).encode() + b"\n")
    import fcntl

    with ledger.open("r+b") as f:
        fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
        data = f.read()
        if (
            pending.exists()
            or not data.startswith(original)
            or not data.endswith(b"\n")
        ):
            raise ValueError("Review pending call or damaged ledger before proceeding")
        rows = list(map(json.loads, data.splitlines()))
        validate(rows, plan, qs, router, version)
        if len(rows) < 444 or rows[443]["failure"] != "cancelled_HTTP_500":
            raise ValueError("Missing cancellation")
        for n, (i, a) in enumerate(plan[len(rows) :], len(rows) + 1):
            q = qs[i]
            p = prompt(q, a, router)
            with pending.open("x") as marker:
                print(n, file=marker)
                marker.flush()
                os.fsync(marker.fileno())
            r = call(q, p, version)
            r.update(index=i, arm=a, freeze=FREEZE)
            f.write(json.dumps(r).encode() + b"\n")
            f.flush()
            os.fsync(f.fileno())
            pending.unlink()
            if r["failure"]:
                raise RuntimeError("Failed attempt recorded, inspect provider")
            if n % 64 == 0:
                print(n, flush=True)
    if prior.identity() != version:
        raise ValueError("Runtime changed")


if __name__ == "__main__":
    os.umask(0o077)
    resume(Path(os.environ["DARWIN_V6_PRIVATE"]).resolve())
