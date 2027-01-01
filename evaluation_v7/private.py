"""Private entry point. Reject either failed public gate before opening the seal."""

import json
import os
import sys
from pathlib import Path

from evaluation_v7 import harness as h
from evaluation_v7.score import score

ARMS = (*h.CONTROLS, "v7")


def run(action, d, verified_adapter=None):
    if h.V7 is None or verified_adapter is None:
        raise SystemExit("Waiting for primary-account V7 freeze")
    router = verified_adapter(h.V7)
    from tools.screen_v7 import screen

    from evaluation_v7.public import public

    if not screen(*public())["ready_for_blind_test"]:
        raise SystemExit("Public preflight veto")
    sealed = (d / "sealed.json").read_bytes()
    digest = h.prior.sha(sealed)
    if digest != Path("research/v7/commitment.sha256").read_text().strip():
        raise ValueError("Holdout changed")
    items = json.loads(sealed)["cases"]
    qs = [x["question"] for x in items]
    if len(qs) != 180 or len(set(qs)) != 180:
        raise ValueError("Bad holdout")
    if action == "infer":
        version = h.prior.identity()
        h.collect(d, qs, version, ARMS, router)
        if h.prior.identity() != version:
            raise ValueError("Runtime changed")
    elif action == "score":
        data = (d / "responses.jsonl").read_bytes()
        report = score(items, list(map(json.loads, data.splitlines())), ARMS, router)
        print(
            json.dumps(
                {
                    **report,
                    "commitment": digest,
                    "freeze": h.V7,
                    "ledger_sha256": h.prior.sha(data),
                },
                indent=2,
            )
        )
    else:
        raise ValueError("Expected infer or score")


if __name__ == "__main__":
    os.umask(0o077)
    from evaluation_v7.adapter import verified

    run(sys.argv[1], Path("evaluation_v7/.private"), lambda _: verified())
