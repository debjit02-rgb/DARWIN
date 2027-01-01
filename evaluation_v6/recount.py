"""Replay the routing decision from the manifests and recount by set differences."""

import ast
import json
import random
import sys
from collections import Counter
from hashlib import sha256
from pathlib import Path

from evaluation_v3.score import valid
from tools import route_v4


def failures(c, r):
    """Tags overlap. Only run after scoring."""
    if r["failure"]:
        return ["call_failure"]
    text = r["raw"].strip()
    if not valid(text):
        return ["invalid_format"]
    actual = set() if text == "(none)" else set(text.split(", "))
    expected = set() if c["expected"] == "(none)" else set(c["expected"].split(", "))
    if actual == expected:
        return ["ordering"]
    q = c["question"]
    node = ast.parse("def " + q.split("\nSignature: ")[1] + ": pass").body[0]
    args = node.args
    pos = args.posonlyargs + args.args
    optional = {p.arg for p in pos[len(pos) - len(args.defaults) :]}
    optional.update(
        p.arg for p, d in zip(args.kwonlyargs, args.kw_defaults) if d is not None
    )
    missing = expected - actual
    extra = actual - expected
    tags = []
    if missing:
        tags.append("missing_required")
    if missing & {p.arg for p in args.kwonlyargs}:
        tags.append("missing_keyword_only")
    if extra:
        tags.append("extra_name")
    if node.name in extra:
        tags.append("included_callable")
    if extra & optional:
        tags.append("included_default")
    if q.startswith("Callable type: bound method") and pos and pos[0].arg in extra:
        tags.append("included_receiver")
    if any(p and p.arg in extra for p in (args.vararg, args.kwarg)):
        tags.append("included_variadic")
    return tags


def recount(d, report):
    cases = json.loads((d / "sealed.json").read_bytes())["cases"]
    rows = list(map(json.loads, (d / "responses.jsonl").read_bytes().splitlines()))
    policy = {
        a: json.loads((route_v4.ROOT / f"policy-{a}.json").read_bytes())
        for a in ("v4", "v5", "v6")
    }
    assert len(cases) == 192 and len(rows) == 768
    assert Counter(c["root"] for c in cases) == {i: 3 for i in range(64)}
    order = list(range(192))
    random.Random(20270106).shuffle(order)
    assert [r["index"] for r in rows] == [i for i in order for _ in range(4)]
    orders = Counter(tuple(r["arm"] for r in rows[i : i + 4]) for i in range(0, 768, 4))
    assert len(orders) == 24 and set(orders.values()) == {8}
    assert sha256((d / "sealed.json").read_bytes()).hexdigest() == report["commitment"]
    assert (
        sha256((d / "responses.jsonl").read_bytes()).hexdigest()
        == report["ledger_sha256"]
    )
    assert set(report["arms"]) == {"original", "v4", "v5", "v6"}
    assert set(report["v6_vs"]) == {"original", "v4", "v5"}
    tags = {}
    outputs = {}
    hits = {}
    ordinary = {
        i
        for i, c in enumerate(cases)
        if c["question"].startswith("Callable type: function\nSignature: ")
    }
    assert len(ordinary) == 96
    for a, stats in report["arms"].items():
        calls = [r for r in rows if r["arm"] == a]
        assert len(calls) == len({r["index"] for r in calls}) == 192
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
            else:
                tags[a, i] = failures(c, r)
            if c["variant"] == "required":
                missing += c["expected"].rsplit(", ", 1)[-1] not in answer.split(", ")
        assert missing == stats["missing_added_kw"]
        for k in ("input", "output"):
            assert sum(r[k] or 0 for r in calls) == stats[k + "_tokens"]
        assert round(sum(r["ms"] for r in calls), 2) == stats["total_ms"]
    for a, result in report["v6_vs"].items():
        assert (
            sum(outputs[a][i] != outputs["v6"][i] for i in ordinary)
            == result["ordinary_raw_drift"]
        )
        for name, s in result["scores"].items():
            indices = {
                i
                for i, c in enumerate(cases)
                if name
                in ("all", c["variant"], "function" if i in ordinary else "bound")
            }
            old, new = hits[a] & indices, hits["v6"] & indices
            assert (len(old), len(new), len(new - old), len(old - new)) == (
                s["control"],
                s["candidate"],
                s["fixes"],
                s["losses"],
            )
        gain = hits["v6"] - hits[a]
        assert result["review"]["passes_regression_check"] == bool(
            gain and not gain & ordinary and hits[a] <= hits["v6"]
        )
    assert report["gate"] == all(
        v["review"]["passes_regression_check"] for v in report["v6_vs"].values()
    )

    def counts(arm, ids):
        return dict(sorted(Counter(t for i in ids for t in tags[arm, i]).items()))

    return {
        "misses": {a: counts(a, set(range(192)) - h) for a, h in hits.items()},
        "v6_losses_vs": {
            a: counts("v6", hits[a] - hits["v6"]) for a in report["v6_vs"]
        },
    }


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Assertions required")
    print(
        json.dumps(
            recount(
                Path(sys.argv[1]),
                json.loads(Path("research/v6/results.json").read_bytes()),
            ),
            indent=2,
        )
    )
