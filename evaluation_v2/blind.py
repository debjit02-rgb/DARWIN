"""Split the sealed evaluation, run frozen inference, then score in a separate process."""

import hashlib
import json
import os
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent
LOCK = json.loads((ROOT / "cpu-lock.json").read_text())
COMMIT = (ROOT.parent / "research/v2/commitment.sha256").read_text().strip()


def digest(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def split(folder):
    bundle = folder / "sealed.json"
    if digest(bundle) != COMMIT:
        raise ValueError("Changed suite")
    cases = json.loads(bundle.read_bytes())["cases"]
    qs = [c["question"] for c in cases]
    if len(set(qs)) != 180 or len(qs) != 180:
        raise ValueError("Unexpected case set")
    (folder / "cpu/questions.json").write_text(json.dumps(qs))


def verify(cpu):
    for f, h in LOCK["sha256"].items():
        if digest(cpu / f) != h:
            raise ValueError(f)
    policy = json.loads((cpu / "qwen-candidate.json").read_text())
    if (
        digest(cpu / "model.gguf") != policy["gguf_sha256"]
        or policy["engine"] != LOCK["engine"]
    ):
        raise ValueError("Model or engine changed")
    if (
        json.loads((cpu / "node_modules/node-llama-cpp/package.json").read_text())[
            "version"
        ]
        != "3.22.5"
    ):
        raise ValueError("Runtime version")
    sys.path.insert(0, str(cpu))
    from backend.engine import Policy
    from backend.provider import signature_prompt

    for arm in ["baseline", "candidate"]:
        a = policy[arm]
        if (
            Policy(**a["policy"]).instructions() != a["system"]
            or signature_prompt(a["system"]) != a["typed_system"]
        ):
            raise ValueError("Policy mismatch")
    return policy


def infer(cpu):
    policy = verify(cpu)
    from backend.provider import signature_text

    source = (cpu / "cpu.mjs").read_text()
    # Only add telemetry around the original generation call.
    source = (
        source.replace(
            " const response=",
            " let generated=0; const start=performance.now(); const response=",
        )
        .replace("{maxTokens:", "{onToken:ts=>{generated+=ts.length},maxTokens:")
        .replace(
            "JSON.stringify(response)",
            "JSON.stringify({raw:response,ms:performance.now()-start,input:model.tokenize(prompt,true).length,output:generated})",
        )
    )
    (cpu / "meter.mjs").write_text(source)
    questions = json.loads((cpu / "questions.json").read_text())
    with (
        (cpu / "responses.jsonl").open("x") as out,
        subprocess.Popen(
            ["node", "meter.mjs", "model.gguf", "typed"],
            cwd=cpu,
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            text=True,
        ) as worker,
    ):

        def call(system, q):
            print(
                json.dumps([system, q, "inference", 42, 0]),
                file=worker.stdin,
                flush=True,
            )
            for line in worker.stdout:
                if line.startswith("OUTPUT:"):
                    return json.loads(line[7:])
            raise RuntimeError("Worker exited")

        try:
            call(
                policy["baseline"]["typed_system"],
                "Callable type: function\nSignature: warmup(item)",
            )
            for i, q in enumerate(questions):
                for arm in (
                    ["baseline", "candidate"]
                    if i % 2 == 0
                    else ["candidate", "baseline"]
                ):
                    start = time.monotonic()
                    row = call(policy[arm]["typed_system"], q)
                    row.update(
                        answer=signature_text(row["raw"]),
                        elapsed_ms=(time.monotonic() - start) * 1000,
                        index=i,
                        arm=arm,
                        question_hash=hashlib.sha256(q.encode()).hexdigest(),
                    )
                    print(json.dumps(row), file=out, flush=True)
                if i % 20 == 19:
                    print(i + 1, flush=True)
        finally:
            worker.stdin.close()
        if worker.wait() != 0:
            raise RuntimeError("Worker failed")


if __name__ == "__main__":
    os.umask(0o077)
    {"split": split, "infer": infer}[sys.argv[1]](Path(sys.argv[2]).resolve())
