"""Single-call bound-method prompt for the internal DARWIN signature study."""

import hashlib
import json

from tools import route_v4 as v4

review = v4.review
PARENT = "82958f8bac34db15f059e9c93cbfb95ace3bccbf5aa7ba066c75bfca43935e69"
PROMPT = (
    "Python bound method. Skip the first parameter. Scan left to right. "
    "Skip /, *, *args and **kwargs. For each other parameter, skip it only "
    "if it has its own default (=), even None. Keep all remaining names, "
    "including keyword-only names after * or *args. Omit type annotations. "
    "Output only names joined by comma and space, or (none) if empty."
)


def manifest():
    raw = (v4.ROOT / "policy-v5.json").read_bytes()
    if hashlib.sha256(raw).hexdigest() != PARENT:
        raise ValueError("Unexpected V5 policy")
    return {
        **json.loads(raw),
        "version": 6,
        "parent_sha256": PARENT,
        "candidate": PROMPT,
    }


def verified_policy():
    raw = (v4.ROOT / "policy-v6.json").read_bytes()
    expected = manifest()
    if raw != (json.dumps(expected, indent=2) + "\n").encode():
        raise ValueError("V6 manifest does not match the router")
    return expected


def system(question, arm):
    if not isinstance(question, str) or arm not in ("control", "candidate"):
        raise ValueError("Expected a text question and control or candidate arm")
    policy = verified_policy()
    prefix = policy["routing"]["candidate_if_exact_prefix"]
    return policy[arm if question.startswith(prefix) else "control"]


if __name__ == "__main__":
    print(json.dumps(manifest(), indent=2))
