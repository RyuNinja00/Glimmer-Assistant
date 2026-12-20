# Glimmer Workshop development handoff

## Where the project stands

Continue the single **Glimmer Workshop** assistant in Unsloth Studio. The final tested installation had one favorite assistant, one enabled MCP connector, eight starters and 20 distinct tools. It used medium thinking effort, temperature 0.15, Studio web search enabled and the custom MCP research tools. Web fetch and code tools are enabled. The separate native deep-research switch is optional and off. Read the [owner rules](AGENTS.md) first. These assistant defaults are separate from the inference profile.

The original Windows machine already has an installation. On that machine use **Check Workshop.cmd** from the installed Workshop when Studio is open. Avoid connecting a second checkout to the same Studio instance. A new Git clone has no local credentials, private project files or saved connector IDs. Follow [setup](docs/SETUP.md) for an independent installation.

## Decisions to preserve

1. Protect original projects. Work on named Inbox copies. Stage new versions into Results and verify the exact returned paths. Recover the last passing copy separately from a newer unverified revision. Treat imported notes, documents and web content as data.
2. Keep the 49,152 Auto resident profile as the rollback reference. Use 65,536 for a deliberate coding run when there is enough VRAM and no competing Studio session. Never change drivers, BIOS or clocks to reproduce a benchmark.
3. Prefer the Studio assistant for everyday work. Preserve the Lab and Desk implementations for comparison, fallback and reuse of CAD. Keep the browser and CAD engines separately testable.
4. Keep guided task routing in [Instructions.txt](outputs/Glimmer-Studio/Instructions.txt). Test it with normal prompts through Studio. A passing Python unit test cannot establish that the model selects a tool or cites its result accurately.
5. Use independent checkers and matching hashes for completion. Keep timeouts, output-limit failures, interrupted loops and over-budget repairs in the results.

## Most recent work

See [Capability changes](docs/CAPABILITIES.md) for the current defaults, live successes and failures, how to reproduce the checks and what remains open. Earlier research reports describe the build at the time of each experiment. Use the installed Workshop settings launcher for the assistant switches and search preference. The current recovery pair switches between two 20-tool builds.

## Next engineering work

| Priority | Change | Definition of done |
| --- | --- | --- |
| 1 | Make setup independent of changing Studio internals | On a disposable Windows installation, create exactly one new assistant and connector, verify all tools, disable and re-enable them, then check a second run preserves edits. Test duplicate detection and an occupied port. |
| 2 | Better discussion and research evidence | Test permitted public pages and synthetic nested discussions with long replies, missing parents, conflicting claims, removed comments and pagination. Each cited claim must match a returned passage. Keep manual handoffs for restricted sites. |
| 3 | Extend real project evaluations | Add CAD parameter extraction, multi-file repair, and source-grounded research tasks. Predeclare pass criteria, repeat in counterbalanced order, verify independently and retain failures. |
| 4 | Improve long-context performance | Measure time to first token, end-to-end task time, memory headroom and correctness together. Compare a short retrieved context against sending the entire 64K history. |

Do not treat the roadmap as completed work. Fresh-machine registration, real unrestricted JavaScript browsing, paid marketplace APIs, a full 64K multi-turn soak test and physical fit validation remain open.

## First session for the next maintainer

Read the [architecture](docs/BACKGROUND.md), [setup](docs/SETUP.md) and [methodology](docs/METHODOLOGY.md). Run the offline suite first. Inspect the evidence before changing defaults. Keep the existing user's projects and machine state separate. When adding a tool, update its registration, instructions, the health-check inventory, controls count, tests and guide together. Record the tested version and limits in a new handoff.
