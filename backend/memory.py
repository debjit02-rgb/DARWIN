from django.db import transaction
from .models import CaseHistory


@transaction.atomic
def complete(run, result):
    """Commit snapshots and history as one unit in completion order."""
    memory = {"recurrences": [], "recoveries": [], "new_failures": []}
    selected = result["candidates"][result["selected"]]
    for e in sorted(selected["evidence"], key=lambda x: x["key"]):
        item, _ = CaseHistory.objects.select_for_update().get_or_create(
            suite=result["suite_hash"], model=run.config["model"],
            scorer=run.config["scorer"], key=e["key"])
        if e["passed"]:
            item.passes += 1
            if item.last_passed is False:
                memory["recoveries"].append(item.key)
        else:
            if item.last_passed is True:
                memory["recurrences"].append(item.key)
            if not item.failures:
                memory["new_failures"].append(item.key)
            item.failures += 1
        item.last_passed = e["passed"]
        item.last_run = run
        item.save()
    result["memory"] = memory
    from .export_review import review
    result["release"] = review(result, run.config)
    run.result = result
    run.status = "completed"
    run.save()


def mutation_history(config, digest):
    """Only development evidence from this deployment, suite, scorer and model."""
    from collections import Counter
    from .audit import classify
    from .models import Run
    recent = Run.objects.filter(status="completed", config__model=config["model"],
        config__scorer=config.get("scorer","exact"), result__suite_hash=digest).order_by("-created", "-pk")[:20]
    lessons = []
    for run in recent:
        if bool(run.config.get("cloud")) != bool(config.get("cloud")):
            continue
        for stopped in reversed(run.result.get("allocation", {}).get("stopped", [])):
            # Only observed failures count. Unseen cases have no outcome.
            lessons.append(dict(fix=stopped["fix"], regressions=1, repairs=0,
                                evaluations=stopped["evaluations"], partial=True))
        for row in reversed(run.result["candidates"][1:]):
            failed = [x for x in row["evidence"] if not x["passed"]]
            lessons.append(dict(fix=row["policy"], failed_families=sorted({x["family"] for x in failed}),
                categories=dict(Counter(classify(x["expected"],x["actual"]) for x in failed)),
                regressions=len(set(row["losses"]).union(row.get("parent_losses", ()))), critical=len(row["blockers"]), repairs=len(row["wins"]),
                evaluations=len(row["evidence"]), **probe_feedback(run.result, row)))
    return list(reversed(lessons[:30]))


def probe_feedback(result, row):
    """Summarize measured development probes, including a rejected tied challenger."""
    from collections import Counter
    from .audit import classify

    stress = result.get("stress", {})
    groups = stress.get("evidence", [])
    tested = stress.get("tie_break", {}).get("candidate", result["selected"])
    if not groups or tested != row["id"]:
        return {}
    errors = Counter()
    gains = losses = 0
    for group in groups:
        trial = group.get("challenger", group["selected"])
        for original, current in zip(group["baseline"]["twins"], trial["twins"], strict=True):
            gains += int(current["passed"] and not original["passed"])
            losses += int(original["passed"] and not current["passed"])
            for role, item in (("baseline", original), ("candidate", current)):
                if not item["passed"]:
                    kind = item["key"].rsplit("/", 1)[-1]
                    error = classify(item["expected"], item["actual"])
                    errors[f"{role}:{kind}:{error}"] += 1
    return dict(probe_errors=dict(errors), probe_sources=[g["source"] for g in groups],
                probe_repairs=gains, probe_losses=losses,
                probe_passed=all(g.get("challenger", g["selected"])["passed"] for g in groups))
