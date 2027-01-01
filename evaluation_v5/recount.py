"""Replay the routing decision from the manifests and recount by set differences."""

import json
import random
import sys
from collections import Counter
from hashlib import sha256
from pathlib import Path

from tools import route_v4


def recount(d, report):
    cases = json.loads((d / "sealed.json").read_bytes())["cases"]
    rows = list(map(json.loads, (d / "responses.jsonl").read_bytes().splitlines()))
    policy = {
        a: json.loads((route_v4.ROOT / f"policy-{a}.json").read_bytes())
        for a in ("v4", "v5")
    }
    assert len(cases) == 180 and len(rows) == 540
    assert Counter(c["root"] for c in cases) == {i: 3 for i in range(60)}
    order = list(range(180))
    random.Random(20270105).shuffle(order)
    assert [r["index"] for r in rows] == [i for i in order for _ in range(3)]
    orders = Counter(tuple(r["arm"] for r in rows[i : i + 3]) for i in range(0, 540, 3))
    assert len(orders) == 6 and set(orders.values()) == {30}
    outputs = {}
    hits = {}
    ordinary = {
        i
        for i, c in enumerate(cases)
        if c["question"].startswith("Callable type: function\nSignature: ")
    }
    assert len(ordinary) == 90
    for a, stats in report["arms"].items():
        calls = [r for r in rows if r["arm"] == a]
        assert len(calls) == len({r["index"] for r in calls}) == 180
        outputs[a] = {}
        hits[a] = set()
        missing = 0
        for r in calls:
            i = r["index"]
            c = cases[i]
            p = (
                policy["v4"]["control"]
                if i in ordinary or a == "original"
                else policy[a]["candidate"]
            )
            assert sha256(p.encode()).hexdigest() == r["system_hash"]
            outputs[a][i] = r["raw"]
            answer = r["raw"].strip()
            if not r["failure"] and c["expected"] == answer:
                hits[a].add(i)
            if c["variant"] == "required":
                missing += c["expected"].rsplit(", ", 1)[-1] not in answer.split(", ")
        assert missing == stats["missing_added_kw"]
        for k in ("input", "output"):
            assert sum(r[k] or 0 for r in calls) == stats[k + "_tokens"]
        assert round(sum(r["ms"] for r in calls), 2) == stats["total_ms"]
    for a, result in report["v5_vs"].items():
        assert (
            sum(outputs[a][i] != outputs["v5"][i] for i in ordinary)
            == result["ordinary_raw_drift"]
        )
        for name, s in result["scores"].items():
            indices = {
                i
                for i, c in enumerate(cases)
                if name
                in ("all", c["variant"], "function" if i in ordinary else "bound")
            }
            old, new = hits[a] & indices, hits["v5"] & indices
            assert (len(old), len(new), len(new - old), len(old - new)) == (
                s["control"],
                s["candidate"],
                s["fixes"],
                s["losses"],
            )
        gain = hits["v5"] - hits[a]
        assert result["review"]["passes_regression_check"] == bool(
            gain and not gain & ordinary and hits[a] <= hits["v5"]
        )
    print("Routing replay and set recount passed")


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Assertions required")
    recount(
        Path(sys.argv[1]), json.loads(Path("research/v5/results.json").read_bytes())
    )
