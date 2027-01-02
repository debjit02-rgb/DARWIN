# Evidence API v1

The public Django service exposes GET /evidence/v1 on this branch. Use the same origin as /run. Send a simple GET from the configured Amplify origin with credentials omitted and no custom headers. Missing or mismatched origins receive 403. Check HTTP status, version === 1, mode === "recorded" and official === false. Use a bundled copy if unavailable. Never present the bundled or API report as a live inference run.

For the frontend developer, run the following in a separate checkout of this branch to produce the exact JSON without starting Django or using a provider.

```sh
python3 -B -c 'import json; from backend.public_report import REPORT; print(json.dumps(REPORT, indent=2))' > /tmp/darwin-evidence-v1.json
```

## Chart mappings

- Paired counts give baseline and candidate correct out of total. gain_pp is the percentage point change. Show fixes and regressions separately. Use development and reserved as separate series.
- trials holds 6 strategies × 3 seeds from the archived Qwen2.5 7B signature study. Start with arm darwin and seed 11. Each row has logical_calls, tokens and ledger_ms including cached work charged to that strategy. Compare within seed. These are recorded ledger costs, not live latency or bills. blocked comes from the historical study, before the new worker checks.
- domains compares base versus explicit instructions on invoices, support and scheduling. usage reports actual calls, tokens and median_ms by arm. Show the two scheduling losses alongside the two invoice fixes. These are public examples, not a repair study.
- replay.arms compares logical_calls, calls_with_history and savings_pct. Savings include independent per-fold history compared with fixed. Prediction tokens exclude proposals. The 252 appearances reuse public cases across 56 trials. No new calls. Do not combine these numbers with model request counts.
- future_agi.native_controls contains two previously recorded hosted Equals checks. A failed case-sensitive mismatch is the expected negative control. These records demonstrate integration only. The IDs are from the pinned GitHub receipt, not a fresh dashboard query.
- future_agi.local_equals_demos shows deterministic predictions scored with Equals. Keep these separate from hosted controls, Qwen and official results.
- sources provides pinned GitHub links and SHA-256 digests of original files. No traces, prompts, model answers or inference credentials are required.

## Private runs

Only the private GET /api/runs/<id> adds metrics. The public browser should never request it. Scores refer to the development winner before rollback. effective is the export index. An eligible repair may still lose selection or fail release. Token totals are null when unavailable. Missing paired evidence yields null metrics.

## Reproduction

Run python3 -B -m tools.evidence_report in the full checkout to regenerate backend/public_report.py. Only the generated module and public route are required at serving time. The deployment excludes raw evidence. Run python3 manage.py test tests.test_metrics with PostgreSQL and python3 -m unittest test_public_api separately. To deploy later, reconcile with deploy/darwin-public. No deployment is implied by this branch.
