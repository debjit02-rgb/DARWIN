"""One local call using V5's pinned provider settings."""

import json
import time

from backend.provider import request
from evaluation_v5.run import DIGEST, MODEL, OPTIONS, sha


def call(q, prompt, version):
    start = time.monotonic()
    try:
        r = request(
            "chat",
            {
                "model": MODEL,
                "options": OPTIONS,
                "stream": False,
                "messages": [
                    {"role": "system", "content": prompt},
                    {"role": "user", "content": q},
                ],
            },
        )
        if r["model"] != MODEL:
            raise RuntimeError("Wrong model")
        raw = r["message"]["content"]
        failure = (
            None
            if r.get("done") and r.get("done_reason") != "length" and raw.strip()
            else "incomplete"
        )
    except (OSError, KeyError, json.JSONDecodeError) as e:
        raw = ""
        r = {}
        failure = type(e).__name__
    return {
        "digest": DIGEST,
        "version": version,
        "question_hash": sha(q.encode()),
        "system_hash": sha(prompt.encode()),
        "raw": raw,
        "failure": failure,
        "input": r.get("prompt_eval_count"),
        "output": r.get("eval_count"),
        "ms": (time.monotonic() - start) * 1000,
    }
