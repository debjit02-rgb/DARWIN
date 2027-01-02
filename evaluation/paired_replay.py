"""Post-hoc replay. Read recorded predictions before consulting expected answers."""
import json
from pathlib import Path

from backend.paired import choose
from evaluation.cases import build
from evaluation.freeze import ARCHIVED_LOCK as LOCK, sha
from evaluation.report import read


def replay():
    path = Path("research/responses.csv")
    archive = json.loads(Path("research/independent.json").read_text())
    if sha(path) != archive["responses_sha256"] or sha(LOCK) != archive["lock_sha256"]:
        raise ValueError("Archive mismatch")
    _, labels = build()
    lock = json.loads(LOCK.read_text())
    rows = read(path, lock, labels)
    counts = dict(n=0, baseline=0, raw=0, protected=0, raw_losses=0, losses=0,
                  recovered=0, forfeited=0, extra_calls=0, extra_tokens=0)
    for trial in lock["trials"]:
        if trial["arm"] != "darwin":
            continue
        for key in labels:
            seed = trial["seed"]
            source = rows[seed, "", key]
            old = source["actual"]
            new = rows[seed, "+".join(trial["genes"]), key]["actual"]
            output = choose(old, new)
            target = labels[key]["expected"]
            counts["n"] += 1
            counts["baseline"] += old == target
            counts["raw"] += new == target
            counts["protected"] += output == target
            counts["raw_losses"] += old == target != new
            counts["losses"] += old == target != output
            counts["recovered"] += new != target == output
            counts["forfeited"] += new == target != output
            if new == "(none)":
                counts["extra_calls"] += 1
                counts["extra_tokens"] += source["input"] + source["output"]
    return counts


if __name__ == "__main__":
    print(json.dumps(replay(), indent=2))
