"""Four identical calls per public question, in two shuffled rounds of pairs."""

import json
import random

from evaluation_v4.score import usage
from evaluation_v5.dev import CASES
from evaluation_v5.run import DIGEST, MODEL, OPTIONS, check, identity, system, v4
from evaluation_v6.local import call


def fixtures():
    for sig, ans in CASES:
        receiver = sig.split("(")[1].split(",")[0].rstrip(")")
        for header, label in [
            (v4.FUNCTION, receiver if ans == "(none)" else receiver + ", " + ans),
            (v4.BOUND, ans),
        ]:
            yield header + sig, label


def run():
    check()
    version = identity()
    data = list(fixtures())
    order = list(range(len(data)))
    rng = random.Random(20270106)
    calls = [[] for _ in data]
    for _ in range(2):
        rng.shuffle(order)
        for i in order:
            q = data[i][0]
            for _ in range(2):
                calls[i].append(call(q, system(q, "original"), version))
    if identity() != version:
        raise ValueError("Runtime changed")
    report = {"model": MODEL, "digest": DIGEST, "options": OPTIONS, "ollama": version}
    for j, kind in enumerate(["function", "bound"]):
        groups = calls[j::2]
        report[kind] = {
            **usage([r for g in groups for r in g]),
            "questions": len(groups),
            "raw_drift": sum(len({r["raw"] for r in g}) > 1 for g in groups),
            "trimmed_drift": sum(
                len({r["raw"].strip() for r in g}) > 1 for g in groups
            ),
            "adjacent_drift": sum(
                g[i]["raw"] != g[i + 1]["raw"] for g in groups for i in (0, 2)
            ),
            "correctness_drift": sum(
                len({not r["failure"] and r["raw"].strip() == ans for r in g}) > 1
                for g, (_, ans) in zip(groups, data[j::2])
            ),
        }
    return report


if __name__ == "__main__":
    print(json.dumps(run(), indent=2))
