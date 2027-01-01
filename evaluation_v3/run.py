"""Qwen-only frozen evaluation. No search, tools or external endpoints."""

import argparse
import hashlib
import json
import os
import random
import time
from pathlib import Path

from backend.provider import request

MODEL = "qwen2.5:7b-instruct"
DIGEST = "845dbda0ea48ed749caafd9e6037047aa19acfcfd82e704d7ca97d631a0b697e"
REV = "29ba88c84216b58481f5aa936c341ce65fc2c3ee"
POLICY = "c85c793a57fbc41d0d2716c4b6d364aa0ddea3f86774856d3c8c7d98f31ec7a5"
COMMIT = Path("research/v3/commitment.sha256").read_text().strip()
ARMS = ("control", "candidate")
OPTIONS = {"temperature": 0, "num_predict": 100, "seed": 42, "num_ctx": 4096}


def sha(b):
    return hashlib.sha256(b).hexdigest()


def policy(d):
    raw = (d / "policy.json").read_bytes()
    if sha(raw) != POLICY:
        raise ValueError("Not the approved frozen policy")
    return json.loads(raw)


def cases(d):
    policy(d)
    b = (d / "sealed.json").read_bytes()
    if sha(b) != COMMIT:
        raise ValueError("Commitment mismatch")
    items = json.loads(b)["cases"]
    if len(items) != 246 or len({r["question"] for r in items}) != 246:
        raise ValueError("Invalid set")
    return items


def split(d):
    q = [c["question"] for c in cases(d)]
    with (d / "questions.json").open("x") as f:
        json.dump(q, f)


def identity():
    model = next(m for m in request("tags")["models"] if m["name"] == MODEL)
    if (
        model["digest"] != DIGEST
        or model.get("remote_host")
        or model["details"]["parameter_size"] != "7.6B"
    ):
        raise ValueError("Unexpected weights")
    return request("version")["version"]


def call(prompt, q):
    start = time.monotonic()
    r = request(
        "chat",
        {
            "model": MODEL,
            "options": OPTIONS,
            "stream": False,
            "messages": [
                {"role": "system", "content": prompt},
                {"role": "user", "content": q},
            ],
        },
    )
    elapsed = (time.monotonic() - start) * 1000
    if r["model"] != MODEL:
        raise ValueError("Unexpected response model")
    a = r["message"]["content"].strip()
    return {
        "answer": a,
        "ms": elapsed,
        "input": r["prompt_eval_count"],
        "output": r["eval_count"],
        "failure": not a or not r.get("done") or r.get("done_reason") == "length",
    }


def infer(d):
    p = policy(d)
    version = identity()
    qs = json.loads((d / "questions.json").read_bytes())
    if len(qs) != 246 or not all(isinstance(q, str) for q in qs):
        raise ValueError("Expected questions only")
    order = list(range(len(qs)))
    random.Random(20270101).shuffle(order)
    request("generate", {"model": MODEL, "stream": False, "keep_alive": "10m"})
    with (d / "responses.jsonl").open("x") as out:
        for i, k in enumerate(order):
            for arm in ARMS if i % 2 == 0 else ARMS[::-1]:
                r = call(p[arm], qs[k])
                r.update(
                    arm=arm,
                    index=k,
                    question_hash=sha(qs[k].encode()),
                    version=version,
                    digest=DIGEST,
                    policy=POLICY,
                )
                print(json.dumps(r), file=out, flush=True)
            if i % 20 == 19:
                print(i + 1, flush=True)
    if identity() != version:
        raise ValueError("Runtime changed")


if __name__ == "__main__":
    os.umask(0o077)
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=["split", "infer"])
    parser.add_argument("directory", type=Path)
    args = parser.parse_args()
    (split if args.action == "split" else infer)(args.directory)
