"""Run with the pinned engine checkout on PYTHONPATH. No expected answers."""

import json
import os
import random
import sys
import time
from itertools import permutations
from pathlib import Path

from backend.provider import request
from evaluation_v3.run import DIGEST, MODEL, OPTIONS, identity, sha
from evaluation_v4.run import ROUTER
from tools import route_v4 as v4
from tools import route_v5 as v5

REV = "d145f07864a0d15e8b457d58150ed927c2259fcc"
POLICY = "82958f8bac34db15f059e9c93cbfb95ace3bccbf5aa7ba066c75bfca43935e69"
ARMS = ("original", "v4", "v5")
ORDERS = list(permutations(ARMS))
COMMIT = Path("research/v5/commitment.sha256").read_text().strip()


def check():
    raw = (v4.ROOT / "policy-v5.json").read_bytes()
    if (
        sha(raw) != POLICY
        or json.loads(raw) != v5.manifest()
        or sha(Path(v4.__file__).read_bytes()) != ROUTER
        or sha(Path(v5.__file__).read_bytes())
        != "bff4cc345515bfdec7520f1884769aef92105cd303a328ffa838ca9936a3608a"
        or OPTIONS
        != {"temperature": 0, "num_ctx": 4096, "num_predict": 100, "seed": 42}
    ):
        raise ValueError("Frozen inputs changed")


def system(q, arm):
    if arm == "v5":
        return v5.system(q, "candidate")
    return v4.system(q, {"original": "control", "v4": "candidate"}[arm])


def infer(d):
    check()
    version = identity()
    qs = json.loads((d / "questions.json").read_bytes())
    if len(qs) != 180 or not all(type(q) is str for q in qs) or len(set(qs)) != 180:
        raise ValueError("Expected 180 unique questions")
    order = list(range(len(qs)))
    random.Random(20270105).shuffle(order)
    request("generate", {"model": MODEL, "stream": False, "keep_alive": "10m"})
    with (d / "responses.jsonl").open("x") as out:
        for i, k in enumerate(order):
            q = qs[k]
            for arm in ORDERS[i % 6]:
                prompt = system(q, arm)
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
