"""Replay archived 7B predictions. No network, no training, no official score."""
import gzip
import json
from pathlib import Path

from backend.contracts import verify


def compare(evidence, baseline, candidate):
    if len(baseline) != len(candidate) or len(set(candidate)) != len(candidate):
        raise ValueError("Inconsistent paired records")
    scores = dict(baseline=0, candidate=0, checked=0, parser_only=0)
    changes = []
    by_case = {evidence[i]["case"]: i for i in baseline}
    if len(by_case) != len(baseline):
        raise ValueError("Duplicate baseline case")
    for right in candidate:
        left = by_case.pop(evidence[right]["case"])
        a, b = evidence[left], evidence[right]
        if any(a[k] != b[k] for k in ("seed", "case", "question", "expected")):
            raise ValueError("Mismatched cases")
        question = b["question"]
        raw = b["actual"]
        checked = verify(question, raw)
        control = verify(question, "")
        answers = dict(baseline=a["actual"], candidate=raw, checked=checked, parser_only=control)
        for key, answer in answers.items():
            scores[key] += answer == b["expected"]
        if raw != checked:
            changes.append(dict(case=b["case"], raw=raw, checked=checked))
    return dict(total=len(candidate), scores=scores, changes=changes)


def replay():
    path = Path(__file__).resolve().parents[1] / "evidence" / "paired.json.gz"
    with gzip.open(path, "rt") as stream:
        archive = json.load(stream)
    for run in archive["study"]:
        if run["arm"] == "darwin":
            groups = {"development": (run["baseline"], run["chosen"]),
                      "reserved": (run["before"], run["after"]), "stress": run["stress"]}
            yield dict(seed=run["seed"], **{k: compare(archive["evidence"], *v)
                                           for k, v in groups.items()})


if __name__ == "__main__":
    print(json.dumps(dict(official=False, new_model_calls=0, runs=list(replay())), indent=2))
