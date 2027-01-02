# Backend integration and release handoff

**Hold production.** The review branch preserves main's UI. The public branch contains newer UI commits. Deploying this branch wholesale would replace that work. No new migration is required.

## Ancestry

The full Git history from main 126204c28c83378952f3c8e845057fbf74604d72 through the following backend heads is linear, oldest first.

- engine/adaptive-budget-study c48f786cf15d65b9e1860158ef00e4800812a411
- engine/release-stability 4b24fdeaf7c5409ed3cdf8bba4c2552ccbf85150
- review/release-budget-stress e781a1d0c7e4bd865c5fc5c4f222ef03b25cecd0 includes the stale export fix and separate release lock
- engine/regression-repair 8de598ffa254a49843451ff3d0bfa50696557dd6
- engine/evidence-api a930bf3abf884ac87c068e40dcace8abcf6d1d69

Fast-forwarded integration through the API, then merged the independent public evaluation e70aced28099502b65a126709c3511909ea5fef6 once without conflicts. No optimization source differs from the frozen repair engine. All existing lock files and archived evidence remain intact. frontend/judge-mode-review and deploy/darwin-public both pointed to 6afa3da26c0d788cc75441a3c73da3911c21047b. Their UI files were read only for compatibility.

## Reliability

[Initial PostgreSQL 16 run](https://github.com/debjit02-rgb/DARWIN/actions/runs/53340004833) passed migrations, drift check, 93 Django tests and 25 standalone tests. Separate local processes passed 30 research, version and synthetic intake checks and nine public tests. The frozen public repair replay reproduced 176 calls offline. These are independent checks of existing data, not a new performance result.

The release rule measures sensitivity to removing one family. It is not a calibrated probability or confidence interval. All 256 four-case patterns were cross-checked on three families. Gains confined to one family, ties, net gains with losses, recurring failures and unresolved twins veto release. Tests cover original baseline rollback, stable selection without a reserved runner-up, adaptive partial attempts, repair slot accounting and JSON/ZIP agreement.

Damaged records could still authorize an export through the original decision function. The new HTTP review checks an otherwise accepted record against the budget, development rows, eligibility, protected gains, paired labels, family separation and twin observations. A veto retains the selected index as history, reports effective index zero, returns the original JSON policy and blocks ZIP with 409. It does not rewrite stored history. Worker completion and direct Python bundle helpers now use the same review. The new source lock is in evaluation/runtime-export-review.json. A coherently rewritten record cannot be authenticated this way. Future AGI scorer verdicts are not recomputed during export.

## Public compatibility and rollback

- The current public signed-out check confirmed six recordings, both deterministic tasks at cap 64 (64 approvals calls and 50 Python calls), preflight, denied foreign origin and unavailable private API. The deployed Vercel health revision matched 6afa3da. GET /evidence/v1 returned 404 with the allowed origin. Keep the static fallback enabled. Both evidence and repair snapshots on the public branch matched the integration reports.
- Isolated Python 3.12 processes with public settings and the actual host/origin returned v1 in 89.83, 85.00 and 80.57 ms from before Django import. A second request took about 0.14 ms. This excludes interpreter startup, network and platform scheduling. Hosted cold start remains unmeasured. A live 404 took 6.73 s to first byte, beyond the evidence client's five-second timeout. Do not treat that request as API latency.
- Amplify builds ui/dist with DARWIN_PUBLIC_API=https://darwin-agent-api.vercel.app. Vercel must use backend.public_wsgi, exact DARWIN_UI_ORIGIN=https://darwin-agent-lab.amplify.app without a trailing slash and production host variables or DARWIN_API_HOST=darwin-agent-api.vercel.app. The stateless public app does not need private keys, DB or worker. Source evidence is excluded by .vercelignore. Keep backend/public_report.py in the build. CORS omits credentials and varies by Origin. POST /run uses JSON, OPTIONS preflight and a per-process throttle. GET /evidence/v1 is simple and cacheable for 300 seconds. Do not enable API reads until the hosted report matches the bundle.
- GitHub verification runs on pushes to main and manual dispatch. Branch pushes also triggered a Vercel status check. SPLIT-HOSTING.md assigns both public services to deploy/darwin-public. Render historically followed main with manual deployment. Live dashboard trigger switches and private environment values were not inspected. Confirm these before authorizing release.
- For a future approved release, record the current known-good deployment IDs for each service, preserve the private DB backup and drain private jobs. Reconcile the tested backend with the latest public branch in isolation, keeping its UI. Verify health revision, exact CORS, no private endpoints, report equality, fallback, both tasks, and cold and warm timings before enabling the optional evidence flag. Keep adaptive and repair options disabled by default.
- If any gate fails, disable the optional evidence flag by restoring the previous Amplify build. Restore the known-good Vercel deployment and verify the matching frontend/API pair with tools/check_public.py. Restore the previous private worker and web image together if affected. Preserve queued job IDs and database history. Do not reset Git history, drop data, or rerun ambiguous in-flight requests. Recheck health, read-only history, JSON and ZIP before resuming work.

## Verification commands

Use Python 3.12, repository dependencies and a disposable PostgreSQL 16 database. Run public tests in a fresh process.

```sh
python manage.py migrate --noinput
python manage.py makemigrations --check --dry-run
python manage.py test tests -v 2
python -m unittest darwin evolve workbench test_lab test_hosted
python -m unittest evaluation.test_research evaluation.test_versions integration.track03.test_pin integration.track03.test_synthetic
python manage.py check --settings=backend.public_settings
python -m unittest test_public_api test_public_check test_public_compatibility
python -B -m tools.repair_review
python -B tools/check_public.py --revision "$(git rev-parse origin/deploy/darwin-public)"
```

## Targeted repair comparison pending freeze

Wait for the primary account's full SHA. Review the diff before running it. The new implementation must expose the same optimize(..., repair=True) and repair.attempts contract through backend/engine.py and backend/audit.py with no new dependencies. If a different switch or additional module is necessary, update the adapter before inference. Separate child processes load those two files from the specified commits. Provider, release checks, inputs and scorer stay pinned. Isolation prevents module reuse but does not sandbox untrusted Git code.

The three arms rotate across seeds 23, 41 and 67. Off and existing use 8de598f. Each arm gets 44 calls per seed, maximum 396 total. The public ten development signatures, one twin pair and four post-selection examples are reused, never blind. Require a matching baseline and first proposal prefix. Report selected development and reserved accuracy and losses separately, restored cases, retained gains, eligible versus selected repairs, effective score, calls, tokens and client seconds. There are no targeted results yet.

Only after freezing and fetching the reviewed target, set TARGET to its full commit SHA. Choose a new local output directory outside Git. These commands collect once and independently replay with no model calls on the second pass.

```sh
OUT="$(mktemp -d)"
python -B -m tools.compare_repairs "$TARGET" "$OUT/ledger" --collect > "$OUT/measured.json"
python -B -m tools.compare_repairs "$TARGET" "$OUT/ledger" > "$OUT/replayed.json"
cmp "$OUT/measured.json" "$OUT/replayed.json"
```

The harness checks the installed local Qwen2.5 7B Instruct digest 845dbda0ea48ed749caafd9e6037047aa19acfcfd82e704d7ca97d631a0b697e. No fallback. Collection refuses an existing destination. On interruption preserve the ledger and inspect the last call before any retry.
