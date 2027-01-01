"""Compare two scored model reports on the same fixed policies."""

import json
import sys
from pathlib import Path


def compare(left, right):
    if left["digest"] == right["digest"]:
        raise ValueError("Model aliases cannot be compared as different weights")
    for k in ("suite_sha256", "lock_sha256", "cases"):
        if left[k] != right[k]:
            raise ValueError("Different experiment conditions")
    if left["strategies"].keys() != right["strategies"].keys():
        raise ValueError("Unpaired strategies")
    result = {}
    for arm, a in left["strategies"].items():
        b = right["strategies"][arm]
        if a["by_seed"].keys() != b["by_seed"].keys() or a["total"] != b["total"]:
            raise ValueError("Unpaired observations")
        result[arm] = {
            "delta_pp": b["accuracy_pct"] - a["accuracy_pct"],
            "token_delta": b["inference"]["tokens"] - a["inference"]["tokens"],
            "ms_delta": b["inference"]["ms"] - a["inference"]["ms"],
        }
    return {
        "left": left["digest"],
        "right": right["digest"],
        "right_minus_left": result,
    }


if __name__ == "__main__":
    print(
        json.dumps(
            compare(*(json.loads(Path(p).read_text()) for p in sys.argv[1:])), indent=2
        )
    )
