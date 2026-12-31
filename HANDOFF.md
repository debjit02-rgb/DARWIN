# DARWIN frontend handoff

**Start here.** In the extracted DARWIN folder run `python3 workbench.py` and open [the local app](http://127.0.0.1:8765/). Use Python 3.12 or newer with standard library sources. Exact match needs no keys or extra packages. Stop with Control+C. Opening DARWIN.html directly provides a replay edition. Use the Python server to make new measurements.

## Review path

1. Run Demo plays the 90-second synthetic walkthrough. Pause to change a twin. Compare Duplicate with Veto while testing Drops Veto. A score of 6/7 masks the newly broken veto. Distinct and Green gets 7/7.
2. Launch Lab opens the separate bounded search. Under Experiments, select Synthetic approvals, 256 and Exact match. Run it, then inspect V10. It beats V00 on total passes but fails both mandatory checks. The ledger identifies the first failing ancestor on each path.
3. Inspect V08 in Lineage. Compare its three flags with the parent. Champion shows the reserved comparison and the effect of removing each flag. Download the report and flags together. Policy JSON requires the corresponding adapter.
4. Switch to Python signatures with 64 calls to see a smaller search. The measured result depends on installed Python sources. Six packaged runs remain available after refresh. New runs are held in memory until refresh.

## What changed

The project began from the 31 December handoff. Its Python sources matched GitHub main at 9dca607 apart from a trailing blank line in darwin.py.

| Area | Files and behavior |
| --- | --- |
| Controller | workbench.py still binds only to 127.0.0.1. It serves the bundled app at / and preserves /classic. POST /run accepts the original allowlisted arguments. The response adds per-candidate development answers and prediction timing, run timing, runtime version, gene names and case metadata. No Python source is sent. |
| Evaluation | darwin.py and evolve.py are unchanged. The original demo and the search use different cases. Generation is ancestry depth. The chart follows evaluation order, which can revisit earlier generations. |
| Interface | ui/src/main.tsx handles hash routing, session history and commands. Landing, Orbit, Experiments, Lineage and Analysis contain the views. model.ts defines the API and evidence helpers. style.css holds the visual system. Geist and Geist Mono are bundled under the SIL Open Font License. |
| Packaging | build.py compiles the React and TypeScript sources using Vite, executes the fixtures and embeds assets, licenses and recordings in DARWIN.html. The HTML is the runtime served by Python. Rebuild after source changes. |
| Verification | test_lab.py, ui/tests/model.mjs and screenshots/ cover the API, evidence transformations and selected Chrome views. README.md covers setup and commands. |

## Verification and limits

- Python 3.14.3 passed 20 tests, including the original 15. Node 26.7 passed eight tests. Strict TypeScript, production build and Prettier checks passed. No dedicated lint configuration was supplied.
- Chrome rendered the landing page and overview at 360, 390, 430, 768, 1024, 1280, 1440 and 1920 CSS pixels without document overflow. All twelve lab views were opened on desktop and at 390. Checks included local exact-match runs, empty results, keyboard navigation, replay steps, veto evidence, genome preview, lineage filtering and zoom, regression sorting, autopsy and both champion downloads. No console errors were observed during these checks. The primary reference was inspected on desktop and mobile. The screenshots show the landing page, expanded orbit, mobile hero and recorded dashboard.
- The downloadable HTML was exercised through the Python server. Direct file navigation was unavailable to browser automation. API error paths were tested in memory. No physical mobile devices, Lighthouse scores, sustained frame rates, full assistive technology audit or exhaustive interaction matrix were verified. Registry access was unavailable, so the build used cached packages. A clean online npm install remains unverified.
- The Future AGI SDK was not installed in this runtime. The included historical evidence is for local Equals only. No official agent, practice suite, hosted traces or official results are included. No visitor interaction launches a paid evaluation.
- The server returns complete runs. Playback and pause operate on evidence. There is no live stream, cancellation, durable history, editable production agent, automatic learning, standalone champion binary, or token and monetary accounting. The inspector previews tested flag sets. Rollbacks compare previously evaluated subsets. Missing subsets remain untested.

## Next integration

Obtain the official starter, practice suite and permitted changes. Run the unchanged baseline first. Add a trusted adapter behind the existing allowlist and validate split isolation and scoring before exposing it in the lab. Keep restricted data outside the generated HTML. Reassess generalization on new, uninspected families before making any performance claim.
