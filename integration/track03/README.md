# Track 03 intake · PS02 engineering

**January 2, 2027 · Awaiting official inputs.** The [organizer reply](https://discord.com/channels/1445854954798448714/1581749369718186027/1588492911623016554) indicated January 4 for distribution. No official artifacts were obtained. There is no verified starter revision, checksum, scoring command, baseline run, failure list or score. This directory only exercises DARWIN's existing import contract with synthetic records.

## Evidence and remaining questions

| Item | Confirmed | Still needed |
| --- | --- | --- |
| Problem and track | [Event page](https://spaces.geekroom.co.in/hackathons/future-agi-hacks) and [participant guide](https://spaces.geekroom.co.in/images/programs/future-agi-hacks/participant-guide.pdf) pp. 2, 4 and 9 describe a real engineering workflow for PS02 and a common starting agent for Track 03. | An organizer-designated starter URL, immutable revision and install instructions. The Omega coding-task and release-gate examples are PS02 resources. Neither was designated the shared Track 03 agent. |
| Evaluation | Track 03 requires Future AGI evals. Start with practice failures and generalize. The highest score on the common hidden suite wins the track. The [Evals documentation](https://docs.futureagi.com/docs/agent-learning-kit/evals/) explains SDK usage. | Practice files and version, official harness, exact invocation, output schema, metric, weighting and tie rules. SDK examples are not the harness. |
| Changes | Fix the supplied agent. A runnable public repository is required. Hard-coded answers disqualify an entry. Disclose work from before December 15. | Which prompts, code, dependencies, tools, configuration, models and weights may change. Infer no permissions from DARWIN's test fixture. |
| Resources | The platform-access announcement concerns enrollment. | Required model/provider, allowed tools and network access, inference or GPU limits, timeouts, tokens, retries, external services, data-use terms and free allowance. Free entry does not guarantee free execution. |
| Delivery | [Spaces Rounds](https://spaces.geekroom.co.in/dashboard/future-agi-hacks?tab=submissions) links to one editable team form. Required fields are problem, track, problem description including audience and approach, project name and public GitHub repository with README and setup. | No distinct Track 03 patch, package, runner entry point or result upload format was confirmed. |
| Supporting material | The form also accepts a publicly viewable demo up to three minutes, live URL and presentation. The guide checklist on p. 8 calls for a demo, stack and hallucination safeguards, with trace and evaluation screenshots for the bonus. | Include the video even though the form does not mark the video field required. |

**Deadline conflict.** The refreshed form and dashboard timeline show January 15 at 11:59 PM IST. Earlier public materials showed January 7 at 11:59 PM IST. Plan for January 7, 2027 until organizers reconcile the dates.

**Historical checks before the reply.** The [participant dashboard](https://spaces.geekroom.co.in/dashboard/future-agi-hacks) pins dated December 23 and 28 covered access and prize qualification. The linked five-track document repeated the Track 03 evaluation requirements without download links for the starter or practice suite. Channels listed community invitations. The existing Discord question in the hackathons channel had no visible reply and that channel showed no pins. No duplicate message was sent. No public kit was identifiable in the reviewed organizer GitHub search results. This describes materials visible to the reviewer, not proof no kit exists elsewhere.

## Exact next command · synthetic only

From the repository root with Python 3.12 and no credentials needed, run

```sh
python3 -B -m unittest discover -s integration/track03 -v
```

The original 10 importer tests passed on Python 3.12.13 against the importer from [2b80510](https://github.com/debjit02-rgb/DARWIN/commit/2b805105e1ab033d6f430e4e618015f1c297e55a). Each test creates a disposable local directory. The positive test compares direct paired import, manifest validation and the actual CLI. It uses shuffled IDs and one synthetic repair offset by one synthetic critical loss. Equal pass counts must not hide the loss. The importer returns `official: false`. Negative checks cover changed bytes, reused artifacts, absent permission, prohibited or missing changes, duplicate or missing IDs, family or severity drift and non-boolean labels. No model, external service or scoring harness runs.

## Checklist when materials arrive

- [ ] Verify the organizer's source, licensing and access instructions. Store all originals, configurations, logs, manifests and results outside any Git checkout. Keep credentials and signed URLs out of reports.
- [ ] Record the source, exact release or commit, retrieval time, dependency versions and SHA-256 for each original file in private storage. Compare any published digests before use. A locally calculated hash alone cannot prove origin.
- [ ] Read the instructions and inspect the runner and dependencies before running anything. Obtain the exact scoring command and constraints above. Confirm the specific run is authorized and free.
- [ ] Run only the untouched reference on the practice split, in a disposable environment with no personal files or production secrets, restricted resources and only expressly required network access. Preserve the exact command, settings, seeds, exit status, raw metrics, costs and failures privately. Do not probe hidden cases.
- [ ] Respect the organizer's native metric. Only normalize outcomes to DARWIN's boolean pairs when the official semantics support that conversion. Document the mapping. Keep original scores and normalized counts distinct.
- [ ] For a later permitted comparison, use the same cases and budget. Review every change against the documented permissions. The current validator checks only top-level configuration keys. It cannot enforce nested, code or tool restrictions.

### Local paired import after both runs exist

[backend/intake.py](../../backend/intake.py) needs a private manifest with nonempty source, revision and allowed top-level keys. Each entry under artifacts supplies a distinct file path under the private directory and its SHA-256. The eight roles are starter, practice, harness, rules, baseline_config, candidate_config, baseline_results and candidate_results. Configurations are JSON objects. [backend/benchmark.py](../../backend/benchmark.py) expects paired JSONL with exactly id and family strings plus passed and critical booleans. See [the synthetic generator](test_synthetic.py) for the local layout.

Only after real paired results exist, the offline consistency check is

```sh
python3 -B -m backend.intake "${TRACK03_PRIVATE_DIR:?set an external private directory}"
```

This command cannot run or certify the official benchmark. The validator requires a changed candidate. Do not manufacture one for a baseline-only receipt.

## Before the first inference

Use a private directory outside the checkout. For the existing DARWIN import
format, prepare manifest.json with source, revision and an artifacts object.
For each of starter, practice, harness and rules include a relative file name
under the key file and its lowercase SHA-256 under sha256. Keep the original
archive intact. If the organizer supplies a different structure, review it
and adapt the importer first. These four roles are local conventions.

    python3 -B tools/pin_starter.py "$KIT"

Save the resulting fingerprint separately. Before a run and after collecting
results, compare it to that saved value.

    python3 -B tools/pin_starter.py "$KIT" --expect "$PIN"

The check reads files without executing them. It covers provenance fields
and the four inputs only. It cannot verify permission or authenticity.
For compatible paired results, add the confirmed allowed list and the four
configuration and result entries required by backend/intake.py, then run
`python3 -B -m backend.intake "$KIT"`. Preserve native scores separately.

## Automated comparison after scoring

From the repository root, use Python 3.12. Keep the directory and output private.
Set KIT to the folder above and PIN to the fingerprint saved before running.
Only use normalized boolean outcomes when they preserve the native meaning.
Preserve original scores and logs separately.

    python3 -B -m unittest discover -s integration/track03
    python3 -B -m tools.compare_runs "$KIT" --expect "$PIN"

The command uses the existing local manifest contract. It compares by case ID
and checks family and critical labels. It emits aggregate counts, hashes and
a decision. Exit 0 means a positive gain with zero losses is ready for human
review. Exit 1 blocks a regression or lack of improvement. Exit 2 means input
validation failed. No exit status triggers export, promotion or submission.

A pin detects changes to the four original inputs. It cannot confirm that the
scorer was actually run, the complete case set was provided, or the proposed
change was allowed by the organizers. Check the allowed list against published
rules, capture identical budgets and model settings, and compare the case
roster against the actual kit. Never tune against hidden outcomes.
