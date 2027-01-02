"""Cross-check completed records before recording a release or exporting a policy."""

from .release import decide


def review(result, config):
    decision = decide(result)
    if decision["action"] != "accept":
        return decision
    try:
        validate(result, config)
    except (KeyError, AttributeError, IndexError, TypeError, ValueError):
        decision.update(
            action="rollback", effective=0, reasons=["Inconsistent export evidence"]
        )
    return decision


def validate(result, config):
    def require(condition):
        if not condition:
            raise ValueError("Inconsistent export evidence")

    def index(rows):
        require(isinstance(rows, list) and rows)
        items = {}
        for row in rows:
            key = row["key"]
            require(isinstance(key, str) and key.strip() and key not in items)
            require(type(row["passed"]) is bool)
            require(
                all(
                    isinstance(row[k], str) and row[k].strip()
                    for k in ("actual", "expected")
                )
            )
            if config.get("scorer", "exact") == "exact":
                require(row["passed"] == (row["actual"] == row["expected"]))
            items[key] = row
        return items

    def paired(left, right):
        require(left.keys() == right.keys())
        for key, old in left.items():
            new = right[key]
            require(
                old["expected"] == new["expected"] and old["family"] == new["family"]
            )
            require(not old["passed"] or new["passed"])

    require(config.get("scorer", "exact") in ("exact", "futureagi"))
    calls, cap = result["calls"], result["budget"]
    require(
        type(calls) is int
        and type(cap) is int
        and 0 < calls <= cap == config.get("budget", cap)
    )
    rows = result["candidates"]
    require(isinstance(rows, list) and rows[0]["id"] == 0)
    require(isinstance(result["suite_hash"], str) and len(result["suite_hash"]) == 64)
    winner = rows[result["selected"]]
    require(winner["eligible"] is True and not winner.get("dropped_gains"))
    baseline, chosen = [index(r["evidence"]) for r in (rows[0], winner)]
    paired(baseline, chosen)
    for row, items in ((rows[0], baseline), (winner, chosen)):
        require(
            row["total"] == len(items)
            and row["passed"] == sum(x["passed"] for x in items.values())
        )
    require(
        set(winner["wins"])
        == {
            k
            for k, row in chosen.items()
            if row["passed"] and not baseline[k]["passed"]
        }
    )
    if winner.get("parents"):
        parent = winner["parents"][0]
        require(type(parent) is int and 0 <= parent < result["selected"])
        paired(index(rows[parent]["evidence"]), chosen)
    reserved = result["reserved"]
    before = index(reserved["before"])
    paired(before, index(reserved["after"]))
    require(before.keys().isdisjoint(chosen))
    require(
        {x["family"] for x in before.values()}.isdisjoint(
            x["family"] for x in chosen.values()
        )
    )
    stress = result["stress"]
    require(
        len({e["source"] for e in stress["evidence"]})
        == stress["pairs"]
        == config.get("pairs", stress["pairs"])
    )
    minimum = len(rows) * len(chosen) + 2 * len(before) + 4 * stress["pairs"]
    require(calls >= minimum)
    for group in stress["evidence"]:
        source = group["source"]
        for label, dev in (("baseline", baseline), ("selected", chosen)):
            check = group[label]
            require(
                group["family"] == dev[source]["family"]
                and check["original"] is dev[source]["passed"]
            )
            twins = index(check["twins"])
            require(set(twins) == {source + "/optional", source + "/required"})
            require(
                check["passed"]
                is (check["original"] and all(t["passed"] for t in twins.values()))
            )
