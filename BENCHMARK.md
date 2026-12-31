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
