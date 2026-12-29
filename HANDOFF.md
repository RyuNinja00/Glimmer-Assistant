# Glimmer Workshop development handoff

December 28, 2026 · [Contributor rules](AGENTS.md) · [Documentation](docs/README.md) · [Earlier handoffs](docs/HANDOFF-HISTORY.md)

## Which version is where?

| Location | Version and scope |
| --- | --- |
| Local `dev/workshop-followup` | Runtime `7767876`, followed by evidence, a stronger tuner regression and docs. [Changes and recovery](docs/WORKSHOP-FOLLOWUP.md) include larger projects, explicit tool feedback, archiving, better search and scripted CAD. The unsigned Windows development build is for testing. |
| Last published `main` | `0d5ff2f` with runtime `a33c84e`. The search settings launcher fix is here. The local follow-up has not been pushed. |
| Owner installation | Last updated to `a2357ba`, compact mode enabled. Predates the launcher fix. In-chat search works. This pass left the owner installation and Studio settings alone. |
| Published downloads | Windows preview RC5.2 (`a297d18`, 27 tools) and stable 1.6.3 (21 tools). Both predate the latest source work. |

The earlier [six owner approvals](docs/OWNER-UPGRADE.md) cover the previous upgrade. New decisions are separate. Preserve the account, originals and model configuration. Source defaults to 27 tools. Compact discovery advertises 22 while retaining all 27 handlers.

## Results and next work

- [Windows evidence](evidence/workshop-followup.json) covers 40 offline suites, repeat Studio registration on temporary profiles, and a disposable RC5.2 update with exact restore. Earlier [project trials](docs/PROJECT-RELIABILITY.md#validation) and [owner trials](evidence/owner-upgrade.json) apply to older revisions.
- The current [everyday model run](docs/WORKSHOP-FOLLOWUP.md#model-evaluation) passed 25/26. The migration checker could not find all converted files. Undo needed 18 calls. None of the four settings passed the four private pilot cases. Turn reminders led to four patches and zero passes.
- The [new baseline](docs/WORKSHOP-FOLLOWUP.md#model-evaluation) scored 7/90 on `0d5ff2f`. Half the attempts staged nothing. A stronger reload check would disqualify two historical passes. Keep the 15 held-out cases sealed, with all prompts, patches and individual scores outside Git.
- Before changing defaults, compare the candidate across the full development set and established tasks. Prioritize reaching an edit within budget, targeting the correct tool entry point and testing a revision against a visible failing example. Keep the hidden grader separate. No general improvement in model quality has been demonstrated.
- No automatic personal note insertion, relaxation of web filters, stricter write argument policy, training collection, new licensing, deployment or publication occurred. Review these choices separately. [Open work](docs/WORKSHOP-FOLLOWUP.md#remaining-work) includes reliability under concurrent load and private desktop release checks.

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
