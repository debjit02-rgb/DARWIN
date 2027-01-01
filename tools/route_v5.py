"""Internal bound-method prompt. Reuse V4 routing and its zero-loss veto."""

import hashlib
import json

from tools import route_v4 as v4

review = v4.review
PARENT = "f4c0527f64f8e47ee81a3fe784663d3b4afe8ba7f2817c0e527bd32f21ec727b"
PROMPT = "Ignore the first parameter (bound receiver), parameters with defaults, *args and **kwargs. Include required keyword-only parameters after * or *args. List the required argument names a caller must supply, in declaration order. Output comma-separated names with a space after each comma. If there are no required arguments, output (none). No explanation."


def manifest():
    raw = (v4.ROOT / "policy-v4.json").read_bytes()
    if hashlib.sha256(raw).hexdigest() != PARENT:
        raise ValueError("Unexpected parent")
    return {
        **json.loads(raw),
        "version": 5,
        "parent_sha256": PARENT,
        "candidate": PROMPT,
    }


def system(question, arm):
    if (
        arm == "candidate"
        and isinstance(question, str)
        and question.startswith(v4.BOUND)
    ):
        return PROMPT
    return v4.system(question, arm)


if __name__ == "__main__":
    print(json.dumps(manifest(), indent=2))
