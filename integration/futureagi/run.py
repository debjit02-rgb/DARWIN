"""Trace the public replay and live diagnostic only. No blind inputs accepted."""

import argparse
import json
import os
from pathlib import Path
from unittest.mock import patch

from fi_instrumentation import register
from fi_instrumentation.fi_types import ProjectType

from evaluation import demo, experiment, report
from evaluation.freeze import sha

PROJECT = "DARWIN-evaluation-v2"


def dedicated(*, observe=False, **kwargs):
    kwargs["project_name"] = PROJECT
    if kwargs.get("span_exporter") is None:
        kwargs.update(batch=True, schedule_delay_millis=60000, timeout=12)
        if observe or kwargs["project_version_name"] == "binding-diagnostic-v1":
            kwargs["project_type"] = ProjectType.OBSERVE
            kwargs.pop("project_version_name")
    return register(**kwargs)


def run(hosted=False, comparison_only=False):
    os.environ["LITELLM_LOCAL_MODEL_COST_MAP"] = "True"
    if hosted and (
        os.getenv("DARWIN_FI_FREE_CONFIRMED") != "yes"
        or not all(os.getenv(k) for k in ("FI_API_KEY", "FI_SECRET_KEY"))
    ):
        raise ValueError("Confirm free allowance and configure both keys privately")
    csv = Path("research/responses.csv")
    reference = json.loads(Path("research/independent.json").read_text())
    if sha(csv) != reference["responses_sha256"]:
        raise ValueError("Historical records changed")
    with patch.object(
        experiment, "register", lambda **kw: dedicated(observe=comparison_only, **kw)
    ):
        replay = report.evaluate(csv, hosted)
        if json.loads(json.dumps(replay["strategies"])) != reference["strategies"]:
            raise ValueError("Public results diverged")
        if comparison_only:
            return replay["trace"]
        live = demo.diagnose(hosted)
    roots = [s for s in live["spans"] if s["parent"] is None]
    if len(roots) != 3:
        raise ValueError("Missing diagnostic")
    return {
        "project": PROJECT,
        "dashboard_verified": False,
        "official": False,
        "source": "public v1 replay and fresh local diagnostic only",
        "experiment": replay["trace"],
        "diagnostic": live,
        "before": sum(s["attributes"]["model.correct"] for s in roots),
        "after_tool": sum(s["attributes"]["assisted.correct"] for s in roots),
    }


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--hosted", action="store_true")
    p.add_argument("--comparison-only", action="store_true")
    args = p.parse_args()
    print(json.dumps(run(args.hosted, args.comparison_only), indent=2))
