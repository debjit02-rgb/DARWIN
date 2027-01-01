# A better score can still break a caller

**Internal engineering study · 31 December 2026.** No organizer baseline, hidden test or competition score. The task is to list the Python arguments that callers must supply. A missing name could make a proposed call fail. An extra name can mislead the caller into supplying an optional argument.

[Open the replay](https://darwin-agent-lab.onrender.com/#/lab/models) · [Full compressed JSON](evidence/paired.json.gz) · [UI extract](ui/src/study.json) · [Fresh follow-up](evidence/followup.json)

## Paired comparison

One local Qwen2.5 7B Instruct model, temperature zero, 4,096 context, 100 output tokens, seeds 11, 23 and 41. The control uses the repository's original task verbatim with no hints or schema. All arms share the same 150-request ceiling per seed, split, decoding setup and case order. The basic arm tries one fixed careful-reading instruction. Random draws one to three allowed internal settings. All mutating arms retain their original if no candidate survives screening. The table reports the policy entering independent evaluation, before release gates. Several rejected proposals scored higher than the control.

| Strategy | Mean dev /18 | Mean reserved /7 | Losses per run (critical) | Logical calls | Tokens | Summed seconds | Dev calls saved |
|---|---:|---:|---:|---:|---:|---:|---:|
| Original internal agent | 6 | 0 | 0 (0) | 96 | 7,302 | 54.7 | 0 |
| Basic prompt | 6 | 0 | 0 (0) | 222 | 17,223 | 87.8 | 0 |
| Random | 6 | 0 | 0 (0) | 363 | 34,190 | 241.1 | 27 |
| DARWIN | 15 | 3 | 1 (0) | 357 | 32,334 | 366.7 | 27 |
| Without failure memory | 15 | 3 | 1 (0) | 357 | 32,334 | 366.7 | 27 |
| Without twins | 15 | 3 | 1 (0) | 285 | 26,607 | 320.6 | 27 |

Calls, tokens and seconds total three seeds. Saved calls compare to testing every proposed policy on all 18 development cases. Equal caps do not imply equal spend. Identical requests reuse responses with their original token counts and timings. Summed time includes local contention and cache reuse, so it cannot establish speed superiority. Model service fees were zero. Electricity and hardware costs were not measured. All six arms had zero sample SD in selected scores over three seeds. Temperature zero and common responses make these repetitions weak evidence for other models or inputs.

**Decision — retain original.** Development rose by 9/18, or 50 percentage points and 150% relative to the six original passes. Reserved gained 3/7 or 42.9 points, with relative gain undefined from zero. Ten development repairs came at the expense of statistics.quantiles. One of twelve probes failed. Adding a required keyword-only revision parameter to run(policy) left the model's answer unchanged. The pre-release check denied promotion. The shipped baseline therefore has zero improvement. Accuracy of the underlying task remains limited.

## What the controls reveal

- The free-text pilot used the same protocol without JSON as a mutation. DARWIN rejected both provisional elites on twin regressions and returned 6/18 and 0/7. Turning off twins gave 14/18 and 1/7. The other four arms retained the original. See pilot and pilot_table in the archive.
- Failure analysis showed stray punctuation, non-answers and optional parameters. The second study permitted a validated names array and decoded it into the original text contract. DARWIN selected the schema and a default-argument hint. In all three runs, removing either change individually reduced development passes from 15 to 11. Effects overlap. These are conditional comparisons on the development set, not independent causal estimates.
- Removing memory saved no calls in this sample. Removing twin screening saved 72 logical calls and produced the same score, but lost the diagnostic signal. There is no demonstrated efficiency win from memory here.
- Follow-up [repair.py](repair.py) tried two explicit Python filtering rules with the schema. Each seed produced 9/18 and 7/12 twins for filter versus 11/18 and 8/12 for checklist. The latter lost statistics.mean. It improved 2/8 to 6/8 on a fresh split from calendar, configparser, csv and json with no fresh-set losses. All three seeds agreed. It remains blocked. This is a separate exploratory study with 282 logical requests. Do not pool it with the main comparison.
- Hosted Gemini 3.1 Flash-Lite completed a separate one-round, 19-call run on December 31. Original and selected scored 5/5 development and 2/2 reserved. The selected policy passed 0/1 twin groups. The earlier 15-call run had zero groups. The private history stays private.

## How to reproduce

Use Python 3.12.13 on Apple Silicon and an already installed Ollama model with digest 845dbda0ea48ed749caafd9e6037047aa19acfcfd82e704d7ca97d631a0b697e. Work in a disposable checkout because reporting writes evidence and the UI extract. Use different cache paths for separate experiments.

    python3 -m pip install -r requirements-study.txt
    python3 study.py ../paired.jsonl
    python3 repair.py ../followup.jsonl
    python3 -m unittest tests.test_study
    gzip -dc evidence/paired.json.gz > ../paired.json

For offline verification only, run the last two commands with the published files. Compare recorded IDs, decoded and raw answers, gate decisions, timings, and the archived Future AGI spans. Rebuilding regenerates trace IDs and timings. Model output and inspected source may vary across versions. Study and pilot shared a cache and overlapped during capture. There were 1,017 recorded physical responses covering 942 unique request identities, including extra and repeated calls. Logical tables replay the last response for a repeated ID. The archive retains all physical requests. A serial reproduction normally uses fewer physical calls. No paid provider is involved.

## Evidence boundary

The workbench reads 18 functions from DARWIN, text utilities, statistics and functools. Seven reserved functions come from random and pathlib. Python inspection supplies labels. A separately implemented syntax oracle checks development labels and six variations per function, including optional and required keywords, an empty boundary, a distracting rename, a one-character edit and whitespace. Only two sources receive live twin calls per tested policy. Variations that depart from the intended labels fail before evaluation. The reserved families never enter search. The same seven cases have been used in earlier work, so they are not a blind competition set.

The search ranks observed failure patterns, adds a single instruction or verification setting to the elite, and penalizes failed additions. It screens in batches of four, five and nine, with critical cases and prior misses first. An impossible win, critical loss or two stale attempts can end evaluation early. Gates in study.Gates require at least one extra pass, no development or reserved regressions, all tested twins, 18,000 tokens, 240 seconds and agreement over three runs. The operational Django worker uses its own shorter hosted protocol and export checks. It does not automatically deploy experimental policies.

Local Future AGI Equals agreed with exact comparison for all 1,017 responses. FITracer emitted 1,088 local spans under trace **18abeba859e798e3a27980d01991479b** for replay, search, candidate decisions and evaluation. Model timings are measurements from capture, not live inference spans. This trace was not uploaded to a dashboard.

## Transfer and attribution audit

Rebuild with `python3 replay_analysis.py` in Python 3.12. [Per-case contrasts and exact prediction IDs](evidence/transfer.json) permit independent reanalysis of the original Qwen2.5 study. The observed factor scores in each seed were 6 for neither change, 11 for defaults only, 11 for schema only and 15 for both. The joint effect beyond the sum of individual gains was 15 − 11 − 11 + 6 = −1 case, despite the gain over the baseline. This is conditional on these inputs and decoding choices.

We also compared two selectors over the stored, fully evaluated development policies. For each of four families and three seeds, hold that development family out of ranking. Shuffle the policies ten ways. Evaluate the first two policies either in shuffled order or after sorting by fewest regressions and most repairs on the remaining families. Counts refer to pooled predictions from both proposals, not the best score picked after seeing the test family.

| Selector | Logical evaluations | Passes | Previously correct lost | Replayed tokens |
|---|---:|---:|---:|---:|
| Shuffled | 1,080 | 731 | 71 | 111,785 |
| Ranked on other families | 1,080 | 580 | 80 | 94,294 |

All 2,160 reads reuse earlier predictions. New physical requests and service fees were zero. The 120 paired orders reuse cases and predictions. They are not independent observations suitable for a binomial confidence interval. This is post-hoc analysis on a policy pool informed by the full development set. It neither estimates unseen performance nor tests the production duplicate filter. The transfer rule lost 151 passes and was excluded from production. The original search often stopped before a duplicate could matter. The live worker now looks back at up to 20 matching completed runs, using at most 30 proposals. It rejects exact ineffective repeats after normalizing whitespace and case, and keeps evidence of helpful alternatives. Only development feedback enters proposals. The duplicate test saves 18 model calls on a controlled repeated proposal. Production savings are unknown.

## Repository impact

The proposed addition of a required keyword named approval to optimize is tested in memory. It would invalidate five direct calls across backend/audit.py and tests/test_engine.py. Nothing in those files was changed to introduce that keyword. The tool compares explicit bindings under both signatures, flags rebindings, abstains on dynamic expansion and ignores indirect calls. Aliasing, shadowing, decorators, changes in default values and runtime dispatch require review. This is not a full dependency graph.

## Local tool comparison • Qwen3 0.6B

[Actual screen](screenshots/Contract-study.jpg) · [150 predictions](evidence/contracts.json.gz) · [Inference probe](evidence/inference.json.gz) · [Evaluation replay](evidence/equals.json.gz)

| Set | Model correct, seeds 11 / 23 / 41 | Model plus checker | Checker alone |
|---|---|---|---|
| Development, 18 inputs | 3 / 2 / 2 | 18 / 18 / 18 | 18 / 18 / 18 |
| Variations, 24 inputs | 3 / 3 / 4 | 24 / 24 / 24 | 24 / 24 / 24 |
| Fresh, 8 inputs | 0 / 1 / 0 | 8 / 8 / 8 | 8 / 8 / 8 |

The typed model answered 18 of 150 correctly. The checker replaced 132 incorrect outputs and lost zero correct ones. This is a deterministic repair of the interface contract, not evidence that a model learned. The parser alone matched the hybrid on every case. We would use the parser directly for this task. No competition permission for this tool is assumed. The sample SD of raw scores was 0.577 cases in each split and zero for the tool. Three seeds share inputs and do not support population claims.

The fixed checker maps source declarations to inspect.Signature without executing the target. Fresh labels came from runtime inspection of eight functions across seven previously unused modules. The six variants per development anchor cover optional, required, boundary, distractor, minimal and formatting edits. The syntax oracle and checker both reason from Python declarations, so their shared assumptions limit independence. The fresh set is now public. Use new families for further blind evaluation.

The three-seed capture used a Qwen3 0.6B GGUF on CPU, temperature 0.2, 42 generated tokens maximum and structured output. Invalid JSON counts as a miss. No cache, no paid API and 418.619 summed seconds including startup and scheduling. Exact token usage was unavailable. The initial trace was sampled out. Do not cite its empty span collection. A separate eight-request live probe produced 17 local spans under d1f20bfda991c080f9579a4971e83212. The independent evaluation replay used Future AGI Equals twice per row, retained all 151 spans under 9ec4b34c52c9453973367ee256cce2af and agreed with exact comparison throughout. Neither is hosted.

Run with Python 3.12 and the V2.md model digest. Use a clean environment and new output names to preserve the archive.

    python3 -m pip install -r requirements-study.txt
    npm install --prefix tools node-llama-cpp@3.22.5
    python3 contract_study.py "$GGUF" ../study-new.json.gz
    python3 contract_study.py "$GGUF" ../probe-new.json.gz --probe
    python3 replay_analysis.py

The last command regenerates the public summary from the committed files. Run trace_replay.py only in a disposable checkout because it writes a new replay ID. For optional hosted tracing use the probe with --hosted only after confirming the free allowance and permission to transmit metadata. Supply FI_API_KEY, FI_SECRET_KEY and DARWIN_FI_FREE_CONFIRMED=yes in the process environment. Never include credentials in command history. Check dashboard ingestion before reporting any remote success. This path uses the pinned SDK register function for the standalone study. It does not instrument the Render worker or create a hosted dataset.

## January 1 engineering follow-up

The internal engine now reserves four requests per development probe pair before search. It selects the best candidate preserving every baseline development pass. When the original leads on a tie, a lossless challenger can win by passing every probe group and improving strictly over the original. These probes then count as selection data. The independent reserved cases still run only after selection. The original release checks apply. Previously a tie could replay the original against itself. The 19-call test of this change uses a simulated model. A new hosted Gemini result is still needed.

Run `python -m tools.replay_guard` for a separate offline check of the archived Qwen 7B responses. The command joins by case and validates the question, label and seed before comparing predictions. All three seeds agree.

| Internal split | Original | Candidate | Candidate plus parser | Parser alone |
|---|---:|---:|---:|---:|
| Development | 6/18 | 15/18 | 18/18 | 18/18 |
| Reserved | 0/7 | 3/7 | 7/7 | 7/7 |
| Stress cases | 5/12 | 11/12 | 12/12 | 12/12 |

The parser alone explains every correction, including the missing keyword and quantiles regression. The replay adds no inference calls and makes no change to deployed model answers. These previously seen examples offer no evidence of an official score or a model improvement.
