# Glimmer Workshop 2.0.0-rc.4 · preliminary

December 23, 2026 · Source release on `main`, built on [RC3](RC3.md). Preliminary: not yet measured with Muse-Glimmer or on a 4070 Ti. Stable signed download: 1.6.3.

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
- **Speed test.cmd** measures your card. It reloads the current model with larger prompt batches and different speculation modes, runs an agent-like test and keeps a setting only if it is at least 4% faster and leaves 400 MiB of graphics memory free. It never changes model, context or GPU layers. You decide whether to keep the result.

## Use it

1. Download `main` to a new folder and update with **Update Glimmer.cmd** as described for [RC3](RC3.md#update-an-existing-installation).
2. Load your usual model, close other chats and run **Speed test.cmd** in `outputs/Glimmer-Studio`. It takes several minutes.
3. Work normally for a week, then open **Learning.cmd** and compare the failure rate by week.

## Tests

`tests/harness_rc4.py` has 23 tests through a real MCP session: call repair and its limits, remembered fixes, retiring bad hints, privacy, project separation, recipes, damage to the learning file, switching off, deletion, cost per call and the tuner on a simulated machine. Every RC3 and earlier suite also passes. 

| Windows check | Result |
| --- | --- |
| Every suite on Windows Server 2025 | Passed |
| Real Unsloth Studio 2026.12.14 | 27 tools registered and listed directly to the model (3,512 tokens). A 1.6.3 installation updated, restored and updated again |
| Speed tuner | Reloaded, measured and restored a model through the real load API. That machine has no graphics card, so its numbers mean nothing for a 4070 Ti |
| Live chat with a small 4B stand-in model | The model found and corrected the sample bug, checked independently. It ran out of time before proving it, on a machine without a graphics card. Earlier runs exposed two harness faults that are now fixed: a run without tests counted as passed, and an unmatched filter looked like an empty file |

**Not tested.** Whether learning raises the real pass rate, and any speed figure on the 4070 Ti. Both need the owner's PC. `tests/harness_hard.py --learn` measures the first. Without that option each task starts fresh, which gives the baseline.

## Next for RC4

1. Run the speed test on the 4070 Ti and record the numbers here.
2. Run `tests/harness_hard.py --repeat 4 --learn C:\glimmer-learning --out learned.jsonl`. It keeps what was learned between rounds and compares them. This is the direct test of "gets better with use".
3. If the drafter is refused or slow at 12 GB, test it with a smaller model file against quality in `harness_hard.py`.
4. Use the common problems list from **Learning.cmd** to improve tool descriptions within the size budget.
