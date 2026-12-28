# Project context after RC1

> Historical results for the build described below. See [Windows setup](SETUP.md) for downloads, [RC5](RC5.md) for the current preview and the [handoff](../HANDOFF.md) for development status.

Development source on `codex/harness-v2` · December 21, 2026

The goal is to get the relevant project files, edit verification and saved next steps into the model's first response. The 21 tools, public instructions, permissions, on-disk receipts and hardware settings remain available. The signed RC1 executable predates these changes.

## What clients receive

- **Project maps.** Large MCP replies list matching files or code landmarks first. Counts describe the whole project. A non-null `next_cursor` means more rows exist. Repeat `project_map` with the same folder and search arguments, passing that value as `cursor`. Stop at null. A page can contain only images. The listing budget is about 4,800 JSON characters plus metadata. An unusually long single row stays intact. The tool rescans on each request, so reading every page can take longer than one complete listing.
- **Stale pages.** A cursor identifies the folder, search and ordered file previews and image names. Restart without a cursor on mismatch. This detects changes to the listing, not every possible content change. Read the source before editing. Use `full=true` without a cursor for RC1-style complete rows. Long answers can still be clipped by the chat client.
- **File relationships.** An unfiltered map can show up to 12 observed `[source, target]` pairs in `local_links`, with a 1,200-character preview budget. The scan resolves local HTML assets, CSS references, JavaScript imports and relative Python imports within the included project. It never fetches or runs them. The list is a sample even in full mode. Comments, aliases, generated paths and incomplete code can mislead static inspection. A missing link cannot establish that a file is unused.
- **Revisions.** If the complete MCP reply exceeds 6,000 characters, the default receipt replaces the inline `files` dictionary with `files_in_manifest` and `manifest_entries`. Inspect the saved `manifest` and `diff_file` with `read_file` on the same copy. Supply `full=true` on the original revision if an integration needs inline hashes. Calling the write tool again creates another copy. Very large previews can be shortened further, with flags and counts. The local Python functions `project_map` and `revise_project` continue to return all rows and hashes.
- **Small edit receipts.** On a default `revise_project` reply with an inline `files` manifest, look up the syntax check and SHA-256 by staged path in `files`. The matching `changed_details` entry keeps its line count. Integrations that read the duplicate check and digest from `changed_details` can request `full=true` on the initial call. Large receipts without inline `files` retain preview checks and hashes subject to the size limits above. Single-file `patch_copy` retains both fields.
- **File counts.** The existing `file_count` and `unchanged_count` refer to staged text. `changed_count` counts the paths in `changed`, including deleted paths. For deletions, `deleted_count` gives the complete count and `deleted` previews up to 20 names. When a project includes images, revisions also report `total_files`, `total_unchanged`, `unchanged_text` and `unchanged_images`. Removing a source path does not subtract it again from the staged files. These totals exclude skipped files and internal receipts.
- **Reading and continuity.** File pages count JSON escaping and retain the source column across clipped lines. Reuse the same filter and context when continuing. Resume extracts blockers and next steps before limiting each note preview to 600 characters. Details later in a note can be absent. Use `find_handoffs` for the earlier 3,600-character preview or `read_file` for the complete note. Missing optional WORKSHOP.md files skip unused filename suggestions. A failed user-requested read still suggests eligible close names.

## Verification and recovery

Use Unsloth Studio Python with `-I -B` and the existing project dependencies. Run `tests/harness_context.py` for the in-memory MCP contract. It checks all 120 rows and 32 images across five pages against the full response, invalid and stale cursors, both manifest modes, file hashes, sensitive names, escaped text, late actions, nested paths and cyclic imports. It also checks that map access stays read-only and revision access stays a write.

Registration tests cover stale RC1 schemas that mention `any_of` but lack `cursor` or `full`. The signed 1.6.3 upgrade path refreshes stale project schemas on a matching installation. The disposable Unsloth Studio registration test checks discovery and refresh without changing a personal favorite. For a source deployment refresh the existing connector after switching versions. To undo this protocol, restore the backed-up RC1 runtime and refresh again. Keep later user files and settings intact.

These measurements preceded deployment. The project context changes were subsequently deployed to the customized installation, exercised in desktop chats and included in the signed local RC2 candidate. See [later validation](HARNESS-DEVELOPMENT.md#making-large-projects-practical). Clean Windows installation and upgrade, a physical 16 GB GPU and authenticated live Reddit remain separate release checks.

## Measured on the local model

The [synthetic trial record](../evidence/project-context.json) compares the earlier RC1 session with this development pass. Both used `tests/harness_live.py` with all 21 MCP tools, identical public instructions, the same prompts and the resident Muse-Glimmer 1.5 30B IQ3_XXS on a 12 GB RTX 4070 Ti. Unsloth Studio used a 49,152-token context, 53 GPU layers, Q8_0 KV, one slot and vision off. Each local API request specified medium reasoning, seed 42, temperature 0.15 and up to 2,048 generated tokens. All file operations used temporary projects.

One observation per task and version. Timings include tool execution and model turns, exclude setup and desktop approvals, and can vary with background work. Other tests ran during some measurements. The runs were separate, not randomized. Prompt counts sum repeated history across calls. Peak prompt counts measure the largest single input. Raw characters precede the runner's 16,000-character clip. An exclamation mark indicates an unsuccessful tool call and null indicates incomplete reasoning counters. No raw replies or personal files are included.

Each pair shows **RC1 / development**.

| Task | Seconds | Prompt tokens | Tool calls | Raw tool characters |
| --- | --- | --- | --- | --- |
| Saved handoff | 27.10 / 10.72 | 19,246 / 11,449 | 2 / 1 | 6,882 / 1,227 |
| Two-file change | 28.40 / 27.59 | 25,188 / 25,022 | 4 / 4 | 3,897 / 3,811 |
| Saved offers | 16.80 / 18.66 | 11,891 / 11,844 | 1 / 1 | 2,062 / 2,062 |
| Ambiguous edit | 27.28 / 25.68 | 23,573 / 23,517 | 3 / 3 | 1,405 / 1,405 |
| CAD inspection | 14.31 / 15.51 | 11,383 / 11,343 | 1 / 1 | 494 / 494 |
| Trace the button | 29.58 / 24.56 | 18,059 / 17,877 | 4 / 4 | 1,901 / 1,815 |
| Find the file | 12.46 / 14.97 | 17,106 / 17,045 | 2 / 2 | 350 / 350 |
| 120 text files and 32 images | 70.18 / 38.11 | 77,923 / 49,124 | 7 / 7 | 60,577 / 11,480 |
| Total | 226.11 / 175.80 | 204,369 / 167,221 | 24 / 23 | 77,568 / 22,644 |

The project change and the handoff saved 48.45 of the 50.31 seconds observed. The other six tasks together took 128.83 / 126.97 seconds. Single-run elapsed time does not predict a general speedup. The large revision's peak prompt fell from 19,041 to 9,722 tokens. The new map used 5,488 characters and the revision receipt used 1,357. The model read both complete source files and checked the two changes after staging. Independent verification covered every file and the original inputs. The memory answer recovered 0.73 mm per side, a missing caliper and the hinge measurement. CAD returned 5.2 mm. Both shopping trials selected the correct ten-pack and flagged unknown shipping.

**Failures and qualifications.** The first map prototype led to a redundant directory listing. The later version removed that call in the observed trial but the model still read an unrelated control file. It traced both source files and computed 28, then called 4 the multiplier in the unlabeled product. With input 4 specified in `map_clear` it identified 7, returned 28 and read only the two linked files. Both ordinary typo trials listed first despite the requested order. In `typo_retry` the development model used the failure hint and then read the right file. Both duplicate-replacement trials recovered from an expected failed patch. One initial learning-suite run lost Chromium in the sandbox. It passed with the installed browser.

An intermediate model reply counted 118 unchanged text files without including the images. The combined counts were then added. The matched large prompt did not require a count, so the explicit `large_counts` follow-up is separate from totals. The usage record uses the last run for each affected task. The count-only code change affects revisions with images, so only the matched large task needed repetition after it.

The follow-up returned all five correct counts in 54.59 seconds, including 152 staged files, two changed files and 150 unchanged files (118 text plus 32 images). All 152 hashes passed again. It did not require a second revision.

The development pass also exercised the simulated Windows setup and registration tests, temporary live connector, all 13 harness regressions, core browser tests, all 21 MCP handlers, guidance, continuity, learning, scale and CAD round trip. The stock scale fixture still exercises the complete Python responses above the chat limit. The separate MCP test verifies the shorter client responses without relaxing those checks.
