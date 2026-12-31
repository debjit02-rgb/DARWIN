"""Internal Python contract tool ablation. No network unless explicitly opted in."""
import argparse, ast, gzip, hashlib, inspect, json, os, subprocess, time, textwrap
from pathlib import Path
from backend.contracts import verify
from backend.provider import signature_prompt, signature_text
from backend.suite import Example, TASK, signature_suite
from study import variations, oracle


def fresh():
    import bisect, fnmatch, heapq, shlex, difflib, urllib.parse, string, uuid
    for fn in (fnmatch.filter, shlex.split, heapq.merge, difflib.SequenceMatcher().find_longest_match,
               urllib.parse.urlencode, string.Formatter().format_field, uuid.uuid5, shlex.join):
        node = ast.parse(textwrap.dedent(inspect.getsource(fn))).body[0]
        kind = "bound method" if inspect.ismethod(fn) else "function"
        q = f"Callable type: {kind}\nSignature: {node.name}({ast.unparse(node.args)})"
        label = ", ".join(p.name for p in inspect.signature(fn).parameters.values()
                if p.default is p.empty and p.kind not in (p.VAR_POSITIONAL,p.VAR_KEYWORD)) or "(none)"
        if label != oracle(q):
            raise ValueError("Inconsistent independent label")
        yield Example(fn.__qualname__, fn.__module__, q, label, reserved=True)


def splits():
    dev = [c for c in signature_suite() if not c.reserved]
    return {"development":dev, "variants":[v for i in [0,8,10,12] for v in variations(dev[i])],
            "fresh":list(fresh())}


def tracing(hosted):
    from fi_instrumentation import FITracer, register
    from opentelemetry.sdk.trace import TracerProvider
    from opentelemetry.sdk.trace.export import SimpleSpanProcessor
    from opentelemetry.sdk.trace.export.in_memory_span_exporter import InMemorySpanExporter
    sink = InMemorySpanExporter()
    if hosted:
        if not all(os.getenv(k) for k in ("FI_API_KEY","FI_SECRET_KEY")) or os.getenv("DARWIN_FI_FREE_CONFIRMED")!="yes":
            raise ValueError("Hosted export requires confirmed free allowance and both server credentials")
        from fi_instrumentation.fi_types import ProjectType
        provider = register(project_name="DARWIN-contracts", project_type=ProjectType.OBSERVE, verbose=False)
    else:
        from opentelemetry.sdk.trace.sampling import ALWAYS_ON
        provider = TracerProvider(sampler=ALWAYS_ON)
    provider.add_span_processor(SimpleSpanProcessor(sink))
    return provider, FITracer(provider.get_tracer("darwin.contracts")), sink


def measure(path, output, hosted=False, probe=False):
    from evolve import fi_equal
    groups = {"fresh":list(fresh())} if probe else splits()
    provider, tracer, sink = tracing(hosted)
    if not hosted:
        with tracer.start_as_current_span("sampling check") as test:
            if not test.is_recording():
                raise RuntimeError("Local trace disabled")
        sink.clear()
    proc = subprocess.Popen(["node",str(Path(__file__).parent/"tools/cpu.mjs"),str(path),"typed"],
                            stdin=subprocess.PIPE, stdout=subprocess.PIPE,text=True)
    rows=[]
    try:
        with tracer.start_as_current_span("DARWIN internal contract audit") as root:
            for seed in ([11] if probe else [11,23,41]):
                for split, cases in groups.items():
                    for c in cases:
                        with tracer.start_as_current_span("Qwen3 local inference") as span:
                            span.set_attribute("split",split)
                            span.set_attribute("seed",seed)
                            t=time.monotonic()
                            print(json.dumps([signature_prompt(TASK),c.question,"baseline",seed,0.2]),
                                  file=proc.stdin,flush=True)
                            line=next(l for l in proc.stdout if l.startswith("OUTPUT:"))
                            ms=round((time.monotonic()-t)*1000)
                            raw=json.loads(line[7:])
                            before=signature_text(raw)
                        with tracer.start_as_current_span("Contract reconciliation and Equals") as span:
                            after=verify(c.question,before)
                            a,b=[fi_equal(x,c.answer) for x in (before,after)]
                            if (a,b)!=(before==c.answer,after==c.answer):
                                raise ValueError("Metric mismatch")
                            span.set_attribute("before.pass",a)
                            span.set_attribute("after.pass",b)
                            rows.append(dict(seed=seed,split=split,key=c.key,question=c.question,
                                expected=c.answer,raw=raw,before=before,after=after,ms=ms,passed=b,original=a,
                                tool_only=verify(c.question,"")==c.answer))
                    print(seed,split,len(rows),flush=True)
                    Path(str(output)+".partial").write_text(json.dumps(rows))
            trace=f"{root.get_span_context().trace_id:032x}"
            root.set_attribute("calls",len(rows))
    finally:
        proc.stdin.close()
        proc.wait(timeout=30)
        provider.force_flush()
        provider.shutdown()
    data=dict(official=False,hosted_requested=hosted,model="Qwen3 0.6B",temperature=0.2,
              digest=hashlib.file_digest(path.open("rb"),"sha256").hexdigest(),rows=rows,trace=trace,
              spans=[json.loads(s.to_json()) for s in sink.get_finished_spans()])
    output.write_bytes(gzip.compress(json.dumps(data).encode(),mtime=0))
    Path(str(output)+".partial").unlink()


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("gguf",type=Path)
    p.add_argument("output",type=Path)
    p.add_argument("--probe",action="store_true")
    p.add_argument("--hosted",action="store_true")
    a=p.parse_args()
    if a.output.exists(): p.error("Choose a new output")
    measure(a.gguf,a.output,a.hosted,a.probe)
