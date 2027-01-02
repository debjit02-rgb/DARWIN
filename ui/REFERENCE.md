# Landing review

Source [Content Architecture](https://www.contentarchitecture.dev/), Chrome at 1470 × 745 and 390 × 844. Observed on January 2. Measurements in CSS pixels. Timing for script-driven effects is approximate. No reference assets included.

| Reference feature | DARWIN implementation | Status |
|---|---|---|
| Textured floating dock, 16 top, 54 high, 30 inner targets, 13.8 Geist Mono | Six rolling anchors, chapter indicator, mobile disclosure, page map | Verified, wider labels |
| Split at 50.55%, 80 gutter, 45.4 / 500 Geist heading, 48 buttons | Canvas rings, two joined button segments and replay | Verified, 44.1 heading |
| Pinned paper receipt and masked rolling number | Scroll through recorded development outcomes | Verified, case-level steps |
| 268-wide copy at x 80, 187, 295 beside sticky ASCII | Ten diagrams, stacked under a sticky illustration on mobile | Adapted, original diagrams |
| Full-window repository, file tree and terminal | Public excerpts, search, recorded commands | Adapted, read-only subset |
| Transitions through character fields | Diagram tracking selection through release review | Adapted, six stages |
| 643 × 362 media, 24 gap, pointer labels | Six linked interactive experiment views | Verified, six previews |
| Perforated charcoal ticket, 58/42 split | Switch policies and compare outcomes | Verified, two states |
| Pinned heading, 73 high rows, initial answer expanded | Numbered accessible questions | Verified, ten questions |
| Circular 448 CTA, glyph edge, paper footer | Laboratory entry, documentation and source | Adapted, original closing |

## Reproduce

From the repository root with Node 24 and the existing public API origin configured, run

```sh
npm ci --prefix ui --include=dev
npm test --prefix ui
npm run build --prefix ui
DARWIN_PUBLIC_API=https://darwin-agent-api.vercel.app node tools/amplify.mjs
```

This produces the Amplify artifact locally. The API checks its allowed origin. For a separate local checkout with the Python dependencies installed, run `python3 build.py` followed by `python3 workbench.py` to exercise both local adapters. That packaging command regenerates DARWIN.html. Keep that generated file out of the review commit.

## Verification and limits

- Chrome responsive widths of 320, 390, 430, 768, 1024, 1440 and 1920 matched the document width. The 390 × 844 review used emulation. No physical device or guaranteed frame rate.
- At 1470 × 745 both docks measured 54 high. DARWIN measured 580 wide against 516 for the reference. Both use a 523-wide hero text column and 46.3 section headings. DARWIN uses its existing 26-ring canvas, native scroll, a progress indicator with command search, original ASCII point clouds and CSS transitions. The reference uses different ring spacing, a miniature view, more projects and different animation timing. Timing and hover coverage were sampled. There is no pixel-equivalence claim.
- Scroll both ways across the ten features, then choose Python in Architecture, open study.json, and run policy. The embedded terminal only reads packaged results. Use the lab for new experiments. The explorer includes two source excerpts and selected study fields.
- Both local Exact match tasks completed at 256. Approvals reached 12/12 development and 8/8 reserved. Python reached 18/18 and 7/7. All six packaged recordings opened. A simulated HTTP 503 exposed the matching recovery button and the recording loaded.
- Model runs showed 6 to 15 of 18, 3 of 7 reserved, 11 of 12 twins and a blocked release. These are internal recorded model results. The gallery uses screenshots from public lab routes.
- 18 frontend and 31 Python checks passed, as did TypeScript, Vite, Amplify packaging and Django's public settings check. The separate private Django suite could not start because local PostgreSQL initialization lacked shared memory permission.
