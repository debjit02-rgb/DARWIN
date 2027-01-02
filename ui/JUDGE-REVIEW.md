# Judge Mode review

Start from the public frontend at 894e6efbdbd18669e9a08feb4cf1ff5769e88c2c. Review against deploy/darwin-public. No production changes. The separate [repair evaluation](https://github.com/debjit02-rgb/DARWIN/blob/e70aced28099502b65a126709c3511909ea5fef6/REPAIR-REVIEW.md) targets the frozen engine, not this website.

## Walkthrough

- From the homepage choose Start Judge Mode, or open #/judge. Read each scene for about nine seconds. The decision appears at 36 seconds and stays visible. Pause or step directly through the numbered sequence. Manual navigation pauses playback. Reduced motion starts paused.
- Seed 11 of the recorded internal Qwen study supplies every example. Start at 6/18. Inspect the extra defaults in evolve. Structured names and a defaults rule deliver 15/18. Inspect the lost data parameter in quantiles. The 3/7 reserved result and 11/12 twins cannot override a regression. Keep the original. This is a recorded walkthrough with no inference requests.
- Compare costs opens #/lab/efficiency. Inspect the recorded answers opens #/lab/models. The synthetic replay remains at #/demo. Existing laboratory paths remain valid, grouped under Overview, Experiments, Analysis and Research & Evidence. Private Render access on Amplify is under Developer settings.
## Recorded evidence v1

The bundled report comes from backend.public_report.REPORT at [a930bf3](https://github.com/debjit02-rgb/DARWIN/blob/a930bf3abf884ac87c068e40dcace8abcf6d1d69/EVIDENCE-API.md). No API request is made by default. Only after deployment and origin verification, opt in with data-evidence="v1" on the packaged Amplify html element. The client sends a simple GET with credentials omitted to /evidence/v1 on the configured public API. Non-OK status, timeout, malformed replies and differences from the pinned snapshot leave the bundle active. Regenerate the snapshot following EVIDENCE-API.md and review the walkthrough before adopting future revisions.

- Judge Mode uses the DARWIN seed-11 scores and historical decision. The matching study.json supplies examples and twin results omitted by v1.
- Compare the six strategies within each seed and split. Efficiency measures 100 × (candidate correct − baseline correct) / logical calls. Whole-trial ledger costs charge reused work. The public prompt comparisons and zero-new-call budget replay have separate views. Negative savings indicate extra work.
- The separate repair comparison remains at e70aced28099502b65a126709c3511909ea5fef6. It uses development appearances over two seeds and selected losses on both splits.
- #/lab/evidence separates two hosted synthetic Equals controls from deterministic local demonstrations. Case mismatch is the expected negative control. Receipt IDs are historical. Expand sources for pinned GitHub files and SHA-256 hashes. No private API, live dashboard or official score is involved.

## Verification

Use Node 24 from the repository root.

```sh
npm ci --prefix ui --include=dev
npm test --prefix ui
npm run build --prefix ui
DARWIN_PUBLIC_API=https://darwin-agent-api.vercel.app node tools/amplify.mjs
python3 -m http.server 5298 --bind 127.0.0.1 --directory ui/dist
```

Open http://127.0.0.1:5298/#/judge. The QA-only branch qa/judge-layout contains the browser test and temporary workflow. It is separate from the review branch. Do not merge QA files. Browser checks use packaged data. They do not submit experiments or contact private services.

[Browser checks](https://github.com/debjit02-rgb/DARWIN/actions/runs/53330435651) passed on the same UI sources in the QA branch. All 22 tests, TypeScript, Vite and Amplify packaging passed. Chromium checked 1440×900 desktop and 390×844 mobile emulation, the judge walkthrough, all seeds and splits, controls, repair, domains, replay, legacy routes, reduced motion and absence of public evidence or inference requests. [32 screenshots](https://github.com/debjit02-rgb/DARWIN/actions/runs/53330435651/artifacts/18478168319) are subject to Actions retention. The future network path was tested with mocked responses only. The Mac disconnected before the push. The remote frontend/judge-mode-review branch is authoritative.
