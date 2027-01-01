"""Private evaluator for reviewed, inference-only Git checkouts. No engine imports."""

import argparse
import hashlib
import json
import os
import random
import re
import statistics
import subprocess
import sys
import time
from collections import defaultdict
from pathlib import Path

COMMITMENT = Path("research/v2/commitment.sha256")
SEEDS = (11, 23)
ARMS = ("control", "candidate")


def load(path):
    raw = path.read_bytes()
    if hashlib.sha256(raw).hexdigest() != COMMITMENT.read_text().strip():
        raise ValueError("Commitment mismatch")
    data = json.loads(raw)
    cases = data["cases"]
    if len({r["question"] for r in cases}) != len(cases) or len(cases) < 150:
        raise ValueError("Invalid questions")
    return data


def git(repo, *args):
    return subprocess.check_output(["git", "-C", str(repo), *args], text=True).strip()


def check(repo, revision):
    if (
        not re.fullmatch("[0-9a-f]{40}", revision)
        or git(repo, "rev-parse", "HEAD") != revision
        or git(repo, "status", "--porcelain")
    ):
        raise ValueError("Expected clean frozen revision")
    git(repo, "ls-files", "--error-unmatch", "darwin_predict.py")


def invoke(repo, arm, seed, case, kind):
    payload = {"arm": arm, "seed": seed, "task": kind}
    if kind == "signature":
        payload["question"] = case["question"]
    else:
        payload.update({k: case[k] for k in ("old", "new", "caller", "symbol")})
    start = time.monotonic()
    p = subprocess.run(
        [sys.executable, "-B", "darwin_predict.py"],
        check=False,
        cwd=repo,
        input=json.dumps(payload),
        text=True,
        capture_output=True,
        timeout=120,
        env={
            "PATH": os.environ["PATH"],
            "PYTHONNOUSERSITE": "1",
            "LITELLM_LOCAL_MODEL_COST_MAP": "True",
        },
    )
    elapsed = (time.monotonic() - start) * 1000
    if p.returncode:
        raise RuntimeError("Inference failed")
    result = json.loads(p.stdout)
    if not isinstance(result.get("answer"), str) or any(
        type(result.get(k)) is not int or result[k] < 0
        for k in ("input_tokens", "output_tokens", "requests")
    ):
        raise ValueError("Malformed telemetry")
    if kind == "signature" and (
        result["requests"] != 1
        or not 0 < result["output_tokens"] <= 100
        or not 0 < result["input_tokens"] <= 4096
        or result.get("parser") is not False
        or result.get("model_digest")
        != json.loads(Path("evaluation/frozen.json").read_text())["digest"]
    ):
        raise ValueError("AI-only budget violation")
    if kind == "binding" and any(
        result[k] for k in ("requests", "input_tokens", "output_tokens")
    ):
        raise ValueError("Binding audit must be deterministic")
    return {
        k: result[k] for k in ("answer", "input_tokens", "output_tokens", "requests")
    } | {"ms": elapsed}


def interval(blocks):
    rng = random.Random(37)
    samples = sorted(
        sum(rng.choices(blocks, k=len(blocks))) / len(blocks) for _ in range(5000)
    )
    return [samples[124], samples[4874]]


def score(cases, pairs):
    grouped = defaultdict(list)
    slices = defaultdict(list)
    for i, seed, a, b in pairs:
        c = cases[i]
        hit = (int(a["answer"] == c["expected"]), int(b["answer"] == c["expected"]))
        grouped[c["root"]].append(hit)
        for key in (c["domain"], c["variant"], str(seed)):
            slices[key].append(hit)
    scores = [v for group in grouped.values() for v in group]
    n = len(scores)
    before = sum(x for x, y in scores)
    losses = scores.count((1, 0))
    out = {
        "paired": n,
        "losses": losses,
        "fixes": scores.count((0, 1)),
        "regression_rate": losses / before if before else None,
        "delta_ci95": interval(
            [statistics.mean(y - x for x, y in g) for g in grouped.values()]
        ),
        "correct_by_slice": {
            k: [sum(x for x, y in g), sum(y for x, y in g), len(g)]
            for k, g in slices.items()
        },
    }
    for j, arm in enumerate(ARMS):
        rows = [r[j + 2] for r in pairs]
        out[arm] = {
            "accuracy": sum(t[j] for t in scores) / n,
            "ci95": interval(
                [statistics.mean(t[j] for t in g) for g in grouped.values()]
            ),
            "median_ms": statistics.median(r["ms"] for r in rows),
            **{
                k: sum(r[k] for r in rows)
                for k in ("input_tokens", "output_tokens", "requests", "ms")
            },
        }
    return out


def run(data, repo, revision, kind):
    check(repo, revision)
    cases = (
        data["cases"]
        if kind == "signature"
        else [
            dict(c, root=i // 2, variant="migration", domain="binding")
            for i, c in enumerate(data["compatibility"])
        ]
    )
    pairs = []
    for step, seed in enumerate(SEEDS if kind == "signature" else [11]):
        for i, c in enumerate(cases):
            order = ARMS if (i + step) % 2 == 0 else ARMS[::-1]
            answers = {arm: invoke(repo, arm, seed, c, kind) for arm in order}
            pairs.append((i, seed, answers["control"], answers["candidate"]))
    check(repo, revision)
    return {
        "official": False,
        "revision": revision,
        "task": kind,
        "commitment": COMMITMENT.read_text().strip(),
        "metrics": score(cases, pairs),
        "private_records": pairs,
    }


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("suite", type=Path)
    p.add_argument("repo", type=Path)
    p.add_argument("revision")
    p.add_argument("task", choices=["signature", "binding"])
    args = p.parse_args()
    repo = args.repo.resolve()
    if args.suite.resolve().is_relative_to(repo):
        raise ValueError("Separate the suite from the engine")
    result = run(load(args.suite), repo, args.revision, args.task)
    target = args.suite.parent / (args.task + "-" + args.revision + ".json")
    with target.open("x") as f:
        json.dump(result, f)
