# Glimmer Workshop development handoff

Updated December 28, 2026 · Read [AGENTS.md](AGENTS.md) first. Earlier release, desktop, CAD and comparison notes are in [the history](docs/HANDOFF-HISTORY.md).

## Current state

The local branch `dev/project-reliability` starts at `6a2be65`, which includes the December 27 CAD corrections. Runtime `d5d2552` passed all 36 Windows suites after one isolated retry. A learning speed check exceeded its limit during concurrent tests. The [change guide](docs/PROJECT-RELIABILITY.md) and [test record](evidence/project-reliability.json) describe the changes, test conditions and remaining limits. The public RC5.2 source is `a297d18`. Selected installed runtime, instruction and defaults files matched that version before this work. The owner's installation and published release remain unchanged.

- Batch edits use original coordinates. Linked projects preserve unrelated changes and support backed-up refresh deletions. Project tools accept ordinary Windows names and find real source under build folders. More test runners produce counts.
- Search on 350 synthetic files went from **5.934 s to 0.731 s** median after warm-up with identical results on five queries. No embedding model ran in this timing.
- The stricter five-task trial improved from **2/5 to 5/5**. The candidate passed **24/25** on repeat. These cases were selected to expose specific bugs. They are too small and familiar to estimate overall coding ability. The later refresh guards and .NET parser change passed separate checks. The model passed 5/5 full-project previews and 5/5 single-file previews.
- The same 27 tools, stock instructions and model defaults remain in place relative to the source baseline. Per-project Python environments and npm directory reuse are optional. No personal memory, network-policy change, tool merger, remote Git write or installation was enabled.

## Code map

Start with [staging and MCP](outputs/Glimmer-Studio/workshop.py), [project files](outputs/Glimmer-Studio/project_files.py), [linked apply and undo](outputs/Glimmer-Studio/project_apply.py), [execution](outputs/Glimmer-Studio/project_run.py), [test summaries](outputs/Glimmer-Studio/test_results.py), [search](outputs/Glimmer-Studio/project_rag.py) and [learning](outputs/Glimmer-Studio/learning.py). The [regressions](tests/project_reliability.py), [model tasks](tests/field_tasks.py) and [search timing](tests/search_profile.py) are reproducible independently.

## Next in order

Use the [source update and restore procedure](docs/SETUP.md#update-a-source-installation) after owner approval. Keep a complete backup. Updating individual Python files would omit new dependencies. Run the [offline suites](tests/run_all.py) with the Studio Python environment and the required CAD and browser dependencies. For release decisions, keep the synthetic regressions and add unfamiliar tasks once the owner picks the benchmark scope.

The following decisions are open. Each accepts yes or no independently.

1. Revise the web reader's public documentation URL and robots handling while keeping protection for credentials and real actions?
2. Merge overlapping tools with compatibility for old calls, then keep the change only if model results hold?
3. Build a private benchmark of 40–60 historical repository fixes, reserving a third for evaluation?
4. Add cross-project personal memory saved only by explicit request, with view and delete controls?
5. Add GitHub branch and pull request support with separate approval for every push?
6. Apply this development build to the personal installation after a verified backup and rollback check?
