# Future AGI Hacks readiness · January 2, 2027

Reviewed the [event page](https://spaces.geekroom.co.in/hackathons/future-agi-hacks), [participant guide](https://spaces.geekroom.co.in/images/programs/future-agi-hacks/participant-guide.pdf) pp. 4–9, registered Spaces dashboard, announcements, submission form, [Evals](https://docs.futureagi.com/docs/agent-learning-kit/evals/) and [traceAI](https://github.com/future-agi/traceAI). The guide links to Evals for Track 03. Its [Omega](https://github.com/future-agi/omega) coding task and release gate examples are problem-statement examples. Neither was identified as the required reference agent.

| Requirement or check | Evidence and remaining action | State |
|---|---|---|
| Team of 1–4, register by Dec 31 | Existing registered dashboard reviewed | Registered |
| Recheck the [submission form](https://spaces.geekroom.co.in/dashboard/future-agi-hacks?tab=submissions) before delivery | Submission is reserved for owner approval | Pending |
| Declare one problem and one track | PS02 Engineering at enterprise scale and Track 03 Beat Our Agent | Prepared |
| PS02 engineering work on a real codebase | Inspects DARWIN and standard library functions, blocks unsafe agent export. No end-to-end pull request or repository merge protection | Partial |
| Start from organizer agent | Access to the reference version and its instructions is missing | Blocked |
| Run provided practice tests, identify failures and generalize | Internal testing works. Organizer data and harness unavailable | Blocked |
| Use Future AGI evals | Local Equals checked the paired study. Official metric mapping unknown | Partial |
| Same hidden tests for all entries | No submissions to hidden evaluator. Scoring formula, model, allowed settings, API and compute limits unverified | Blocked |
| Avoid hard-coded answers | Runtime checks use independent labels and fixed mutation rules. No model-generated code execution | Implemented internally |
| Public runnable repo, problem, setup and stack | README, deployment guide and committed app | Prepared |
| Demo video up to three minutes | Script prepared. Form link fields do not supersede the participant guide | Recording pending |
| Explain hallucination safeguards | README and submission paragraph | Prepared |
| Disclose work before Dec 15 | Owner confirmed no prior DARWIN work | Confirmed |
| Live and presentation links | Live demo available. Form lists presentation as optional | Partial |
| Real value, works live, hallucination handling, agent design | Four equal 25% rubric categories. Show real failure, public run, release veto and search trace | Evidence prepared, no self-awarded score |
| Potential +10 for Future AGI traces and evals | Hosted aggregate tracing and [native Equals sanity checks](https://github.com/debjit02-rgb/DARWIN/blob/7d0da3459508b294399180fd1658c470dd2a31c8/research/v3/native.json) were reported separately from the local study. Still need suitable trace and evaluation screenshots and an on-screen walkthrough | Unclaimed |

## Integration boundary

The signed-in dashboard did not expose a downloadable Track 03 kit in the reviewed areas. Obtain the organizer's exact version, public or authorized dataset, harness and compute rules. Pin their hashes, run the reference unchanged first, map scores to the offline adapter, constrain settings to the actual allowed set, then run all arms under the same budget. Keep private and hidden fixtures out of the repository. No official run can be inferred from this study.

For hosted evidence, open [Future AGI Keys](https://app.futureagi.com/dashboard/keys) as a workspace administrator, create a project-specific key pair, and store FI_API_KEY and FI_SECRET_KEY in an owner-controlled server secret store. See [key management](https://docs.futureagi.com/docs/admin-settings/api-keys). Do not paste keys into chat or public screenshots. The local study deliberately uses an in-memory exporter. Setting keys alone does not send spans. Before any upload, verify free allowance and organizer data policy, connect a hosted exporter, then capture a genuine live trace, evaluation and repair. Hosted datasets and experiment tracking are unverified.

## Recheck and disclosure

Debjit Modak confirmed that no DARWIN code, assets or experiments predate December 15, 2026. The dashboard showed January 15, 2027 at 11:59 PM IST. Keep January 7 as an internal target given the earlier conflicting guidance. The guide lists the four 25% criteria and potential ten-point bonus. The [December 28 qualification document](https://docs.google.com/document/d/138zTq7Bk5HLe766m_JxdIRBIDW2GanSysDEPQUwgbbc/edit) linked by the registered dashboard describes itself as a draft. It names Future AGI evals but supplies no direct starter or practice download. The reviewed organizer emails had no matching kit. Follow the [existing Discord thread](https://discord.com/channels/1445854954798448714/1581749369718186027/1588492911623016554) for the starter revision, practice tests, evaluation command, permitted modifications and resource limits. Do not treat Omega, this repository or a guessed interface as the organizer baseline.

The project now scans actual direct callers under a proposed interface change. This is static analysis of selected Python files. It does not implement general repository-wide symbol resolution or enforce a merge policy. The contract tool remains separate from the competition agent. Use backend.intake only as a provenance preflight. No official benchmark result or prize entitlement is asserted.
