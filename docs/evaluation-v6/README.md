# V6 evaluation handoff

**Waiting for the primary account’s frozen V6 revision.** No private calls, scores or promotion decision. Base f36c674. The only holdout artifact published is the [salted SHA-256 commitment](../../research/v6/commitment.sha256) at 1ab09039bc0b6b41aa97d7c591c7d1af12b3fe75.

## Public stability check

Original prompt only. Four calls per public question in two shuffled rounds of adjacent pairs. The 16 V5 public signatures were each presented as a function and a bound method. Identical system and user text within each question. Local Ollama 0.40.21, Qwen2.5 7B Instruct, temperature 0, seed 42, context 4096, output limit 100. [Aggregate measurements and exact digest](../../research/v6/public-stability.json).

| Header | Calls | Questions with raw / trimmed drift | Correctness changes | Invalid calls | Tokens in / out | Median / p95 ms |
|---|---:|---:|---:|---:|---:|---:|
| Function | 64 | 0 / 0 | 0 | 0 | 4544 / 352 | 307.65 / 608.85 |
| Bound | 64 | 1 / 1 | 0 | 10 | 4608 / 380 | 358.99 / 700.50 |

No failed calls. One bound question varied within both adjacent pairs. This small screen cannot establish determinism or explain V5 drift. No drift correction or retries.

## Locked comparison

The private custodian sealed 64 fresh roots, equally split across the two headers. Each contributes base, added optional default and mandatory keyword-only variants. Argument ASTs were checked against prior local pools, public fixtures and each other. Labels were checked separately. The nonce, inputs, answers and generator remain local.

Request the full V6 Git SHA, router path, manifest path and SHA-256 from the primary account. Verify the frozen source against that revision and its one-call contract. Pin FREEZE and wire a verified adapter returning system(question, arm) into private() before running. The current CLI exits before accessing private files. A different interface requires review before inference.

- Original, V4, V5 and V6 get the same 192 questions verbatim, one independent call per arm. The schedule shuffles question IDs and all 24 arm permutations, eight blocks, for 768 calls. No parser assistance, retry or fallback.
- Score only a complete, matched ledger offline. Exact match strips outer whitespace. Count failures as misses. Report invalid syntax, tokens, latency, omissions and ordinary drift separately. Gains are V6 minus each named control with paired 95% bootstrap intervals over roots, 5,000 samples, seed 37.
- Require the V4 gate against each comparator. Any loss, ordinary correctness change, missing group or no bound gain vetoes. Recount and replay before publishing aggregates. Never tune on the holdout.

## Public checks

From evaluation-v6 with Python 3.12 and project dependencies, load the existing V5 router from a separate pinned checkout.

```sh
git fetch origin engine/route-v5
git worktree add --detach ../darwin-v5-engine d145f07864a0d15e8b457d58150ed927c2259fcc
export PYTHONPATH="$PWD/../darwin-v5-engine"
python -B -m unittest evaluation_v6.test_v6
python -B -m evaluation_v6.stability
```

The first Python command runs five offline fixture tests with scripted responses. The second repeats the 128 public model calls. All 45 tests across routing, intake and evaluation passed. After adapter verification the planned commands are `python -B -m evaluation_v6.harness infer` and separately `python -B -m evaluation_v6.harness score`.
