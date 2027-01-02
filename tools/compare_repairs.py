"""Offline by default. Only run --collect after reviewing the frozen target."""

import argparse
import json
import re
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from backend import provider
from tools.repair_review import DIGEST, MODEL, trial

CURRENT = "8de598ffa254a49843451ff3d0bfa50696557dd6"
ARMS = ("off", "existing", "targeted")
SEEDS = (23, 41, 67)


def schedule():
    for offset, seed in enumerate(SEEDS):
        for arm in ARMS[offset:] + ARMS[:offset]:
            yield seed, arm


def summarize(row):
    selected = row["selected"]
    attempts = row["attempts"]
    restored = retained = 0
    for attempt in attempts:
        if "candidate" in attempt:
            candidate = attempt["candidate"]
            restored += len(set(attempt["lost"]) - set(row["regressions"][candidate]))
            retained += len(set(attempt["gains"]) & set(row["gains"][candidate]))
    return {
        "development_accuracy": row["scores"][selected] / 10,
        "reserved_accuracy": row["reserved"][1] / 4,
        "restored": restored,
        "retained_gains": retained,
        "available_gains": sum(len(a["gains"]) for a in attempts),
        "development_correct": row["scores"][selected],
        "development_total": 10,
        "reserved_correct": row["reserved"][1],
        "reserved_total": 4,
        "development_losses": len(row["losses"]),
        "reserved_losses": len(row["reserved_losses"]),
        "triggered": len(attempts),
        "successful": sum(a["outcome"] == "eligible" for a in attempts),
        "selected_repair": any(a.get("candidate") == selected for a in attempts),
        "tokens": row["input"] + row["output"],
        "seconds": row["seconds"],
        "calls": row["calls"],
        "effective_correct": row["scores"][row["effective"]],
        "action": row["action"],
    }


def execute(seed, arm, path, live):
    request = provider.request
    if live and not any(
        m["name"] == MODEL and m["digest"] == DIGEST for m in request("tags")["models"]
    ):
        raise RuntimeError("Pinned local weights required")

    def seeded(route, payload):
        if route != "chat" or payload["model"] != MODEL:
            raise ValueError("Unexpected provider request")
        payload["options"]["seed"] = seed
        return request(route, payload)

    with (
        path.open("x" if live else "r") as stream,
        patch.object(provider, "request", seeded),
    ):
        row = trial(seed, arm != "off", stream, live)
        if not live and stream.read().strip():
            raise ValueError("Unexpected trailing call")
    return row


def run(target, folder, live=False):
    if (
        not re.fullmatch("[0-9a-f]{40}", target)
        or target == CURRENT
        or not any(c != "0" for c in target)
    ):
        raise ValueError("Supply a distinct, reviewed frozen commit")
    if not __debug__:
        raise RuntimeError("Replay assertions must be enabled")

    # Import only the optimizer and audit adapter from the specified Git objects.
    # Scoring, inputs, local provider, settings and release gate stay pinned.
    def source(ref, name):
        return subprocess.check_output(["git", "show", f"{ref}:backend/{name}.py"])

    if source(target, "engine") == source(CURRENT, "engine"):
        raise ValueError("Target requires a distinct engine implementation")
    plan = {
        "existing": CURRENT,
        "target": target,
        "model": MODEL,
        "digest": DIGEST,
        "order": list(map(list, schedule())),
        "cap": 44,
    }
    manifest = folder / "plan.json"
    if live:
        folder.mkdir(parents=True, exist_ok=False)
        manifest.write_text(json.dumps(plan, indent=2))
    elif json.loads(manifest.read_text()) != plan:
        raise ValueError("Trial plan mismatch")
    results, prefixes = [], {}
    with TemporaryDirectory() as temp:
        root = Path(temp)
        (root / "backend").mkdir()
        (root / "tools").mkdir()
        (root / "tools/__init__.py").touch()
        for name in ("compare_repairs", "repair_review"):
            (root / f"tools/{name}.py").write_bytes(
                Path(f"tools/{name}.py").read_bytes()
            )
        for name in ("__init__", "provider", "release", "suite"):
            (root / f"backend/{name}.py").write_bytes(source(CURRENT, name))
        for seed, arm in schedule():
            revision = target if arm == "targeted" else CURRENT
            for name in ("engine", "audit"):
                (root / f"backend/{name}.py").write_bytes(source(revision, name))
            path = (folder / f"{seed}-{arm}.ndjson").resolve()
            code = (
                "import sys,json;sys.path.insert(0,sys.argv[1]);from pathlib import Path;"
                "from tools.compare_repairs import execute;"
                "print(json.dumps(execute(int(sys.argv[2]),sys.argv[3],Path(sys.argv[4]),sys.argv[5]=='True')))"
            )
            row = json.loads(
                subprocess.check_output(
                    [
                        sys.executable,
                        "-IB",
                        "-c",
                        code,
                        temp,
                        str(seed),
                        arm,
                        str(path),
                        str(live),
                    ],
                    cwd=temp,
                )
            )
            calls = [json.loads(line) for line in path.read_text().splitlines()]
            prefix = [(c["key"][2:], c["text"]) for c in calls[:21]]
            if prefix != prefixes.setdefault(seed, prefix):
                raise ValueError(
                    "Unmatched baseline or first proposal. Inspect ledgers before comparing."
                )
            results.append(
                {
                    "arm": arm,
                    "revision": revision,
                    "metrics": summarize(row),
                    "trial": row,
                }
            )
    return {"model": MODEL, "digest": DIGEST, "cap": 44, "trials": results}


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("target")
    parser.add_argument("folder", type=Path)
    parser.add_argument("--collect", action="store_true")
    args = parser.parse_args()
    print(json.dumps(run(args.target, args.folder, args.collect), indent=2))
