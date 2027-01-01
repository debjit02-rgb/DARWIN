# DARWIN | What changed, what failed, what remains untested

January 1, 2027 • Independent internal evidence • Track 03, PS02

## What judges can verify now

The public study asks which arguments a Python caller must supply. For each seed, six strategies searched development examples before any of the 108 evaluation questions were generated. Each had a ceiling of 136 logical development requests. All took exactly 108 test questions per seed. We replayed the [public responses](../../research/responses.csv) and verified every strategy against the [original report](../../research/independent.json). These are **v1 results**. The improved engine has no v2 score yet.

| Frozen strategy | Hits /216 | Accuracy | Lost prior hits | Test tokens | Median latency |
|---|---:|---:|---:|---:|---:|
| Original, basic search, random search (each) | 57 | 26.39% | 0 | 18,172 | 353 ms |
| DARWIN, without memory, without twins (each) | 139 | 64.35% | 18 | 23,240 | 713.5 ms |

Three arms kept the original policy. The other three selected the same guidance on defaults and constrained JSON output. Shared identical requests meant 432 physical calls for 1,296 logical observations. Neither ablation establishes a benefit from the removed component. Two seeds at zero temperature give limited evidence about variability.

DARWIN fixed 100 errors but lost 18 of 57 correct answers (31.58%). The same nine cases regressed twice. The net gain was 37.96 percentage points, with a paired 95% bootstrap interval of +22.22 to +53.70 points across 36 roots. Real-module hits rose from 44/144 to 96/144. Stress hits rose from 13/72 to 43/72. This task does not measure general software engineering. The syntax parser on its own solved all 108 signatures.

## A failure we can explain

In a fresh diagnostic on public Requests code, Qwen returned an empty argument list for the ordinary function `super_len(o: Any)`. The annotation does not make the argument optional. A syntax check restored `o`. Across the selected family the raw policy scored 1/3 and the tool-assisted path 3/3. This is a targeted repair in the diagnostic only. It provides no evidence of retraining or a deployed engine fix.

[Local Future AGI record](../../research/v2/local.json) • replay trace `4505c7acec2b492193860efcb8763d6a` • first diagnostic trace `007fe2f44f164994980716960a3ea0c5`. The SDK recorded seven experiment spans and three five-span diagnostic traces. On January 1 we verified four [hosted Observe traces](../../research/v2/hosted.json) in the dashboard and captured the diagnostic and comparison views in the working session. The dashboard displays local Equals results as span attributes. Separate hosted experiment ingestion remains unverified. The [participant guide](https://spaces.geekroom.co.in/images/programs/future-agi-hacks/participant-guide.pdf) pp. 6 and 8 requests a full run, small-set scores, a resulting fix and screenshots for the possible +10 bonus. No bonus claimed.

## Three-minute demo

| Time | Show | Explain |
|---|---|---|
| 0–20 s | A Python caller and the missing argument | An optional-looking annotation led to a broken call. |
| 20–45 s | The policy freeze and the dated SHA commitment | Training and evaluation are separate. Show only public examples. |
| 45–80 s | The public comparison table | Explain both the gain and the 18 losses. Point out the tied ablations. |
| 80–120 s | Trace tree and Equals scores | Follow policy selection, Qwen, the binding check and the corrected answer. Show hosted captures only after checking their trace IDs. Otherwise label evidence local. |
| 120–150 s | Caller audit | Show a keyword change and a silent binding change. Explain why dynamic unpacking stays unknown. |
| 150–180 s | Reproduction commands and limitations | Separate tool accuracy from model accuracy. Show official scores only after an authorized run. |

## Organizer status

The [existing Discord question](https://discord.com/channels/1445854954798448714/1581749369718186027/1588265163964948512), [participant dashboard](https://spaces.geekroom.co.in/dashboard/future-agi-hacks) and [public program](https://spaces.geekroom.co.in/hackathons/future-agi-hacks) did not identify a downloadable shared starter, practice set or scorer on this check. The dashboard still showed December 23 and 28 pins. No duplicate message sent. Keep January 7 as the planning target despite the January 15 dashboard date. Follow the [official intake checklist](../../integration/track03/README.md) when the kit arrives.

[Reproduction and primary-agent handoff](HANDOFF.md)
