# Does failure memory pay for itself?

In this public replay, avoiding previously regressive policies saved work. All arms still lost 12 previously correct answers across repeated held-out appearances. Keep adaptive stopping opt-in. No candidate clears a zero-loss release gate on this evidence.

## Matched replay

| Prior and stopping rule | Logical calls | With cached prior | With separate fold histories | Correct / 252 | Losses |
|---|---:|---:|---:|---:|---:|
| None, fixed | 2884 | 2884 | 2884 | 124 | 12 |
| Failures only | 2360 | 2504 | 2792 | 142 | 12 |
| Successes only | 2884 | 3028 | 3316 | 124 | 12 |
| Full history | 2360 | 2504 | 2792 | 142 | 12 |
| Adaptive only | 2502 | 2502 | 2502 | 124 | 12 |
| Full history and adaptive | 2244 | 2388 | 2676 | 142 | 12 |

The unmodified baseline got 84/252. These are 18 public development questions reused across seeds 23 and 41, four leave-one-family-out splits and seven cyclic orders of the same proposals. The 56 trials are dependent. The 252 appearances are neither independent questions nor a fresh blind benchmark. All scoring uses recorded predictions from evidence/paired.json.gz. Each fold builds its prior from seed 11 excluding its withheld family. No comparable probe records exist here, so successful policies cannot warm-start. The successes-only arm is a negative control.

Each trial reserves both withheld passes and a full baseline, then budgets two complete proposals with development checks. Each proposal slot costs one logical call even though the replay supplies a fixed policy. Extra attempts must still fit the cap. Prediction token counts exclude proposal generation. A shared prior costs 18 × 8 = 144 predictions. Recomputing each fold once costs 432, shared over its rotations and seeds. Combined savings fall from 22.2% to 17.2% or 7.2% respectively. Building a prior for one run could cost more than it saves. No live latency or provider cost reduction is inferred.

## Opt-in budgeting

Send JSON boolean `adaptive: true` with a private POST to `/api/runs`. The default is false. A candidate that misses an incumbent success cannot win, so the worker may skip its remaining development cases. Partial attempts appear in `allocation.stopped`, never enter ranking and contribute only observed failure evidence to memory. Unspent calls can fund another full attempt within the proposal limit. Adaptive selection can change later proposals. Reserved and stress checks retain their budgets.

## Cross-model check

| Runtime | Development | Reserved | Development losses |
|---|---:|---:|---:|
| Qwen2.5 7B Instruct, archived Ollama | 6 → 15/18 | 0 → 3/7 | 1 |
| Qwen3 0.6B, fresh local CPU | 0 → 5/18 | 0 → 0/7 | 0 |

Both use seed 11, temperature zero and the same public questions and baseline versus defaults + schema policies. The candidate uses structured decoding and names normalization. The 7B run used a 4096 context and 100 output limit, the smaller model 2048 and 42. These are policy transfer checks under different runtimes. The smaller model had no correct baseline answers to lose. Its development gains did not transfer to the seven reserved questions.

## Reproduction

From the repository root with project dependencies installed and a test PostgreSQL database configured for Django, run

```sh
python3 -B -m tools.budget_study
python3 -B -m tools.public_transfer evidence/transfer-public.ndjson
python3 manage.py test tests.test_budget
python3 -B tools/check_public.py
```

The first two commands are offline. The test suite checks both JSON receipts, rejects duplicate or missing records, compares 512 small outcome combinations and exercises the worker and history. The last command contacts the deployed public demo separately. It checks the deployed revision, not this branch.

For 50 new local calls, install node-llama-cpp 3.22.5 for tools/cpu.mjs and run
`python3 -m tools.public_transfer --model /path/to/qwen3.gguf new.ndjson`.
The collector checks the weight digest and requires a new output path. The recorded outputs remain available for exact replay. No official kit, private cases or cloud inference were used.
