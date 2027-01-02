"""Replay only the pinned development calls. Fail rather than request new labels."""

import gzip
import hashlib
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

import study
from backend.provider import SIGNATURE_SCHEMA
from backend.suite import check_suite, signature_suite

BASE = "6c276e34db5dab16500773bab41fc5200918219b"
SEEDS = (11, 23)
DEV_CAP = 136
ARCHIVED_LOCK = Path("evaluation/frozen.json")
LOCK = Path("evaluation/runtime-export-review.json")
ARCHIVE = Path("evidence/paired.json.gz")


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def freeze():
    data = json.loads(gzip.decompress(ARCHIVE.read_bytes()))
    dev, _, digest = check_suite(signature_suite())
    if digest != data["suite"] or data["model"] != study.MODEL:
        raise ValueError("Development suite or model mismatch. Use Python 3.12.13.")
    allowed = {c.question for c in dev}
    allowed.update(t.question for c in dev for t in study.variations(c))
    with TemporaryDirectory() as tmp:
        with patch(
            "study.request",
            return_value={
                "models": [{"name": data["model"], "digest": data["digest"]}]
            },
        ):
            cache = study.Recorder(Path(tmp) / "empty")
        cache.data = {r["id"]: r for r in data["requests"] if r["question"] in allowed}
        trials = []
        with patch(
            "study.request",
            side_effect=RuntimeError("Missing pinned development record"),
        ):
            for seed in SEEDS:
                for arm in study.ARMS:
                    trial = study.search(cache, dev, seed, arm)
                    rows = trial["ledger"]
                    if len(rows) > DEV_CAP:
                        raise ValueError("Development budget exceeded")
                    original = next(
                        t for t in data["study"] if (t["seed"], t["arm"]) == (seed, arm)
                    )
                    if (
                        trial["genes"] != original["genes"]
                        or [r["id"] for r in rows] != original["ledger"][:-14]
                    ):
                        raise ValueError("Search replay diverged")
                    trials.append(
                        {
                            "seed": seed,
                            "arm": arm,
                            "genes": trial["genes"],
                            "development": study.cost(rows),
                        }
                    )
    return {
        "base": BASE,
        "archived_lock_sha256": sha(ARCHIVED_LOCK),
        "model": study.MODEL,
        "digest": data["digest"],
        "suite": digest,
        "archive_sha256": sha(ARCHIVE),
        "dev_cap": DEV_CAP,
        "test_cap": 108,
        "trials": trials,
        "rules": study.RULES,
        "schema": SIGNATURE_SCHEMA,
        "sources": {
            f: sha(Path(f))
            for f in (
                "study.py",
                "backend/provider.py",
                "backend/engine.py",
                "backend/suite.py",
                "backend/audit.py",
                "backend/memory.py",
                "backend/release.py",
                "backend/bundle.py",
                "backend/export_review.py",
                "backend/paired.py",
                "backend/cloud.py",
                "evaluation/predict.py",
            )
        },
    }


if __name__ == "__main__":
    result = freeze()
    archived = json.loads(ARCHIVED_LOCK.read_text())
    if any(result[k] != v for k, v in archived.items() if k != "sources"):
        raise SystemExit("Archived study changed. Use a fresh experiment.")
    if LOCK.exists() and json.loads(LOCK.read_text()) != result:
        raise SystemExit("Different policy lock. Use a fresh experiment.")
    LOCK.write_text(json.dumps(result, indent=2, sort_keys=True) + "\n")
    print("Frozen", sha(LOCK))
