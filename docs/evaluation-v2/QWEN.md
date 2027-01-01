# January 1 blind study | independent, diagnostic only

The [sealed commitment](../../research/v2/commitment.sha256) predates the freeze. [Engine](https://github.com/debjit02-rgb/DARWIN/tree/af27ecf82b04ffd137cd24d416bd518b81f73b1d) and [policy](https://github.com/debjit02-rgb/DARWIN/blob/abc18467816f8611f16a7c6703e9160a8c3a509d/docs/evaluation/qwen-candidate.json) were checked against [file hashes](../../evaluation_v2/cpu-lock.json). No policy search or production changes. Earlier Qwen 2.5 results use different weights, tasks and settings and should not serve as this study's baseline.

## Protocol

The supplied freeze supersedes the earlier proposed two-seed worker protocol. Both arms used Qwen3 0.6B, the supplied JSON grammar and typed prompts, seed 42, temperature zero, thinking off, 2,048 context and 42 output tokens. We retained the candidate instruction to include bound receivers even though it conflicts with the typed prompt. The same local node-llama-cpp 3.22.5 CPU runner handled both arms with four threads. One synthetic baseline warm-up was excluded. We alternated order within each pair. The engine received only question text and system instructions. Scoring was a separate process. No syntactic correction of model answers. Invalid structured responses count as failures.

All 180 cases carry equal weight. The 60 independent source signatures each have two related edits. Intervals resample whole triplets 5,000 times with pairing preserved, measuring case variation conditional on this single seed. They cannot establish repeatability across seeds or unseen repositories. Generalization slices in [the report](../../research/v2/qwen.json) give correct and total. The 24 caller compatibility scenarios are scored separately with deterministic code.

The optional fallback reuses the matched baseline only when the decoded candidate is exactly `(none)`. We cross-check every replay against both choose and predict. All triggered calls count, including unchanged decisions. Reported input is full prompt token count before cache savings and output is generated content tokens observed by callback. Elapsed time covers IPC, generation and decoding with a warm worker. Fallback elapsed time sums paired measurements and is an estimate for lazy execution. The fallback required no third physical run. Exact timing will vary.

## Reproduction

Public accounting and offline export tests use Python 3.12 and evaluation/requirements.txt.

```sh
python -B -m unittest discover -s evaluation_v2 -v
python -B -m integration.futureagi.blind_summary
```

Private rerun from the repository root requires the original sealed.json in a new private directory D, the exact Ollama GGUF blob as model.gguf and the two Git objects available locally. Keep raw responses and answers private. No keys required.

```sh
umask 077
mkdir -p "$D/cpu/backend"
engine=af27ecf82b04ffd137cd24d416bd518b81f73b1d
policy=abc18467816f8611f16a7c6703e9160a8c3a509d
for f in engine paired provider suite contracts; do
  git show "$engine:backend/$f.py" > "$D/cpu/backend/$f.py"
done
git show "$engine:tools/cpu.mjs" > "$D/cpu/cpu.mjs"
git show "$policy:docs/evaluation/qwen-candidate.json" > "$D/cpu/qwen-candidate.json"
cp "$D/model.gguf" "$D/cpu/model.gguf"
npm install --prefix "$D/cpu" --ignore-scripts node-llama-cpp@3.22.5
(cd "$D/cpu" && node_modules/.bin/node-llama-cpp source download --gpu false --nu)
python -B evaluation_v2/blind.py split "$D"
python -B evaluation_v2/blind.py infer "$D/cpu"
python -B evaluation_v2/score_cpu.py "$D" > "$D/results.json"
```

Use a C++ toolchain, CMake and Ninja for the CPU build. Tested on Apple arm64, Node 26.7.0. The worker adds a token callback and timing around the pinned generation call. The startup log reported a token-type override for a control-looking token and unavailable swap statistics. No model file was edited. With approved free capacity and private credentials, add --hosted to the aggregate export command and set DARWIN_FI_FREE_CONFIRMED=yes. The dashboard stores scores as custom span attributes, with no uploaded holdout content.

## Findings and decision

| Arm | Correct | Accuracy | Fixes | Lost | Input + output tokens | Calls | Elapsed | Median |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Baseline | 9/180 | 5.00% | 0 | 0 | 17,908 + 1,910 | 180 | 49.12 s | 269 ms |
| Frozen candidate | 33/180 | 18.33% | 28 | 4 | 25,648 + 2,846 | 180 | 64.45 s | 350 ms |
| Optional fallback replay | 33/180 | 18.33% | 28 | 4 | 25,648 + 2,846 | 180 | 64.45 s | 350 ms |

Keep this candidate diagnostic only. The paired gain was 13.33 percentage points (95% interval +6.67 to +20.56). The candidate cost 8,676 more tokens (+43.8%) and 15.33 additional seconds (+31.2%). Invalid responses rose from three to five. All four losses were bound methods, consistent with a receiver instruction conflict but insufficient to prove causality. Four of nine baseline successes were lost (44.44%). Bound accuracy went from 5/90 to 11/90, ordinary functions from 4/90 to 22/90. Real API variants rose from 9/144 to 30/144. Adversarial accuracy rose from 0/36 to 3/36. The deterministic binding check passed 24/24 separately.

The candidate never returned the empty sentinel, so fallback added zero calls, tokens or corrections. No evidence here measures what happens when it actually fires. Future development should test receiver handling on development data and reserve a new holdout for the next freeze.

Verified January 1 in [Future AGI Observe](https://app.futureagi.com/dashboard/observe/30e4648a-2236-4ef4-a645-b7ec2d5ccce1/llm-tracing?tab=traces), trace blind.qwen3.jan1, ID 8c621477-a319-428a-9052-7603984a14c7. Matched all three hit, regression and call counts. Inspect eval.* attributes for measured inference cost. Dashboard default duration and token fields describe the summary export. These local scores are independent of the organizer's hidden test.
