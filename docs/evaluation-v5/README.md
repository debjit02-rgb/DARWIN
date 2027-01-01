# DARWIN V5 · internal, same-account evaluation

The account that developed V5 also created and scored this holdout. It is a single local experiment, with no official or independent validation.

## Decision · zero-loss gate failed against both comparators

Do not promote. All losses were on bound methods. On the same 180 cases, V5 answered 47 correctly (26.11%), including 31/90 bound and 16/90 ordinary. V4 scored 33/180 (18.33%) and original scored 21/180 (11.67%).

| V5 compared with | Fixes | Losses / prior successes | Paired gain in percentage points (95% CI) | Ordinary raw differences |
|---|---:|---:|---:|---:|
| Original | 27 | 1/21 | +14.44 [7.78, 21.67] | 1/90 |
| V4 | 20 | 6/33 | +7.78 [1.67, 14.44] | 1/90 |

Ordinary correctness never changed, though a text difference persisted after trimming against each comparator. Investigate identical-prompt instability on public inputs. The six V4 losses span five roots, with three base and three optional variants. Two losses included optional names and two omitted required names. None included the receiver. Focus a new public screen on over-inclusion and preserving mandatory names. Use a separate evaluator and new roots for the next freeze.

| Arm | Added keyword missing / 60 | All mandatory keyword-only omissions / 108 | Invalid | Calls | Tokens in / out | Median / p95 ms |
|---|---:|---:|---:|---:|---:|---:|
| Original | 33 | 41 | 8 | 180 | 14209 / 1204 | 535.11 / 1191.41 |
| V4 | 31 | 40 | 14 | 180 | 21409 / 1147 | 482.56 / 1102.87 |
| V5 | 19 | 27 | 9 | 180 | 16819 / 1241 | 530.60 / 1315.37 |

No failed calls or missing usage. V5 spent 4,496 fewer tokens than V4 and 2,647 more than original. On required variants it solved 14/60 versus 5 for V4 and 3 for original. The offline set recount, prompt replay and byte-identical score replay passed. All 40 tests passed across the routing, evaluation and intake suites.

## Protocol

- [Frozen V5](https://github.com/debjit02-rgb/DARWIN/commit/d145f07864a0d15e8b457d58150ed927c2259fcc) extends V4 at 9c5086e. Policy SHA-256 `82958f8bac34db15f059e9c93cbfb95ace3bccbf5aa7ba066c75bfca43935e69`. Only the exact bound-method header selects the new prompt.
- [Public development screen](../../evaluation_v5/dev.py) used 16 bound cases. In script order V4, rules, rules with examples, direct examples, short, short with examples scored 3, 2, 2, 5, 7, 2. Selected short before building the holdout. Each prompt received one call per case. These 96 development calls are excluded from holdout costs.
- [Salted commitment](../../research/v5/commitment.sha256) published at 1fc8c1e before inference. Each header has 20 Python standard library roots and 10 synthetic stress roots. Each root contributes its base, an added optional keyword and the same keyword made mandatory. Checked argument AST uniqueness against prior local pools, the public screen and within this set. This does not exclude conceptual overlap or pretraining exposure. Manual or introspected labels cross-checked by a separate oracle.
- Local Qwen2.5 7B Instruct, seed 42, temperature 0, context 4096, output limit 100. Full digest in [results](../../research/v5/results.json). All six arm orders repeated 30 times after shuffling. One independent call per arm per case, even for identical prompts. Empty model load excluded. No retries, parsing assistance or fallback. Wall time includes local request overhead and cache effects.
- Offline exact string match after outer whitespace removal. Failed calls count as misses. Invalid syntax uses the V3 identifier-list check. Keyword diagnostics count missing comma-space-delimited names, including on malformed answers. They never affect scores. The added-keyword metric is a subset of all required keyword-only occurrences.
- Each comparison uses V4's review independently. Both must pass. Any loss, ordinary correctness drift, missing group or absent bound gain vetoes. Raw differences reported separately. Intervals use 5,000 paired resamples of root means (seed 37). They describe this sample, excluding run-to-run variation. In JSON, control denotes the named comparator and candidate denotes V5.

## Reproduction

Run in the evaluation-v5 checkout with Python 3.12 and a separate clean engine checkout on the module path.

```sh
git fetch origin engine/route-v5
git worktree add --detach ../darwin-v5-engine d145f07864a0d15e8b457d58150ed927c2259fcc
export PYTHONPATH="$PWD/../darwin-v5-engine"
python -B -m unittest tools.test_route_v5 evaluation_v5.test_v5
# Optional public screen with the pinned local model
python -B -m evaluation_v5.dev
# Custodian only, using the original sealed.json and responses.jsonl
D=evaluation_v5/.private
python -B -m evaluation_v5.score "$D" | cmp - research/v5/results.json
python -B -m evaluation_v5.recount "$D"
```

For a separate future inference run use `python -B -m evaluation_v5.run "$D"` with questions.json in a fresh private directory. The recorded replay reuses the ledger to avoid extra model calls. Private inputs and responses are excluded from GitHub.
