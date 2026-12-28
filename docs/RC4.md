# Glimmer Workshop 2.0.0-rc.4 · preliminary

December 23, 2026, updated December 25 · Historical source release built on [RC3](RC3.md). See [RC5](RC5.md) for the current preview and [Windows setup](SETUP.md) for installation. Preliminary: measured with Muse-Glimmer on one RTX 4070 Ti, see [the speed test](#speed-test-on-the-4070-ti--december-23-2026) and [the weakest tasks](#weakest-tasks--december-24-2026). Stable signed download: 1.6.3.

**Goal.** Glimmer should get better the more it is used, choose and call tools well, and run as fast as an RTX 4070 Ti (12 GB), 32 GB RAM and an NVMe drive allow. It stays local, uncensored and under the owner's control.

## Plan

### What the evidence says

| Finding | Source | Consequence |
| --- | --- | --- |
| Workshop tools take about 60 to 480 ms on a 300-file project. A model turn takes several seconds. | Profiled for RC4. Turn times from the [Windows runs](WINDOWS-PROMPT-REUSE.md) | Save turns, not tool milliseconds. |
| Reading a 42,000-token prompt took 26 s on the owner's card at the default 512 micro-batch. | [auto-speed.csv](../outputs/auto-speed.csv) | Prompt reading speed is worth tuning. |
| Muse Glimmer 1.5 mixes full attention with a 2,048-token sliding window. Changing text early in a chat can force a full re-read. | Model documentation, llama.cpp reports | Anything learned must arrive at the end of the chat, inside a tool result. Never edit the system prompt or tool list during use. |
| Unsloth Studio hides all tools once their list passes 10% of the window. | Unsloth Studio source, confirmed in a live run | No new tools. Learning works inside the existing ones. |
| Unsloth measured the DFlash drafter at 1.85 to 2.17 times ngram speculation on an RTX 5090. It needs about 1.9 GB beside an 11.1 GB model. | Unsloth Studio source | It does not fit fully on 12 GB. Measure alternatives instead of assuming. |

### Design

1. **Learn from outcomes, not from chats.** Record what each tool call was, whether it worked and what fixed it. Never read or store conversations. The model's weights do not change.
2. **Give a lesson only when it applies.** A hint appears in the tool result it relates to. A hint that does not help stops being shown.
3. **Fix small calling mistakes before they cost a turn.** Accept obvious variants such as `path` for `file`.
4. **Fewer turns.** Edit and run in one call.
5. **Tune the real card.** Measure load options with an agent-like test and let the owner keep the best.
6. **Owner control.** One place to see, delete or switch off everything learned.

### Order of work

1. Outcome log, fix hints, repeat-call warning, argument repair.
2. Remembered test commands and past repairs per project.
3. Finished tasks reused as recipes for similar goals.
4. Edit and run in one call.
5. Speed tuner.
6. Owner screen, tests, Windows checks.

## What is built

### Gets better with use

| What it learns | When it comes back |
| --- | --- |
| The change in arguments that turned a failed tool call into a working one | Added to the same kind of error next time: "This worked before: add start_line (number)." |
| Which commands passed for a project | First in `suggested_checks` when mapping or changing that project |
| The code change or setup step that cleared a specific error | `seen_before` in a later `run_project` result with the same error |
| Goal, steps and a one-line lesson from a finished `track_task` plan | `similar_finished_work` when a plan with a similar goal starts |

- **Retired when wrong.** Each hint counts whether it helped. After it fails twice more than it helps it is no longer shown. Undoing an applied change retires that recipe.
- **Private.** Stored in `outputs/Glimmer-Studio/Learning` on the PC and excluded from Git. It holds tool names, kinds of errors, error lines and commands from project runs, short code excerpts of repairs, and the goals, steps and lessons of finished plans. Conversations are never read. Code excerpts are shown only in the same project. Goals, steps and lessons can appear in another project with a similar goal. Credentials are removed. Lessons containing links are dropped.
- **Yours to control.** **Learning.cmd** shows the failure rate by week, common problems and everything learned. Delete single entries or all of it, or switch learning off.
- **What it is not.** The model's weights do not change. This improves what the model is told at the right moment.

### Calls tools better

- Obvious variants work the first time: `path` for `file`, a plain string where a list is needed, `old_string` and `new_string` in edits, a single edit without a list. Values are never guessed, and two possible meanings stay an error.
- Argument mistakes give one line with the full shape of the call instead of a long validation dump.
- Repeating an identical failed call is pointed out, so the model changes approach instead of looping.

### Faster on a 4070 Ti

- **Edit and test in one call.** `run_project` accepts `edits`. Each round of fixing now takes one model turn instead of two.
- **Stable start of the chat.** A test proves that nothing learned changes the tool list or prompt, which keeps prompt caching effective.
- **Speed test.cmd** measures your card. It reloads the current model with larger prompt batches and different speculation modes, and runs an agent-like test. A setting that looks faster is measured again, in turns with the best one so far. It is kept only if the repeat is at least 4% faster, the gain is larger than normal variation and 400 MiB of graphics memory stays free. It never changes model, context or GPU layers. You decide whether to keep the result.

## Use it

1. [Install the current source candidate](SETUP.md#install-rc5-from-source) or [update a source installation](SETUP.md#update-a-source-installation). Always use the updater from the new download. Copies from before December 24, 2026 replace files you edited.
2. Optional: load your usual model, close other chats and run **Speed test.cmd** in `outputs/Glimmer-Studio`. It usually takes 10 to 30 minutes. On the 4070 Ti profile below it found nothing faster, so it is mainly useful after changing the model or graphics card. Saved settings are not applied by themselves. After loading a model another way, run `& '.\Speed test.cmd' --load-saved` in PowerShell from that folder.
3. Work normally for a week, then open **Learning.cmd** and compare the failure rate by week.

## Tests

`tests/harness_rc4.py` has 28 tests through a real MCP session: call repair and its limits, remembered fixes, retiring bad hints, privacy, project separation, recipes, damage to the learning file, switching off, deletion, cost per call and the tuner on a simulated machine. `tests/harness_proof.py` has 15 for `break_code` and exact CSV answers. Every RC3 and earlier suite also passes.

The [Windows check of `main`](https://github.com/RyuNinja00/Glimmer-Assistant/actions/runs/51899455771) at `ae571e4` passed on December 25, 2026. It includes the speed test fix, the updater change and the December 24 tools.

| Windows check · December 25 | Result |
| --- | --- |
| All 24 suites on Windows Server 2025 | Passed |
| Real Unsloth Studio 2026.12.16 | Glimmer registered with a temporary profile and all 27 tools were found |
| Unsigned launcher | Compiled |

These deeper checks ran on December 23 and were not repeated for the later changes.

| Windows check · December 23 | Result |
| --- | --- |
| Real Unsloth Studio 2026.12.14 | 27 tools registered and listed directly to the model (3,512 tokens). A 1.6.3 installation updated, restored and updated again |
| Speed tuner | Reloaded, measured and restored a model through the real load API. That machine has no graphics card, so its numbers mean nothing for a 4070 Ti |
| Live chat with a small 4B stand-in model | The model found and corrected the sample bug, checked independently. It ran out of time before proving it, on a machine without a graphics card. Earlier runs exposed two harness faults that are now fixed: a run without tests counted as passed, and an unmatched filter looked like an empty file |

### Not tested

- Whether learning helps over weeks of real work. The [benchmark below](#rc4-against-rc3--december-23-2026) showed no clear gain.
- A full chat in the visible Unsloth Studio window.
- A signed RC4 installer, a first source installation on a clean PC, and other graphics cards.

An existing source installation older than RC3 was updated on the owner's PC. All 27 tools connected and a test call worked. The updater of that day replaced five files the owner had edited, which is [now fixed](CAPABILITIES.md#updater-keeps-edited-files--december-24-2026).

### RC4 against RC3 · December 23, 2026

RC3 (`6e32fa9`) and RC4 (`22bd817`) on the owner's PC with the same model and settings as the speed test. Each row is the same 24 hard tasks run four times.

| Version | Passed | Average per task | Tool calls per task |
| --- | --- | --- | --- |
| RC3 | 88 of 96 | 38.0 s | 6.6 |
| RC4, learning reset for each task | 87 of 96 | 38.3 s | 6.9 |
| RC4, learning kept between tasks | 89 of 96 | 36.6 s | 6.5 |

**A tie.** These gaps are small enough to be chance. With learning kept, the four rounds scored 23, 21, 22 and 23 of 24, which is no steady improvement. One failure there was an Unsloth Studio server error. The two weakest tasks are covered [below](#weakest-tasks--december-24-2026).

### Speed test on the 4070 Ti · December 23, 2026

Muse-Glimmer 1.5 30B IQ3_XXS, 49,152 context, 53 GPU layers, q8_0 cache. Eight timings per setting over two loads each, in mixed order. The first timing after each load is included.

| Setting | Writing speed | Typical tool step |
| --- | --- | --- |
| Speculation auto, prompt batch 512 (current) | 50.1 tokens/s | 6.67 s |
| Speculation ngram, which auto also picks | 48.8 tokens/s | 6.82 s |
| Prompt batch 1024 | 42.7 tokens/s | 7.47 s |
| Speculation off | 39.4 tokens/s | 7.94 s |

Nothing beat the current settings. Prompt batch 2048 left too little graphics memory and no drafter is available for this model.

**Fault found and fixed.** The first version timed each setting twice and accepted any 4% difference. It measured auto and ngram 21% apart although both use ngram, so it could recommend a change that does nothing. The tuner now ignores the first round after a load and repeats every apparent gain in turns before keeping it. On the same PC the fixed version kept the current settings. Started with speculation off, it confirmed ngram as 19% faster. `--quick` uses the same rule with a smaller test.

### Weakest tasks · December 24, 2026

RC4 (`7670423`) and this version, same PC, model and settings as the speed test. All 26 tasks in `tests/harness_hard.py` ran twice on each version. The four related tasks ran twice more. The order was mixed.

| Task | RC4 | This version |
| --- | --- | --- |
| Total of filtered CSV rows | 4 of 4, 78.7 s, 10.2 calls | 4 of 4, 7.4 s, 1 call |
| Largest group in a CSV (new task) | 4 of 4, 30.3 s | 4 of 4, 17.0 s |
| Write useful tests | 3 of 4, 74.2 s | 4 of 4, 67.1 s |
| Strengthen weak tests (new task) | 4 of 4, 54.5 s | 4 of 4, 50.9 s |
| The other 22 tasks | 44 of 44 | 44 of 44 |

**CSV.** RC4 had no way to filter rows, so the model added them by hand. In an earlier set of six, three runs failed by resending a calculation over the old 300-character limit. An earlier build of this version passed 6 of 6 in 6.5 s. `summarize_csv` now filters, multiplies and groups in one exact call, and `calculate` takes 2,000 characters.

**Tests.** In the RC4 against RC3 runs, only 1 of 12 attempts at writing tests passed. That was mostly the benchmark's fault. The model wrote good tests, then broke the code on purpose to prove them and left that broken copy as the newest one. The benchmark graded that copy. It now grades the copy handed over. The habit was still a risk, because work continued later could pick up the broken copy. `break_code` runs the same proof on a temporary copy and saves nothing broken.

**Read with care.** Two to four runs per task can show a large change, such as the CSV time. They cannot show small ones. The test-writing scores and times are too close to call a gain. RC4's one failure there was a delivered `parse.py` that had been changed.

## Next for RC4

1. Use it for daily work, then check the failure rate by week in **Learning.cmd**. The benchmark test of learning is done and showed no clear gain.
2. Use the common problems list from **Learning.cmd** to improve tool descriptions within the size budget.
3. Add harder benchmark tasks before comparing further versions. The latest version passed all 60 runs.

The [handoff](../HANDOFF.md#next-in-order) has the full order of work.
