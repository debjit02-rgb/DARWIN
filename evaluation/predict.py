"""Answer-free inference. Identical policy/seed requests are shared across arms."""

import argparse
import json
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from backend.provider import MODELS, request
from evaluation.freeze import ARCHIVED_LOCK, LOCK, sha
from study import Recorder


def run(folder, transfer=None):
    lock = json.loads(LOCK.read_text())
    if sha(ARCHIVED_LOCK) != lock["archived_lock_sha256"]:
        raise ValueError("Historical lock changed")
    if any(sha(Path(f)) != v for f, v in lock["sources"].items()):
        raise ValueError("Frozen implementation changed")
    cases = json.loads((folder / "questions.json").read_text())
    if len(cases) != lock["test_cap"] or any(
        set(c) != {"key", "question"} for c in cases
    ):
        raise ValueError("Unexpected evaluation inputs")
    if len({c["key"] for c in cases}) != len(cases) or len(
        {c["question"] for c in cases}
    ) != len(cases):
        raise ValueError("Duplicate evaluation input")
    model = transfer or lock["model"]
    if model not in MODELS:
        raise ValueError("Only allowlisted local Ollama models")
    info = next(m for m in request("tags")["models"] if m["name"] == model)
    if info.get("remote_host") or info["size"] < 100000000:
        raise ValueError("Local weights required")
    manifest = folder / "model.json"
    identity = {"model": model, "digest": info["digest"]}
    if manifest.exists() and json.loads(manifest.read_text()) != identity:
        raise ValueError("Use a fresh directory for a new model")
    manifest.write_text(json.dumps(identity))
    with patch("study.MODEL", model):
        infer(folder, cases, lock, identity, transfer)


def infer(folder, cases, lock, identity, transfer):
    recorder = Recorder(folder / "predictions.jsonl")
    if recorder.digest != identity["digest"] or (
        not transfer and recorder.digest != lock["digest"]
    ):
        raise ValueError("Wrong model")
    groups = list(dict.fromkeys((t["seed"], tuple(t["genes"])) for t in lock["trials"]))
    for i, c in enumerate(cases):
        prompt = SimpleNamespace(**c, answer=None, critical=False, family="blind")
        for seed, genes in groups[i % len(groups) :] + groups[: i % len(groups)]:
            recorder.ask(seed, list(genes), prompt)
        if i % 6 == 5:
            print(
                i + 1,
                "cases completed",
                len(recorder.data),
                "unique responses",
                flush=True,
            )


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("folder", type=Path)
    p.add_argument("--transfer", choices=MODELS)
    args = p.parse_args()
    run(args.folder, args.transfer)
