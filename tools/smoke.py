"""Optional offline reproduction with a local Qwen3 0.6B GGUF, no Ollama required."""
import argparse
import json
from pathlib import Path
import subprocess
from backend.audit import run_audit
from backend.bundle import blockers
from backend.provider import signature_prompt, signature_text
from backend.suite import signature_suite


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("gguf", type=Path)
    parser.add_argument("out", type=Path)
    parser.add_argument("--typed", action="store_true")
    args = parser.parse_args()
    if not args.gguf.is_file() or args.out.exists():
        parser.error("Supply an existing GGUF and a fresh output path")
    cmd = ["node", str(Path(__file__).with_name("cpu.mjs")), str(args.gguf.resolve()),
           "typed" if args.typed else "plain"]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True)
    cases = signature_suite()
    subset = [cases[i] for i in [0, 1, 2, 4, 6, 18, 22]]
    def chat(system, prompt, stage):
        structured = args.typed and stage != "proposal"
        if structured:
            system = signature_prompt(system)
        print(json.dumps([system, prompt, stage]), file=proc.stdin, flush=True)
        for line in proc.stdout:
            if line.startswith("OUTPUT:"):
                raw = json.loads(line[7:])
                return signature_text(raw) if structured else raw
        raise RuntimeError("CPU inference process stopped")
    try:
        report = run_audit(subset, chat, pairs=1, rounds=1, budget=19)
        report.update(model="qwen3:0.6b", typed=args.typed,
                      runtime="node-llama-cpp CPU 3.22.5", export_blockers=blockers(report))
        with args.out.open("x", encoding="utf-8") as f:
            json.dump(report, f, indent=2)
    finally:
        proc.stdin.close()
        proc.wait(timeout=20)


if __name__ == "__main__":
    main()
