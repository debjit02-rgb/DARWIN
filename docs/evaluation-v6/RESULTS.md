# Route V6 · internal evaluation handoff

The primary account developed the candidate. The evaluation used a separate private holdout committed before the freeze. These are local signature-task measurements. No official competition score is implied.

## Do not promote V6

The independent [aggregate checker](https://github.com/debjit02-rgb/DARWIN/commit/5e75970ddd97d67d7996ac3faaac40ccc79f5bb1) returned [exit 1](../../research/v6/check.json), confirming a veto for losses against each comparator. All regressions were on bound methods. Ordinary correctness was identical at 18/96. V6 solved 8/96 bound cases versus 2 original, 30 V4 and 37 V5.

| Arm | Correct / 192 | Invalid | Input / output tokens | Median / p95 ms | Added keyword omissions / 64 |
|---|---:|---:|---:|---:|---:|
| Original | 20 (10.42%) | 20 | 15,376 / 1,407 | 421.18 / 978.09 | 42 |
| V4 | 48 (25.00%) | 18 | 23,056 / 1,374 | 392.17 / 949.22 | 31 |
| V5 | 55 (28.65%) | 14 | 18,092 / 1,537 known | 489.50 / 1,124.40 | 20 |
| V6 | 26 (13.54%) | 14 | 19,216 / 1,771 | 533.52 / 1,113.00 | 18 |

| V6 vs | Fixes | Losses / prior successes | Paired change in percentage points (95% CI) |
|---|---:|---:|---:|
| Original | 7 | 1/20 | +3.13 [0.00, 6.77] |
| V4 | 4 | 26/48 | −11.46 [−18.75, −4.69] |
| V5 | 1 | 30/55 | −15.10 [−22.92, −8.33] |

Of 30 losses against V5, 27 included extra names, 20 included the callable name, 12 omitted required names, 9 included defaults and 2 had invalid syntax. These categories overlap. The callable-name tag was added during diagnosis. V6 included the callable name in 47 misses versus 4 for V5. On a fresh public screen, test explicit exclusion of the callable name and defaults. Keep V5 as a development comparator only. Freeze again before testing new roots.

## Interruption and recovery

The original run stopped after 443 complete rows. SHA-256 of the unmodified prefix was `45666399b92368647eef9e24ace3fc88814246163b16a0c695707cc607ce1e72`. The local Ollama server log for the original run showed 443 successes followed by HTTP 500 and task cancellation at 21:14:13 IST on January 1, 2027. There was no response for attempt 444. Its V5 ordinary-function identity was inferred from the serial schedule. The recovered ledger records the failure as a miss, with no token counts and the logged 166.47 ms server duration in place of unavailable client latency. The invalid count includes this empty output, leaving 13 malformed V5 responses. The only ordinary raw difference was this missing response. Both arms missed that pair. Excluding it leaves 55/191 vs 26/191 and unchanged fixes and losses.

Recovery verified the entire prefix and used a new locked ledger with a pending marker. Only attempts 445–768 were sent after reconnection. Total 768 attempts, 767 model responses and one cancellation. No retries. The interruption and model reload limit timing comparisons. The prefix matched byte for byte after completion. All 18 paired intervals were independently recomputed from root totals. Scoring and category replay matched byte for byte.

## Evidence

- [Engine freeze](https://github.com/debjit02-rgb/DARWIN/commit/d1ea2af9858f2b41748470a3869921408918dc43) and [pre-run evaluation protocol](https://github.com/debjit02-rgb/DARWIN/tree/8e6a3c547584244835807603045f4f4fc6282808/docs/evaluation-v6). The adapter verifies the imported module locations, engine revision, V4/V5 dependencies, router and manifest hashes. The regenerated V6 policy matched byte for byte.
- [Salted commitment](../../research/v6/commitment.sha256) at 1ab0903. The question list matched the sealed payload before inference. No holdout data was sent to an external model.
- [Aggregate scores](../../research/v6/results.json) and [failure categories](../../research/v6/failures.json). The latter counts overlapping tags on valid incorrect outputs. Failed requests and invalid syntax are classified separately. A required keyword omission in the scores uses literal comma-space membership across all outputs, including invalid ones.
- One local Qwen2.5 7B Instruct run. Seed 42, temperature 0, context 4096, output cap 100. Each of 192 questions was sent unchanged once per arm. All 24 arm orders occurred eight times. No retries, parser assistance or fallback. Timings include request overhead and may reflect cache state.
- Offline exact match after outer whitespace removal. The 95% percentile intervals resample paired root means (64 triplets, 5,000 draws, seed 37). They measure sample uncertainty, excluding runtime variation. Gain means V6 minus the named comparator. Any loss, ordinary correctness drift, absent group or no bound gain vetoes that comparison. All three must pass.
- A second count uses correct-index sets and manifest-based routing. The replay checks frozen scoring and saved responses without making additional model calls. Public tests cover adapter rejection, routing, the veto and failure tagging.

## Reproduction

The evaluation checkout also contains a tools package. Expose just the frozen engine's tools ahead of it so that the provider, harness and scoring modules come from evaluation-v6. Use Python 3.12 with the project dependencies.

```sh
git fetch origin engine/route-v6
git worktree add --detach ../engine6 d1ea2af9858f2b41748470a3869921408918dc43
(cd ../engine6 && python -B -m tools.route_v6 | cmp - docs/evaluation/policy-v6.json)
(cd ../engine6 && python -B -m unittest tests.test_route_v4 tools.test_route_v5 tools.test_route_v6)
mkdir -p ../imports6
ln -s "$PWD/../engine6/tools" ../imports6/tools
export PYTHONSAFEPATH=1 PYTHONPATH="$PWD/../imports6:$PWD"
python -B -m unittest discover -s evaluation_v6
# Custodian only. Point DARWIN_V6_PRIVATE to the recovered private directory.
python -B -m evaluation_v6.harness score | cmp - research/v6/results.json
python -B -m evaluation_v6.recount "$DARWIN_V6_PRIVATE" | cmp - research/v6/failures.json
```

In the separate checker checkout pinned to 5e75970ddd97d67d7996ac3faaac40ccc79f5bb1, unset PYTHONPATH and PYTHONSAFEPATH. Run `python -B -m unittest tools.test_check_v6_report` and `python -B -m tools.check_v6_report /absolute/path/to/results.json`. Exit 1 confirms a veto. Exit 2 indicates an inconsistent or missing report.

The one-time collection command was `python -B -m evaluation_v6.harness infer`. It creates the ledger exclusively. Keep the original private files local and use fresh roots for any later policy.
