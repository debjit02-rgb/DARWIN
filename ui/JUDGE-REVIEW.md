# Judge Mode review

Start from the public frontend at 894e6efbdbd18669e9a08feb4cf1ff5769e88c2c. Review against deploy/darwin-public. No production changes. The separate [repair evaluation](https://github.com/debjit02-rgb/DARWIN/blob/e70aced28099502b65a126709c3511909ea5fef6/REPAIR-REVIEW.md) targets the frozen engine, not this website.

## Walkthrough

- From the homepage choose Start Judge Mode, or open #/judge. Read each scene for about nine seconds. The decision appears at 36 seconds and stays visible. Pause or step directly through the numbered sequence. Manual navigation pauses playback. Reduced motion starts paused.
- Seed 11 of the recorded internal Qwen study supplies every example. Start at 6/18. Inspect the extra defaults in evolve. Structured names and a defaults rule deliver 15/18. Inspect the lost data parameter in quantiles. The 3/7 reserved result and 11/12 twins cannot override a regression. Keep the original. This is a recorded walkthrough with no inference requests.
- Compare costs opens #/lab/efficiency. Inspect the recorded answers opens #/lab/models. The synthetic replay remains at #/demo. Existing laboratory paths remain valid, grouped under Overview, Experiments, Analysis and Research & Evidence. Private Render access on Amplify is under Developer settings.
- The six-arm chart uses ui/src/study.json verified against evidence/paired.json.gz by ui/tests/study.mjs. The two-arm chart uses the exact public repair summary from evaluation commit e70aced. Keep these datasets separate. Accuracy counts selected development successes across repeated runs. Regression counts are losses against baseline across development and public reserved checks. Cost totals include all recorded calls, including reuse for the older comparison. Efficiency is 100 times net additional correct development appearances divided by calls. It does not imply release eligibility.
- To refresh repair results, first run the offline replay and receipt tests on the evaluation branch. Compare its evidence/repair-review.json to ui/src/repair-review.json byte for byte. Review the fixed case count and narrative before replacing the snapshot.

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

[Successful browser run](https://github.com/debjit02-rgb/DARWIN/actions/runs/53311754565) on Ubuntu 24.04 verified frontend commit 6a5ec59c3b51a44597bcacfa096ce4ec9adf5b0e. All 18 unit tests, TypeScript, Vite and Amplify packaging passed. Chromium checked 1440×900 and 390×844, all five steps and metric views, both datasets, private link placement, all 13 prior lab routes, reduced-motion startup, horizontal overflow and page errors. [22 screenshots](https://github.com/debjit02-rgb/DARWIN/actions/runs/53311754565/artifacts/18470079911) are subject to GitHub artifact retention. Checks used mobile emulation, not a physical device. The initial Ubuntu 26.04 job failed during Playwright installation before browser tests. The Mac disconnected after the initial local build. The remote review commit is authoritative. Avoid pushing the unfinished local frontend/judge-review branch over this one.
