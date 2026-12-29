# Glimmer Workshop development handoff

December 29, 2026 · [Contributor rules](AGENTS.md) · [Documentation](docs/README.md) · [Earlier handoffs](docs/HANDOFF-HISTORY.md)

## Which version is where?

| Location | Version and scope |
| --- | --- |
| GitHub `main` | Runtime `75f4550` plus documentation and test evidence. [Source changes and recovery](docs/WORKSHOP-FOLLOWUP.md) include scripted CAD, search, task recovery, larger projects, stricter writes and public reference fixes. |
| Owner installation | Source update from `a2357ba`, with the 22-tool compact profile and existing model settings. The saved favorite includes the new equipment memory guidance. |
| Published downloads | Windows preview RC5.2 (`a297d18`, 27 tools) and stable 1.6.3 (21 tools). Both predate the latest source work. |

[Approval record](docs/CAPABILITIES.md#owner-update--december-29-2026) · [Synthetic examples](docs/LEARNING.md#synthetic-examples) · [License scope](docs/LICENSING.md). Source defaults to 27 tools. Compact discovery advertises 22 while retaining all 27 handlers.

## Results and next work

- At `75f4550`, 39/40 Windows suites passed on the first run, plus three disposable chats. The corrected conflict test then passed. This is a smoke test of the new runtime. The full benchmarks below predate the stricter argument handling.
- [Earlier Windows evidence](evidence/workshop-followup.json) covers 40 offline suites, repeat Studio registration on temporary profiles, and a disposable RC5.2 update with exact restore. Earlier [project trials](docs/PROJECT-RELIABILITY.md#validation) and [owner trials](evidence/owner-upgrade.json) apply to older revisions.
- The earlier [everyday model run](docs/WORKSHOP-FOLLOWUP.md#model-evaluation) passed 25/26. The migration checker could not find all converted files. Undo needed 18 calls. None of the four settings passed the four private pilot cases. Turn reminders led to four patches and zero passes.
- The [new baseline](docs/WORKSHOP-FOLLOWUP.md#model-evaluation) scored 7/90 on `0d5ff2f`. Half the attempts staged nothing. A stronger reload check would disqualify two historical passes. Keep the 15 held-out cases sealed, with all prompts, patches and individual scores outside Git.
- Before changing defaults, compare the candidate across the full development set and established tasks. Prioritize reaching an edit within budget, targeting the correct tool entry point and testing a revision against a visible failing example. Keep the hidden grader separate. No general improvement in model quality has been demonstrated.
- [Open work](docs/WORKSHOP-FOLLOWUP.md#remaining-work) includes web search reliability, recovery after failing tests, and clean-machine release checks. Collection stays off by default. No model training, automatic personal context or new installer.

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
