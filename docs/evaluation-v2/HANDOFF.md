# Evaluation v2 handoff

Branch evaluation-v2 starts at d1ce8617e28b389323ea0e9aa0e3fc3d480545f1. The first commit e210926d5c22e775b365c8d8179e8f4ca46ef696 contains only the [SHA-256 commitment](../../research/v2/commitment.sha256). The salted bundle, provenance and generator stay with the evaluator. Never provide them to search or include them in a worker checkout. No v2 scores exist.

## Public checks

Use CPython 3.12.13 from the repository root. Tests use a disposable synthetic Git worker. The public replay needs no keys. The diagnostic additionally requires running local Ollama with qwen2.5:7b-instruct at the digest in evaluation/frozen.json.

```sh
python -m pip install -r evaluation/requirements.txt
export LITELLM_LOCAL_MODEL_COST_MAP=True
python -B -m unittest discover -s evaluation_v2 -v
python -B -m unittest discover -s evaluation -v
python -B -m unittest discover -s integration/track03 -v
python -B -m integration.futureagi.run
```

## Primary agent interface

Supply the immutable 40-character Git SHA, model and policy configuration, and a clean separate checkout with a tracked darwin_predict.py at its root. The driver should wrap only the frozen inference interface. Disable learning, retrieval of labels, caching across cases and mutation. Both arms must be present in this revision. Review control equivalence against the original and freeze all configuration before opening the suite. The evaluator checks Git status and revision before and after. It does not authenticate self-reported counters or sandbox hostile code. Use a trusted worker isolated from private files, credentials and outbound services, with only local model access.

One process receives one JSON object on stdin and prints one JSON object on stdout. Inputs contain arm (control or candidate), seed and task. Signature inputs add question. Binding inputs add old, new, caller and symbol. Return answer (exact string), requests, input_tokens and output_tokens (nonnegative integers). Signature replies also require parser=false and model_digest from evaluation/frozen.json. Use original comma-space name order or (none), temperature zero, 4096 context, 100 generated tokens maximum and one request. Binding uses no model calls and returns the status vocabulary from backend.contracts.compare. Unknowns count as misses unless labelled unknown. Timeout is 120 seconds per call. Invalid telemetry, timeouts or missing trials invalidate the run. Log failed attempts privately. Do not drop failures.

## Evaluator only, after freeze

The private bundle is absent from GitHub by design. Set SUITE to the retained sealed.json, ENGINE to the reviewed checkout and SHA to the final revision. Keep outputs private with the bundle.

```sh
umask 077
test "$(shasum -a 256 "$SUITE" | cut -d' ' -f1)" = "$(cat research/v2/commitment.sha256)" || exit 1
python -B -m evaluation_v2.paired "$SUITE" "$ENGINE" "$SHA" signature
python -B -m evaluation_v2.paired "$SUITE" "$ENGINE" "$SHA" binding
```

The signature benchmark contains 60 roots with preserving and counterfactual variants, including 48 real definitions across 12 module or class groups and 12 adversarial roots. Signatures were checked against earlier project suites and variants. Independent inspection or manual labels were verified by syntax. Pretraining exposure is unknown. The separate 24 simulated API edits use real definitions with callers valid before the change. Treat these as deterministic compatibility checks.

Use seeds 11 and 23, alternating arm order, 360 signature calls per arm and 24 deterministic calls per arm. Latency includes subprocess startup. Exact string match includes ordering and punctuation. Regression rate divides lost hits by original hits. Report null if there are none. Slices contain control hits, candidate hits and count by source, variant and seed. Accuracy and delta intervals resample entire paired roots 5,000 times. Report fractions as percentages. Never pool binding and model hits. Results include private predictions, so publish only reviewed aggregates after freeze.

## Hosted evidence

Use [BUILD → Keys](https://app.futureagi.com/dashboard/keys) in the authorized workspace. Follow [tracing setup](https://docs.futureagi.com/docs/sdk/tracing/set-up-tracing), [SDK evals](https://docs.futureagi.com/docs/agent-learning-kit/evals/) and [experiment guidance](https://docs.futureagi.com/docs/dataset/guides/run-an-experiment). Only after confirming remaining free capacity for 22 spans, export both credentials privately in a clean shell. Do not enable billing.

```sh
umask 077
out=$(mktemp)
DARWIN_FI_FREE_CONFIRMED=yes python -B -m integration.futureagi.run --hosted > "$out"
echo "$out"
```

The batched export sends the public comparison to EXPERIMENT and diagnostics to OBSERVE under DARWIN-evaluation-v2. To reproduce the dashboard comparison separately, append --comparison-only to the hosted command using a new output file. This sends seven more spans to OBSERVE. It sends public v1 aggregate scores and three fresh public diagnostic traces. Equals runs locally. No hosted judge or dataset job is launched. An SDK flush is insufficient evidence. The initial unbatched request timed out and may have sent partial data. Only the four matched Observe IDs in [hosted.json](../../research/v2/hosted.json) are verified. In the signed-in workspace match the new trace IDs to the JSON, check the six score spans and all three diagnostic trees, and capture the project/version, original output, corrected result and Equals scores. Redact account information. Store screenshots separately from this immutable run. If ingestion is missing, check the endpoint and budget before retrying. Never upload blind inputs.
