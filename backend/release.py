"""Post-selection checks only. Never use reserved outcomes to search for a runner-up."""
import json
from collections import Counter

from .engine import decode


def stability(reserved):
    """Require positive gain after removing any one reserved family."""
    def index(rows):
        result = {}
        for row in rows:
            key = row["key"]
            if (not isinstance(key, str) or not key.strip() or key in result or type(row["passed"]) is not bool
                    or not row["family"].strip()):
                raise ValueError
            result[key] = (row["family"], row["passed"])
        return result

    try:
        if (not isinstance(reserved["losses"], list) or
                any(type(reserved[k]) is not int for k in ("total", "baseline", "selected"))):
            raise ValueError
        left, right = index(reserved["before"]), index(reserved["after"])
        if (not left or left.keys() != right.keys() or len(left) != reserved["total"]
                or sum(v for _, v in left.values()) != reserved["baseline"]
                or sum(v for _, v in right.values()) != reserved["selected"]):
            raise ValueError
        gains = Counter()
        losses = []
        for key, (family, old) in left.items():
            group, new = right[key]
            if family != group:
                raise ValueError
            gains[family] += int(new) - int(old)
            if old and not new:
                losses.append(key)
        if sorted(losses) != sorted(reserved["losses"]):
            raise ValueError
    except (KeyError, AttributeError, TypeError, ValueError):
        return dict(stable=False, reason="Invalid paired evidence")
    worst = sum(gains.values()) - max(gains.values())
    return dict(stable=worst > 0 and not losses, families=len(gains),
                worst_remaining_gain=worst,
                reason="Reserved regressions" if losses else
                "Gain depends on one family or is absent" if worst <= 0 else None)


def _checks(result):
    selected = result["candidates"][result["selected"]]
    reasons = []
    if selected["id"] == 0:
        reasons.append("Original policy retained")
    if selected["losses"]:
        reasons.append("Development regressions")
    if selected.get("parent_losses"):
        reasons.append("Incumbent regressions")
    if result.get("reserved") and result["reserved"].get("losses"):
        reasons.append("Reserved regressions")
    stress = result.get("stress", {})
    if not stress.get("pairs"):
        reasons.append("No stress pairs evaluated")
    elif stress["selected"] != stress["pairs"] or stress["losses"]:
        reasons.append("Unresolved stress cases")
    if result.get("memory", {}).get("recurrences"):
        reasons.append("Prior passing cases failed")
    return reasons


def checks(result):
    try:
        index = result["selected"]
        if (type(index) is not int or index < 0 or result["candidates"][index]["id"] != index):
            raise ValueError
        row = result["candidates"][index]
        if index:
            decode(json.dumps(row["policy"]))
        if not isinstance(row["losses"], list):
            raise ValueError
        stress = result.get("stress", {})
        if stress.get("pairs"):
            if (type(stress["pairs"]) is not int or stress["pairs"] < 1
                    or type(stress["selected"]) is not int or not isinstance(stress["losses"], list)
                    or len(stress["evidence"]) != stress["pairs"]
                    or sum(t["selected"]["passed"] is True for t in stress["evidence"]) != stress["selected"]):
                raise ValueError
        return _checks(result)
    except (IndexError, KeyError, AttributeError, TypeError, ValueError):
        return ["Invalid release evidence"]


def decide(result):
    # The persisted decision is an audit snapshot, never an authorization.
    check = stability(result.get("reserved"))
    reasons = checks(result)
    if check["reason"] and check["reason"] not in reasons:
        reasons.append(check["reason"])
    candidate = result.get("selected")
    return dict(candidate=candidate, effective=0 if reasons else candidate,
                action=("retain" if candidate == 0 else "rollback" if reasons else "accept"),
                reasons=reasons, stability=check)
