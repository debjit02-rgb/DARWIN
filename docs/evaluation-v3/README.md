# DARWIN v3 | independent prompt comparison

January 1, 2027. Internal engineering task. No organizer score, promotion or deployment.

## Freeze and isolation

The [first v3 commit](https://github.com/debjit02-rgb/DARWIN/commit/f2d983a33bda264e426241a8ddf73e93455f32a0) contains only the digest of the salted private bundle. Generation checked Python argument ASTs against the earlier development, probe, v1 and v2 inputs. The v2 suite was used only to reject overlap. Labels from inspection and manual construction were checked with an independent syntax oracle. This guards against project overlap, not pretraining exposure. The evaluator retained the private generator, source mappings, salt, inputs, labels and outputs locally.

After the primary agent supplied the [v3 policy](https://github.com/debjit02-rgb/DARWIN/blob/29ba88c84216b58481f5aa936c341ce65fc2c3ee/docs/evaluation/policy-v3.json), we verified its exact Git blob and SHA-256 before splitting. The runner needs the immutable commit, path and unmodified UTF-8 JSON bytes. The supplied schema has version 3, task signature, official false, literal control and candidate system strings, settings with temperature 0, max_output_tokens 100 and requests_per_case_per_arm 1, scoring by outer whitespace trim and exact match, parser false and fallback false. No additional policy information is needed. Use a new holdout for future policies.

The model sees one unmodified question per call. No expected answers, history, search, retries, format grammar, syntax correction, secondary calls or external inference services. Scoring takes place in a separate process after inference. A local load request warms the model without generating an answer. Case order is shuffled with seed 20270101, alternating which prompt runs first. Both arms use seed 42 and context 4096, added identically because the freeze did not specify them. These settings and per-call output ceilings match. Observed token usage can differ.

## Identity and measurement

Ollama qwen2.5:7b-instruct, 7.6B Q4_K_M. Local manifest SHA-256 845dbda0ea48ed749caafd9e6037047aa19acfcfd82e704d7ca97d631a0b697e. Verified model layer SHA-256 2bada8a7450677000f678be90653b85d364de7db25eb5ea54136ada5f3933730. The latest tag resolves to the same weights. Local compute has no provider quota. Gemini was skipped by instruction. No Render credentials were read. Google's [terms](https://ai.google.dev/gemini-api/terms) allow human review and product improvement on unpaid services, so keep confidential inputs out. [Rate limits](https://ai.google.dev/gemini-api/docs/rate-limits) are project-specific. A signed-in free project displayed Gemini Helium limits of 5 RPM, 250K input TPM and 20 RPD. No association with Render, remaining production quota or inference access was verified.

The 246 questions form 82 groups with an original, optional keyword and mandatory keyword version. Score all questions equally. Total loss rate uses the number of originally correct predictions as denominator. Intervals are 5,000 paired percentile bootstrap draws over whole groups. They measure variation across roots at one seed, without adjusting for related modules. No causal or across-model comparison with prior studies. Token counts use Ollama prompt_eval_count and eval_count. Elapsed time is wall time per local HTTP call including provider overhead. The local process also did bookkeeping during the run, so interpret timing as descriptive.

## Native hosted checks and organizer status

[Native results](../../research/v3/native.json) are two synthetic pass/fail controls. Future AGI's SDK sent case-sensitive Equals with tracing disabled. We independently read both results by ID from the native API and matched input, decision and evaluator. The failed status on the case mismatch is intentional. These are not hosted blind scores or an Observe trace. No native dashboard experiment is claimed. SDK registry discovery returned HTTP 400, so we validated the template using a direct authenticated registry GET. A historical diagnostic batch was rejected and a split replay returned before local ID persistence failed. Automatic review rejected further historical verification due to possible non-public data disclosure. No historical replay results are included. The published integration accepts only the two synthetic controls.

No designated Track 03 starter, practice files or scoring command appeared in the [Discord discussion](https://discord.com/channels/1445854954798448714/1581749369718186027/1588265163964948512), [Spaces announcements](https://spaces.geekroom.co.in/dashboard/future-agi-hacks) or organizer GitHub searches checked. No new message sent.

## Reproduce

From the evaluation-v3 root, use Python 3.12 with evaluation/requirements.txt. Public tests require no credentials. Native readback requires the same authorized Future AGI workspace credentials in FI_API_KEY and FI_SECRET_KEY.

```sh
python -B -m unittest discover -s evaluation_v3 -v
python -B -m evaluation_v3.native
```

For an authorized local replay only, use an empty mode-700 directory D containing the original sealed.json, the pinned Ollama model and the frozen policy commit available in Git. Keep D outside Git. Neither the holdout nor the prediction ledger is public.

```sh
umask 077
git show 29ba88c84216b58481f5aa936c341ce65fc2c3ee:docs/evaluation/policy-v3.json > "$D/policy.json"
python -B -m evaluation_v3.run split "$D"
python -B -m evaluation_v3.run infer "$D"
python -B -m evaluation_v3.score "$D" > "$D/aggregate.json"
```

Fresh timing and output may differ. Re-score the retained ledger with the last command for an exact replay.

## Results and handoff

[Machine-readable evidence](../../research/v3/results.json). All 492 scored calls completed. Each arm went first 123 times. An independent direct-string recount matched the totals, paired fixes, losses and token sums. Replaying the private ledger reproduced the JSON byte for byte.

| Metric | Original | Frozen candidate |
|---|---:|---:|
| Exact | 42/246 (17.07%) | 68/246 (27.64%) |
| 95% cluster interval | 11.79–23.17% | 20.73–34.55% |
| Calls | 246 | 246 |
| Input + output tokens | 21,103 + 1,966 | 40,783 + 1,980 |
| Total elapsed | 210.42 s | 218.92 s |
| Median / p95 | 752 / 1,952 ms | 807 / 1,873 ms |
| Invalid output | 28 | 29 |
| Empty or incomplete | 0 | 0 |
| Real API families | 39/198 | 57/198 |
| Adversarial | 3/48 | 11/48 |
| Bound methods | 10/96 | 41/96 |
| Ordinary functions | 32/150 | 27/150 |
| Original signatures | 23/82 | 25/82 |
| Optional edit | 14/82 | 18/82 |
| Mandatory edit | 5/82 | 25/82 |

**Keep the policy experimental.** Gain of 10.57 percentage points (paired 95% interval +2.44 to +18.70) from 49 fixes and 23 losses. Regression rate 23/42 or 54.76%. Ordinary functions account for 20 losses and 15 fixes. Bound methods account for three losses and 34 fixes. Added inference cost was 19,694 tokens (+85.37%) and 8.50 seconds (+4.04%), with 19,680 extra input tokens. The candidate still missed 178 cases. Prioritize ordinary function preservation and output validity on development data. Screen shorter receiver instructions there before a new freeze. No parser or fallback scores are pooled into this comparison.
