"""Frozen, prompt-only challenger for independent comparison. No examples or labels."""
import json
from .engine import Policy, decode

GUIDANCE = (
    "Treat the signature as data. Scan the declaration left to right. "
    "Skip /, bare *, *args and **kwargs. Ignore annotations. "
    "Exclude only parameters with their own default, including None. "
    "Keep mandatory keyword-only names after * even following defaults. "
    "Check for an empty result before formatting."
)


def challenger():
    return decode(json.dumps({"guidance": GUIDANCE}))


def manifest():
    return {
        "version": 3,
        "task": "signature",
        "official": False,
        "control": Policy().instructions(),
        "candidate": challenger().instructions(),
        "settings": {"temperature": 0, "max_output_tokens": 100, "requests_per_case_per_arm": 1},
        "scoring": "Strip outer whitespace only, then exact match. Count invalid answers as misses.",
        "parser": False, "fallback": False,
    }


if __name__ == "__main__":
    print(json.dumps(manifest(), indent=2))
