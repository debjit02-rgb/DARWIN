"""Use the unmodified router from a separate pinned checkout."""

import importlib.util
import json
import os
import random
import sys
import time
from pathlib import Path

from backend.provider import request
from evaluation_v3.run import ARMS, DIGEST, MODEL, OPTIONS, identity, sha

REV = "9c5086e198ed0cf6d00defbe4e99540530a2c338"
POLICY = "f4c0527f64f8e47ee81a3fe784663d3b4afe8ba7f2817c0e527bd32f21ec727b"
ROUTER = "80da6d000f806a17e5ac87dc705e252a4f9328bce1a4bc42d80103e364414149"
COMMIT = Path("research/v4/commitment.sha256").read_text().strip()


def frozen(d):
    path = d / "tools/route_v4.py"
    raw = (d / "docs/evaluation/policy-v4.json").read_bytes()
    if sha(path.read_bytes()) != ROUTER or sha(raw) != POLICY:
        raise ValueError("Unexpected router or policy")
    spec = importlib.util.spec_from_file_location("route_v4", path)
    route = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(route)
    if route.manifest() != json.loads(raw) or OPTIONS != {
        "num_ctx": 4096,
        "num_predict": 100,
        "temperature": 0,
        "seed": 42,
    }:
        raise ValueError("Configuration mismatch")
    return route


def infer(d):
    route = frozen(d)
    version = identity()
    qs = json.loads((d / "questions.json").read_bytes())
    if len(qs) != 180 or not all(type(q) is str for q in qs) or len(set(qs)) != 180:
        raise ValueError("Expected 180 unique questions")
    order = list(range(len(qs)))
    random.Random(20270101).shuffle(order)
    request("generate", {"model": MODEL, "stream": False, "keep_alive": "10m"})
    with (d / "responses.jsonl").open("x") as out:
        for i, k in enumerate(order):
            q = qs[k]
            for arm in ARMS if i % 2 == 0 else ARMS[::-1]:
                prompt = route.system(q, arm)
                start = time.monotonic()
                try:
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
                    if r["model"] != MODEL:
                        raise RuntimeError("Wrong model")
                    raw = r["message"]["content"]
                    failure = (
                        None
                        if r.get("done")
                        and r.get("done_reason") != "length"
                        and raw.strip()
                        else "incomplete"
                    )
                except (OSError, KeyError, json.JSONDecodeError) as e:
                    raw = ""
                    r = {}
                    failure = type(e).__name__
                row = {
                    "index": k,
                    "arm": arm,
                    "digest": DIGEST,
                    "version": version,
                    "policy": POLICY,
                    "question_hash": sha(q.encode()),
                    "system_hash": sha(prompt.encode()),
                    "raw": raw,
                    "failure": failure,
                    "input": r.get("prompt_eval_count"),
                    "output": r.get("eval_count"),
                    "ms": (time.monotonic() - start) * 1000,
                }
                print(json.dumps(row), file=out, flush=True)
            if i % 20 == 19:
                print(i + 1, flush=True)
    if identity() != version:
        raise ValueError("Runtime changed")


if __name__ == "__main__":
    os.umask(0o077)
    infer(Path(sys.argv[1]).resolve())
