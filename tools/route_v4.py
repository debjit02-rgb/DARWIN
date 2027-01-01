"""Internal one-call prompt routing experiment. Does not change the deployed agent."""
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1] / "docs/evaluation"
PARENT = "c85c793a57fbc41d0d2716c4b6d364aa0ddea3f86774856d3c8c7d98f31ec7a5"
BOUND = "Callable type: bound method\nSignature: "
FUNCTION = "Callable type: function\nSignature: "


def manifest():
    raw = (ROOT / "policy-v3.json").read_bytes()
    if hashlib.sha256(raw).hexdigest() != PARENT:
        raise ValueError("Unexpected v3 policy")
    policy = json.loads(raw)
    policy.update(version=4, parent_sha256=PARENT, routing={
        "candidate_if_exact_prefix": BOUND,
        "otherwise": "control",
        "preserve_question": True,
    })
    return policy


def system(question, arm):
    if arm not in ("control", "candidate") or not isinstance(question, str):
        raise ValueError("Expected control or candidate and a text question")
    policy = manifest()
    return policy[arm if question.startswith(BOUND) else "control"]


def review(rows):
    """Post-scoring veto only. Rows contain question and two exact-match booleans."""
    seen = set()
    counts = {kind: dict(n=0, fixes=0, losses=0) for kind in ("function", "bound")}
    for question, before, after in rows:
        if type(before) is not bool or type(after) is not bool:
            raise ValueError("Incomplete score")
        if question in seen or not question.startswith((BOUND, FUNCTION)):
            raise ValueError("Duplicate or unsupported question")
        seen.add(question)
        group = counts["bound" if question.startswith(BOUND) else "function"]
        group["n"] += 1
        group["fixes"] += int(after and not before)
        group["losses"] += int(before and not after)
    # A difference on an identical-prompt control indicates run instability.
    clean = (all(g["n"] and not g["losses"] for g in counts.values())
             and not counts["function"]["fixes"] and counts["bound"]["fixes"] > 0)
    return {"groups": counts, "passes_regression_check": clean}


if __name__ == "__main__":
    print(json.dumps(manifest(), indent=2))
