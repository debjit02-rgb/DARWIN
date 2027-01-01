"""Run one experiment directly against local Ollama without a database."""
import argparse
import json
from pathlib import Path

from .audit import run_audit
from .provider import Ollama, MODELS, available
from .suite import signature_suite


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model", choices=MODELS)
    parser.add_argument("--rounds", type=int, default=1)
    parser.add_argument("--budget", type=int, default=51)
    parser.add_argument("--pairs", type=int, default=0)
    parser.add_argument("--screen", action="store_true", help="Stop evaluating a candidate after a mandatory development failure")
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    if args.out.exists():
        parser.error("Use a new output path")
    try:
        installed = available()
        name = args.model or next((m for m in MODELS if m in installed), None)
        if not name or name not in installed:
            parser.error("No matching model. Check ollama list or run ollama pull qwen3:8b")
        model = Ollama(name)
        print("Running", name, flush=True)
        def show(e):
            print(e["stage"], e["calls"], "/", e["budget"], flush=True)
        result = run_audit(signature_suite(), model, pairs=args.pairs, rounds=args.rounds, budget=args.budget, emit=show, screen=args.screen)
        result.update(tokens=model.tokens, model=name)
        with args.out.open("x", encoding="utf-8") as f:
            json.dump(result, f, indent=2)
        print("Selected", result["selected"], "Rejected", result["rejected"])
        print("Report:", args.out)
    except (OSError, ValueError) as error:
        parser.error(f"{error}. Check local Ollama and output path.")


if __name__ == "__main__":
    main()
