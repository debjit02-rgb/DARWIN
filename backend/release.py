"""Post-selection checks only. Never use reserved outcomes to search for a runner-up."""
from collections import Counter


def stability(reserved):
    """Require positive gain after removing any one reserved family."""
    def index(rows):
        result = {}
        for row in rows:
            key = row["key"]
            if (not key or key in result or type(row["passed"]) is not bool
                    or not row["family"].strip()):
                raise ValueError
            result[key] = (row["family"], row["passed"])
        return result

    try:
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


def decide(result):
    from .bundle import blockers
    check = stability(result["reserved"])
    reasons = blockers(result)
    if check["reason"] and check["reason"] not in reasons:
        reasons.append(check["reason"])
    candidate = result["selected"]
    return dict(candidate=candidate, effective=0 if reasons else candidate,
                action=("retain" if candidate == 0 else "rollback" if reasons else "accept"),
                reasons=reasons, stability=check)
