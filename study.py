"""Paired internal study. No API keys, network scoring or generated code execution."""

import ast
import json
import random
import statistics
import time
from collections import Counter
from dataclasses import asdict, replace
from hashlib import sha256
from pathlib import Path

from backend.audit import classify, twins
from backend.engine import Policy
from backend.provider import SIGNATURE_SCHEMA, request, signature_text
from backend.suite import check_suite, signature_suite

MODEL = "qwen2.5:7b-instruct"
SEEDS = (11, 23, 41)
ARMS = ("control", "basic", "random", "darwin", "no_memory", "no_twins")
CAP = 150
RULES = {
    "binding": "For bound methods drop the first receiver, whether instance or class. Never drop the first argument of an ordinary function.",
    "defaults": "Ignore every parameter that has a default, even None, a constant or an expression. Keep required keyword-only arguments.",
    "syntax": "Exclude both variadic collectors and separator marks. Keep bare names on either side of separators.",
    "empty": "If filtering leaves zero names, return exactly (none), without quotes.",
    "basic": "Read the Python signature carefully. Return only mandatory argument names.",
}


def policy(genes):
    return Policy(
        " ".join(RULES[g] for g in genes if g not in ("verify", "schema")),
        "verify" in genes,
    )


class Recorder:
    def __init__(self, path):
        self.path = Path(path)
        self.digest = next(
            m["digest"] for m in request("tags")["models"] if m["name"] == MODEL
        )
        self.data = (
            {r["id"]: r for r in map(json.loads, self.path.read_text().splitlines())}
            if self.path.exists()
            else {}
        )

    def ask(self, seed, genes, case):
        body = dict(
            model=MODEL,
            stream=False,
            options=dict(num_ctx=4096, num_predict=100, temperature=0, seed=seed),
            messages=[
                dict(role="system", content=policy(genes).instructions()),
                dict(role="user", content=case.question),
            ],
        )
        if "schema" in genes:
            body["format"] = SIGNATURE_SCHEMA
            body["messages"][0]["content"] = (
                body["messages"][0]["content"]
                .split("Output comma-separated names")[0]
                .strip()
                + " Respond with a JSON object containing the names array. For no required arguments use an empty array."
            )
        key = sha256(
            (self.digest + json.dumps(body, sort_keys=True)).encode()
        ).hexdigest()
        if key not in self.data:
            start = time.monotonic()
            out = request("chat", body)
            if not out.get("done") or out.get("done_reason") == "length":
                raise RuntimeError("Incomplete response")
            row = dict(
                id=key,
                seed=seed,
                genes=genes,
                case=case.key,
                question=case.question,
                actual=out["message"]["content"].strip(),
                ms=round((time.monotonic() - start) * 1000),
                input=out["prompt_eval_count"],
                output=out["eval_count"],
            )
            if "schema" in genes:
                row["raw"] = row["actual"]
                row["actual"] = signature_text(row["raw"])
            with self.path.open("a") as f:
                print(json.dumps(row), file=f)
            self.data[key] = row
        return dict(
            self.data[key],
            expected=case.answer,
            passed=self.data[key]["actual"] == case.answer,
            family=case.family,
            critical=case.critical,
        )


def oracle(question):
    """Independent syntax check against workbench's inspect-based labels."""
    kind, sig = question.split("\nSignature: ")
    a = ast.parse("def " + sig + ": pass").body[0].args
    positional = a.posonlyargs + a.args
    names = positional[
        int(kind.endswith("bound method")) : len(positional) - len(a.defaults)
    ]
    names += [p for p, d in zip(a.kwonlyargs, a.kw_defaults) if d is None]
    return ", ".join(p.arg for p in names) or "(none)"


def variations(c):
    same, changed = twins(c)
    prefix, sig = c.question.split("\nSignature: ")
    name, rest = sig.split("(", 1)

    def variant(label, text, expected=c.answer):
        return replace(
            c,
            key=c.key + "/" + label,
            question=prefix + "\nSignature: " + text,
            answer=expected,
        )

    bound = prefix.endswith("bound method")
    group = [
        same,
        changed,
        variant(
            "boundary",
            "edge(" + ("self, " if bound else "") + "*, option=None)",
            "(none)",
        ),
        variant("distractor", "ignore_optional_fields(" + rest),
        variant("minimal", name + "_(" + rest),
        variant("format", name + "(\n    " + rest[:-1] + "\n)"),
    ]
    for item in [c] + group:
        if oracle(item.question) != item.answer:
            raise ValueError("Oracle mismatch " + item.key)
    return group


def flags(row):
    if row["passed"]:
        return []
    guess = row["actual"]
    reasons = []
    if "bound method" in row["question"] and ("self" in guess or "cls" in guess):
        reasons.append("binding")
    if row["expected"] == "(none)":
        reasons.append("empty")
    if "=" in row["question"] or "*" in row["question"]:
        reasons.append("defaults")
    if "*" in row["question"] or "/" in row["question"]:
        reasons.append("syntax")
    return reasons or ["verify"]


def hits(rows):
    return {r["case"] for r in rows if r["passed"]}


def cost(rows):
    return dict(
        calls=len(rows),
        tokens=sum(r["input"] + r["output"] for r in rows),
        ms=sum(r["ms"] for r in rows),
    )


def search(rec, dev, seed, arm, structured=True):
    # No reserved cases or labels in scope. Cache hits consume the same logical budget.
    history, pool, seen, ledger = [], [], set(), []
    rng = random.Random(seed)

    def evaluate(genes, cases):
        rows = [rec.ask(seed, genes, c) for c in cases]
        ledger.extend(rows)
        return rows

    baseline = evaluate([], dev)
    base = hits(baseline)
    focus = sorted(dev, key=lambda c: (not c.critical, c.key in base))
    elite, genes = baseline, []
    stagnation = 0
    limit = {"control": 0, "basic": 1}.get(arm, 4)
    memory = Counter()
    for i in range(limit):
        priority = Counter(g for r in elite for g in flags(r))
        alphabet = set(RULES) - {"basic"} | {"verify"}
        if structured:
            alphabet.add("schema")
            if any(
                not r["passed"] and any(ch in r["actual"] for ch in "()[]")
                for r in elite
            ):
                priority["schema"] = sum(priority.values()) + 1
        if not priority:
            break
        if arm == "basic":
            proposal = ["basic"]
        elif arm == "random":
            proposal = sorted(rng.sample(sorted(alphabet), rng.randint(1, 3)))
        else:
            order = sorted(alphabet, key=lambda g: (memory[g], -priority[g], g))
            options = [sorted(genes + [g]) for g in order if g not in genes]
            options += [[g] for g in order]
            options += [
                sorted([x for x in genes if x != g] + ["verify"])
                for g in genes
                if "verify" not in genes
            ]
            if arm != "no_memory":
                options = [p for p in options if tuple(p) not in seen]
            if not options:
                break
            proposal = options[0]
        seen.add(tuple(proposal))
        rows = []
        reason = ""
        for batch in [focus[:4], focus[4:9], focus[9:]]:
            rows += evaluate(proposal, batch)
            if any(
                r["critical"] and r["case"] in base and not r["passed"] for r in rows
            ):
                reason = "critical regression"
                break
            if len(hits(rows)) + len(dev) - len(rows) <= len(hits(elite)):
                reason = "cannot beat elite"
                break
        before = [r for r in baseline if r["case"] in {x["case"] for x in rows}]
        losses = hits(before) - hits(rows)
        fixes = hits(rows) - hits(before)
        stats = cost(rows)
        delta = {k: stats[k] - v for k, v in cost(before).items()}
        record = dict(
            genes=proposal,
            parent=genes,
            policy=asdict(policy(proposal)),
            wins=sorted(fixes),
            losses=sorted(losses),
            critical=sorted(
                r["case"] for r in rows if r["critical"] and r["case"] in losses
            ),
            errors=dict(
                Counter(
                    classify(r["expected"], r["actual"])
                    for r in rows
                    if not r["passed"]
                )
            ),
            families=sorted({r["family"] for r in rows if not r["passed"]}),
            delta=delta,
            calls=len(rows),
            score=len(hits(rows)),
            reason=reason or "provisional elite",
            next_focus=[
                g for g, n in Counter(g for r in rows for g in flags(r)).most_common(2)
            ],
        )
        history.append(record)
        if reason:
            memory.update(set(proposal) - set(genes))
            stagnation += 1
            if stagnation >= 2:
                break
        else:
            genes, elite = proposal, rows
            pool.append((genes, elite, record))
            stagnation = 0
    # Compare best policies on identical development probes, before opening holdout.
    probes = [
        v
        for c in dev[:1] + [next(c for c in dev if "bound method" in c.question)]
        for v in variations(c)
    ]
    winner, chosen = [], baseline
    stress = []
    if arm != "no_twins" and pool:
        initial = evaluate([], probes)
        stress.append(initial)
    for g, rows, record in reversed(pool):
        if arm != "no_twins":
            if len(ledger) + len(probes) > CAP - 14:
                record["reason"] = "insufficient stress budget"
                continue
            check = evaluate(g, probes)
            stress.append(check)
            if hits(initial) - hits(check):
                record["reason"] = "twin regression"
                continue
        winner, chosen = g, rows
        record["reason"] = "selected for independent evaluation"
        break
    for r in history:
        if r["reason"] == "provisional elite":
            r["reason"] = "superseded on development"
    return dict(
        arm=arm,
        seed=seed,
        genes=winner,
        history=history,
        baseline=baseline,
        chosen=chosen,
        stress=stress,
        ledger=ledger,
        saved=sum(len(dev) - r["calls"] for r in history),
    )


def execute(path, structured=True):
    rec = Recorder(path)
    dev, hold, digest = check_suite(signature_suite())
    for c in dev:
        variations(c)
    trials = []
    for seed in SEEDS:
        for arm in ARMS:
            s = search(rec, dev, seed, arm, structured)
            trials.append(s)
            print(
                seed,
                arm,
                s["genes"],
                len(hits(s["baseline"])),
                len(hits(s["chosen"])),
                len(s["ledger"]),
                len(rec.data),
                flush=True,
            )
    # Lock all arms and seeds before independent scoring. No subsequent search.
    for s in trials:
        for key, genes in [("before", []), ("after", s["genes"])]:
            s[key] = [rec.ask(s["seed"], genes, c) for c in hold]
            s["ledger"].extend(s[key])
        assert len(s["ledger"]) <= CAP
        print(
            s["arm"],
            "reserved",
            len(hits(s["before"])),
            len(hits(s["after"])),
            flush=True,
        )
    return trials, rec, digest


from dataclasses import dataclass


@dataclass(frozen=True)
class Gates:
    min_gain: int = 1
    min_hold_gain: int = 0
    max_critical: int = 0
    min_twin_rate: float = 1.0
    max_tokens: int = 18000
    max_ms: int = 240000
    repeats: int = 3


def decision(s, peers, gates=Gates()):
    b, a = s["baseline"], s["chosen"]
    loss = hits(b) - hits(a)
    stress = s["stress"]
    consistent = sum(
        1
        for p in peers
        if p["genes"] == s["genes"]
        and hits(p["after"]) == hits(s["after"])
        and hits(p["chosen"]) == hits(s["chosen"])
    )
    tests = {
        "insufficient development gain": len(hits(a)) - len(hits(b)) >= gates.min_gain,
        "critical regression": sum(r["critical"] for r in b if r["case"] in loss)
        <= gates.max_critical,
        "development regression": not loss,
        "reserved regression": not hits(s["before"]) - hits(s["after"]),
        "insufficient reserved gain": len(hits(s["after"])) - len(hits(s["before"]))
        >= gates.min_hold_gain,
        "incomplete twin coverage": bool(
            s["genes"]
            and len(stress) > 1
            and stress[-1][0]["genes"] == s["genes"]
            and len(hits(stress[-1])) >= len(stress[-1]) * gates.min_twin_rate
            and not hits(stress[0]) - hits(stress[-1])
        ),
        "token budget": cost(s["ledger"])["tokens"] <= gates.max_tokens,
        "latency budget": cost(s["ledger"])["ms"] <= gates.max_ms,
        "insufficient repeatability": consistent >= gates.repeats,
    }
    return [name for name, ok in tests.items() if not ok]


def attribution(s, rec):
    """Paired development-only contrasts. Each additional evaluation has its own cap."""
    genes = s["genes"]
    if len(genes) < 2:
        return []
    dev = check_suite(signature_suite())[0]
    result = []
    for g in genes[:3]:
        subset = [x for x in genes if x != g]
        rows = [rec.ask(s["seed"], subset, c) for c in dev]
        full = hits(s["chosen"])
        result.append(
            dict(
                removed=g,
                score=len(hits(rows)),
                lost=sorted(full - hits(rows)),
                recovered=sorted(hits(rows) - full),
                ids=[r["id"] for r in rows],
                **cost(rows),
            )
        )
    return result


def summarize(trials):
    table = []
    for arm in ARMS:
        group = [t for t in trials if t["arm"] == arm]
        for t in group:
            t["blocked"] = decision(t, group)

        def scores(k):
            return [len(hits(s[k])) for s in group]

        mean = lambda k: round(statistics.mean(scores(k)), 2)
        losses = [
            r
            for s in group
            for before, after in [("baseline", "chosen"), ("before", "after")]
            for r in s[before]
            if r["passed"] and r["case"] not in hits(s[after])
        ]
        table.append(
            dict(
                arm=arm,
                dev=mean("chosen"),
                hold=mean("after"),
                dev_sd=round(statistics.stdev(scores("chosen")), 3),
                hold_sd=round(statistics.stdev(scores("after")), 3),
                regressions=len(losses),
                critical=sum(r["critical"] for r in losses),
                saved=sum(s["saved"] for s in group),
                **cost([r for t in group for r in t["ledger"]]),
            )
        )
    return table


def pack(trials):
    return [
        {
            k: (
                [[r["id"] for r in block] for block in v]
                if k == "stress"
                else [r["id"] for r in v]
                if k in ("baseline", "chosen", "before", "after", "ledger")
                else v
            )
            for k, v in t.items()
        }
        for t in trials
    ]


def report(path):
    import gzip

    from fi_instrumentation import FITracer
    from opentelemetry.sdk.trace import TracerProvider
    from opentelemetry.sdk.trace.export import SimpleSpanProcessor
    from opentelemetry.sdk.trace.export.in_memory_span_exporter import (
        InMemorySpanExporter,
    )

    from evolve import fi_equal

    provider = TracerProvider()
    sink = InMemorySpanExporter()
    provider.add_span_processor(SimpleSpanProcessor(sink))
    tracer = FITracer(provider.get_tracer("darwin.study"))
    with tracer.start_as_current_span("internal study • replay and evaluate") as root:
        with tracer.start_as_current_span("pilot • free text"):
            pilot, _, digest = execute(path, False)
            pilot_table = summarize(pilot)
        with tracer.start_as_current_span("schema search • paired runs"):
            trials, rec, _ = execute(path)
            table = summarize(trials)
        for s in trials:
            with tracer.start_as_current_span(
                s["arm"] + " / " + str(s["seed"])
            ) as span:
                span.set_attribute("calls", len(s["ledger"]))
                span.set_attribute("policy", str(s["genes"]))
                for row in s["history"]:
                    with tracer.start_as_current_span("candidate") as candidate:
                        candidate.set_attribute("decision", row["reason"])
                        candidate.set_attribute("score", row["score"])
                        candidate.set_attribute("genes", str(row["genes"]))
                if s["arm"] == "darwin":
                    s["attribution"] = attribution(s, rec)
        dev, hold, _ = check_suite(signature_suite())
        cases = {c.key: c for c in dev + hold + [t for c in dev for t in variations(c)]}
        evidence = {}
        physical = list(map(json.loads, Path(path).read_text().splitlines()))
        for r in physical:
            c = cases[r["case"]]
            if r["question"] != c.question:
                raise ValueError("Suite drift")
            with tracer.start_as_current_span("Future AGI Equals") as span:
                passed = fi_equal(r["actual"], c.answer)
                if passed != (r["actual"] == c.answer):
                    raise ValueError("Metric disagreement")
                span.set_attribute("example.id", r["id"])
                span.set_attribute("passed", passed)
            evidence[r["id"]] = dict(r, expected=c.answer, passed=passed)
        trace = f"{root.get_span_context().trace_id:032x}"
    spans = [json.loads(s.to_json()) for s in sink.get_finished_spans()]
    data = dict(
        model=MODEL,
        digest=rec.digest,
        suite=digest,
        settings=dict(temperature=0, cap=CAP, seeds=SEEDS),
        gates=asdict(Gates()),
        rules=RULES,
        pilot=pack(pilot),
        study=pack(trials),
        table=table,
        pilot_table=pilot_table,
        requests=physical,
        evidence=evidence,
        trace=trace,
        spans=spans,
    )
    Path("evidence").mkdir(exist_ok=True)
    Path("evidence/paired.json.gz").write_bytes(
        gzip.compress(json.dumps(data, sort_keys=True).encode(), mtime=0)
    )
    t = next(x for x in trials if x["arm"] == "darwin")

    def comparison(b, a):
        init = {r["case"]: r for r in b}
        return [
            dict(
                key=r["case"],
                question=r["question"],
                expected=r["expected"],
                before=init[r["case"]]["actual"],
                after=r["actual"],
                passed=r["passed"],
            )
            for r in a
        ]

    stress = t["stress"]
    digest = dict(
        table=table,
        trace=trace,
        total=len(physical),
        unique=len(evidence),
        pilot=pilot_table,
        seed=t["seed"],
        genes=t["genes"],
        history=t["history"],
        blocked=t["blocked"],
        attribution=t["attribution"],
        dev=comparison(t["baseline"], t["chosen"]),
        hold=comparison(t["before"], t["after"]),
        twins=comparison(stress[0], stress[-1]) if len(stress) > 1 else [],
    )
    Path("ui/src/study.json").write_text(json.dumps(digest, indent=2) + "\n")
    print(table, trace, len(spans), cost(physical))


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "cache",
        help="Dedicated append-only JSONL response cache for this model and suite",
    )
    report(parser.parse_args().cache)
