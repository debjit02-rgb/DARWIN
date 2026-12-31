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
    run.result = result
    run.status = "completed"
    run.save()
