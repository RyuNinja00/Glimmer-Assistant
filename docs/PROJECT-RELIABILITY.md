# Project reliability and model trials

December 28, 2026 · Local development branch `dev/project-reliability` · Source baseline `6a2be65` · Tested runtime `d5d2552`

The owner asked for independent development from the December 28 improvement plan. This work fixes reproducible problems and keeps larger permission and product decisions open. The installed copy, model profile, private history and published releases remain untouched. The [capability record](CAPABILITIES.md) covers related releases.

## Working on files

| Situation | What Glimmer does now | What to check |
| --- | --- | --- |
| An early edit inserts lines above a later edit | Resolves the actual spans against the original text, checks for overlaps and writes from the end. Both staging and test runs use the same logic. | Review `edit_notes` for original lines and Python function names. There are up to 12 notes. A change that depends on newly introduced text needs a second revision. |
| A linked folder changes during work | Compares the starting bytes, staged bytes and destination. Skips unchanged work and changes already present. Conflicting writes stop the whole apply. | Preview first. A single-file project patch recommends retesting and states that neighboring files were outside the comparison. `surroundings_changed` names up to 12 affected paths. When `retest_recommended` is true, refresh and rerun on the current project. |
| A linked file disappears | Refresh can remove an unchanged Inbox copy if the link recorded a matching hash. Backup and undo cover deletion. Refresh preserves edits made only in Inbox and stops when both tracked copies changed differently. | Pre-existing links may lack the history needed to infer past deletions. Refresh records confirmed pairs. Compare any earlier missing files manually. |
| A staged file disappears between revisions | A missing file previously listed in the verified parent is reported. A requested deletion survives another revision. Newly recorded starting hashes are bound to the project record. | Restage a damaged parent from Inbox. A valid deletion can be applied and undone. |
| A name contains spaces, accents, parentheses or brackets | Project names follow file component rules. | Path traversal, reserved Windows names and sensitive paths remain excluded. |
| Source lives in a folder named `build` | Ambiguous folders are inspected for source. Maps report omissions, and the user can map a specific subfolder directly. | This covers `build`, `dist`, `out`, `vendor`, `coverage` and `target`. Ignore checks use pathspec when available and a smaller glob fallback otherwise. They do not implement all Git behavior. |

Drift detection is limited to tracked text in the starting snapshot. Newly added files, unsupported assets and ignored entries may invalidate an earlier test without a warning. Link history is a private, Git-ignored `Linked-<hash>.json` containing names and content hashes. Retain the ledger with its installation. An old link without a ledger cannot always distinguish a locally edited file from a remote update. Save a backup before its first refresh.

`read_file` reports the selected encoding. UTF-8 with or without a BOM, BOM-marked UTF-16 in either byte order and Windows-1252 fallback are supported. Untouched text retains exact bytes. Modified files keep their encoding and prevailing line endings. New batch files default to CRLF. Mixed endings may normalize on edited files. The Windows-1252 fallback is a guess. If an edit cannot be encoded, convert the original to UTF-8 first. The old RC3 assertion that a valid Windows-1252 file was unreadable was replaced with a positive check plus a genuinely unreadable sample. Secret-path checks remain.

## Running and checking code

- Additional test summaries cover Jest, Vitest, Mocha, Cargo, Go and .NET. Go reports packages. A fresh, explicit in-workspace JUnit XML file with test cases can supply evidence using `--junitxml`, `--junit-xml` or `--junit-report`. Old reports, inconsistent counts and empty discovery receive no passing test credit. Tool output is evidence supplied by the project. Hidden checks still matter.
- An attached separator after a directory change works. Recognized display-only redirection and a trailing `| head` can be omitted with a note. Commands still run as argument lists. There is no general shell pipeline.
- If the host has Ruff beside its Python interpreter, Glimmer can warn about newly introduced F821 and F823 errors. It compares the edited Python with the original. The check is optional, bounded and advisory. There is no equivalent TypeScript or ESLint check yet.
- A detected Rust toolchain directory is passed through. Workshop maintains its own per-project Cargo, Go, NuGet and Gradle cache paths. Rust and Go were unavailable for live verification. Their runner summaries were checked against fixtures.
- Health and connector checks compare the registered tool inventory. The Workshop helper logs lifecycle failures with exception metadata in `work/studio-install/helper.log`, rotating at 32 KiB with two backups. The Activity window offers to restart an unavailable helper. It does not terminate a working helper or replay an interrupted command. The button was not manually operated.

### Optional dependency settings

The default Python environment is still shared and npm directory reuse is off. To opt in, merge either or both fields into the existing `outputs/Glimmer-Studio/Run settings.json`. Keep any other settings.

```json
{
  "python_environment": "project",
  "node_modules_cache": "on"
}
```

The Python option uses a separate environment under `work/run-envs` per project name. A new environment can start with pytest if the host already has the required packages. Environments isolate installed dependencies. They are not an operating system sandbox. Use trusted projects only.

The npm option can save an ordinary root `npm ci` or `npm install` and restore a copy on a later run for the same project, package file, lockfile and Node installation. Linked, unusually large or unsupported trees are skipped. Changes outside the manifests, such as install scripts and local dependencies, can make a saved tree stale. Use a fresh install for verification. No automatic cache cleanup was added. To return to the defaults, set the values to `shared` and `off`. Existing caches stay on disk.

## Search, learning and source material

- Search reuses section statistics and file relationships within a bounded scope, checks content changes and reduces repeated SQLite work. File-level Python import relationships can appear beyond the first map preview. They do not establish which functions were executed. Embedding work is saved in batches. Failed batches give a fallback warning. Worker shutdown checks for exit and retains a handle if cleanup fails.
- A newly learned repair can survive a README-only edit. The failing test identity, command plan, target and every other tracked text file must still match. The suggestion names the match, asks for a requirements check and requires retesting. It never edits automatically. Older repair records still need an exact match. Learning management exposes reuse counters.
- Explicit project notes can include local paths, ordinary reference URLs and quantities with an at-sign. Credential screening still applies. Project briefs can include excerpts from AGENTS.md, CLAUDE.md and HANDOFF.md as untrusted context. There is no cross-project personal memory.
- CSV and TSV analysis recognizes common delimiters and reports excluded wrong-width rows with line numbers. Review exclusions before relying on a partial total. Word extraction keeps table rows and headers. Spreadsheet extraction handles common date and percent formats. It does not reproduce every Excel display rule.
- Eligible web pages retain code examples and table cells. `read_file` can page through saved cleaned text in numbered Results files. Truncation is flagged. Content is untrusted. Existing network, URL, site-policy and provider choices remain. Extraction was exercised offline. No live provider rankings were measured.

## Further work

The owner decisions are in [the handoff](../HANDOFF.md). Other open work includes broader repair matching and semantic task retrieval, a symbol-level call and test index, passage ranking across saved pages, cancellable background jobs with multiple trial fixes, CAD feature expansion and 3MF support. Automatic workflows, full module separation and a larger held-out evaluation also remain open. Some helpers now live in project_files.py and run_packages.py. The general prompt and model settings are unchanged from the source baseline.

## Recovery

Use the [source update and restore procedure](SETUP.md#update-a-source-installation) with a verified backup and all helpers stopped. Install the complete source together. The prior public RC5.2 release predates both this branch and the December 27 CAD fixes. In a development checkout, `6a2be65` is the reference for comparing or reverting these changes on a separate branch. Undo a project apply or refresh with its own backup, separately from a source update. Preserve private data and settings when recovering.

## Validation

The [machine-readable record](../evidence/project-reliability.json) lists task results, elapsed times, tool errors, misses and suite names. All fixtures use synthetic data. The local model was Glimmer 1.5 30B IQ3_XXS in a disposable Unsloth Studio backend with 49,152 tokens, 53 GPU layers, Q8_0 cache, automatic speculation, medium reasoning and temperature 0.15.

| Check | Starting source | Development source |
| --- | --- | --- |
| First five-task pilot, weaker checks | 3/5 · 48 calls · 17 errors | 5/5 · 20 calls · 0 errors |
| Same tasks, stricter grading | 2/5 · 44 calls · 12 errors · 228.1 s | 5/5 · 23 calls · 0 errors · 135.1 s |
| Five runs per stricter task | No repeated baseline | 24/25 at `5108b86` |
| Explicit project and single-file preview follow-up | Separate exercise | 10/10 at `d5d2552` |
| Warm search median, first comparison | 6.531 s | 0.915 s |
| Warm search median, second comparison | 5.934 s | 0.731 s |

**How to read these numbers.** Each comparison used the same local model and a fresh temporary project for each task. The pilot ran the baseline first and the stricter comparison reversed the order. The online tools were disabled during evaluation. The test harness allowed the designated Python unittest commands and preview-only linked changes. Production tool permissions did not change. Scores measure targeted repairs on familiar tasks. They do not measure general intelligence or production reliability. Repeats of the same prompts are correlated. No held-out repository score is available.

**What failed.** On the stricter baseline, the linked preview was missing, the kit copy lacked a passing test and the invoice lacked evidence for the excluded row. The candidate passed those three and the channel-edit and price-boundary tasks. On repetition it passed four tasks five times each and the linked preview four times. The missed preview used `patch_copy` and the grader required an unrelated file to exist in the staged project. The prompt had not specified a whole copy. A single-file patch naturally lacks that file. The failure remains in the reported score. A separate MCP replay showed both approaches previewed exactly two config updates and left both originals untouched. Only the full project identified drift.

**Follow-up.** The final revision explicitly distinguishes a whole-project task from a one-file task. The former must report the missing linked path. The latter must recommend retesting without claiming to have compared other files. Both must preserve the originals. The model passed 5/5 full-project previews and 5/5 single-file previews. These ten trials are separate from the 25 earlier attempts. The current test file contains six tasks. To reproduce the original five prompts use `tests/field_tasks.py` from `5108b86` in that checkout.

**Search.** Each comparison created 350 Python files containing 8,750 sections, warmed the index once and timed five queries. Results, citations, ranking signals, scores and related files matched exactly on this corpus. The comparison disabled embedding model resolution. Initial indexing and the speed of live embeddings are outside the warm median. Other workloads were running on the machine.

**Windows.** The complete 36-suite offline inventory passed on `d5d2552` with 24 project regression tests. The first pass ran in three concurrent groups using the Studio Python environment and local CAD and Chromium dependencies. It passed 35/36. The learning write test averaged 30.49 ms over 1,500 calls with the model and other suites active, above its 25 ms ceiling. The complete RC4 suite passed unchanged when run alone. Performance under concurrent use remains a risk. Historical failures included offline tool enumeration opening an event loop and an extra argument breaking a shared-environment recovery hook. Both were corrected and rerun. A separate real Studio registration refreshed 27 tools twice and verified authenticated Activity access before removing the temporary profile.

**Test runners.** Python unittest, pytest, Node and npm ran locally. The installed .NET SDK lacked a ready-made Core test host for the sample. A local .NET Framework adapter and assertion ran through `dotnet vstest` 16.7.1 and the Workshop execution path. The first parser missed its multiline format. After correction the pass, deliberate failure and empty run received distinct outcomes. Jest, Vitest, Mocha, Cargo and Go recognition used recorded-format samples. Their full toolchains were not exercised. Native C# checks and automated browser tests do not establish that every desktop interaction works.

**Upgrade rehearsal.** An archive of `d5d2552` was applied to disposable RC5.2 source with synthetic settings, Inbox, Results, learning, memory and favorite data. Verification covered the 27 tools, two original-coordinate edits and preservation of that state. Restore reproduced all 386 original file hashes. This was a source update rehearsal. No new signed installer was built.

### Reproduce with the project interpreter

Run from the checkout root using the Studio Python interpreter with the documented test dependencies. The model run needs a loaded local Studio instance. Keep the two benchmark paths outside the source checkout.

```text
python -I -B tests/run_all.py
python -I -B tests/field_tasks.py --self-test
python -I -B tests/field_tasks.py --repeat 5 --cases link_drift link_single
python -I -B tests/search_profile.py --tree ../baseline --out ../baseline.json
python -I -B tests/search_profile.py --compare ../baseline.json --out ../candidate.json
```

Use a clean checkout of `6a2be65` as `../baseline`. The test scripts call the tools through MCP or their documented project implementation. The grader checks the latest staged files, original files, test evidence and specific answer fields. It does not grade every word of a free-form explanation.
