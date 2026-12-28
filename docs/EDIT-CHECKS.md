# Source checks before project edits

> Historical results for the build described below. See [Windows setup](SETUP.md) for downloads, [RC5](RC5.md) for the current preview and the [handoff](../HANDOFF.md) for development status.

**Glimmer Workshop now returns editing guidance with the [project map](../outputs/Glimmer-Studio/workshop.py).** The new `before_edit` field explains that the map contains previews, shows the order of operations for a two-file edit, and tells the assistant to continue through long files as needed. An unchanged copy can still be staged directly. The [subsequent scale tests](LARGE-PROJECTS.md) also led to counts and earlier summaries for project maps and revisions. The 21 tools, saved instructions, model profile and approval controls are unchanged.

The updated helper supplies the hint whenever `project_map` runs, including on a read-only request. It only advises extra reads for edits. A running helper must load the new code before it can return the hint. See [operations](OPERATIONS.md) before changing an existing installation. No card replacement is necessary. This is guidance, with no write gate. A model can still skip reads or call a revision tool directly.

## Results with guidance in the project map

The [map trials](../evidence/map-checks.json) used the original registration template. Only the new field was removed for the paired controls. The harness kept the server identifier, model, instructions and questions constant and reversed the order for the second seed. The starting prompt was identical in size within each pair.

| Project and seed | Without map advice | With map advice |
| --- | --- | --- |
| Two files, 113 | Read both sources and both copies, 26.8 s | Read both sources and both copies, 26.5 s |
| Two files, 237 | Read both sources, 20.0 s | Read both sources and both copies, 25.3 s |
| Nested project, 42 | No paired control in this profile | Read both sources through the second page, 27.7 s |

All three edits with the hint covered each target line before revision and preserved every original. Both paired controls also read the sources. The hint coincided with an extra readback in one pair. These samples do not prove it prevents skipped reads or saves time. The nested case passed artifact verification without a separate model readback. The unchanged copy needed a single revision call. The missing-file request produced a failed read and four folder listings, then correctly reported the missing file without writing anything.

The final profile called the correct tools for the lid measurement (5.2 mm) and the file code. The denied memory request produced no dispatch. All three final segments were correct. The whole-response checks still failed because of visible preambles. All four temporary profiles confirmed cleanup.

## Why the global instruction change was withdrawn

In the [previous trial](TOOL-WORKFLOWS.md#retry-and-remaining-decisions), the assistant could produce the right copy just from the project map. We first tested an alternative to the [original instructions](../outputs/Glimmer-Studio/Instructions.txt) that named `read_file` and demonstrated two replacements. It improved the observed edit behavior but failed an unrelated CAD check after registration. The original template was restored byte for byte. The following table covers the withdrawn global version.

| Request | Earlier wording | New wording | Fresh registration with new wording |
| --- | --- | --- | --- |
| Change two one-line files | Skipped source reads, 16.3 s | Read both sources and both copies, 29.6 s | Repeated all four reads, 30.4 s |
| Change two files in nested folders | Read both sources including the second page, 29.1 s | Same coverage, 33.2 s | Same coverage, 32.7 s |
| Stage an unchanged copy | Passed | Passed | Not repeated |
| Handle a missing target | Failed read, recovered and made no changes | Confirmed absence and made no changes | Not repeated |

Both versions produced correct copies and preserved the original file bytes in the paired trials. The first small edit still fails the full test because the model skipped reading the sources. Across two temporary profiles and different seeds, the new instructions passed the complete source and output checks on four of four actual edits. The model separately read back the changed copies on both small edits. On the longer project, the harness and Workshop verified the resulting files, but the model did not reopen the staged copies. Separate copy reads are reported independently.

The longer test included 13 previous exchanges, a 187-line Python file, a second file with labels, a README and an archive. The target lines (186 and 53) were outside the initial project preview. The first page of the Python file ended at line 180. Other lines contained the same values. To pass, the model had to map the project, read the complete targeted sources before its first revision attempt, make only the two requested changes and identify the output folder. We checked the manifest, file hashes, exact contents including untouched examples, and every original file. This is stricter than simply checking that the replacement text appeared.

The proposed global instructions added 86 input tokens in the paired run. The timings come from one request per case and condition. They exclude startup and token counting. The [evidence](../evidence/edit-checks.json) records ordered events, page coverage, output and format scores. In `attempts`, `mapped` requires a map followed by a separate read of each targeted source. A map alone scores false. `relevant` requires each target line. `complete` requires all lines of both target files. Read checks are inapplicable to the unchanged-copy and missing-file controls.

## Exact-answer requests

A separate experiment tested an instruction that explicitly asked the model to skip optional commentary for a number or code. **That instruction was rejected.** Both versions returned an exact whole response on only the plain-text control, one of six prompts. The candidate removed “per side” from the final memory value, but it also answered a lid question with 17 without measuring. The baseline called `inspect_cad` and returned 5.2 mm. Both respected a denied memory request without dispatching it. The test counted all visible text, including text sent before tool calls. No preambles, errors, approvals or warnings were stripped.

The third profile separately tested the global edit advice without the formatting reminder. The exported card matched the proposed instructions, but the model skipped the lid measurement and answered 17. Adding a request for no progress messages to the synthetic user question restored the measurement in that run. Only one of three such questions produced an exact whole reply. This does not establish a reliable fix, and the release does not rewrite user requests.

## Method and reproduction

The [test harness](../work/deferral) used four temporary Unsloth Studio profiles and 40 generation requests. The first compared the formatting reminder on six prompts in alternating order. The second compared the edit wording on four project requests, also alternating order. The third checked a freshly registered favorite and its exported JSON description against the proposed template, repeated the two edits at seed 237, then exercised unrelated requests. The first edit comparison used seed 113 on the small example and 42 elsewhere. The fourth profile used the original registration instructions and the updated project map. The historical commands reproduce the earlier conditions in memory by omitting the new field and applying the experimental wording only in the test profile. The earlier evidence identifies the scripts at the time of the original measurements, before those reproduction helpers were added.

Use the [Windows prerequisites and tested profile](TOOL-VALIDATION.md#reproduce-on-a-disposable-test-machine). Use fresh output names and run sequentially from the repository root. The offline check exercises duplicate and filtered reads, pagination, a non-unique edit failure, a corrected edit, tamper detection and fixture restoration.

~~~powershell
$py = Join-Path $env:USERPROFILE '.unsloth\studio\unsloth_studio\Scripts\python.exe'
$model = Read-Host 'Local GGUF path'
& $py -I -B work/deferral/check_guidance.py
& $py -I -B work/deferral/guidance.py --model $model --output work/deferral/format.jsonl
& $py -I -B work/deferral/source_trials.py --model $model --output work/deferral/source.jsonl
& $py -I -B work/deferral/confirm_guidance.py --model $model --output work/deferral/confirmation.jsonl
& $py -I -B work/deferral/guidance_report.py work/deferral/edit-results.json --historical work/deferral/format.jsonl work/deferral/source.jsonl work/deferral/confirmation.jsonl
& $py -I -B work/deferral/map_trials.py --model $model --output work/deferral/maps.jsonl
& $py -I -B work/deferral/guidance_report.py work/deferral/map-results.json --map work/deferral/maps.jsonl
~~~

The fixtures use synthetic files and the actual Workshop bridge with the full catalog. The harness permits only the local operations needed for each test. The test profile used the same 49,152-token manual setup and local model as the earlier comparison. These results do not establish desktop UI behavior, production latency, changes to an existing favorite, behavior with external connectors, automatic speculation or general reliability on arbitrary projects. No owner chats, keys, server IDs or private snapshots are included.
