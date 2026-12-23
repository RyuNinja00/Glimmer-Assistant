# Glimmer Workshop 2.0.0-rc.4 · preliminary

December 23, 2026 · Branch `rc4`, built on [RC3](RC3.md). Not merged to `main`.

**Goal.** Glimmer should get better the more it is used, choose and call tools well, and run as fast as an RTX 4070 Ti (12 GB), 32 GB RAM and an NVMe drive allow. It stays local, uncensored and under the owner's control.

## Plan

### What the evidence says

| Finding | Source | Consequence |
| --- | --- | --- |
| Workshop tools take about 60 to 480 ms on a 300-file project. A model turn takes several seconds. | Profiled for RC4. Turn times from the [Windows runs](WINDOWS-PROMPT-REUSE.md) | Save turns, not tool milliseconds. |
| Reading a 42,000-token prompt took 26 s on the owner's card at the default 512 micro-batch. | [auto-speed.csv](../outputs/auto-speed.csv) | Prompt reading speed is worth tuning. |
| Muse Glimmer 1.5 mixes full attention with a 2,048-token sliding window. Changing text early in a chat can force a full re-read. | Model documentation, llama.cpp reports | Anything learned must arrive at the end of the chat, inside a tool result. Never edit the system prompt or tool list during use. |
| Unsloth Studio hides all tools once their list passes 10% of the window. | Found during RC3 testing | No new tools. Learning works inside the existing ones. |
| The DFlash drafter roughly doubles speed on a 24 GB or larger card, but needs 1.9 GB beside an 11.1 GB model. | Unsloth Studio source | It does not fit fully on 12 GB. Measure alternatives instead of assuming. |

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
