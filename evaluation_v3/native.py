"""Two fixed public controls only. No Observe spans and no blind input path."""

import argparse
import json
import os
import uuid
from pathlib import Path

import requests

BASE = "https://api.futureagi.com"
CHECKS = [("public_alpha", "public_alpha"), ("PUBLIC_ALPHA", "public_alpha")]


def fetch(eid, pair):
    eid = str(uuid.UUID(eid))
    r = requests.get(
        BASE + "/sdk/api/v1/new-eval/",
        params={"eval_id": eid},
        headers={
            "X-Api-Key": os.environ["FI_API_KEY"],
            "X-Secret-Key": os.environ["FI_SECRET_KEY"],
        },
        timeout=40,
        allow_redirects=False,
    )
    r.raise_for_status()
    envelope = r.json()
    a = envelope["result"]["result"]
    expected = "Passed" if pair[0] == pair[1] else "Failed"
    if (
        not envelope["status"]
        or a["eval_id"] != eid
        or a["name"] != "equals"
        or a.get("error_message")
        or a["value"] != expected
        or a["input_data"] != {"text": pair[0], "expected_text": pair[1]}
    ):
        raise ValueError("Hosted result mismatch")
    return {
        "eval_id": eid,
        "value": a["value"],
        "status": envelope["result"]["eval_status"],
        "reason": a["reason"],
    }


def submit():
    if os.getenv("DARWIN_FI_FREE_CONFIRMED") != "yes":
        raise ValueError("Free allowance required")
    from fi.evals.evaluator import Evaluator

    ev = Evaluator(fi_base_url=BASE, timeout=40)
    fixtures = CHECKS
    result = ev.evaluate(
        "equals",
        inputs={
            "text": [a for a, b in fixtures],
            "expected_text": [b for a, b in fixtures],
        },
        eval_config={"case_sensitive": True},
        skip_input_mapping=True,
        trace_eval=False,
        timeout=40,
    )
    if len(result.eval_results) != len(fixtures) or any(
        not r.eval_id or r.output != ("Passed" if a == b else "Failed")
        for r, (a, b) in zip(result.eval_results, fixtures, strict=True)
    ):
        raise ValueError("Native evaluation incomplete or disagrees with exact match")
    return [str(uuid.UUID(str(r.eval_id))) for r in result.eval_results]


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--submit", action="store_true")
    args = p.parse_args()
    if args.submit:
        print(json.dumps(submit()))
    else:
        report = json.loads(Path("research/v3/native.json").read_text())
        for row, pair in zip(report["results"], CHECKS, strict=True):
            if fetch(row["eval_id"], pair) != row:
                raise ValueError("Readback changed")
        print("Verified native Equals records")
