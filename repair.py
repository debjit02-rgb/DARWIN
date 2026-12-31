"""Follow-up to the documented pilot and schema study, with new reserved families."""

import ast
import calendar
import configparser
import csv
import inspect
import json
import textwrap
from pathlib import Path

from backend.suite import Example, check_suite, signature_suite
from study import RULES, SEEDS, Recorder, cost, hits, oracle, variations

FIXES = {
    "filter": "Use Python call semantics. Discard a bound receiver. Scan all parameters including keyword-only ones after a star. Keep each bare name. Skip every assignment (including zero or None), separator and variadic collector. Do not stop scanning at a star.",
    "checklist": "Python signatures: a parameter without an equals sign is mandatory, including after a lone star. A parameter with any equals sign is optional. Ignore variadic parameters. Omit the first parameter of bound methods only.",
}
RULES.update(FIXES)


def independent():
    cfg = configparser.ConfigParser()
    cal = calendar.Calendar()
    for fn in (
        cfg.get,
        cfg.set,
        cfg.read_string,
        cal.itermonthdays,
        cal.monthdayscalendar,
        json.JSONDecoder().raw_decode,
        json.JSONEncoder().encode,
        csv.DictWriter.writerow,
    ):
        node = ast.parse(textwrap.dedent(inspect.getsource(fn))).body[0]
        kind = "bound method" if inspect.ismethod(fn) else "function"
        q = f"Callable type: {kind}\nSignature: {node.name}({ast.unparse(node.args)})"
        params = inspect.signature(fn, follow_wrapped=False).parameters.values()
        label = (
            ", ".join(
                p.name
                for p in params
                if p.default is p.empty
                and p.kind not in (p.VAR_KEYWORD, p.VAR_POSITIONAL)
            )
            or "(none)"
        )
        if oracle(q) != label:
            raise ValueError("Independent oracle mismatch")
        yield Example(
            fn.__module__ + "/" + fn.__qualname__,
            fn.__module__,
            q,
            label,
            reserved=True,
        )


def run(path):
    dev, new, digest = check_suite(
        [c for c in signature_suite() if not c.reserved] + list(independent())
    )
    probes = [v for c in (dev[0], dev[4]) for v in variations(c)]
    rec = Recorder(path)
    out = []
    for seed in SEEDS:

        def assess(genes, split):
            return [rec.ask(seed, genes, c) for c in split]

        base = assess([], dev)
        candidates = []
        for name in FIXES:
            genes = [name, "schema"]
            rows = assess(genes, dev)
            problems = sorted(hits(base) - hits(rows))
            twins = assess(genes, probes)
            candidates.append(dict(genes=genes, dev=rows, losses=problems, twins=twins))

        def rank(c):
            fees = cost(c["dev"] + c["twins"])
            return (
                not c["losses"],
                len(hits(c["twins"])),
                len(hits(c["dev"])),
                -fees["tokens"],
                -fees["ms"],
            )

        chosen = max(candidates, key=rank)
        out.append(
            dict(seed=seed, candidates=candidates, base=base, selected=chosen["genes"])
        )
        print(
            seed,
            [
                (c["genes"], len(hits(c["dev"])), c["losses"], len(hits(c["twins"])))
                for c in candidates
            ],
            flush=True,
        )
    for item in out:
        for k, genes in [("before", []), ("after", item["selected"])]:
            item[k] = [rec.ask(item["seed"], genes, c) for c in new]
        print(
            item["seed"],
            len(hits(item["before"])),
            len(hits(item["after"])),
            hits(item["before"]) - hits(item["after"]),
            flush=True,
        )
    Path("evidence/followup.json").write_text(
        json.dumps(
            dict(digest=digest, model=rec.digest, fixes=FIXES, runs=out), indent=2
        )
        + "\n"
    )


if __name__ == "__main__":
    import sys

    run(sys.argv[1])
