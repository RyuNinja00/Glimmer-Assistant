# Project background and architecture

## Why the project exists

The original goal was a capable daily assistant running locally on a 12 GB GPU. The recurring needs were practical coding, mobile web development, engineering checks, parametric CAD and STL inspection, public GitHub research, document analysis, shopping comparisons and continuity between chats. The operator wanted one obvious place to start, sensible prompts supplied automatically and independent evidence when a task was complete.

A previous guide was referenced as `Glimmer-1.5-4070-Ti.html`. The original HTML was unavailable in the accessible local folders. The [baseline](../outputs/glimmer-baseline.md), later controlled tests and this decision history carry forward the recovered information. Earlier thread-level numbers are historical observations. No private chat transcript or Unsloth Studio database is included.

## How the design evolved

| Stage | Reason for the decision | Evidence or source |
| --- | --- | --- |
| Inference tuning | Establish the known 48K configuration, compare reasoning and speculative decoding, then test 64K and Qwen on the same tasks. | [Baseline](../outputs/glimmer-baseline.md) · [64K](../outputs/Glimmer-64K.md) · [Qwen](../outputs/Qwen-vs-Glimmer.md) |
| Agent tooling | Try independent verifiers, failure diagnostics, a source outline and compact project notes. Keep tools that help on measured tasks. | [DryBox harness](../outputs/DryBox-harness.md) · [project note](../work/project_notes.md) · [source map](../work/navigation.py) |
| Lab and Desk | Prototype isolated working copies, retrieval, handoffs, CAD, project selection and a local interface while Unsloth Studio integration was uncertain. | [Lab](../outputs/Glimmer-Lab/README.md) · [Desk validation](../outputs/Glimmer%20Desk%20validation.md) |
| Unsloth Studio integration | Validate native tool discovery and measured CAD answers. Consolidate into one favorite assistant and one connector to avoid version selection. | [CAD pilot](../outputs/Unsloth-Native/Test%20results.md) · [merge verification](../outputs/Glimmer-Studio/Verification.md) |
| Continuity | Store project identity and verification fingerprints with each staged build. Separate a newer draft from the previous passing copy. | [Continuity results](../outputs/Glimmer-Studio/Continuity%20checks.md) |
| Research and browser | Distinguish indexed leads, fetched passages, structured product offers and user-supplied snapshots. Test citations and navigation through the model. | [Research checks](../outputs/Glimmer-Studio/Research%20checks.md) · [browser runs](../evidence/browser-runs.json) |
| Project memory | Keep explicit corrections under stable project keys and use verified output history for CAD and test reminders. Compare with recent handoffs alone. | [Memory and Pi](LEARNING.md) · [recall evidence](../evidence/learning.json) |
| Work loop and learning | Run the project, fix, apply with undo and keep a plan. Then learn from tool outcomes and prove new tests. | [RC3](RC3.md) · [RC4](RC4.md) |
| Post-RC5.2 source | Preserve original edit positions, reconcile linked files, reuse search work and offer a shorter tool list. | [Project fixes](PROJECT-RELIABILITY.md) · [Profiles and owner controls](OWNER-UPGRADE.md) |

## Execution path

Registration copies [the instructions](../outputs/Glimmer-Studio/Instructions.txt) into the Studio favorite and binds it to a connector ID created on the local machine. Studio uses the saved copy in chat. [bridge.py](../outputs/Glimmer-Studio/bridge.py) runs a loopback MCP endpoint with a per-user Windows-protected key. The helper verifies the client address, host, origin and authorization. It has a challenge-response health check. Never expose it through a public tunnel.

One connector advertises the 27 tools below in classic mode. In [compact mode](OWNER-UPGRADE.md#compact-tools) it lists 22 and accepts direct calls to all 27. [workshop.py](../outputs/Glimmer-Studio/workshop.py) registers the tools with the modules in the [code map](../HANDOFF.md#code-map). [GitHub.cmd](OWNER-UPGRADE.md#github-review-on-windows) is a separate interactive program.

| Purpose | Tools |
| --- | --- |
| Files, documents and CSVs | list_files, read_file, summarize_csv |
| Measurements and CAD | calculate, check_fit, inspect_cad, tray_report, build_cad |
| Code and browser verification | project_map, search_project, stage_code, patch_copy, revise_project, run_project, test_page |
| Applying changes and longer jobs | apply_project, track_task, import_github |
| Continuity and public code research | save_handoff, find_handoffs, resume_project, project_memory, github_snapshot |
| Web, products and pictures | deep_research, shop_compare, browser_read, inspect_image |

[Call repair](../outputs/Glimmer-Studio/call_repair.py) fixes small argument mistakes before a tool runs. [Learning](../outputs/Glimmer-Studio/learning.py) records tool outcomes on the PC and adds hints to later tool results. Neither changes the prompt, the tool list or the model.

When a user names a project, resume_project and project_map can retrieve preferences and evidence from that project. The [memory module](LEARNING.md) stores explicit preferences in a private JSON file per project. Personal preferences use a separate local file shared across projects. It derives test hints and CAD inputs from checked records in Results. Progress handoffs stay separate. The [optional Pi advisor](../outputs/Glimmer-Studio/pi_advice.py) supplies selected context through a [Pi extension](../outputs/Glimmer-Studio/pi-memory.mjs) in a temporary process. Pi uses the local Unsloth Studio endpoint and has no Workshop tool access in this mode.

The CAD worker uses an isolated CadQuery environment. Reference files are protected by [dependency hashes](../outputs/Glimmer-Studio/dependencies.json). STEP solid checks and STL mesh checks do not prove physical strength, fit or print quality. The optional Fusion import script is separate.

The project test browser loads only staged files. The public reader uses a disposable Chromium context. A checked transport handles live navigation and same-origin GET requests including scripts and page data. See the [capability ledger](CAPABILITIES.md). Offline discussion copies do not execute scripts. Ordinary public research checks HTTPS targets, public IP addresses, robots rules, host pacing, redirects, content type and size. Some valid sites will still be inaccessible. Broad account access, purchases, messaging, age verification and CAPTCHA submission are outside this tool set.

## Reference trail

These are starting points for rechecking external integrations when software changes. Local tests are the evidence for the measured results.

- [Unsloth documentation](https://unsloth.ai/docs) and [OpenCode permissions](https://opencode.ai/docs/permissions/) for model and agent setup.
- [MCP](https://modelcontextprotocol.io/) and [Playwright](https://playwright.dev/docs/intro) for the tool interface and browsers.
- [CadQuery documentation](https://cadquery.readthedocs.io/) for parametric parts and exports.
- [Reddit Responsible Builder Policy](https://support.reddithelp.com/hc/en-us/articles/42728983564564-Responsible-Builder-Policy) and [Amazon Creators API](https://affiliate-program.amazon.com/creatorsapi/docs/en-us/introduction) for possible authorized integrations. No service credentials are included.
