# Glimmer Workshop development handoff

December 28, 2026 · [Contributor rules](AGENTS.md) · [Documentation](docs/README.md) · [Earlier handoffs](docs/HANDOFF-HISTORY.md)

## Current state

| Where | What to expect |
| --- | --- |
| GitHub `main` | Runtime `a33c84e` includes the owner upgrade and a fix for the standalone search settings launcher. A fresh source install advertises 27 tools. Compact mode advertises 22, with all 27 handlers still callable. |
| Owner’s Windows installation | Source updated through `8f9d879` to `a2357ba`. Compact mode enabled, favorite updated, registration checked. This installation predates the launcher fix. In-chat search still works. Use the next source update to pick up the [settings fix](docs/RAG.md#optional-embeddings-on-windows) and new guides. |
| Published downloads | Windows preview RC5.2 (`a297d18`, 27 tools) and stable 1.6.3 (21 tools). Neither installer contains the later CAD, project or owner updates. |

All six follow-up decisions were approved and implemented. See [project behavior and caveats](docs/PROJECT-RELIABILITY.md), [compact mappings, personal memory and GitHub controls](docs/OWNER-UPGRADE.md) and [the change record](docs/CAPABILITIES.md). Each future push or pull request requires its own authorization.

## What was verified

- The isolated search settings command failed on `a2357ba`. The new regression test and Windows launcher passed after the import fix at `a33c84e`. The interactive check used disposable settings. All 38 offline Windows suites passed on that exported runtime without skips.
- The [earlier run record](evidence/owner-upgrade.json) covers `7af78a1`. Studio registration, live model tasks, public web reading and source update/restore were separate checks. See [earlier failures and remaining test gaps](docs/PROJECT-RELIABILITY.md#validation).
- The same eight synthetic tasks passed with both profiles. Classic took 24 calls and 153.2 s. The first compact prompt took 33 and 191.1 s, the revised one 21 and 144.4 s. One pass cannot establish a general speedup. Four synthetic personal-memory trials passed.
- Four public documentation pages were saved and reopened. Search ranking remains unmeasured. GitHub.cmd ran local Git operations with simulated remote writes. Publishing this repository via Git does not exercise its approval dialogs.
- The private benchmark has 45 cases from 18 fixes. All failed on their parent and passed with the reference fix. The model has yet to run it. Keep cases, prompts and raw results outside Git.

## Next in order

1. Establish a model baseline on the 30 private development cases. Freeze the grader and settings before using the 15 cases held out by revision. Track exact edits, test evidence, task completion, errors and elapsed time.
2. Exercise remaining integration gaps on disposable systems. Priorities are a clean Windows source install, the Activity restart button and the GitHub helper with separately authorized test writes. Check under concurrent load and at 32K context before recommending a smaller window.
3. Before a new Windows release, build and validate a separate candidate. Test fresh install, upgrade, restore and the first real chat. Keep existing download links until matching signed artifacts and checksums are available.

Longer-term work includes symbol-level code and test relationships, cancellable multi-attempt jobs and additional CAD features. [Full limits and backlog](docs/PROJECT-RELIABILITY.md#further-work)

## Code map

| Work | Entry points |
| --- | --- |
| Tool discovery and prompts | [workshop.py](outputs/Glimmer-Studio/workshop.py), [Instructions.txt](outputs/Glimmer-Studio/Instructions.txt), [defaults.json](outputs/Glimmer-Studio/defaults.json) |
| Stage, test and apply | [Project files](outputs/Glimmer-Studio/project_files.py), [runner](outputs/Glimmer-Studio/project_run.py), [apply and undo](outputs/Glimmer-Studio/project_apply.py) |
| Context | [Search](outputs/Glimmer-Studio/project_rag.py), [learning](outputs/Glimmer-Studio/learning.py), [memory](outputs/Glimmer-Studio/project_memory.py) |
| External access | [Research](outputs/Glimmer-Studio/research_tools.py), [interactive GitHub utility](outputs/Glimmer-Studio/github_owner.py) |
| Validation | [Developer setup](docs/MANUAL.md), [offline suites](tests/run_all.py), [project tasks](tests/field_tasks.py), [profile trials](tests/profile_tasks.py) |

## Updating safely

Keep the installed copy separate from development. Use the [source updater](docs/SETUP.md#update-a-source-installation) with private backups. Preserve local edits, the compact setting, live favorite and connector state. One upgrade attempt rolled back when a helper startup log changed during verification. The retry verified the append and preserved the remaining protected state. Restore one update at a time and check the favorite separately. Run **Check Workshop.cmd**, then the [new-chat lid test](docs/SETUP.md#3-try-it-once).
