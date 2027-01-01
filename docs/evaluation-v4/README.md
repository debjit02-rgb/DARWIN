# Route v4 independent blind evaluation · 1 January 2027

**Do not promote.** The [frozen router](https://github.com/debjit02-rgb/DARWIN/blob/9c5086e198ed0cf6d00defbe4e99540530a2c338/tools/route_v4.py) vetoed two losses on separate bound-method roots. One prediction added the receiver, the other an optional parameter. Ordinary functions had zero raw differences. Bound outputs changed 71 times.

| Slice | Control | Routed | Fixed / lost | Paired change in percentage points (95% CI) |
|---|---:|---:|---:|---:|
| All | 36/180 | 54/180 | 20 / 2 | +10.00 [4.44, 16.11] |
| Functions | 29/90 | 29/90 | 0 / 0 | 0 [0, 0] |
| Bound methods | 7/90 | 25/90 | 20 / 2 | +20 [10, 31.11] |
| Added required keyword | 2/60 | 10/60 | 8 / 0 | +13.33 [5, 23.33] |

Losses affected 2/36 control successes (5.56%) and 2/7 bound successes. Routed outputs omitted the newly required name as a comma-space delimited item in 35/60 cases. Prioritize required keyword coverage, receiver exclusion and optional defaults on separate development data. Freeze again before a fresh test.

| Arm | Calls | Input / output tokens | Median / p95 ms | Invalid | Failed |
|---|---:|---:|---:|---:|---:|
| Control | 180 | 14054 / 1112 | 364.68 / 953.27 | 18 | 0 |
| Routed | 180 | 21254 / 1004 | 366.58 / 875.65 | 18 | 0 |

Routing used 7,092 more tokens (+46.8%). One local run, warm model, alternating first arm across shuffled pairs. Cache and machine load limit timing comparisons. The empty load request is excluded. No retries, parsing assistance, fallback or external inference. Each arm received the original question independently. Only literal bound headers selected the alternative system prompt in the routed arm.

## Evidence and limits

[Commitment before inference](../../research/v4/commitment.sha256) at 7efaee8 covers a nonce and 60 triplets. Each header has 20 Python standard library roots and 10 constructed stress roots. Each original has an added optional keyword and a required counterpart. Argument AST duplicates were excluded across the suite and checked against local prior evaluation and development pools. This cannot rule out model pretraining exposure. Labels from inspection or manual construction were cross-checked with a separate oracle. All questions, labels and raw responses stay local.

Exact comparison strips outer whitespace only. Failures count as misses. Invalid means outside the unique identifier list or empty-answer syntax used by v3. Intervals use 5,000 paired bootstrap samples of root means, seed 37. They describe this case mix, excluding run-to-run variation. [Results](../../research/v4/results.json) include model digest, options, usage and ledger hash. An independent set-difference recount checked both groups, routing hashes, call balance and token totals. Offline rescoring matched byte for byte.

The [official event](https://spaces.geekroom.co.in/hackathons/future-agi-hacks) describes a starter and practice tests. No usable official kit was verified. These are internal scores.

## Recheck

From the evaluation-v4 repository root with Python 3.12 and project dependencies, run the public tests. Full scoring requires the private custodian files. Use a new private directory for fresh inference. Never overwrite the recorded responses.

```sh
for d in evaluation_v4 evaluation_v3 evaluation_v2 evaluation integration/track03; do
  python -B -m unittest discover -s "$d" || exit 1
done
D=evaluation_v4/.private
REV=9c5086e198ed0cf6d00defbe4e99540530a2c338
git fetch origin engine/route-v4
mkdir -p "$D/tools" "$D/docs/evaluation"
for f in tools/route_v4.py docs/evaluation/policy-v3.json docs/evaluation/policy-v4.json; do
  git show "$REV:$f" > "$D/$f" || exit 1
done
# With questions.json and the pinned local Ollama model, only in a fresh directory
# python -B -m evaluation_v4.run "$D"
# With original sealed.json and responses.jsonl
python -B -m evaluation_v4.score "$D" | cmp - research/v4/results.json
```
