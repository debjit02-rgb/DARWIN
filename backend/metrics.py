"""Paired measurements. Do not substitute a zero for a missing observation."""


def paired(before, after, key="key"):
    def index(rows):
        values = {}
        for row in rows:
            name = row[key]
            if name in values or type(row["passed"]) is not bool:
                raise ValueError("Duplicate case or invalid verdict")
            values[name] = row["passed"]
        return values

    a, b = index(before), index(after)
    if not a or a.keys() != b.keys():
        raise ValueError("Unmatched cases")
    return counts(len(a), sum(a.values()), sum(b.values()),
                  sum(a[k] and not b[k] for k in a))


def counts(total, baseline, candidate, losses):
    fixes = candidate - baseline + losses
    if (any(type(n) is not int for n in (total, baseline, candidate, losses))
            or not 0 <= losses <= baseline <= total or not 0 <= fixes <= total - baseline
            or not total):
        raise ValueError("Inconsistent paired scores")
    return dict(total=total, baseline=baseline, candidate=candidate, fixes=fixes,
                regressions=losses, gain_pp=round(100*(candidate-baseline)/total, 2))


def run_metrics(result):
    """Private diagnostic view. Raw selected candidate, before any export rollback."""
    try:
        rows = result["candidates"]
        selected = result["selected"]
        if type(selected) is not int or selected < 0 or rows[selected]["id"] != selected:
            return None
        reserved = result["reserved"]
        if not result["release"]["stability"].get("families"):
            return None
        tokens = result.get("tokens") or {}
        attempts = result.get("repair", {}).get("attempts", [])
        usage = [tokens.get(k) for k in ("input", "output")]
        return dict(development=paired(rows[0]["evidence"], rows[selected]["evidence"]),
                    reserved=paired(reserved["before"], reserved["after"]),
                    calls=result["calls"], budget=result["budget"],
                    tokens=sum(usage) if all(type(n) is int and n >= 0 for n in usage) and sum(usage) else None,
                    elapsed_ms=round(result["elapsed_seconds"]*1000),
                    repair_attempts=len(attempts),
                    eligible_repairs=sum(r["outcome"] == "eligible" for r in attempts),
                    selected_repair=rows[selected].get("source") == "repair",
                    effective=result["release"]["effective"])
    except (KeyError, IndexError, AttributeError, TypeError, ValueError, OverflowError):
        return None
