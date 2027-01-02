# Release and budget review

**Hold the merge.** Tested engine/release-stability at 4b24fdeaf7c5409ed3cdf8bba4c2552ccbf85150, including the budget change. Test commit d6135f329a5ff8c7a309c261709e8560b8c2cfaa merged without conflicts into an isolated copy of main at 126204c28c83378952f3c8e845057fbf74604d72. [PostgreSQL CI](https://github.com/debjit02-rgb/DARWIN/actions/runs/53298779273) ran on integration/release-budget-check at 373e022799f26b0e0cf504ec568e5bc720ead71b. This report is the only subsequent change.

## Two blocking tests

Migrations and migration drift checks passed. Django ran 79 tests. Five subtest failures came from two new tests using deliberately damaged database fixtures. There is no evidence that healthy worker writes produce these records.

1. Remove reserved.losses from a legacy completed result without a release decision. Detail, policy JSON and ZIP all return HTTP 500. The paired check rejects the record but backend.bundle.blockers indexes the missing field. Report the invalid evidence, return the original policy and block ZIP with 409.
2. Save a valid acceptance, then duplicate one reserved after-row in that fixture. Stability rejects it, but backend.urls.detail trusts the stored decision. JSON returns the winner and ZIP returns 200. Revalidate the frozen pair before export and veto inconsistent approvals in memory. Never repair history or try another candidate.

## Passing simulation checks

- Scripted invoice, support and scheduling rotations use one development domain and two reserved domains. Inputs include repeats, absent fields, ambiguity and conflicting directives. Duplicate IDs and normalized duplicate questions are rejected. Fixed search used 37/37 calls. Adaptive runs used 27/32 and 33/33, including all 20 reserved calls. No partial candidate ranked. No domain-specific probes means no release.
- Public signature simulations ranked three policies at 0, 1 and 18 development passes. Each used 74 calls. Only baseline and winner received the seven reserved inputs each. One-family improvement, a tie and a net gain with a loss rolled back to the original empty-guidance policy. Robust cross-family gains passed. A remembered failure vetoed an otherwise stable result and subsequent recovery cleared it.
- Normal and intact legacy records preserved stored evidence across reads. Accepted ZIP policy matched JSON. Vetoes blocked ZIP. The baseline remained distinct from the runner-up. No reserved labels were needed to choose a replacement.
- The archived budget and transfer replays matched their receipts. Over 56 dependent trials, fixed search used 2,884 logical calls for 124/252. Combined memory and adaptive stopping used 2,244 for 142/252, or 2,676 calls including independent fold histories. Both lost 12 previously correct appearances. Keep adaptive stopping opt-in. These counts do not measure live savings.

## Local Qwen experiment

Thirty real localhost calls on 15 synthetic public inputs. See [receipt](evidence/release-public-tasks.json) and [prompts](tools/release_tasks.py). Each input used two manually written instructions in alternating order with the same Qwen2.5 7B Instruct digest, temperature zero, context 4096 and output cap 100. Exact string comparison after trimming. The worker's native instructions and twins target Python signatures, so this tests prompt transfer separately from worker selection. No official or private cases.

| Task | Base | Explicit | Fixed | Lost |
|---|---:|---:|---:|---:|
| Invoice | 2/5 | 4/5 | 2 | 0 |
| Support | 4/5 | 4/5 | 0 | 0 |
| Scheduling | 3/5 | 1/5 | 0 | 2 |
| Total | 9/15 | 9/15 | 2 | 2 |

Base used 905 input and 125 output tokens in 13.878 s. Explicit used 1,325 and 131 in 9.408 s. Single passes include startup effects. Both invented a missing currency and mishandled a login ticket containing an embedded command. Explicit added a UTC suffix and resolved an ambiguous date without support. No zero-loss pass or latency claim.

## Other checks and reproduction

The failed Django step skipped the final CI command. It passed locally on the integration checkout (25 tests). Six public API checks, four starter pin checks, 16 UI tests and the TypeScript/Vite build passed. Of 24 additional research and synthetic intake checks, test_lock and test_no_labels failed. Both also failed on untouched main. The runtime lock differs for engine.py and memory.py on main and additionally audit.py on integration. Preserve the original lock and review versioning separately.

Run from the integration checkout with Python 3.12 and a disposable PostgreSQL 16 database. Only the last command requests new local inference.

```sh
python -m pip install -r requirements.txt
python manage.py migrate --noinput
python manage.py makemigrations --check --dry-run
python manage.py test tests -v 2
python -m unittest darwin evolve workbench test_lab test_hosted test_public_api test_public_check
python -m unittest evaluation.test_research evaluation.test_versions integration.track03.test_synthetic integration.track03.test_pin
python -m tools.budget_study
python -m tools.public_transfer evidence/transfer-public.ndjson
npm ci --prefix ui --include=dev
npm test --prefix ui
npm run build --prefix ui
python -m tools.release_tasks > /tmp/darwin-new-public.json
```

The verification workflow runs on main pushes or manual dispatch. Public Amplify and Vercel production use deploy/darwin-public per SPLIT-HOSTING.md. A branch push can trigger a Vercel preview. Render tracks main per the handoff, which previously recorded manual deployment. Current Render auto-deployment settings were not verified. Do not assume a main merge is deployment-safe.

## Follow-up on the review branch

The findings above refer to the original test revision. Commit c9798dc revalidates release evidence when reading or exporting a completed run. The original five failing subtests now pass locally. The revised suite passed 80 Django tests against disposable PostgreSQL and 31 CLI and public API checks. No production deployment was exercised.

The separate runtime update preserves both previous locks, versions the new source list and binds the historical replay to its original lock. All 11 evaluation and 18 Track 03 integration tests passed locally. Replaying 216 archived observations reproduced 57 baseline, 139 candidate and 149 protected correct answers with six protected losses. This does not change the zero-loss verdict. Require independent integration checks and deployment review before merging.
