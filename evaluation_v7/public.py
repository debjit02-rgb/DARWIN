"""Reuse the pinned development controls and collect only new public calls."""

import json
import os
import sys
from pathlib import Path

from evaluation_v7 import harness as h
from evaluation_v7.adapter import verified
from evaluation_v7.fixtures import VALIDATION
from evaluation_v7.score import score

ROOT = Path("research/v7")
LOCAL = Path("evaluation_v7/.private")
VERSION = "0.40.21"
PAIRED = ("v5", "v7")


def read(path, digest):
    data = path.read_bytes()
    if h.prior.sha(data) != digest:
        raise ValueError("Evidence changed")
    return json.loads(data)


def inventory():
    pool = read(
        ROOT / "fixtures.json",
        "2e136e2e256e7560f40e56c26a6f04a23d1b80e3d8b46232682e90ca1b9cece6",
    )
    dev, val = pool["development"], pool["validation"]
    if dev != h.cases(h.DEV) or val != h.cases(VALIDATION):
        raise ValueError("Fixture drift")
    return {"dev": dev, "validation": val}


def controls(items):
    old = read(
        ROOT / "dev.json",
        "f0514a51550364d87ee103e3c390d5157c36db830dd398335a50a6d9da40a9b7",
    )
    data = (LOCAL / "dev/responses.jsonl").read_bytes()
    if h.prior.sha(data) != old["ledger_sha256"]:
        raise ValueError("Control ledger changed")
    rows = list(map(json.loads, data.splitlines()))
    replay = score(items, rows)
    if replay["ollama"] != VERSION or any(old[k] != v for k, v in replay.items()):
        raise ValueError("Control replay mismatch")
    return [r for r in rows if r["arm"] == "v5"]


def public(collect=False):
    router = verified()
    pool = inventory()
    saved = controls(pool["dev"])
    cases = []
    responses = {}
    for split, items in pool.items():
        arms = ("v7",) if split == "dev" else PAIRED
        qs = [c["question"] for c in items]
        folder = LOCAL / ("screen-" + split)
        if collect:
            if h.prior.identity() != VERSION:
                raise ValueError("Runtime changed")
            h.collect(folder, qs, VERSION, arms, router)
            if h.prior.identity() != VERSION:
                raise ValueError("Runtime changed")
        rows = list(
            map(json.loads, (folder / "responses.jsonl").read_bytes().splitlines())
        )
        plan = list(h.schedule(len(qs), arms))
        if len(rows) != len(plan):
            raise ValueError("Incomplete split")
        h.verify(rows, plan, qs, VERSION, router)
        cases.extend(dict(c, split=split) for c in items)
        for r in saved + rows if split == "dev" else rows:
            responses.setdefault(r["question_hash"], {})[r["arm"]] = r
    return cases, {"options": h.prior.OPTIONS, "responses": responses}


if __name__ == "__main__":
    os.umask(0o077)
    cases, ledger = public(sys.argv[1:] == ["collect"])
    for name, value in [("cases", cases), ("ledger", ledger)]:
        (LOCAL / f"{name}.json").write_text(json.dumps(value, indent=2) + "\n")
