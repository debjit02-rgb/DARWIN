"""Post-study diagnostic on the first failing root. Excluded from benchmark totals."""

import argparse
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace

from backend.contracts import verify
from evaluation.cases import build
from evaluation.experiment import tracing
from evaluation.freeze import ARCHIVED_LOCK as LOCK
from evolve import fi_equal
from study import Recorder


def diagnose(hosted=False):
    lock = json.loads(LOCK.read_text())
    trial = next(t for t in lock["trials"] if t["arm"] == "darwin" and t["seed"] == 11)
    cases, labels = build()
    provider, tracer, sink = tracing(hosted, "binding-diagnostic-v1")
    try:
        with TemporaryDirectory() as d:
            rec = Recorder(Path(d) / "calls")
            if rec.digest != lock["digest"]:
                raise ValueError("Model changed")
            for case in cases[:3]:
                with tracer.start_as_current_span("diagnose." + case["key"]) as root:
                    with tracer.start_as_current_span("load_frozen_policy") as span:
                        span.set_attribute("policy", "+".join(trial["genes"]))
                        span.set_attribute("signature", case["question"])
                        prompt = SimpleNamespace(
                            **case, answer=None, critical=False, family="diagnostic"
                        )
                    with tracer.start_as_current_span("ollama.chat") as span:
                        row = rec.ask(trial["seed"], trial["genes"], prompt)
                        span.set_attribute("model", lock["model"])
                        for k in ("input", "output", "actual", "ms", "id"):
                            span.set_attribute("model." + k, row[k])
                    with tracer.start_as_current_span(
                        "deterministic_binding_check"
                    ) as span:
                        checked = verify(case["question"], row["actual"])
                        span.set_attribute("changed", checked != row["actual"])
                        span.set_attribute("tool_result", checked)
                    with tracer.start_as_current_span("future_agi.equals") as span:
                        for key, pred in [
                            ("model", row["actual"]),
                            ("assisted", checked),
                        ]:
                            passed = fi_equal(pred, labels[case["key"]]["expected"])
                            span.set_attribute(key + ".correct", int(passed))
                            root.set_attribute(key + ".correct", int(passed))
        if not provider.force_flush() or len(sink.get_finished_spans()) != 15:
            raise RuntimeError("Incomplete diagnostic trace")
        return {
            "official": False,
            "mode": "hosted attempted, verify in dashboard" if hosted else "local only",
            "spans": [
                {
                    "name": s.name,
                    "trace": f"{s.context.trace_id:032x}",
                    "span": f"{s.context.span_id:016x}",
                    "parent": f"{s.parent.span_id:016x}" if s.parent else None,
                    "attributes": dict(s.attributes),
                }
                for s in sink.get_finished_spans()
            ],
        }
    finally:
        provider.shutdown()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--hosted", action="store_true")
    print(json.dumps(diagnose(parser.parse_args().hosted), indent=2))
