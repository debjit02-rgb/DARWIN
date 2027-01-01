"""Offline public V5/V7 preflight. Does not issue model calls or read private data."""
import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path

from tools import route_v4 as v4, route_v5 as v5, route_v7 as v7


DIGEST = "845dbda0ea48ed749caafd9e6037047aa19acfcfd82e704d7ca97d631a0b697e"
OPTIONS = {"temperature": 0, "num_predict": 100, "seed": 42, "num_ctx": 4096}


def prompt_hash(question, router):
    return sha256(router.system(question, "candidate").encode()).hexdigest()


def check_response(row, arm, router):
    result = row[arm]
    if result["digest"] != DIGEST or result["version"] != "0.40.21":
        raise ValueError("Expected pinned Qwen2.5 7B and Ollama version")
    if result["system_hash"] != prompt_hash(row["question"], router):
        raise ValueError("Unexpected prompt")
    if result["question_hash"] != sha256(row["question"].encode()).hexdigest():
        raise ValueError("Wrong question")
    if result["failure"] is not None or not isinstance(result["raw"], str) or not result["raw"].strip():
        raise ValueError("Public screen needs successful, complete calls")
    if any(type(result[k]) is not int or result[k] < 0 for k in ("input", "output")):
        raise ValueError("Missing token usage")
    return result["raw"].strip(), result["input"] + result["output"]


def compare(rows):
    evidence = []
    counts = Counter()
    tokens = {"v5": 0, "v7": 0}
    for r in rows:
        q = r["question"]
        if not isinstance(r["expected"], str) or not r["expected"].strip():
            raise ValueError("Missing public reference")
        old, cost5 = check_response(r, "v5", v5)
        new, cost7 = check_response(r, "v7", v7)
        tokens["v5"] += cost5
        tokens["v7"] += cost7
        before, after = old == r["expected"], new == r["expected"]
        evidence.append((q, before, after))
        if r["v5"]["system_hash"] == r["v7"]["system_hash"]:
            counts["unchanged"] += 1
            counts["trimmed_drift"] += old != new
            counts["correctness_drift"] += before != after
        else:
            counts["targeted"] += 1
            counts["target_fixes"] += after and not before
            counts["target_losses"] += before and not after
    review = v7.review(evidence)
    extra = tokens["v7"] - tokens["v5"]
    clean = (review["passes_regression_check"] and counts["target_fixes"] > 0
             and counts["correctness_drift"] == 0)
    return dict(review=review, routes=dict(counts), tokens=tokens, extra_tokens=extra,
                extra_tokens_per_fix=extra / counts["target_fixes"] if clean else None,
                passed=clean)


def screen(cases, ledger):
    """Root IDs are supplied by the evaluator. Each root must stay in one split."""
    if not isinstance(cases, list) or ledger["options"] != OPTIONS:
        raise ValueError("Expected public cases and pinned model options")
    responses = ledger["responses"]
    if not isinstance(responses, dict) or len(cases) != len(responses):
        raise ValueError("Incomplete or extra public responses")
    splits = {"dev": [], "validation": []}
    seen = set()
    roots = {}
    for row in cases:
        root, split, question = row["root"], row["split"], row["question"]
        if type(root) not in (int, str) or not str(root).strip() or split not in splits:
            raise ValueError("Missing public root or invalid split")
        if roots.setdefault(root, split) != split:
            raise ValueError("Root crosses public splits")
        if not isinstance(question, str) or not question.startswith((v4.FUNCTION, v4.BOUND)):
            raise ValueError("Unsupported public question")
        key = " ".join(question.split())
        if key in seen:
            raise ValueError("Duplicate public question")
        seen.add(key)
        digest = sha256(question.encode()).hexdigest()
        if digest not in responses or set(responses[digest]) != {"v5", "v7"}:
            raise ValueError("Expected paired V5 and V7 responses for each public case")
        splits[split].append({**row, **responses[digest]})
    if not all(splits.values()):
        raise ValueError("Both public splits required")
    results = {name: compare(group) for name, group in splits.items()}
    return {"official": False, "public_only": True, "splits": results,
            "ready_for_blind_test": all(x["passed"] for x in results.values())}


def unique(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("Duplicate public JSON field")
    return obj


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("cases", type=Path)
    parser.add_argument("ledger", type=Path)
    args = parser.parse_args()
    try:
        report = screen(json.loads(args.cases.read_bytes(), object_pairs_hook=unique),
                        json.loads(args.ledger.read_bytes(), object_pairs_hook=unique))
    except (ValueError, OSError, TypeError, AttributeError, KeyError) as exc:
        parser.error(str(exc))
    print(json.dumps(report, indent=2))
    raise SystemExit(0 if report["ready_for_blind_test"] else 1)
