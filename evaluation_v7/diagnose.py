"""Offline recount for the frozen public screen only."""

import json
from collections import Counter

from tools.screen_v7 import screen

from evaluation_v4.score import summarize, usage
from evaluation_v6.recount import failures
from evaluation_v7.adapter import V7, verified
from evaluation_v7.public import PAIRED, h, inventory


def diagnose(cases, ledger):
    preflight = screen(cases, ledger)
    report = {
        "official": False,
        "revision": V7,
        "model": h.prior.MODEL,
        "digest": h.prior.DIGEST,
        "options": ledger["options"],
        "splits": {},
    }
    for split, result in preflight["splits"].items():
        items = [c for c in cases if c["split"] == split]
        pairs = [
            ledger["responses"][h.prior.sha(c["question"].encode())] for c in items
        ]
        hits = {
            a: {
                i
                for i, p in enumerate(pairs)
                if p[a]["raw"].strip() == items[i]["expected"]
            }
            for a in PAIRED
        }
        old, new = hits["v5"], hits["v7"]
        losses = old - new
        targeted = {
            i
            for i, c in enumerate(items)
            if c["kind"] == "bound" and "=" in c["question"]
        }
        if targeted != {
            i
            for i, p in enumerate(pairs)
            if p["v5"]["system_hash"] != p["v7"]["system_hash"]
        }:
            raise ValueError("Routing mismatch")
        if (
            bool((new - old) & targeted and not losses and not (new - old) - targeted)
            != result["passed"]
        ):
            raise ValueError("Verdict mismatch")
        for kind, g in result["review"]["groups"].items():
            ids = {i for i, c in enumerate(items) if c["kind"] == kind}
            if (len(ids & (new - old)), len(ids & losses)) != (g["fixes"], g["losses"]):
                raise ValueError("Recount mismatch")

        def tags(a, ids, items=items, pairs=pairs):
            return dict(
                sorted(
                    Counter(
                        t for i in ids for t in failures(items[i], pairs[i][a])
                    ).items()
                )
            )

        metrics = {}
        for a in PAIRED:
            metrics[a] = {
                **usage([p[a] for p in pairs]),
                "errors": tags(a, set(range(len(items))) - hits[a]),
            }
            if (
                metrics[a]["input_tokens"] + metrics[a]["output_tokens"]
                != result["tokens"][a]
            ):
                raise ValueError("Usage mismatch")
        report["splits"][split] = {
            "paired": summarize(
                [(c["root"], i in old, i in new) for i, c in enumerate(items)]
            ),
            "arms": metrics,
            "loss_tags": tags("v7", losses),
            "losses": [
                {
                    "root": items[i]["root"],
                    "variant": items[i]["variant"],
                    "targeted": i in targeted,
                    "tags": failures(items[i], pairs[i]["v7"]),
                }
                for i in sorted(losses)
            ],
        }
    return report


if __name__ == "__main__":
    from pathlib import Path

    verified()
    root = Path("research/v7")
    cases = json.loads((root / "cases.json").read_bytes())
    ledger = json.loads((root / "ledger.json").read_bytes())
    if cases != [dict(c, split=s) for s, g in inventory().items() for c in g]:
        raise ValueError("Unexpected public inventory")
    print(json.dumps(diagnose(cases, ledger), indent=2))
