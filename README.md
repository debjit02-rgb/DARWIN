# DARWIN

**Change the agent. Challenge the fix. Keep what survives.**

Future AGI Hacks · Problem 02, Engineering at enterprise scale · Track 03, Beat our agent

[Official challenge](https://spaces.geekroom.co.in/hackathons/future-agi-hacks) · [Participant guide](https://spaces.geekroom.co.in/images/programs/future-agi-hacks/participant-guide.pdf)

DARWIN is an experiment runner for developers improving an existing AI agent. It answers a practical question before a change ships. Did the agent learn to follow the rule, or did it just get better at the examples we showed it?

**Status** · Local prototype with synthetic fixtures. The official starter, practice suite and Future AGI evaluations are pending integration. No competition scores are claimed. The entry will be the improved starter agent, with DARWIN providing the evidence behind its changes.

## Run the prototype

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

The prototype implements the paired checks, regression ledger and a conservative selection rule. The remaining capabilities are planned.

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
- **Review UI** · FastAPI and a small web client. Start with a side-by-side diff, a family score table and a decision log. Defer animations until the agent improves.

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
