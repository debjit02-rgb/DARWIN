# Independent worker

Use this commit in a separate clean Git checkout. Keep evaluation-v2 and the private bundle outside it. No learning, hosted model, label or fallback access is needed.

The default command `python -B darwin_predict.py` implements the evaluator's 7B study contract for seeds 11 and 23. It checks the local Ollama tag against evaluation/frozen.json, selects the frozen control or DARWIN genes, and sends one inference request. Binding uses static comparison only. This measures the historical policy pair, not the 0.6B diagnostic or a new optimization. Run the existing evaluation_v2.paired commands from the evaluator checkout with this worker's Git SHA.

For the separate 0.6B diagnostic, install node-llama-cpp@3.22.5 under tools and use `python -B darwin_predict.py --gguf /path/to/model.gguf` with seed 42. Both arms use the typed system instructions from docs/evaluation/qwen-candidate.json. The returned digest is for the GGUF bytes, not an Ollama manifest. Never pass it off as the 7B run. The published evaluator deliberately rejects that profile. Keep diagnostic results separate.

Example input for the default worker

    {"task":"signature","arm":"candidate","seed":11,"question":"Callable type: function\nSignature: send(parcel, *, note=None)"}

Use a single JSON line on stdin. Unknown fields, unavailable weights and invalid counts fail closed.
