# DARWIN independent evaluation · January 1, 2027

Internal Python task only. The organizer baseline remains unmeasured. Use January 7 as the planning deadline. Never tune on this now-public suite. Start a new blind set after freezing the next engine.

## Reproduce from the branch root

Use CPython 3.12.13 in a clean virtual environment. The source signatures and the archived development suite are version-sensitive. No API keys or model needed for replay.

```sh
python -m pip install -r evaluation/requirements.txt
python -B -m unittest discover -s evaluation -v
python -B -m unittest discover -s integration/track03 -v
d=$(mktemp -d)
python -B -m evaluation.report research/responses.csv "$d/replay.json"
```

For new inference, start local Ollama with the exact Qwen digest in evaluation/frozen.json already installed. No model download is performed. Keep working files outside Git.

```sh
d=$(mktemp -d)
python -B -m evaluation.freeze
python -B -m evaluation.cases "$d"
python -B -m evaluation.predict "$d"
python -B -m evaluation.report "$d/responses.csv" "$d/report.json" --from-log "$d/predictions.jsonl"
```

Resume interrupted inference with the same directory. Use a new one for independent repetitions. The committed CSV retains model text after the recorder's outer whitespace trim, before JSON decoding. The JSON has hashes, counters, losses, slices, cluster intervals, binding outcomes and local span IDs. Replay checks every field except regenerated trace identifiers. Runtime and outputs on fresh inference may vary.

For transfer to a distinct, locally installed allowlisted model, use a new directory, repeat cases, append `--transfer qwen3:0.6b` to predict and `--transfer-manifest "$d/model.json"` to report. Run `python -B -m evaluation.compare research/independent.json "$d/report.json"`. The model identity must come from that run. Compare inference only. Development costs still refer to Qwen 2.5. Only one distinct local digest was installed. The cloud model was excluded. Comparison plumbing was tested with a synthetic double, with no empirical second-model claim.

## Experimental design

* Base 6c276e3. Commit 5a7f55f froze study.search before blind generation. Only development IDs and development variants enter search replay. Each selected policy and ordered development request ledger must match the pinned archive. Historical model calls are reused, with zero new optimization requests. This measures the existing public six-arm study, not the parallel engine rewrite. For that rewrite expose serializable frozen policies, an answer-free predict interface, per-call counters and explicit memory/twin toggles.
* Same maximum of 136 logical development requests and exactly 108 evaluation requests per arm and seed. Control stops immediately after baseline, basic tries one proposal, random and adaptive arms have up to four. Early rejection is unchanged. Equal caps do not imply equal spending. Cache hits count logically. Development latency and tokens are historical ledger sums. Inference latency includes local HTTP and cold start, excludes scoring. Context 4096, output cap 100, temperature zero, seeds 11 and 23. Rotate request order by case, share identical requests within a seed. Do not treat shared predictions as independent replications.
* 24 definitions inspected from Requests, Django, Jinja, ipaddress, base64 and shutil, plus 12 hand-labelled stress inputs. Each root has an optional keyword twin and required keyword counterfactual. Real signatures with up to two parameters are easy, longer ones medium, adversarial fixtures hard. Independent inspect/manual labels cross-checked by syntax oracle. Check against original development, variants and previous probe sets. This checks project overlap, not model pretraining exposure. Generalization is across modules within one task.
* Case-sensitive Future AGI Equals must agree with direct equality. Schema decoding validates JSON names without reading the Python signature. Parser-assisted verify uses syntax and can replace the entire answer. Report separately. Triplet success requires all three answers correct. Regression denominator is correct control predictions. Relative gain divides net change by baseline hits. Efficiency is additional correct predictions per 100 logical development calls. Percentile intervals use 5,000 paired bootstrap samples of 36 roots, keeping variants and both seeds together. Descriptive only, with correlated modules and few independent families.
* The separate deterministic audit uses real source definitions with proposed edits and simulated callers. It checks explicit argument binding only. Dynamic unpacking stays unknown. Changes to implementation behavior, implicit defaults and import resolution are outside its scope.

## Measured outcomes

| Strategy | Seed 11 /108 | Seed 23 /108 | Exact | Lost /57 | Dev calls | Test tokens | Test seconds |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Original | 29 | 28 | 26.39% | 0 | 36 | 18172 | 94.007 |
| Basic search | 29 | 28 | 26.39% | 0 | 120 | 18172 | 94.007 |
| Random search | 29 | 28 | 26.39% | 0 | 243 | 18172 | 94.007 |
| DARWIN | 69 | 70 | 64.35% | 18 | 210 | 23240 | 166.378 |
| Without memory | 69 | 70 | 64.35% | 18 | 210 | 23240 | 166.378 |
| Without twins | 69 | 70 | 64.35% | 18 | 162 | 23240 | 166.378 |

Basic and random retained the original. All three adaptive arms selected defaults plus structured JSON. These data cannot isolate benefits of memory, twins or schema alone. 1,296 logical test calls required 432 physical calls, 41,412 tokens and 260.385 seconds of summed model request time. DARWIN fixed 100, lost 18 (31.58% of prior hits) and gained 37.96 percentage points (paired 95% interval +22.22 to +53.70), or 143.86% relative. All three variants passed together on 27/72 root-seed pairs versus 2/72. Real module results were 96/144 vs 44/144, stress 43/72 vs 13/72. Base64 reached only 10/24. Do not promote on this evidence alone.

Parser alone passed 108/108. Parser-assisted arms all reached 216/216. This task is syntactically solvable. The 12/12 caller audit belongs to the deterministic tool. No hidden-suite, general coding or self-improvement claim follows.

## Judging evidence and remaining actions

[Participant guide](https://spaces.geekroom.co.in/images/programs/future-agi-hacks/participant-guide.pdf) pp. 6 and 8 describe a possible +10. Show a step-by-step agent run, eval scores on a small set and a fix motivated by the evidence. Include screenshots of Future AGI tracing and evals in the demo. No bonus or dashboard receipt claimed. See [manual tracing](https://docs.futureagi.com/docs/observe/features/manual-tracing/set-up-tracing), [experiments](https://docs.futureagi.com/docs/dataset/guides/run-an-experiment) and [evals](https://docs.futureagi.com/docs/agent-learning-kit/evals/).

* Local traceAI EXPERIMENT project DARWIN-independent, version frozen-fde856b47e066e4e. Seven spans in research/independent.json record metrics and reproducibility hashes. Scores come from local SDK Equals plus our regression and triplet metrics. No hosted dataset job or cloud judge was run.
* Run `python -B -m evaluation.demo` with Ollama for three extra post-study diagnostic calls. research/diagnostic.json records 15 local spans. Trace 8ac9f054b2414e1f941c6cc9a597f004 shows Qwen dropped the required argument of Requests super_len. Adding the existing syntax verifier to the diagnostic recovered it. The selected failing family went from 1/3 to 3/3. This is a targeted demonstration, excluded from benchmark totals. It changes no production code.
* After confirming free allowance and privately exporting FI_API_KEY, FI_SECRET_KEY and DARWIN_FI_FREE_CONFIRMED=yes, run the following only in the authorized workspace. The report exports aggregate scores and hashes. The demo exports public diagnostic signatures, model responses, tool outputs and scores. Check the returned trace IDs and version in the dashboard before claiming receipt. Capture the step tree and scored comparison, redacting account details. If native hosted eval columns are required, verify them separately. A local flush cannot establish ingestion.

```sh
d=$(mktemp -d)
python -B -m evaluation.report research/responses.csv "$d/export.json" --hosted
python -B -m evaluation.demo --hosted > "$d/diagnostic.json"
```

See [Track 03 checklist](../../integration/track03/README.md) reused from track03-intake b7d2618. The [existing question](https://discord.com/channels/1445854954798448714/1581749369718186027/1588265163964948512) and [dashboard](https://spaces.geekroom.co.in/dashboard/future-agi-hacks) checks did not yield the designated starter, practice suite or scorer. No duplicate post. Re-run the synthetic importer tests on this branch. When the official kit arrives, verify rights, limits and costs before any isolated official run.
