"""Trace a fresh evaluation of archived predictions, without claiming live inference."""
import json, gzip
from pathlib import Path
from contract_study import tracing, splits
from backend.contracts import verify
from evolve import fi_equal


def run(source):
    data=json.loads(gzip.decompress(source.read_bytes()))
    groups=splits()
    cases={(k,x.key):x for k,v in groups.items() for x in v}
    provider,tracer,sink=tracing(False)
    with tracer.start_as_current_span("Internal evaluation replay") as root:
        for row in data["rows"]:
            case=cases[row["split"],row["key"]]
            if row["question"]!=case.question or row["expected"]!=case.answer:
                raise ValueError("Suite drift")
            with tracer.start_as_current_span("Future AGI Equals") as span:
                fixed=verify(case.question,row["before"])
                scores=[fi_equal(v,case.answer) for v in [row["before"],fixed]]
                if scores!=[row["original"],row["passed"]] or fixed!=row["after"]:
                    raise ValueError("Evidence mismatch")
                span.set_attribute("case",case.key)
                span.set_attribute("seed",row["seed"])
                span.set_attribute("model.pass",scores[0])
                span.set_attribute("checked.pass",scores[1])
        trace=f"{root.get_span_context().trace_id:032x}"
    spans=[json.loads(s.to_json()) for s in sink.get_finished_spans()]
    provider.shutdown()
    if len(spans)!=len(data["rows"])+1: raise RuntimeError("Incomplete replay trace")
    return dict(trace=trace,spans=spans)


if __name__=="__main__":
    out=run(Path("evidence/contracts.json.gz"))
    print(out["trace"],len(out["spans"]))
    Path("evidence/equals.json.gz").write_bytes(gzip.compress(json.dumps(out).encode(),mtime=0))
