# DARWIN · demonstration and submission draft

[Open the recorded Qwen study](https://darwin-agent-lab.amplify.app/#/lab/models) or [run a public experiment](https://darwin-agent-lab.amplify.app/#/lab/experiments). Both are key-free. The live tasks use deterministic scoring. The Qwen results are recordings. If the API fails, use the recordings and disclose the interruption.

## Project description

Engineering teams need to know whether an updated agent will break existing workflows. DARWIN inspects real Python interfaces, measures a model's current mistakes and searches for better instructions and output settings. It tests small changes to the input, tracks regressions and checks separate function families before recommending a release. Our internal Qwen experiment gained nine correct development answers and three reserved answers. DARWIN withheld the candidate because it broke a working case and missed a required keyword. Judges can inspect the evidence without a private key and run a separate deterministic experiment live.

**PS02 · Track 03.** The project addresses interface changes and reliability in engineering workflows. Comparison to the challenge starter remains pending. Update this draft with verified practice results and the pre-December 15 disclosure before submission.

## How it handles hallucinations

A plausible answer can omit a required parameter. DARWIN compares each prediction with a label derived from Python's runtime signature, then checks controlled input edits against a second syntax-based oracle. It records missing and extra arguments, protects critical cases and blocks runnable export when checks fail. The model cannot change its labels, issue commands, or execute the code it suggests. A passing check only covers the evaluated cases.

## 60-second pitch

Would you ship an AI update that fixed ten mistakes but broke a working caller? We faced that choice in DARWIN. Our agent had to read Python signatures and say which parameters were required. A stronger prompt and structured output took it from six to fifteen correct answers out of eighteen. Then we added one mandatory keyword. The answer stayed exactly the same. DARWIN caught that failure, identified a separate regression, and blocked release. You can open the evidence, see what each policy answered, and remove either change to check how much it helped. We used Future AGI’s local evaluator to check the responses and retained the failed experiments too. These are internal measurements. What we want developers to take away is a practical question they can answer before a release. Which working behavior would this update put at risk?

## Demo script · target 2 minutes 45 seconds

| Time | Screen and action | Narration |
|---|---|---|
| 0–15 s | Open Model runs with the failed twin visible | “Our coding agent improved its score by fifty percentage points. Here is why we refused to ship it.” |
| 15–35 s | Select the required twin and compare both signatures | “Originally the caller supplied a policy. This small edit makes revision mandatory too. The agent still reports only policy. A caller following that advice would fail.” |
| 35–55 s | Switch to Development and select statistics/quantiles | “We repaired ten cases but broke one that used to work. An average hides that loss. This view preserves the exact expected and actual answers.” |
| 55–75 s | Open mutation history, then Which change helped | “DARWIN tried structured names and a rule for defaults. Remove either one and we drop from fifteen to eleven passes. That gives us a clue about the interaction.” |
| 75–95 s | Show Reserved, then six strategies | “The original solved none of seven reserved cases. Our candidate solved three. Memory did not improve the score here. Removing twins hid the failing probe.” |
| 95–115 s | Open Evaluation record and the evidence archive | “Future AGI Equals checked 1,017 captured responses. This local replay trace records decisions and checks. Our pilot failed, so we added a structured response option and tested again.” |
| 115–140 s | Open Experiments, run synthetic approvals, inspect lineage | “This second experiment runs live without a model key. It demonstrates ancestry and release decisions on controlled inputs. It is separate from the recorded language model results.” |
| 140–165 s | Return to Model runs, save the study | “The runnable agent stays blocked. You can inspect the cases, repeat the analysis and challenge our decision. These are our own engineering benchmarks.” |

Record only public screens. Warm the service before recording. If genuine organizer results and hosted trace screenshots become available, replace part of the lab segment with those results and stay below three minutes.

## Twenty technical questions

1. **Why optimize a model if Python can solve this directly?** Use Python in production for this narrow task. Its exact answer makes it a useful independent instrument for measuring model behavior.
2. **Have you beaten the organizer?** No official starter or practice harness was available. The internal comparison cannot establish that.
3. **Was the baseline weakened?** The original signature instruction and inference settings were preserved. All additional hints are listed in the study.
4. **What changes are allowed?** Internal experiments use explicit prompt fragments, a verification switch and a structured response contract. Official permissions remain unknown.
5. **What is the key innovation?** A small input intervention tests behavior while removing a policy setting tests the proposed repair. Their evidence appears beside the release decision.
6. **Where does truth come from?** Python inspection labels trusted callables. A syntax parser checks labels and variations without executing generated code.
7. **How do you prevent leakage?** Families are separated before optimization. Only development errors enter search, and all seeds choose policies before reserved scoring.
8. **Is the holdout untouched by humans?** The original seven cases were known from earlier work. A follow-up introduced eight other functions in four different modules.
9. **How much did memory help?** No score advantage appeared in the first comparison. In the separate matched replay, cross-family ranking performed worse than shuffling. We did not deploy that ranking.
10. **Why pay for twins?** A changed keyword exposed a failure missed by ordinary scores. The main comparison spent 72 logical requests across three seeds on this check.
11. **Are the ablations equally expensive?** They share ceilings and use identical response records where possible. Actual usage varies with early exits and disabled stages.
12. **Do three seeds establish significance?** No. Temperature-zero agreement is repeatability on a small suite. A broader sample is needed to estimate uncertainty.
13. **How do you decide when to stop?** Screen critical inputs first. Stop when a candidate cannot beat the elite, loses a critical case, or the search stalls.
14. **Can a higher score override a regression?** A provisional leader can have noncritical losses. Export gates evaluate the losses separately and block release.
15. **Is attribution causal?** A single-removal contrast measures dependence in this configuration. It does not establish a universal contribution.
16. **What happens after a crash?** A stale hosted job is marked failed after inactivity. The worker restarts without resubmitting old inference calls.
17. **How do you avoid duplicate spend?** An advisory lock guards job creation, active jobs block new submissions and rate limits bound starts. No automatic provider retries occur.
18. **Where is Future AGI used?** The local Equals metric validates answers and FITracer records both replay and separate local inference spans. Hosted observability is pending.
19. **What protects workspace data?** The private API checks access and CSRF. Public studies use separate packaged data. Database archives should stay encrypted and private.
20. **What would change for enterprise use?** Add per-user authorization, durable independent workers, monitored recovery, repository-specific validation, broader blinded tests and human approval for deployment.

## Recording update

Replace seconds 95–115 with **Can a Python checker catch the mistake?** Show a required keyword missed by the local model. Scroll to the direct caller in backend/audit.py. Say “A Python checker catches this mistake without needing a model. Here is the actual caller that would fail if we introduced a required keyword. We can trace each inference and its evaluation locally. The official baseline comparison remains pending.” Keep the original video within 165 seconds. Capture only public pages at 1440×960. Never record the workspace connection, provider dashboards containing keys or private history.

Disclose that the owner reports no DARWIN work before December 15. Demonstrate the current negative transfer result if asked about memory. Use the exact counts from BENCHMARK.md. A private recording and owner approval are still required before sharing.
