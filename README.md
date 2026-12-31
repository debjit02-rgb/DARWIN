# DARWIN

**Integrated build** · [Start Django, PostgreSQL and the React lab](DEPLOY.md). The Model runs screen separates recorded evidence from private live inference.

**Change the agent. Challenge the fix. Keep what survives.**

Future AGI Hacks · Problem 02, Engineering at enterprise scale · Track 03, Beat our agent

[Official challenge](https://spaces.geekroom.co.in/hackathons/future-agi-hacks) · [Participant guide](https://spaces.geekroom.co.in/images/programs/future-agi-hacks/participant-guide.pdf)

DARWIN is an experiment runner for developers improving an existing AI agent. It answers a practical question before a change ships. Did the agent learn to follow the rule, or did it just get better at the examples we showed it?

**Status** · Local search and reporting work on synthetic fixtures. Future AGI's local Equals metric has been tested. The Track 03 starter, practice suite, official scoring and hosted tracing are still pending. No competition scores are claimed.

## Render deployment

The free web service in [render.yaml](render.yaml) hosts both the interface and the two built-in exact-match tasks. The same-origin API uses Render's automatic `RENDER_EXTERNAL_HOSTNAME` and `PORT` settings. No keys or databases are required. The shared demo worker allows 90 runs per minute. Recordings remain available in the loaded page if a run fails.

Render installs [requirements.txt](requirements.txt) and runs the Python tests before starting Gunicorn. The health check is `/healthz`. The server uses the committed HTML bundle, so rebuild it after frontend changes. The public server does not expose the classic workbench or optional Future AGI scorer. Use the local instructions below for those features.

## Interactive lab

The included **DARWIN.html** is the compiled application. Open it directly for six recorded searches and the 90-second synthetic Twin Test. For new local runs, use the Python server from the extracted project directory.

```sh
python3 -m unittest darwin evolve workbench test_lab
python3 workbench.py
```

Open [DARWIN](http://127.0.0.1:8765/), [the walkthrough](http://127.0.0.1:8765/#/demo) or [Experiments](http://127.0.0.1:8765/#/lab/experiments). Stop with Control+C. The previous workbench remains at [/classic](http://127.0.0.1:8765/classic). Keep the numeric loopback address for same-origin requests.

Use Python 3.12 or later with standard library sources available. No environment variables, API keys, Node runtime or dependencies are required to run the included build with Exact match. For optional local Equals, use the virtual environment below and restart the server. Do not put keys or private test inputs in the client.

Choose Synthetic approvals or Python signatures. Each supports a prediction limit of 64, 128 or 256. The command palette opens with ⌘ K or Ctrl K. Run history is session-only. The lab exports a full JSON report and a policy configuration under Champion. See [HANDOFF.md](HANDOFF.md) for the verification record, architecture, scope and limitations.

### Rebuild from source

For development use Node 22.13+ and npm. From the project root, run the following. The distribution already includes the output. The build recalculates recordings and timestamps, so the resulting file changes between builds.

```sh
cd ui
npm install
cd ..
python3 build.py
cd ui
npm test
cd ..
python3 -m unittest darwin evolve workbench test_lab
python3 workbench.py
```

The frontend uses hash routes, native scrolling and SVG. The Python packaging step provides the recorded data. Run the packaged application through workbench.py after editing. The raw Vite template alone has no recordings. The API accepts POST /run with JSON fields task (release or source), limit (64, 128 or 256) and use_fi (boolean). Only the supplied tasks are callable from the browser.

### Screenshots

[Desktop](screenshots/DARWIN-Desktop.jpg) · [Phone](screenshots/DARWIN-Mobile.jpg) · [Orbit](screenshots/DARWIN-Orbit.jpg) · [Lab](screenshots/DARWIN-Laboratory.jpg)

## Quick start · Experiment runner

Use Python 3.12 for the tested setup. Run from the repository root after cloning. The standard path needs no dependencies or keys.

```sh
python3 -m unittest darwin evolve
python3 evolve.py --budget 256 --out ../darwin-run-01
open ../darwin-run-01/index.html
```

On Linux or Windows, open the HTML file in your browser. Use a new directory for each run. Keep private data and run reports outside Git. The report compares every candidate with the baseline. Expand a row to see wins, losses and critical regressions. The other files are run.json (comparison evidence) and policy.json (selected flags only, requires the same adapter).

### Future AGI local evaluation

```sh
python3 -m venv ../darwin-env
source ../darwin-env/bin/activate
python3 -m pip install agent-learning-kit==0.3.9
python3 evolve.py --fi --out ../darwin-fi-01
```

The optional scorer runs the SDK's case-sensitive Equals metric locally. This validates the scoring path for deterministic string outputs. It does not measure hallucinations or call an official benchmark.

### Measured synthetic example

| Split | Original | Selected |
| --- | ---: | ---: |
| Development | 6/12 | 12/12 |
| Reserved | 4/8 | 8/8 |

The search used 208 prediction calls, including two reserved passes. It chose identity normalisation, unique approvals and author exclusion. Disabling health checks introduced critical regressions. These cases share a hand-written policy, so the results demonstrate the mechanics only. Re-running after inspecting reserved outcomes makes that split unsuitable for independent validation.

### Connect a deterministic adapter

Create a trusted Python module, e.g. local_agent.py, with these exports.

```python
from evolve import Case

GENES = ("strip",)
CASES = (
    Case("space", "format", {"value": " yes "}, "yes"),
    Case("clean", "format", {"value": "no"}, "no", critical=True),
    Case("newline", "separate", {"value": "ok\n"}, "ok", reserved=True),
)

def predict(inputs, flags):
    text = inputs["value"]
    return text.strip() if "strip" in flags else text
```

Run `python3 evolve.py --adapter local_agent --budget 6`. The empty flag set defines the baseline. The search adds one flag per child, expands eligible parents first and never uses reserved scores to pick a policy. A budget limits prediction calls only. Agent code runs in the same Python process and must be trusted. Rollback compares already tested configurations and marks missing comparisons untested. Use a dedicated official adapter once the starter contract is available.

## Original seven-case demo

Use Python 3.10+ with no API keys or dependencies.

```sh
git clone https://github.com/debjit02-rgb/DARWIN.git
cd DARWIN
python3 darwin.py --test
python3 darwin.py
python3 darwin.py --json
```

The offline example evaluates a fictional release policy. A deployment needs two distinct approvals and green checks. One approval repeated twice must count once. The demo uses deterministic policy functions so the comparison logic can be checked without a model. It does not train weights or call a hosted agent.

## Signature experiment | The Twin Test

A developer selects a failed case and marks the fact that controls the decision. DARWIN builds a family of related cases, each with a verified expected answer.

| Case | Evidence | Expected |
| --- | --- | --- |
| Original | Ana and Bo approve, checks pass | Release |
| Same meaning | Reverse the approvals and add a duplicate | Release |
| Changed meaning | Replace Bo with a second approval from Ana | Hold |
| Independent veto | Keep both approvals but fail a check | Hold |

An agent that always says hold can look safe. An agent that counts rows can look competent. Neither passes this family. A family earns full credit only when every member is correct. For free-text tasks, define the expected relation and validate the labels before scoring. Reject ambiguous generated cases.

## What makes a change worth keeping?

1. **Regression ledger.** Match cases by ID. Show wins and losses separately, even when the average improves. Treat a missing result as an incomplete run.
2. **Blind family split.** Keep all variants of one source case together. Reserve entire task families for final local evaluation. Never feed those results back into search. These are separate from the judges' hidden tests.
3. **Mutation rollback.** Remove one change at a time from the leading configuration. Keep a simpler version when it preserves the gains across repeated comparisons.
4. **Failure memory.** Turn a verified development failure into a permanent regression test. Store the expected behaviour and evidence, never the answer inside the runtime agent.
5. **Budget-aware search.** Screen candidates on cheap development cases. Spend repeat runs on close contenders. Log calls, latency and cost. Stop at a configured cap.
6. **Champion export.** Freeze a versioned agent patch and evaluation manifest. The submitted agent runs without the optimiser or access to test labels.

The runner implements paired checks, family isolation, a regression ledger, bounded search and rollback comparisons. Automated proposal generation, durable failure memory and standalone agent export remain planned.

## Product workflow

| Workspace | Developer action | Output |
| --- | --- | --- |
| Baseline | Import the supplied agent and run practice tests unchanged | Reproducible reference run |
| Failure inbox | Examine failed behaviour and supporting evidence | Validated failure families |
| Experiment lab | Change one permitted behaviour, such as retry handling | Candidate with a parent version |
| Twin inspector | Compare original, equivalent and decision-changing inputs | Exact evidence of brittle behaviour |
| Release review | Inspect regressions, repeatability and resource use | Accept, reject or investigate |
| Export | Freeze the winner and reproduce from a clean checkout | Runnable agent and report |

## Engineering design

- **Offline controller** · Python orchestrates baseline, candidate generation, evaluation, selection and export. Start with hand-authored changes. Add automatic proposal generation only after baseline reproduction.
- **Runtime adapter** · Preserve the supplied entry point, model restrictions, tool contracts and output schema. Allow only changes explicitly permitted by the challenge.
- **Evaluation adapter** · Run the official practice suite through Future AGI evals. Store case-level outcomes and evaluator versions. The official metric takes priority. Twin scores are local diagnostics.
- **Experiment store** · SQLite for runs, parent IDs, patch hashes, evaluator versions, seeds where supported, timing, costs and redacted evidence. Keep labels outside the agent process.
- **Review UI** · The loopback Python workbench serves the React lab. A production service and persistent experiment store remain planned.

### Selection policy

Compare on identical inputs under the same tool and model settings. Reject incomplete runs and critical regressions. Rank eligible candidates by official development performance. Use family consistency and measured cost to break close ties. Repeat stochastic trials and report sample counts and variability. If evidence is inconclusive, keep the baseline. A local win cannot guarantee a hidden-test win.

## Build schedule · IST

| Date | Deliverable |
| --- | --- |
| 31 Dec | Verify registration, obtain official materials, confirm allowed changes and reproduce baseline |
| 1 Jan | Wire Future AGI evals, define failure categories and freeze the family split |
| 2 Jan | Implement the first targeted repair and validated twins |
| 3 Jan | Add candidate search, regression checks and budget limits |
| 4 Jan | Run rollback experiments and repeat close comparisons |
| 5 Jan | Build the evidence view and test clean installation |
| 6 Jan | Freeze the candidate, run the reserved suite once and record the demo |
| 7 Jan | Verify public checkout, submit on Spaces by 8 PM IST and retain the receipt |

Official submission deadline is 7 January 2027 at 11:59 PM IST. The earlier target leaves time for upload issues.

## Demo script · 90 seconds

1. **0–20s** · Run the unchanged starter on a real practice failure.
2. **20–45s** · Show a plausible fix passing the original but failing a twin.
3. **45–70s** · Compare a targeted repair against the baseline. Show any lost cases alongside wins.
4. **70–90s** · Display measured Future AGI results, limitations and the exact command to run the exported agent.

## Release checklist

- Confirm starter distribution rights, permitted modifications, submission format, timeouts and evaluation budget before importing code.
- Keep credentials, raw private traces and restricted datasets out of Git. Document required environment variable names only.
- Disclose any work predating 15 December. Do not hard-code answers, infer hidden labels or bypass the evaluator.
- Publish setup instructions, a reproducible baseline comparison, limitations and the final agent entry point. Verify all dashboard requirements before submission.

