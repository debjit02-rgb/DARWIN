# Independent public repair comparison

Frozen engine `c86a500b386b1edfb5f56fdccbac4b8a3f628415`. All three SHA-256 values in TARGETED-REPAIR.md, the 12 source hashes and pinned Qwen digest matched. [Frozen CI](https://github.com/debjit02-rgb/DARWIN/actions/runs/53340626210) passed.

We reused the prepared public repair-review cases, with ten development examples, one stress pair and four post-selection checks per trial. The same cases repeat across seeds. These are internal diagnostics with no private or official benchmark claims.

All arms use the same engine and local Ollama Qwen2.5 7B Instruct. Each seed rotates the starting arm. Two rounds, 44 calls maximum, no padding, empty prior and adaptive stopping disabled. Context 4096, proposal temperature 0.65 and limit 350, predictions temperature 0 and limit 100. Timings sum client call durations including any loading. The adapter passes the literal targeted mode separately from True. The first 21 request hashes and responses per seed must match across arms.

## Reproduction

From this evaluation branch with repository dependencies installed, replay offline and recount independently.

```sh
git worktree add --detach ../repair-pin c86a500b386b1edfb5f56fdccbac4b8a3f628415
python -B -m tools.targeted_public ../repair-pin evidence/targeted-public > /tmp/replayed-targeted.json
cmp /tmp/replayed-targeted.json evidence/targeted-public/results.json
python -B -m unittest tests.test_targeted_public
```

For a new live run only, start local Ollama with the pinned model and use a fresh directory.

```sh
python -B -m tools.targeted_public ../repair-pin ../new-public-ledgers --collect > ../new-public-results.json
```

## Results

**Three-arm matching failed.** Seed 41 off produced different guidance at call 11 on an identical proposal request. All ten candidate request hashes then differed, including two changed responses. Existing and targeted matched through call 21 on every seed. The two fully matched seeds never triggered repair. All observations are retained. Append `--require-matched` to the replay command to reproduce the nonzero gate exit. The receipt test verifies detection of this mismatch and independently recounts raw exact matches.

| Arm | Selected dev /30 | Selected checks /12 | Effective dev /30 | Effective checks /12 | Input + output tokens | Calls | Seconds |
|---|---:|---:|---:|---:|---:|---:|---:|
| Off | 12 | 1 | 9 | 0 | 13785 + 730 | 132 | 73.4164 |
| Existing | 11 | 1 | 9 | 0 | 13584 + 745 | 132 | 68.8021 |
| Targeted | 11 | 3 | 9 | 2 | 13124 + 689 | 131 | 61.8487 |

Baseline was 3/10 and 0/4 every trial. No selected or effective policy lost any baseline passes. Public check regressions were impossible with zero baseline passes. Effective scores apply the frozen decision, including rollbacks.

- Seed 23, all arms scored 3 → 4 → 5. Both gains rolled back after a failed twin and a single-family check gain.
- Seed 41, off scored 3 → 0 → 4 and rolled back after failed stress and no check gain. The second proposal recovered all three losses plus stamp_manifest. Its different starting proposal prevents causal comparison.
- Seed 41, existing scored 3 → 0 → 2. It restored map_gust and forecast_fog but still lost weigh_crate. Repair was rejected and baseline retained.
- Seed 41, targeted scored 3 → 0 → 3. Three extra-argument errors triggered one incumbent-based edit. It restored all three, added no development gain over baseline and won the stress tie-break. Correct answers on dye_swatch and clear_prism spanned two families, so the engine accepted it.
- Seed 67, all arms scored 3 → 3 → 3 and retained baseline.

Each enabled arm triggered once in three trials, with two untriggered, zero deferred, zero invalid edits and zero new repair losses. Neither triggered proposal had any gains to preserve or drop. Neither repair beat the incumbent on development. Only targeted was eligible, selected and accepted, saving one proposal call. The single trigger cannot establish general superiority or consistent speedups. Next, test additional public roots with simultaneous gains and losses and a shared recorded first proposal across arms.
