# Frozen targeted repair experiment

The private Django worker and backend.engine.optimize accept three values for repair. False disables it (default), True uses the existing model rewrite, and the string "targeted" selects a deterministic one-rule edit. For example, POST this JSON to /api/runs on a private local worker.

```json
{"rounds":2,"budget":74,"pairs":1,"repair":"targeted","adaptive":false}
```

Only a loss of an observed incumbent pass schedules repair. Development failures are grouped by output symptoms. The most frequent applicable category wins, with ties resolved by the order in backend/targeted.py. These are heuristics for Python signatures. They can misclassify complex syntax and do not establish causation. No example, answer or identifier is interpolated into the appended rule.

If the rejected policy gained at least one observed pass, preserve its guidance and verification setting. Otherwise use the incumbent as the starting point. Append one fixed instruction without truncation. Oversize, duplicate and stale edits are rejected. The attempt uses a normal round without a model proposal call. Candidate predictions still consume budget. A complete candidate must preserve incumbent successes and all observed gains to be eligible. No repair chains or reserved-feedback edits. Eligibility is distinct from selection and final release.

## Independent comparison

Use the same frozen source for all three arms. Use public cases only, pinned local Qwen2.5 7B Instruct, identical seeds, ordering of cases, token limits, round cap and call cap. Disable prior memory and adaptive stopping for the primary comparison. Counterbalance arm order. Verify matching request prefixes through the first candidate before attributing differences to repair. If they differ, flag the mismatch. Do not pad calls. With ten development cases, one twin pair, four reserved checks and two rounds, a full ordinary run takes 44 calls. A triggered and fully scored targeted run takes 43.

Inspect result.repair.attempts for category, counts, anchor, lost, gains and outcome. Report triggers, deferred attempts, invalid edits, recovered cases, dropped gains, new losses, selected and effective scores, calls, tokens and latency. Count untriggered trials separately. Do not treat eligible as successful if it adds no value. Keep the existing release gates. No deployment or official claims.

## Reproduce

Run python manage.py test tests.test_targeted tests.test_repair with a disposable PostgreSQL database. Run python -B -m evaluation.freeze for the active runtime lock. These checks are offline and do not measure new model accuracy.

- backend/engine.py SHA-256 ae4f9d45f9aefb933958a23394309fb9ae2f6240f2d76b14daba0930fbcdde68
- backend/targeted.py SHA-256 db89a4f94915ca4ec937c002d64246922165c2d3976de6977f8d285dbae0829b
- evaluation/runtime-targeted-v4.json SHA-256 dbeb0a1e2d85de283b7b3559a24cdfd34a9486ec4ad3fa51a0a24910bbe55929
