"""No dataset upload, model judges, hosted metrics or paid fallback."""

import os

from fi_instrumentation import FITracer, register
from fi_instrumentation.fi_types import ProjectType
from opentelemetry.sdk.trace.export import SimpleSpanProcessor
from opentelemetry.sdk.trace.export.in_memory_span_exporter import InMemorySpanExporter
from opentelemetry.sdk.trace.sampling import ALWAYS_ON


def tracing(hosted, version):
    if hosted and (
        os.getenv("DARWIN_FI_FREE_CONFIRMED") != "yes"
        or not all(os.getenv(k) for k in ("FI_API_KEY", "FI_SECRET_KEY"))
    ):
        raise ValueError("Free workspace confirmation and two credentials required")
    sink = InMemorySpanExporter()
    provider = register(
        project_name="DARWIN-independent",
        project_type=ProjectType.EXPERIMENT,
        project_version_name=version,
        verbose=False,
        batch=False,
        sampler=ALWAYS_ON,
        span_exporter=None if hosted else sink,
    )
    if hosted:
        provider.add_span_processor(SimpleSpanProcessor(sink))
    return provider, FITracer(provider.get_tracer("darwin.evaluation")), sink
