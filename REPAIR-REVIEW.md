# Independent repair review

Frozen engine [8de598f](https://github.com/debjit02-rgb/DARWIN/commit/8de598ffa254a49843451ff3d0bfa50696557dd6). Public, internal exact-match study. No official or private cases. No prompt edits or simulated predictions.

## Protocol

Ten new Python signatures across freight, weather and audio, one development twin pair, and four public post-selection checks across textile and optics. The AST oracle checks the labels. Two paired runs repeat the same inputs with seeds 23 and 41, reversing arm order on the second seed. No prior memory or adaptive stopping. Each arm gets two proposal slots and at most 44 calls per seed (10 baseline, 2 proposals, 20 candidate predictions, 4 twin predictions, 8 public reserved predictions). A repair displaces the second proposal. Only first-round failures can trigger an attempted repair. A final-round loss can be deferred.

The local provider used Qwen2.5 7B Instruct, digest 845dbda0ea48ed749caafd9e6037047aa19acfcfd82e704d7ca97d631a0b697e, context 4096, temperature 0.65 for JSON proposals and zero for answers, output limits 350 and 100. The harness adds the seed to each local request. No change to engine or model instructions. Times sum client call durations including model startup. Input and output token counts include proposals and checks.

## Reproduce

Run from this branch with Python 3.12 and repository dependencies. The first command replays all model responses offline, checking ordered request hashes. The tests independently score the public labels, check the paired prefix and recount gains and losses.

```sh
python -B -m tools.repair_review
python manage.py test tests.test_repair_review tests.test_repair.RepairTests
```

For new inference with the pinned local weights, supply a new destination. Collection refuses to overwrite the receipt. Ollama versions and hardware can affect generation and timing.

```sh
python -B -m tools.repair_review --collect /tmp/darwin-repair-new.ndjson
```

## Results

| Seed | Repair | Dev baseline → proposals | Selected | Public check | Calls | Input + output tokens | Seconds | Decision |
|---|---|---|---|---|---:|---|---:|---|
| 23 | off | 3 → 4 → 5 | 5/10 | 1/4 | 44 | 4657 + 235 | 25.808 | rollback |
| 23 | on | 3 → 4 → 5 | 5/10 | 1/4 | 44 | 4657 + 235 | 19.388 | rollback |
| 41 | on | 3 → 0 → 2 | 3/10 | 0/4 | 44 | 4528 + 275 | 23.364 | retain |
| 41 | off | 3 → 0 → 2 | 3/10 | 0/4 | 44 | 4422 + 256 | 22.262 | retain |

Both arms selected 8/20 development appearances (40%, up from 30%), with two fixes, zero selected losses and 1/8 public post-selection matches versus 0/8. Seed 23 preserved its first gain and added one. Unresolved twins and single-family support blocked release. Effective accuracy remained 6/20 and 0/8. Seed 41 retained baseline. No runner-up was used.

Repair triggered in 1/2 enabled runs, with 0/1 successful repairs. The repair restored map_gust and forecast_fog but still lost weigh_crate. The rejected proposal had no new successes to preserve, so repair-specific gain preservation is unmeasured. Ordinary exploration recovered the same two cases. Each arm used 88 calls. Repair used 9,695 tokens versus 9,570 (+125), and 42.753 versus 48.070 seconds. The off arm paid initial model loading. Two paired seeds on repeated examples cannot establish a speed advantage or general benefit. Leave repair opt-in.
