"""Matched public trials. Default replay never contacts a model."""

import hashlib
import json
import sys
from pathlib import Path
from time import monotonic
from unittest.mock import patch

from backend import provider
from backend.engine import optimize
from backend.release import decide
from backend.suite import Example

MODEL = "qwen2.5:7b-instruct"
DIGEST = "845dbda0ea48ed749caafd9e6037047aa19acfcfd82e704d7ca97d631a0b697e"
LEDGER = Path("evidence/repair-review.ndjson")
CASES = []
for family, method, sig, answer in [
    ("freight", False, "weigh_crate(crate, *, tare=None)", "crate"),
    ("freight", True, "stamp_manifest(receiver, pallet, /, *, port)", "pallet, port"),
    ("freight", False, "quote_dock(route, tier='A', *, currency)", "route, currency"),
    ("freight", True, "seal_bay(self, code=None, **audit)", "(none)"),
    ("weather", False, "map_gust(lat: float, lon: float, /, radius=5)", "lat, lon"),
    ("weather", True, "read_dew(sensor, *ticks, unit, bias=0)", "unit"),
    ("weather", False, "forecast_fog(*, zone, layers=(1, 3))", "zone"),
    ("audio", False, "mix_reel(self, *stems, gain=1)", "self"),
    ("audio", True, "align_cue(self, track, tempo=120, *, offset=None)", "track"),
    ("audio", False, "mute_bus(*channels, **options)", "(none)"),
    ("textile", False, "dye_swatch(fabric, /, *, shade, vat=None)", "fabric, shade"),
    ("textile", True, "spin_skein(wheel, yarn, count=1)", "yarn"),
    ("optics", False, "focus_lens(distance=None, *, aperture)", "aperture"),
    ("optics", True, "clear_prism(self, *, cloth=None)", "(none)"),
]:
    kind = "bound method" if method else "function"
    CASES.append(
        Example(
            sig.split("(")[0],
            family,
            f"Callable type: {kind}\nSignature: {sig}",
            answer,
            reserved=family in ("textile", "optics"),
        )
    )


def trial(seed, enabled, stream, live):
    model = provider.Ollama(MODEL)
    records = []

    def chat(system, prompt, stage):
        key = [
            seed,
            enabled,
            stage,
            hashlib.sha256((system + "\0" + prompt).encode()).hexdigest(),
        ]
        if live:
            start = monotonic()
            before = model.tokens.copy()
            text = model(system, prompt, stage)
            row = dict(
                key=key,
                text=text,
                seconds=round(monotonic() - start, 4),
                **{k: v - before[k] for k, v in model.tokens.items()},
            )
            print(json.dumps(row), file=stream, flush=True)
        else:
            row = json.loads(next(stream))
            assert row["key"] == key
        records.append(row)
        return row["text"]

    result = optimize(
        CASES, chat, rounds=2, budget=44, probes=CASES[:1], repair=enabled
    )
    assert len(records) == result["calls"] <= 44
    rows = result["candidates"]
    choice = rows[result["selected"]]
    hits = [
        {e["key"] for e in c["evidence"] if e["actual"] == e["expected"]} for c in rows
    ]
    assert [len(h) for h in hits] == [c["passed"] for c in rows]
    decision = decide(result)
    r = result["reserved"]
    return dict(
        seed=seed,
        enabled=enabled,
        calls=len(records),
        **{
            k: round(sum(row[k] for row in records), 4)
            for k in ("input", "output", "seconds")
        },
        scores=[len(h) for h in hits],
        selected=choice["id"],
        fixes=choice["wins"],
        losses=choice["losses"],
        reserved=[r["baseline"], r["selected"]],
        reserved_losses=r["losses"],
        effective=decision["effective"],
        action=decision["action"],
        reasons=decision["reasons"],
        attempts=result.get("repair", {}).get("attempts", []),
        deferred=result.get("repair", {}).get("deferred"),
        gains=[sorted(h - hits[0]) for h in hits],
        regressions=[sorted(hits[0] - h) for h in hits],
    )


def run(path, live=False):
    request = provider.request
    if live and not any(
        m["name"] == MODEL and m["digest"] == DIGEST for m in request("tags")["models"]
    ):
        raise RuntimeError("Pinned local weights required")
    with path.open("x" if live else "r") as stream:
        for seed, order in [(23, (False, True)), (41, (True, False))]:

            def seeded(route, payload, seed=seed):
                payload["options"]["seed"] = seed
                return request(route, payload)

            with patch.object(provider, "request", seeded):
                for enabled in order:
                    yield trial(seed, enabled, stream, live)
        if not live:
            assert not stream.read().strip()


if __name__ == "__main__":
    live = len(sys.argv) == 3 and sys.argv[1] == "--collect"
    for summary in run(Path(sys.argv[2]) if live else LEDGER, live):
        print(json.dumps(summary), flush=True)
