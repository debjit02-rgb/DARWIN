"""Export only aggregate metrics of the sealed Jan 1 study to Future AGI Observe."""

import argparse
import json
import os
from pathlib import Path

from fi_instrumentation import FITracer, register
from fi_instrumentation.fi_types import ProjectType
from opentelemetry.sdk.trace.export.in_memory_span_exporter import InMemorySpanExporter


def export(hosted=False):
    r = json.loads(Path("research/v2/qwen.json").read_text())
    if (
        r["suite"] != Path("research/v2/commitment.sha256").read_text().strip()
        or r["official"] is not False
    ):
        raise ValueError("Wrong study")
    if hosted and (
        os.environ.get("DARWIN_FI_FREE_CONFIRMED") != "yes"
        or not all(os.getenv(k) for k in ("FI_API_KEY", "FI_SECRET_KEY"))
    ):
        raise ValueError("Free authorization and credentials required")
    sink = InMemorySpanExporter()
    p = register(
        project_type=ProjectType.OBSERVE,
        project_name="DARWIN-evaluation-v2",
        batch=True,
        schedule_delay_millis=60000,
        timeout=12,
        verbose=False,
        span_exporter=None if hosted else sink,
    )
    tracer = FITracer(p.get_tracer("darwin.blind"))
    try:
        with tracer.start_as_current_span("blind.qwen3.jan1") as root:
            for k in (
                "engine",
                "policy",
                "suite",
                "physical_calls",
                "official",
                "responses_sha256",
            ):
                root.set_attribute(k, r[k])
            for arm in ("baseline", "candidate", "fallback"):
                with tracer.start_as_current_span("blind." + arm) as s:
                    a = r["arms"][arm]
                    for k in (
                        "correct",
                        "accuracy",
                        "regressions",
                        "fixes",
                        "calls",
                        "input",
                        "output",
                        "elapsed_ms",
                        "median_ms",
                        "ci95",
                        "delta_ci95",
                    ):
                        s.set_attribute("eval." + k, a[k])
                    s.set_attribute("eval.total", r["n"])
                    s.set_attribute("eval.paired_replay", arm == "fallback")
            tid = f"{root.get_span_context().trace_id:032x}"
        if not p.force_flush() or (not hosted and len(sink.get_finished_spans()) != 4):
            raise RuntimeError("Check trace delivery")
        return tid
    finally:
        p.shutdown()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--hosted", action="store_true")
    print(export(parser.parse_args().hosted))
