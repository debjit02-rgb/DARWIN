"""Independent matched trials. Run with python -B -m tools.targeted_public."""

import argparse
import hashlib
import json
import subprocess
import sys
from pathlib import Path
from unittest.mock import patch

PIN = "c86a500b386b1edfb5f56fdccbac4b8a3f628415"
LOCK = "dbeb0a1e2d85de283b7b3559a24cdfd34a9486ec4ad3fa51a0a24910bbe55929"
MODES = {"off": False, "existing": True, "targeted": "targeted"}


def verify(root):
    if (
        subprocess.check_output(
            ["git", "rev-parse", "HEAD"], cwd=root, text=True
        ).strip()
        != PIN
    ):
        raise ValueError("Frozen revision mismatch")
    lock = (root / "evaluation/runtime-targeted-v4.json").read_bytes()
    if hashlib.sha256(lock).hexdigest() != LOCK:
        raise ValueError("Lock mismatch")
    for name, digest in json.loads(lock)["sources"].items():
        if hashlib.sha256((root / name).read_bytes()).hexdigest() != digest:
            raise ValueError(name)


def run(root, folder, collect):
    verify(root)
    if not __debug__ or "backend" in sys.modules:
        raise RuntimeError("Use a fresh Python process with assertions")
    import backend

    backend.__path__ = [str(root.resolve() / "backend")]
    from backend import engine, provider
    from tools.compare_repairs import schedule, summarize
    from tools.repair_review import DIGEST, MODEL, trial

    assert Path(engine.__file__).resolve() == root.resolve() / "backend/engine.py"
    if collect:
        folder.mkdir(exist_ok=False)
    request = provider.request
    results = []
    prefixes = {}
    for seed, arm in schedule():
        if collect and not any(
            m["name"] == MODEL and m["digest"] == DIGEST
            for m in request("tags")["models"]
        ):
            raise RuntimeError("Pinned Qwen required")

        def seeded(route, payload, seed=seed):
            assert route == "chat" and payload["model"] == MODEL
            payload["options"]["seed"] = seed
            return request(route, payload)

        path = folder / f"{seed}-{arm}.ndjson"
        with (
            path.open("x" if collect else "r") as stream,
            patch.object(provider, "request", seeded),
        ):
            row = trial(seed, MODES[arm], stream, collect)
            if not collect:
                assert not stream.read().strip()
        calls = [json.loads(line) for line in path.read_text().splitlines()]
        prefix = [(c["key"][2:], c["text"]) for c in calls[:21]]
        matched = prefix == prefixes.setdefault(seed, prefix)
        metrics = summarize(row)
        metrics["eligible"] = metrics.pop("successful")
        metrics["effective_reserved"] = row["reserved"][int(row["effective"] != 0)]
        metrics["selected_losses"] = row["regressions"][row["selected"]]
        metrics["new_losses"] = (
            sorted(set(row["regressions"][-1]) - set(row["regressions"][1]))
            if len(row["scores"]) == 3
            else None
        )
        metrics["net_positive_repairs"] = sum(
            a["outcome"] == "eligible"
            and row["scores"][a["candidate"]] > row["scores"][a["parent"]]
            for a in row["attempts"]
        )
        results.append(
            {"arm": arm, "prefix_matched": matched, "metrics": metrics, "trial": row}
        )
        print(
            seed, arm, row["calls"], row["scores"], matched, file=sys.stderr, flush=True
        )
    return {
        "revision": PIN,
        "model": MODEL,
        "digest": DIGEST,
        "adaptive": False,
        "prior": [],
        "cap": 44,
        "rounds": 2,
        "results": results,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("source", type=Path)
    parser.add_argument("folder", type=Path)
    parser.add_argument("--collect", action="store_true")
    parser.add_argument("--require-matched", action="store_true")
    args = parser.parse_args()
    report = run(args.source, args.folder, args.collect)
    print(json.dumps(report, indent=2))
    if args.require_matched and not all(r["prefix_matched"] for r in report["results"]):
        raise SystemExit(
            "Unmatched first candidate. Do not attribute three-arm differences to repair."
        )
