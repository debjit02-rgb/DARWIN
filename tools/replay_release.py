"""Re-score the published Qwen study with Future AGI Equals and local spans."""
import gzip
import hashlib
import json
from pathlib import Path

from contract_study import tracing
from evolve import fi_equal


def score(rows, seed, ids, genes, equals):
    outcomes = {}
    for key in ids:
        row = rows[key]
        case = row["case"]
        if (case in outcomes or row["id"] != key or row["seed"] != seed
                or row["genes"] != genes):
            raise ValueError("Duplicate or mismatched evidence")
        hit = equals(row["actual"], row["expected"])
        if hit is not row["passed"]:
            raise ValueError("Evaluator disagrees with archived result")
        outcomes[case] = (row["question"], row["expected"], hit)
    return outcomes


def compare(rows, trial, left, right, size, equals=fi_equal):
    a = score(rows, trial["seed"], left, [], equals)
    b = score(rows, trial["seed"], right, trial["genes"], equals)
    if len(a) != size or a.keys() != b.keys() or any(a[k][:2] != b[k][:2] for k in a):
        raise ValueError("Cases or labels differ")
    before, after = [{k for k in arm if arm[k][2]} for arm in (a, b)]
    return dict(total=size, baseline=len(before), candidate=len(after),
                fixes=len(after-before), losses=len(before-after))


def replay():
    path = Path(__file__).resolve().parents[1] / "evidence/paired.json.gz"
    raw = path.read_bytes()
    data = json.loads(gzip.decompress(raw))
    trials = [t for t in data["study"] if t["arm"] == "darwin"]
    if sorted(t["seed"] for t in trials) != [11, 23, 41]:
        raise ValueError("Unexpected trial coverage")
    provider, tracer, sink = tracing(False)
    summaries = []
    try:
        with tracer.start_as_current_span("DARWIN local release replay") as root:
            root.set_attribute("official", False)
            for t in trials:
                row = dict(seed=t["seed"])
                for split, left, right, size in [
                    ("development", t["baseline"], t["chosen"], 18),
                    ("reserved", t["before"], t["after"], 7),
                    ("twins", *t["stress"], 12),
                ]:
                    with tracer.start_as_current_span("Future AGI Equals / " + split) as span:
                        row[split] = compare(data["evidence"], t, left, right, size)
                        span.set_attribute("seed", t["seed"])
                        for key, value in row[split].items():
                            span.set_attribute(key, value)
                row["blocked"] = (any(row[s]["losses"] for s in ("development","reserved","twins"))
                                  or row["twins"]["candidate"] != 12
                                  or not row["development"]["fixes"])
                summaries.append(row)
        spans = sink.get_finished_spans()
        if len(spans) != 10 or any(s.context.trace_id != root.get_span_context().trace_id for s in spans):
            raise ValueError("Trace coverage incomplete")
        return dict(official=False, hosted=False, new_inference_calls=0,
                    archive_sha256=hashlib.sha256(raw).hexdigest(), trials=summaries,
                    spans=[dict(name=s.name, attributes={k:v for k,v in s.attributes.items()
                           if k in ("seed","baseline","candidate","fixes","losses","total","official")})
                           for s in spans])
    finally:
        provider.shutdown()


if __name__ == "__main__":
    print(json.dumps(replay(), sort_keys=True, indent=2))
