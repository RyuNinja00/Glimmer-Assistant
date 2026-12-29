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

## Evidence

[Regression tests](../tests/workshop_followup.py) run through local Workshop with disposable data. [Provider compatibility](../tests/harness_regression.py) and [sampling options](../tests/harness_hard.py) are independent checks. The model benchmark uses historical development tasks only. A passing reference patch establishes that a task is solvable. Credit for the model requires its own staged patch to pass the hidden test.
