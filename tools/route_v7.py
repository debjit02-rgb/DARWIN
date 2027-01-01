"""V7 public-screen candidate: a narrow, one-call change to V5."""
from hashlib import sha256
import json

from tools import route_v4 as v4, route_v5 as v5

PARENT = "82958f8bac34db15f059e9c93cbfb95ace3bccbf5aa7ba066c75bfca43935e69"
PATH = v4.ROOT / "policy-v7.json"
review = v4.review
HINT = (
    "Use only parameter names inside the parentheses. "
    "Exclude each name with its own '=' (even '=None'). "
    "A later keyword without a default is still required. "
)


def manifest():
    raw = (v4.ROOT / "policy-v5.json").read_bytes()
    if sha256(raw).hexdigest() != PARENT:
        raise ValueError("Unexpected V5 policy")
    parent = json.loads(raw)
    if parent != v5.manifest() or parent["control"] != v4.manifest()["control"]:
        raise ValueError("Inconsistent control or V5 prompt")
    prefix = parent["candidate"].removesuffix(parent["control"])
    return {
        **parent,
        "version": 7,
        "parent_sha256": PARENT,
        "candidate": prefix + HINT + parent["control"],
        "routing": {
            "candidate_if_exact_prefix": v4.BOUND,
            "and_contains_literal": "=",
            "otherwise_bound": parent["candidate"],
            "otherwise": "control",
            "preserve_question": True,
        },
    }


def verified_policy():
    policy = manifest()
    if PATH.read_bytes() != (json.dumps(policy, indent=2) + "\n").encode():
        raise ValueError("V7 manifest does not match frozen routing")
    return policy


def system(question, arm):
    if not isinstance(question, str) or arm not in ("control", "candidate"):
        raise ValueError("Expected a text question and control or candidate arm")
    policy = verified_policy()
    rule = policy["routing"]
    if arm == "control" or not question.startswith(rule["candidate_if_exact_prefix"]):
        return policy["control"]
    if rule["and_contains_literal"] in question:
        return policy["candidate"]
    return rule["otherwise_bound"]


if __name__ == "__main__":
    print(json.dumps(manifest(), indent=2))
