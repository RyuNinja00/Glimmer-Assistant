# Workshop follow-up

Development source from `0d5ff2f`. The owner requested work from the second review. This record describes changes in the local branch. See the [handoff](../HANDOFF.md) for versions in use.

## What changed

| Former problem | Current behavior and limits |
| --- | --- |
| Extra arguments disappeared | `read_file` understands `start_line`, `from_line`, `to_line` and `start_column`. `shop_compare` recognizes `domains` and folder tools accept `cwd`. Canonical fields win. Unexpected fields on successful calls are reported first, with accepted names. Check for side effects before retrying. Strict CAD validation is unchanged. |
| Repeating a goal erased the plan | Repeating an open, untruncated, unredacted goal keeps progress. A new goal parks unfinished work under `Tasks/Parked` and reports its file. A plan without steps says so. |
| A command could run without space for its receipt | The runner checks available slots, allows for a requested stage and reserves a Run folder before executing. See [archive instructions](#recovering-space-in-results). Disk exhaustion or interruption can still lose output. |
| Editing stopped at 400 files | [Mapping and staging](LARGE-PROJECTS.md) support up to 1,500 text files and 20 million decoded characters. Full copies preserve independent verification, deletion detection and undo. Disk use scales with project size. Other limits still apply. |
| Local variables split functions | [Project search](RAG.md#finding-callers-and-definitions) uses declaration boundaries, shows likely Python callers and supports optional embedding prefixes. |
| A plural could miss a personal note | Explicit personal memory searches match common English plurals. Project queries remain separate. |
| One bad replacement hid other mistakes | Independent edit and overlap errors return together. The entire batch stays unstaged. Syntax and cross-file checks still follow edit validation. |
| Documentation links looked like actions | Errors identify Workshop's local URL and search filters. The four reported documentation paths and scoped package searches still require an owner decision. |
| Snapshot mode rejected a GitHub URL | Both modes normalize a GitHub repository URL or `owner/repo` before validation. A mocked snapshot verifies dispatch only. |
| Unreadable settings | A broken `compact-tools.json` warns and uses classic discovery. Fix it and restart. A malformed `Run settings.json` names the file and preserves the existing stop so a disabled runner cannot restart by accident. |
| Line numbers disagreed with Python | Reads, search, map and replacements count CR, LF and CRLF. Form feeds and Unicode separators stay within a line. |
| Provider test depended on POST | The test checks actual options for GET and POST. The installed ddgs 9.14.4 and separate 9.16.3 were exercised with simulated transport. |

## Recovering space in Results

A warning starts at 4,000 items. At 5,000, saves need a free slot. Finish active work. Run **Archive results.cmd** from the Workshop folder. Press Enter to preview. Review the stage names, then type **ARCHIVE** to confirm. Closing the preview keeps everything in place.

Only verified older Code stages are eligible. The newest per project and stages named in standard test, browser, backup, note, task and memory records stay. No Run, Check, Backup or Notes folders move. External links and old chat references are unknown. If the preview is empty, this utility cannot free slots.

Keep both **Originals** and **stages.zip** inside the resulting **Result archives** batch. This operation uses additional disk. For recovery, restart the utility, type **restore**, enter the batch folder name and type **RESTORE**. It checks the ZIP against the parked originals and stops on name conflicts.

## Learning and recovery

After a repeated failing test and matching command, a past repair can return as `repair_advice` when another Python file changed. The target file, function, test files and non-Python content must match. This hint has no edit payload. Read dependencies, stage a fresh fix and rerun the tests. Two matching vocabulary groups can retrieve a previous task lesson. Verify any lesson against current requirements.

Keep backups of Tasks, Learning, Results and Result archives together. A parked plan is a private JSON snapshot. With Workshop stopped, back up the active task file before copying its matching parked snapshot back under its original project hash. Check `resume_project` after restart. Restore file changes separately with project undo.

To revert this branch in a separate source checkout, return to `0d5ff2f`. Preserve private data separately. Restore any needed archived stages first and rebuild search indexes with the target version. Larger stages may exceed the earlier limits. The [source updater](SETUP.md#update-a-source-installation) has its own restore procedure.

## Scripted CAD

`build_cad` still offers plate, tray and part. For a part, use either existing `ops` or a `script` in `parameters`. For example, ask Workshop to make a plate with two holes and rounded vertical edges using this specification.

~~~json
{
  "kind": "part",
  "parameters": {
    "script": "w=50\nresult=cq.Workplane(\"XY\").box(w,30,6).edges(\"|Z\").fillet(4).faces(\">Z\").workplane().pushPoints([(-w/4,0),(w/4,0)]).hole(4)",
    "bed_mm": [45,40,12]
  }
}
~~~

This example intentionally exceeds the specified width by 5 mm. `bed_mm` is optional. It checks the current orientation, without rotating the part or allowing for a brim. The output includes a four-view preview, STEP, STL, 3MF and measurements. STEP is reopened. Both meshes are checked against the solid. Use STEP or STL with `inspect_cad`. 3MF is export only.

- Start with `cq.Workplane("XY")`. Use numeric assignments and arithmetic, followed by one expression or `result =`. A conventional `import cadquery as cq` header is optional and inert. Only the listed geometry operations run in the separate CAD environment with a 110-second timeout.
- Chain up to 32 operations with positional arguments. Shapes include `box`, `circle`, `rect`, `slot2D` and `extrude`. Select `faces` or `edges` by axis. Use `workplane`, `center`, `fillet`, `chamfer`, `cutBlind` and `cutThruAll`. For drilling, use `hole`, `cboreHole` or `cskHole`, optionally after `pushPoints` with up to 32 XY pairs.
- To try a spacer, use `cq.Workplane("XY").circle(10).extrude(12).faces(">Z").workplane().hole(8)`. For a recessed pocket, use `cq.Workplane("XY").box(40,25,8).edges("|Z").chamfer(1).faces(">Z").workplane().rect(30,15).cutBlind(-3)`.
- Downward surface area above the bed is a geometric warning. It cannot identify all support needs or check wall thickness. Verify dimensions, print orientation and any remaining clearances in a slicer. No physical print or slicer import was checked.

## Browser capture and Windows builds

`test_page` still reports layout and step outcomes under `passed`. For requested images, check `screenshots_complete` too. A failed or oversized capture identifies the affected width and records the error separately. The old helper silently dropped those errors. PNG capture has its own five-second timeout. Other interaction limits stay in place.

This checkout builds as `2.0.0-rc.6-dev`. It uses a separate backup filename and recognizes an unmodified Windows RC5.2 installation using both the published executable hash and its embedded manifest hash. Older supported upgrade paths remain. The existing [download instructions](SETUP.md) refer to published builds only. Keep the exact installer that created a backup for restore. A development executable is unsigned and intended for isolated testing.

## Model evaluation

The revised harness passed **25/26** established tasks in one live run with compact tools, medium effort, 0.15 temperature and up to 30 responses per task. These synthetic projects allow local tools, tests and retries. The single-patch baseline below uses different tasks and a different protocol. The two scores cannot be used to calculate an improvement.

The 26 tasks took 790.9 seconds across 127 tool calls. The grader could not locate the expected set of twelve converted configuration files. The log does not establish whether the model missed files or chose an unexpected output path. Undo passed after 18 calls and five tool errors. A single run does not establish reliability.

On the earlier `0d5ff2f` harness, Glimmer passed **7 of 90 attempts** on four distinct cases. The rounds scored 1, 3 and 3 out of 30. The 15 cases reserved by revision remain unseen by the model. The [aggregate record](../evidence/workshop-followup.json) contains counts and settings only.

Each attempt used a fresh copy of the historical pre-fix source and the same plain-language requirement. The model saw compact discovery with 22 tools. It could inspect files, plan and stage an edit. It had no network, command execution, apply, visible test suite or grader feedback. The first staged change to existing production Python or CommonJS ended the attempt. This is a **nine-response, single-patch trial**. A response could request several tools. It measures a narrower task than everyday interactive Workshop.

The runner used a temporary Studio profile with IQ3_XXS, 49,152 context, 53 GPU layers, one slot, Q8_0 cache, medium effort, temperature 0.15 and 4,096 output tokens per response. It randomized case order each round. Before grading, each patch was reviewed and identified by its content hash. The original hidden test ran in a separate temporary tree. The model received no reference patch or hidden test output.

| Outcome | Attempts |
| --- | ---: |
| Passed the designated test | 7 |
| Staged a patch that failed an assertion | 30 |
| Staged a patch that raised a test error | 8 |
| Reached the turn limit without staging | 38 |
| Returned an incomplete tool call | 4 |
| Reached the output limit | 3 |

There were 922 calls. Only five returned tool errors. File reads and project searches accounted for 775 calls. Median time was 94.8 seconds. These counts identify where time went. They cannot establish what the model understood. Several checks expect particular fields or wording, so some failures reflect compatibility gaps.

**Grader caveat.** One historical speed test treated two memory readings as two loads. All three patches for that case passed the original check. Only one also passed a separate check requiring independent loads. The pre-fix source failed that stronger check and the reference fix passed. [New regression](../tests/harness_rc4.py) keeps the stronger behavior covered. Retain the original 7/90 for comparisons. One passing test does not establish complete correctness.

### Settings pilot on the candidate

The same four development cases were drawn with a fixed seed and attempted once per condition on `7767876`. The turn cap stayed at nine. This is a small screen for obvious improvements. A win would still need repeated trials across the development set.

| Reasoning and temperature | Reply limit | Staged | Passed | Total time |
| --- | ---: | ---: | ---: | ---: |
| Medium, 0.15 | 4,096 | 1 | 0/4 | 421 s |
| High, 0.15 | 8,192 | 0 | 0/4 | 707 s |
| Medium, 1.0 | 4,096 | 1 | 0/4 | 332 s |
| High, 1.0 | 8,192 | 1 | 0/4 | 659 s |

The 1.0 trials also requested `top_p=0.95` and `top_k=64`. High effort took longer in both pairs. Nothing here establishes a better default. The model, loading options, favorite and production prompt are unchanged.

A separate pilot kept medium effort and 0.15 and appended a budget reminder after responses 5, 7 and 8. All four attempts staged a patch, compared with one without reminders. None passed. The four trials took 482 seconds. The added messages were confined to this pilot.

## Evidence

[Regression tests](../tests/workshop_followup.py) run through local Workshop with disposable data. [Provider compatibility](../tests/harness_regression.py) and [sampling options](../tests/harness_hard.py) are independent checks. The model benchmark uses historical development tasks only. A passing reference patch establishes that a task is solvable. Credit for the model requires its own staged patch to pass the hidden test.

The independent load regression also passed in a separate run of all 33 RC4 tests. The source updater preserved synthetic project, learning, memory and preference files and restored 386 original hashes in an RC5.2 rehearsal.

The first Windows run passed 38/39 suites. A scale assertion expected the old 400-file limit. The revised test keeps the original over-limit scenarios, asserts the new limit and adds an actual 1,500-file map and 1,501-file refusal. The second run passed 37/39 with a missing browser capture and a failed page check under concurrent load. The original page assertion lacked diagnostics. After adding capture reporting, a separate screenshot timeout and assertion details, all 40 suites at `7767876` passed. The extra suite checks portable behavior. Intermittent browser delays remain possible.

Temporary Studio profiles refreshed 27 and 22 tools twice each. A disposable Windows smoke test checked extraction, dependencies, Chromium, project memory and sample CAD. A separate Windows update test verified the original RC5.2 launcher hash and all 378 embedded manifest entries. Two upgrade and restore cycles preserved 18 synthetic private items and settings. The prior executable was self-signed. Windows did not trust its certificate chain on this PC. No trust settings changed.

## Remaining work

- **Owner choices.** Rejecting unknown arguments on writes or commands would prevent silent side effects, but harmless extra fields would also require a retry. Current calls warn. The current local web rules block some legitimate documentation and `@scope/package` queries. Narrow exceptions require explicit approval. Keep credentials and account actions excluded.
- **Memory.** A comparison used synthetic facts with the installed Studio context selector and a stubbed store. Default project mode included personal and project facts. Project-only mode excluded personal facts. Workshop queries returned just the chosen scope. No personal store was inspected or migrated. Avoid recording contradictory copies. Automatic personal context would expose notes to more tasks.
- **Validation.** Hosted CI, a live embedding model, current web ranking, a paired full-suite model comparison on both builds, 32K context, helper restart, real remote GitHub writes, a clean-machine signed install and a first chat under the installed candidate remain unverified. The local test app does not change the published links.
- **Later development.** Larger projects still use full snapshots. More work remains on calibrated lesson reuse, prompt length, web passage ranking, cancellable long jobs, retry with tests, Git history, optional execution isolation and more CAD operations. No training examples were collected for fine-tuning. No license was selected.
