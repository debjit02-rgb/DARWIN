# V7 handoff · January 1, 2027

**Private inference is locked.** This is an internal public development comparison. V7 has no reported score.

## Track 03 status

[Spaces](https://spaces.geekroom.co.in/hackathons/future-agi-hacks) and the [participant guide](https://spaces.geekroom.co.in/images/programs/future-agi-hacks/participant-guide.pdf) describe a shared starter and practice tests. Use [Future AGI Evals](https://docs.futureagi.com/docs/agent-learning-kit/evals/). The best score on common unseen tests wins the track prize. The general 25% × 4 judging rubric and possible +10 for demonstrating tracing and evals are separate. The public repository must run, hard-coded answers disqualify, and work predating December 15 must be disclosed.

The [Spaces dashboard](https://spaces.geekroom.co.in/dashboard/future-agi-hacks) pins cover access and [track qualification](https://docs.google.com/document/d/138zTq7Bk5HLe766m_JxdIRBIDW2GanSysDEPQUwgbbc/edit?uuspsharing). The guide links Track 03 to Evals. The PS02 Omega examples are not confirmed as the shared starter. In response to [our question](https://discord.com/channels/1445854954798448714/1581749369718186027/1588265163964948512), [Salil said the kit would be shared Monday](https://discord.com/channels/1445854954798448714/1581749369718186027/1588492911623016554), understood as January 4. No channel pins or duplicate message.

No designated download, practice files, scoring command, metric formula, tie-break, allowed modifications, model or inference caps, parser/tool/network permissions or special submission packaging verified. Recheck the same thread on Monday before claiming compliance. The internal zero-loss rule and local budgets are project choices.

## Public development evidence

[Fixtures](../../research/v7/fixtures.json) contain 24 development roots and 8 disjoint public validation roots. Each has an original, an optional keyword defaulting to None, and the same keyword made mandatory. Only the 72 development cases were run on Qwen. Public validation is reserved for subsequent testing and is not blind. Labels were checked with the project oracle. Argument ASTs were checked for duplicates across these splits and prior local pools including V6.

[Results](../../research/v7/dev.json) use the pinned Qwen2.5 7B Instruct digest, Ollama 0.40.21, temperature 0, seed 42, context 4096, maximum 100 generated tokens. Both arms receive each question verbatim once in balanced randomized order. No retries, answer repair, assistance or fallback. Offline exact match strips outer whitespace. Zero failed requests. Counts and tokens were independently recounted and scoring replayed.

| Arm | Correct | Invalid | Calls | Input / output tokens | Median / p95 ms |
|---|---:|---:|---:|---:|---:|
| Original | 12/72 (16.67%) | 10 | 72 | 5,387 / 401 | 405.49 / 622.65 |
| V5 | 18/72 (25.00%) | 3 | 72 | 6,431 / 379 | 392.25 / 570.41 |

V5 gained 8.33 percentage points (paired 95% interval 0 to 19.44, 5,000 bootstrap draws over roots). Seven bound fixes, one ordinary loss. **Gate failed.** The required variant of checkpoint changed correctness despite identical question and prompt hashes. Do not attribute that loss to a prompt change. Replicate public stability checks separately. The original bound score was zero, so this set cannot demonstrate preservation of bound successes.

| Type and arm | Correct / 36 | Invalid | Extra | Default | Receiver | Variadic | Missing required | Missing keyword-only | Callable name |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Function original | 12 | 3 | 20 | 19 | 0 | 6 | 4 | 4 | 0 |
| Function V5 | 11 | 3 | 21 | 20 | 0 | 6 | 4 | 4 | 0 |
| Bound original | 0 | 7 | 29 | 9 | 29 | 4 | 2 | 2 | 0 |
| Bound V5 | 7 | 0 | 29 | 21 | 10 | 4 | 3 | 0 | 0 |

Tags overlap on valid misses. Invalid syntax is counted separately. Some public roots intentionally use a required parameter identical to the callable name. Avoid blanket name suppression. Focus on defaulted parameters while retaining receiver exclusion.

## Reproduce from evaluation-v7

Use Python 3.12, project dependencies, Git and the pinned model already installed locally. The frozen V6 checkout supplies verified historical routers only. Expose its tools package ahead of the evaluation checkout.

```sh
git fetch origin engine/route-v6
git worktree add --detach ../engine7-controls d1ea2af9858f2b41748470a3869921408918dc43
mkdir -p ../imports7
ln -s "$PWD/../engine7-controls/tools" ../imports7/tools
export PYTHONSAFEPATH=1 PYTHONPATH="$PWD/../imports7:$PWD"
python -B -m unittest discover -s evaluation_v7
D=evaluation_v7/.private/dev
python -B -m evaluation_v7.harness dev "$D"
python -B -m evaluation_v7.score "$D"
```

Reuse the same directory to resume. A lock prevents concurrent writers. Every saved call must match its schedule, model, runtime and prompt. A pending marker or partial line blocks resumption until reconciled with the provider. Use a new directory for a separate run. Runtime variation can change answers and timings.

## Next freeze

[Salted commitment](../../research/v7/commitment.sha256) covers 60 new private roots and 180 questions. No private inference. Keep inputs and responses local. Request the primary account's full revision, router and policy paths and SHA-256 values. Verify in a separate checkout, bind the verified system function and pin V7 before enabling the private entry point. Check disjointness from any additional public tuning data before running.

Planned comparison uses original, V5 and V7 with 180 calls each, six orders repeated 30 times. Score only the complete ledger. Require both comparisons to pass V4 review with zero losses, unchanged ordinary correctness and at least one bound fix. Report raw drift separately. Recount and replay before publishing aggregates. Keep any assisted run in a separate experiment and ledger.
