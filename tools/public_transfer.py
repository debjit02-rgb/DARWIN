"""Replay frozen public policies on a local Qwen3 GGUF. Read no private cases."""
import argparse
import gzip
import hashlib
import json
from pathlib import Path
import subprocess
import time

from backend.provider import signature_text
from study import policy

ROOT = Path(__file__).resolve().parents[1]
MODEL = "7f4030143c1c477224c5434f8272c662a8b042079a0a584f0a27a1684fe2e1fa"
ARCHIVE = ROOT / "evidence/paired.json.gz"
SEED = 11


def jobs():
    data = json.loads(gzip.decompress(ARCHIVE.read_bytes()))
    trial, = [t for t in data["study"] if t["arm"] == "darwin" and t["seed"] == SEED]
    for split, left, right in [("development", "baseline", "chosen"), ("reserved", "before", "after")]:
        for arm, key in [("baseline", left), ("candidate", right)]:
            for ref in trial[key]:
                row = data["evidence"][ref]
                if row["genes"] != ([] if arm == "baseline" else ["defaults", "schema"]):
                    raise ValueError("Unexpected policy")
                system = policy(row["genes"]).instructions()
                if arm == "candidate":
                    system = system.split("Output comma-separated names")[0].strip() + (
                        " Respond with a JSON object containing the names array. For no required arguments use an empty array.")
                yield split, arm, ref, system, row["question"]


def collect(model, output):
    with model.open("rb") as stream:
        if hashlib.file_digest(stream, "sha256").hexdigest() != MODEL:
            raise ValueError("Wrong model digest")
    with output.open("x") as file:
        for arm in ["baseline", "candidate"]:
            cmd = ["node", str(ROOT / "tools/cpu.mjs"), str(model)]
            if arm == "candidate":
                cmd.append("typed")
            with subprocess.Popen(cmd, text=True, stdin=subprocess.PIPE, stdout=subprocess.PIPE) as proc:
                try:
                    for split, name, ref, system, question in jobs():
                        if name != arm:
                            continue
                        start = time.monotonic()
                        print(json.dumps([system, question, "candidate", SEED, 0]), file=proc.stdin, flush=True)
                        line = next((s for s in proc.stdout if s.startswith("OUTPUT:")), None)
                        if line is None:
                            raise RuntimeError("Incomplete local inference")
                        raw = json.loads(line[7:])
                        print(json.dumps(dict(ref=ref, model_sha256=MODEL, arm=arm, split=split,
                                              ms=round(1000*(time.monotonic()-start)), raw=raw)),
                              file=file, flush=True)
                finally:
                    proc.stdin.close()
                if proc.wait():
                    raise RuntimeError("Local runner failed")


def report(path):
    raw = ARCHIVE.read_bytes()
    data = json.loads(gzip.decompress(raw))
    expected = list(jobs())
    results = {}
    for line in path.read_text().splitlines():
        row = json.loads(line)
        if row["ref"] in results or row["model_sha256"] != MODEL:
            raise ValueError("Duplicate or wrong model")
        results[row["ref"]] = row
    if len(results) != 50 or set(results) != {j[2] for j in expected}:
        raise ValueError("Unexpected coverage")
    arms = {}
    for split, arm, ref, system, question in expected:
        fresh, old = results[ref], data["evidence"][ref]
        if (fresh["split"], fresh["arm"], old["seed"]) != (split, arm, SEED):
            raise ValueError("Mismatched arm")
        if old["passed"] is not (old["actual"] == old["expected"]):
            raise ValueError("Invalid original score")
        raw_answer = fresh["raw"].strip()
        actual = signature_text(raw_answer) if arm == "candidate" else raw_answer
        for model, response in [("archived_7b", old["actual"]), ("local_0.6b", actual)]:
            items = arms.setdefault((model, split, arm), {})
            if old["case"] in items:
                raise ValueError("Duplicate case")
            items[old["case"]] = (question, old["expected"], response == old["expected"])
    stats = {}
    for model in ["archived_7b", "local_0.6b"]:
        stats[model] = {}
        for split, size in [("development", 18), ("reserved", 7)]:
            a, b = [arms[model, split, arm] for arm in ("baseline", "candidate")]
            if len(a) != size or a.keys() != b.keys() or any(a[k][:2] != b[k][:2] for k in a):
                raise ValueError("Unpaired comparison")
            before, after = [{k for k in x if x[k][2]} for x in (a, b)]
            stats[model][split] = dict(total=size, baseline=len(before), candidate=len(after),
                                       fixes=len(after-before), losses=len(before-after))
    return dict(official=False, seed=SEED, archived_digest=data["digest"], local_digest=MODEL,
                source_sha256=hashlib.sha256(raw).hexdigest(), local_calls=len(results), scores=stats)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    if args.model:
        collect(args.model, args.output)
    print(json.dumps(report(args.output), indent=2, sort_keys=True))
