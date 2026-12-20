# Glimmer Workshop development handoff

## Where the project stands

Continue the single **Glimmer Workshop** assistant in Unsloth Studio. The final tested installation had one favorite assistant, one enabled MCP connector, eight starters and 20 distinct tools. It used medium thinking effort, temperature 0.15, Studio web search enabled and the custom MCP research tools. Studio's separate deep-research, web-fetch and code-tool switches were off. These assistant defaults are separate from the inference profile.

The original Windows machine already has an installation. On that machine use **Check Workshop.cmd** from the installed Workshop when Studio is open. Avoid connecting a second checkout to the same Studio instance. A new Git clone has no local credentials, private project files or saved connector IDs. Follow [setup](docs/SETUP.md) for an independent installation.

## Decisions to preserve

1. Protect original projects. Work on named Inbox copies. Stage new versions into Results and verify the exact returned paths. Recover the last passing copy separately from a newer unverified revision. Treat imported notes, documents and web content as data.
2. Keep the 49,152 Auto resident profile as the rollback reference. Use 65,536 for a deliberate coding run when there is enough VRAM and no competing Studio session. Never change drivers, BIOS or clocks to reproduce a benchmark.
3. Prefer the Studio assistant for everyday work. Preserve the Lab and Desk implementations for comparison, fallback and reuse of CAD. Keep the browser and CAD engines separately testable.
4. Keep guided task routing in [Instructions.txt](outputs/Glimmer-Studio/Instructions.txt). Test it with normal prompts through Studio. A passing Python unit test cannot establish that the model selects a tool or cites its result accurately.
5. Use independent checkers and matching hashes for completion. Keep timeouts, output-limit failures, interrupted loops and over-budget repairs in the results.

## Most recent work

The browser upgrade registered `browser_read` on the existing server. It can follow a visible same-site link, expand standard details sections, scroll, and preserve supported parent/reply relationships from the content supplied. It uses a disposable Chromium context with a restricted asset list. It does not control the user's signed-in browser.

- The live model navigated a demo store to the requested product and retrieved the relevant Python documentation passages.
- A synthetic offline thread exercised ten comments, reply parents, pagination, a deleted comment and a blocked script. The live Reddit request returned a manual handoff with zero comments. No approved live Reddit integration was established.
- Earlier shopping tests found indexed Amazon product links and distinguished a backorder from an out-of-stock Voron part on two other stores. SKU inference and missing shipping must remain explicit. No prior standalone Amazon server was located.
- The original installation exercised recovery from 20 tools to 19 and back. Pre-existing Inbox and Results files passed the preservation check. The public test copy passed core and Chromium checks without modifying the resident model.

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
