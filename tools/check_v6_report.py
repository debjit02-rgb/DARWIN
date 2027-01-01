"""Cross-check a published V6 aggregate. No model, private ledger or release actions."""
import argparse
import json
import math
import re
from pathlib import Path

REVISION = "d1ea2af9858f2b41748470a3869921408918dc43"
COMMITMENT = "9ab51d775be738c91e0cf9dedad59eff4e89c6dfab37ce1a9f2fe7e402c8beaa"
DIGEST = "845dbda0ea48ed749caafd9e6037047aa19acfcfd82e704d7ca97d631a0b697e"
OPTIONS = {"temperature": 0, "num_ctx": 4096, "num_predict": 100, "seed": 42}
CONTROLS = ("original", "v4", "v5")
COUNTS = ("control", "candidate", "fixes", "losses")


def require(condition, field):
    if not condition:
        raise ValueError(f"Inconsistent V6 report: {field}")


def count(value, maximum, field):
    require(type(value) is int and 0 <= value <= maximum, field)
    return value


def check_score(row, size, roots, field):
    require(count(row["n"], size, field) == size and
            count(row["roots"], roots, field) == roots, field + " coverage")
    a, b, fixed, lost = (count(row[k], size, field + " " + k) for k in COUNTS)
    require(lost <= a and fixed <= size - a and a - lost + fixed == b,
            field + " paired counts")
    rates = {"control_accuracy": a / size, "candidate_accuracy": b / size,
             "delta": (b - a) / size, "regression_rate": lost / a if a else None}
    for key, expected in rates.items():
        value = row[key]
        require(value is None if expected is None else
                type(value) in (int, float) and math.isclose(value, expected, abs_tol=1e-9),
                field + " " + key)


def _check(report):
    require(report["official"] is False and report["freeze"] == REVISION, "freeze")
    require(report["commitment"] == COMMITMENT, "commitment")
    require(re.fullmatch("[0-9a-f]{64}", report["ledger_sha256"]), "ledger digest format")
    require(report["digest"] == DIGEST and report["ollama"] == "0.40.21", "runtime")
    opts = report["options"]
    require(opts == OPTIONS and all(type(v) is int for v in opts.values()), "settings")
    require(set(report["arms"]) == {*CONTROLS, "v6"}, "arms")
    require(set(report["v6_vs"]) == set(CONTROLS), "comparators")
    warnings = []
    for arm, usage in report["arms"].items():
        require(count(usage["calls"], 192, arm) == 192, arm + " calls")
        for key in ("failures", "missing_usage"):
            if count(usage[key], 192, key):
                warnings.append(f"{arm}: {key}={usage[key]}")

    candidate = None
    vetoes = []
    for name in CONTROLS:
        comparison = report["v6_vs"][name]
        scores = comparison["scores"]
        kinds = ("function", "bound")
        variants = ("original" if "original" in scores else "base", "optional", "required")
        require(set(scores) == {"all", *kinds, *variants}, name + " groups")
        check_score(scores["all"], 192, 64, name)
        for groups, size, roots in ((kinds, 96, 32), (variants, 64, 64)):
            for group in groups:
                check_score(scores[group], size, roots, name + " " + group)
            for k in COUNTS:
                require(sum(scores[g][k] for g in groups) == scores["all"][k],
                        name + " split " + k)
        for arm, key in ((name, "control"), ("v6", "candidate")):
            require(report["arms"][arm]["failures"] <= 192 - scores["all"][key],
                    arm + " failures counted as correct")
        observed = {g: scores[g]["candidate"] for g in scores}
        require(candidate is None or candidate == observed, name + " V6 totals")
        candidate = observed
        review = comparison["review"]
        for group in kinds:
            for key in ("n", "fixes", "losses"):
                value = count(review["groups"][group][key], 96, key)
                require(value == scores[group][key], name + " review " + group)
        if count(comparison["ordinary_raw_drift"], 96, "drift"):
            warnings.append(name + ": ordinary output drift")
        reasons = []
        if scores["all"]["losses"]:
            reasons.append("regressions")
        if scores["function"]["fixes"] or scores["function"]["losses"]:
            reasons.append("ordinary correctness changed")
        if not scores["bound"]["fixes"]:
            reasons.append("no bound-method gain")
        require(review["passes_regression_check"] is (not reasons), name + " verdict")
        vetoes.extend(f"{name}: {reason}" for reason in reasons)
    require(report["gate"] is (not vetoes), "overall verdict")
    return {"gate": not vetoes, "vetoes": vetoes, "warnings": warnings,
            "candidate_correct": candidate["all"], "cases": 192}


def check(report):
    try:
        return _check(report)
    except (KeyError, TypeError, AttributeError, OverflowError) as error:
        raise ValueError("Missing or malformed V6 aggregate field") from error


def unique_fields(pairs):
    result = dict(pairs)
    require(len(result) == len(pairs), "duplicate JSON key")
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("report", type=Path)
    args = parser.parse_args()
    try:
        decision = check(json.loads(args.report.read_bytes(), object_pairs_hook=unique_fields))
    except (ValueError, OSError) as exc:
        parser.error(str(exc))
    print(json.dumps(decision, indent=2))
    raise SystemExit(0 if decision["gate"] else 1)
