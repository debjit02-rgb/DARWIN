"""Build a redacted, reproducible public report from committed records only."""
import gzip
import hashlib
import json
from pathlib import Path
from statistics import median
from uuid import UUID

from backend.metrics import counts, paired
from tools.release_tasks import TASKS, DIGEST

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "backend" / "public_report.py"
REV = "8de598ffa254a49843451ff3d0bfa50696557dd6"
NATIVE = "7d0da3459508b294399180fd1658c470dd2a31c8"
LINK = "https://github.com/debjit02-rgb/DARWIN/blob/"


def controls(data):
    if data["official"] is not False or len(data["results"]) != 2:
        raise ValueError("Expected two unofficial Equals controls")
    result = []
    for row, name, expected in zip(data["results"], ("exact", "case_mismatch"), ("Passed", "Failed")):
        result.append(dict(control=name, id=str(UUID(row["eval_id"])), expected=expected,
                           observed=row["value"], verified=row["value"] == expected))
    if len({r["id"] for r in result}) != 2 or not all(r["verified"] for r in result):
        raise ValueError("Native control mismatch")
    return result


def trials(data):
    arms = ("control", "basic", "random", "darwin", "no_memory", "no_twins")
    expected = {(a, seed) for a in arms for seed in (11, 23, 41)}
    output = []
    for t in data["study"]:
        if (t["arm"], t["seed"]) not in expected:
            raise ValueError("Unexpected trial")
        expected.remove((t["arm"], t["seed"]))

        def rows(ids):
            items = [data["evidence"][key] for key in ids]
            if any(r["seed"] != t["seed"] or r["passed"] is not (r["actual"] == r["expected"])
                   for r in items):
                raise ValueError("Mismatched trial")
            return items

        def compare(a, b):
            return paired(rows(t[a]), rows(t[b]), "case")

        ledger = rows(t["ledger"])
        dev, hold = compare("baseline", "chosen"), compare("before", "after")
        if dev["total"] != 18 or hold["total"] != 7:
            raise ValueError("Incomplete trial")
        output.append(dict(arm=t["arm"], seed=t["seed"], development=dev, reserved=hold,
                           blocked=bool(t["blocked"]), logical_calls=len(ledger),
                           tokens=sum(r["input"] + r["output"] for r in ledger),
                           ledger_ms=sum(r["ms"] for r in ledger)))
    if expected:
        raise ValueError("Missing trial")
    return output


def domains(data):
    if data["digest"] != DIGEST:
        raise ValueError("Model changed")
    groups = {task: {"base": [], "explicit": []} for task in TASKS}
    for row in data["rows"]:
        task, i = row["task"], row["case"]
        cases = TASKS[task][2]
        if (type(i) is not int or not 0 <= i < len(cases)
                or row["passed"] is not (row["answer"] == cases[i][1])):
            raise ValueError("Invalid task evidence")
        groups[task][row["arm"]].append(row)
    output = []
    for task, arms in groups.items():
        if len(arms["base"]) != len(TASKS[task][2]):
            raise ValueError("Missing task cases")
        usage = {name: dict(calls=len(rows),
                            tokens=sum(r["tokens"]["input"] + r["tokens"]["output"] for r in rows),
                            median_ms=round(1000*median(r["seconds"] for r in rows)))
                 for name, rows in arms.items()}
        output.append(dict(task=task, scores=paired(arms["base"], arms["explicit"], "case"), usage=usage))
    return output


def build():
    sources = {}

    def load(name):
        raw = (ROOT / "evidence" / name).read_bytes()
        link = NATIVE + "/research/v3/native.json" if name == "native-controls.json" else REV + "/evidence/" + name
        sources[name] = dict(url=LINK + link, sha256=hashlib.sha256(raw).hexdigest())
        return json.loads(gzip.decompress(raw) if name.endswith(".gz") else raw)

    model = load("paired.json.gz")
    budget = load("budget-study.json")
    if (model["digest"] != DIGEST or budget["archive_sha256"] != sources["paired.json.gz"]["sha256"]
            or budget["new_model_calls"] != 0 or budget["official"] is not False):
        raise ValueError("Archive mismatch")
    replay = []
    fixed = budget["totals"]["fixed"]["calls"]
    for arm in ("fixed", "successes", "failures", "memory", "adaptive", "both"):
        r = budget["totals"][arm]
        cost = r["with_independent_fold_history"]
        replay.append(dict(arm=arm, logical_calls=r["calls"], calls_with_history=cost,
                           savings_pct=round(100*(fixed-cost)/fixed, 2),
                           prediction_tokens=r["prediction_tokens"],
                           appearances=counts(r["cases"], r["baseline"], r["selected"], r["losses"])))
    demos = []
    for task in ("release", "source"):
        r = load(task + "-fi.json")
        if r["scorer"] != "Future AGI Equals" or r["task"] != task:
            raise ValueError("Wrong scorer or task")
        base, candidate, hold = r["candidates"][0], r["candidates"][r["selected"]], r["reserved"]
        demos.append(dict(task=task, calls=r["calls"], budget=r["budget"],
                          development=counts(r["size"], base["passed"], candidate["passed"], len(candidate["losses"])),
                          reserved=counts(hold["size"], hold["baseline"], hold["selected"], len(hold["losses"]))))
    return dict(version=1, official=False, mode="recorded", model="Qwen2.5 7B Instruct",
                trials=trials(model), domains=domains(load("release-public-tasks.json")),
                replay=dict(matched_trials=budget["matched_trials"], new_calls=0, arms=replay),
                future_agi=dict(native_controls=controls(load("native-controls.json")),
                                local_equals_demos=demos), sources=sources)


def render():
    return ('"""Generated by python -m tools.evidence_report. Do not edit."""\n'
            'import json\n\nREPORT = json.loads(' + repr(json.dumps(build(), sort_keys=True, separators=(",", ":"))) + ')\n')


if __name__ == "__main__":
    OUTPUT.write_text(render())
