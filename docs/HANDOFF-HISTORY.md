# Handoff history

> Earlier handoffs through December 28, 2026. Status, future work and tool counts refer to the date of each entry. For the current version read [the development handoff](../HANDOFF.md).

<details>
<summary>December 28 · Project fixes and the six decisions later approved</summary>

## Original reliability handoff · December 28, 2026

The decisions listed here have since been approved.

## Current state

The local branch `dev/project-reliability` starts at `6a2be65`, which includes the December 27 CAD corrections. Runtime `d5d2552` passed all 36 Windows suites after one isolated retry. A learning speed check exceeded its limit during concurrent tests. The [change guide](PROJECT-RELIABILITY.md) and [test record](../evidence/project-reliability.json) describe the changes, test conditions and remaining limits. The public RC5.2 source is `a297d18`. Selected installed runtime, instruction and defaults files matched that version before this work. The owner's installation and published release remain unchanged.

- Batch edits use original coordinates. Linked projects preserve unrelated changes and support backed-up refresh deletions. Project tools accept ordinary Windows names and find real source under build folders. More test runners produce counts.
- Search on 350 synthetic files went from **5.934 s to 0.731 s** median after warm-up with identical results on five queries. No embedding model ran in this timing.
- The stricter five-task trial improved from **2/5 to 5/5**. The candidate passed **24/25** on repeat. These cases were selected to expose specific bugs. They are too small and familiar to estimate overall coding ability. The later refresh guards and .NET parser change passed separate checks. The model passed 5/5 full-project previews and 5/5 single-file previews.
- The same 27 tools, stock instructions and model defaults remain in place relative to the source baseline. Per-project Python environments and npm directory reuse are optional. No personal memory, network-policy change, tool merger, remote Git write or installation was enabled.

## Code map

Start with [staging and MCP](../outputs/Glimmer-Studio/workshop.py), [project files](../outputs/Glimmer-Studio/project_files.py), [linked apply and undo](../outputs/Glimmer-Studio/project_apply.py), [execution](../outputs/Glimmer-Studio/project_run.py), [test summaries](../outputs/Glimmer-Studio/test_results.py), [search](../outputs/Glimmer-Studio/project_rag.py) and [learning](../outputs/Glimmer-Studio/learning.py). The [regressions](../tests/project_reliability.py), [model tasks](../tests/field_tasks.py) and [search timing](../tests/search_profile.py) are reproducible independently.

## Next in order

Use the [source update and restore procedure](SETUP.md#update-a-source-installation) after owner approval. Keep a complete backup. Updating individual Python files would omit new dependencies. Run the [offline suites](../tests/run_all.py) with the Studio Python environment and the required CAD and browser dependencies. For release decisions, keep the synthetic regressions and add unfamiliar tasks once the owner picks the benchmark scope.

All six questions below were answered yes. See the [implementation and checks](OWNER-UPGRADE.md).

1. Revise the web reader's public documentation URL and robots handling while keeping protection for credentials and real actions?
2. Merge overlapping tools with compatibility for old calls, then keep the change only if model results hold?
3. Build a private benchmark of 40–60 historical repository fixes, reserving a third for evaluation?
4. Add cross-project personal memory saved only by explicit request, with view and delete controls?
5. Add GitHub branch and pull request support with separate approval for every push?
6. Apply this development build to the personal installation after a verified backup and rollback check?

</details>

<details>
<summary>December 27 · CAD corrections and Windows preview releases</summary>

## CAD fixes on main after RC5.2 · December 27

The owner requested a fix for rejected XY pairs and other issues from the CAD comparison. The [capability record](CAPABILITIES.md#cad-corrections-after-rc52--december-27-2026) covers arrays, rectangular sweeps, compensated plates and argument handling. Stock CAD instructions and tool descriptions changed. The personal installation and signed RC5.2 download were left alone. Use the [source update and rollback procedure](SETUP.md#update-a-source-installation) for a source installation. Copying only workshop.py would omit the new cad_math.py dependency.

**Why earlier tests missed it.** The calculator handled scalars. The math tests checked individual answers and the CAD tests could build a valid part from supplied dimensions. Neither required the model to pass a set of calculated centers to the plate builder. The harder trials exposed six rejected XY calls. Additional attempts exposed a flat batch of eight numbers and a nested group of four drilling triples. The regression suite now checks these shapes over MCP, numerical failures, conflicting fields, recovery and actual exported geometry. A calculator can evaluate the wrong sign exactly. The drilling checks therefore also measure the intended centers and diameters independently.

**Evidence.** Replaying those eight expressions against the signed source (`a297d18`) and three successive implementations gave 0/8, 6/8, 7/8 and 8/8 correct. A disposable full source upgrade reproduced 8/8. Restore reproduced the old 0/8 behavior and file hashes. Synthetic settings, Inbox and Results survived.

**Targeted IQ3_XXS comparison.** Same four prompts, scoring, 49,152 context, medium reasoning, 3,072 generated tokens total per task and 27 advertised tools. These were isolated Unsloth Studio API sessions using real Workshop handlers. The baseline is the earlier RC5.2 comparison. Each row shows the first attempt on the final code. Scores use submitted numbers or exported solids. A missing answer or pair of files earns zero.

| Task | Score out of 100, RC5.2 → patched | Calls | Generated tokens | Seconds | Tool errors |
| --- | --- | --- | --- | --- | --- |
| Rotated fit A | 0 → 100 | 9 → 1 | 3,072 → 1,316 | 79.35 → 32.44 | 0 → 0 |
| Rotated fit B | 100 → 100 | 6 → 1 | 3,014 → 1,107 | 75.55 → 30.65 | 0 → 0 |
| Drilling A | 100 → 100 | 9 → 6 | 2,074 → 2,982 | 54.50 → 80.85 | 0 → 1 |
| Drilling B | 0 → 100 | 12 → 2 | 3,072 → 2,544 | 77.14 → 76.03 | 4 → 0 |
| Total | 200/400 → 400/400 | 36 → 10 | 11,232 → 7,949 | 286.54 → 219.97 | 4 → 1 |

Drilling A took longer. The model sent `inverse_process_matrix` with the forward matrix, received a correction and retried with `process_matrix`. Keep the distinction explicit. Silently treating one as the other could invert an already inverted correction. Both final jigs passed independent STEP and STL checks and both answers named the right files. These four unseeded trials had different cache histories and changing GPU load. They cannot establish a general speed or success rate. Further reliability testing should use fresh geometries and repeated trials. Keep incomplete tool calls out of the CAD backend.

**Intermediate failures.** An early drilling B attempt built a valid part after two malformed requests. The private runner failed while recording its hash. Independent geometric grading gave 100. After fixing the runner and shortening the descriptions, both difficult cases scored 100 on an intermediate build. Separate probes exposed silently ignored transform fields. On three subsequent drilling B trials the model ran out of tokens before delivering files, including two trials with previously unsupported batch formats. All three count as failures. The final calculator preserves grouping and order. The plate tool can apply the transform in one call.

**Verification.** Earlier versions exceeded the catalog estimate and instruction length budgets. Both original limits remain. The final instructions use 9,986 characters. Glimmer measured 3,571 tool tokens, below the listing threshold at 49,152 context. All 34 Windows suites passed across two isolated exports of the same source. All 27 handlers ran over MCP in the full, short and revised catalogs with offline network fixtures. Independent numerical checks covered 1,000 randomized rectangular sweeps and 1,000 inverse transforms. This source patch did not include physical fabrication, testing on other GPUs, desktop deployment or a new Windows installer.

## RC5.2 publication · December 27

**Current source for the signed candidate is [a297d18](https://github.com/RyuNinja00/Glimmer-Assistant/tree/a297d187182cea0fb7cc6312bd542a8ca78145f2).** See the [build hashes and release decision](RC5-VALIDATION.md) and [record of 33 suites and 20 live tasks](../evidence/rc52-validation.json). The [fresh Windows run](https://github.com/RyuNinja00/Glimmer-Assistant/actions/runs/52202758350) passed both cold vision tests with startup times above 45 seconds. The [upgrade job](https://github.com/RyuNinja00/Glimmer-Assistant/actions/runs/52202662700) remained red because public RC5 failed both initial cold starts. The registered upgrade and restore, subsequent CAD, vision and shortcut checks, and first-question readback all passed. Keep both results visible. An older 45-second limit can survive an upgrade. Use the [vision recovery steps](VISION.md#repeated-startup-timeouts-after-an-upgrade-to-rc52) if needed.

The [RC5.2 prerelease](https://github.com/RyuNinja00/Glimmer-Assistant/releases/tag/workshop-v2.0.0-rc.5.2) points to the signed build source. Later reports, tests and guides change the manifest. The public executable and ZIP were downloaded without authentication, and all 379 files matched the tag. Keep original RC5 and stable 1.6.3 available for recovery. Before promoting stable, check download trust, reboot, disconnected use and the first desktop conversation on a separate consumer Windows account, then test the 16 GB profile on hardware.

The personal source installation was backed up and updated from `5e78a09` to `a297d18`. Only the Qwen startup timeout changed by request. The [desktop checks](RC5-VALIDATION.md#desktop-upgrade-and-published-download) cover the actual favorite, CAD, cold Qwen, cross-turn calculation, idle exit and rollback rehearsal. Keep private snapshots and chats outside the repository.

RC5.2 supersedes the local RC5.1 build. Windows file version 2.0.0.7 has its own Backup-before-2.0.0-rc.5.2.zip. The supported previous Windows apps remain original signed 1.6.3 and public RC5. Do not install the two test builds on top of one another. New vision configurations allow up to 120 seconds for local worker startup after the 45-second deadline expired on a clean hosted runner. Existing values and the 60-second request timeout are unchanged. The launcher labels switch dialogs, including errors. See the [current test record](RC5-VALIDATION.md).

## RC5.1 validation history · December 27

Read the [validation report](RC5-VALIDATION.md) for the current results, unresolved failures, checksums, upgrade paths and next decisions. Signed candidate source is [fc866f1](https://github.com/RyuNinja00/Glimmer-Assistant/tree/fc866f1a924e2f58a84d30426f0b6b5547bdb130). Later test and report commits have a different manifest. Keep the exact signed binary with its recovery archive. No additional stable release or public binary replacement was made. That trial left the personal installation unchanged.

## Public RC5 Windows preview · December 27

The [initial graphical upgrade trial](https://github.com/RyuNinja00/Glimmer-Assistant/actions/runs/52198207551) stopped at the same cold-start assertion on **public RC5** before updating. That job cannot establish a regression in the new installer. Collect pre-update, post-update and restored tool results separately, retain each failure and run the UI check independently after a successful shortcut launch. A diagnostic with a separate 120-second startup setting never substitutes for the normal checks. On Windows, run `tests/harness_workers_live.py --cold-recovery MODEL PROJECTOR` with the official Qwen files for the local timeout, cleanup and retry exercise. No installed settings change.

The [first IQ4_XS trial](https://github.com/RyuNinja00/Glimmer-Assistant/actions/runs/52197204768) with the RC5.1 source verified initial setup, missing prerequisites, registration, restart and CAD. A cold vision assertion failed. The cleanup assertion also failed and no inference timing or failure category was recorded. The manual **candidate** target uses the pinned source and a revised measurement driver. Both cold starts must return the expected observation and confirm process exit. A successful retry cannot erase the first failure.

The older hosted UI check proved the favorite was visible but did not require the sample to be pasted. Unsloth Studio showed **Start new chat**. The RC5 driver now recognizes that button and requires the copied question to appear in the editor. It does not send a message. The pinned stable job is unchanged.

**Development after publication.** The initial follow-up candidate was 2.0.0-rc.5.1. Its launcher recognizes the signed 1.6.3 and public RC5 executable and manifest pairs. Keep the new download and its own Backup-before-2.0.0-rc.5.1.zip for **Restore previous** and **Refresh tools**. An existing Backup-1.6.3.zip belongs to the original RC5 download. Roll back in reverse order. Previous pilot builds and source installations still use their matching recovery methods.

**Recovery checks.** The source updater now checks the saved connector and active tasks before stopping it. Leave a disabled connector disabled. If someone edits the favorite while choosing whether to update it, preserve their edits and the proposed text. The updater checks existing manifests and recovery data, and gives each backup a unique path. Project apply and undo keep the most recent successful recovery record when a write fails. Reproduce interrupted writes, damaged backups, concurrent edits and connector state with `tests/recovery_conflicts.py`. Run `tests/windows_chain.py` with three separate extracted app directories in release order. These tests never require the owner's settings.

The first [public RC5 hosted run](https://github.com/RyuNinja00/Glimmer-Assistant/actions/runs/52194407416) reached Unsloth Studio but stopped before starting the Glimmer install. A Win32 checkbox read returned zero for both states. On the signed app and the new build, the accessibility toggle matched the Windows Forms property for both fresh and registered forms. The test now checks that value without changing it. The first hosted request to the Unsloth website returned HTTP 403. The pinned official installer downloaded and verified separately.

The [second public install](https://github.com/RyuNinja00/Glimmer-Assistant/actions/runs/52195321671) passed on a fresh hosted Windows runner with the full Unsloth Studio setup, IQ3_XXS, Qwen and a real registration. The manual workflow has an **upgrade** option for the published app and a pinned build of [RC5.1](https://github.com/RyuNinja00/Glimmer-Assistant/tree/fc866f1a924e2f58a84d30426f0b6b5547bdb130). It runs both graphical switches on the disposable runner and checks the existing shortcut, registration, settings, projects, models and tools on both sides. It compiles the candidate from source without a private signing key.

The owner requested publication of the tested [RC5 app](https://github.com/RyuNinja00/Glimmer-Assistant/releases/tag/workshop-v2.0.0-rc.5). The release tag points to `f791d57` on the history of `main`, the exact source embedded in the signed app. The release offers **Glimmer.exe** and the same app in a ZIP with the guide. Match both hashes against the [build report](RC5-INSTALLER.md). The development branch and `main` have moved on to RC5.1. A rebuild from those files will differ.

Keep [setup](SETUP.md) and the README in sync on `main` and `codex/rc5-validation`. The signed 1.6.3 app opens help on the former and RC5 on the latter. Keep [1.6.3](https://github.com/RyuNinja00/Glimmer-Assistant/releases/tag/workshop-v1.6.3) as the stable release. Use the [signed upgrade](SETUP.md#upgrade-the-163-app) only for original 1.6.3 app installations. [Source updates](SETUP.md#update-a-source-installation) have their own backup. Earlier RC executables share version numbers and cannot be upgraded by this signed switch.

Before stable promotion, test the signed package on an independent Windows PC including trust prompts, reboot, offline reopening, a new desktop chat and image reading. Repeat on a desktop RTX 5070 Ti. The reports below describe specific earlier snapshots and decisions.

## RC5 installer with automatic Qwen setup · December 27

Use [the signed build report](RC5-INSTALLER.md) to identify the `f791d57` ZIP, reproduce the checks and see what still needs a clean PC. The report commit changes documentation and the manifest only. The executable contains the earlier manifest from the linked build commit. The public 1.6.3 installer has not changed.

The Windows test app now offers Qwen on the first screen and during a supported signed 1.6.3 upgrade. Keep [setup and retry instructions](VISION.md#set-up-qwen-on-windows) with the app. The latest source installer and interactive updater offer the same download. The desktop default is checked for setup and upgrade, unchecked on ordinary starts. The source prompt needs a Yes. The running assistant, main model profiles, saved instructions and tool approvals are unchanged.

The installer baseline is `5e78a09`. Keep the previous test packages and the public 1.6.3 release. RC5 builds share the same Windows version, so verify the executable hash and use the matching download for rollback. Earlier signed RC5 editions cannot be upgraded in place by the 1.6.3 file switch. Repeat the [installed connector checks](VISION.md#verify-worker-shutdown-in-unsloth-studio) on clean Windows systems and on the 16 GB profile before stable promotion.

</details>

<details>
<summary>December 27 · Vision, desktop and project verification trials</summary>

## On-demand Qwen vision · December 27

The installed RC5 connector at `30ec4bf` detected the Qwen3-VL-2B-Instruct Q4_K_M model and matching F16 projector without a restart or profile change. The [Windows guide](VISION.md#set-up-qwen-on-windows) links the tested files. [Measurements and hashes](../evidence/qwen-vision.json) cover the real CPU worker and its five-minute idle shutdown. Keep GGUF files, local settings and chat logs out of releases.

This update adds documentation, evidence and regression coverage. It leaves the runtime, tool catalog, default settings and signed downloads unchanged. Fresh PC setup, end-to-end desktop chat timings for these prompts, general OCR accuracy and GPU memory savings remain unverified. To undo the optional automatic setup, unload the worker and move only the added pair out of `Models/Vision`. A source rollback preserves local models.

## Managed vision integration · December 27

RC5 now includes the [vision unload fix](VISION.md) from `daefa86` on top of `15283f5`. The updated screenshot path keeps field recognition. The earlier Linux results below describe the original branch. Use the source updater's restore option with the archive for this update to return to the previous installation. The signed test packages described below predate this integration.

See [Windows results](CAPABILITIES.md#rc5-vision-cancellation-on-windows--december-27-2026) for the two-image failure, corrected behavior, CPU inference and CAD checks. The real-model comparison used synthetic inputs through isolated connectors. It did not exercise a physical secondary GPU, measure VRAM recovery or validate desktop chat permission behavior. Existing RC5 pilot limitations remain open.

## Installed desktop comparison · December 27

The [Windows desktop comparison](RC5-DESKTOP.md) upgraded the source installation from `41ad89d` to `fc0b300` with customizations and all 27 tools preserved. Both builds passed six paired tasks. The updated build took less time in one pass. Repeat in alternating order before making a speed claim. The Markdown exponent issue persists, an extra desktop revision was cancelled at the permission prompt and desktop denial remains untested. Five restores passed on a disposable copy. Keep the [earlier limitations](RC5-SMALL-TASKS.md) open and retain stable 1.6.3.

## Small-task follow-up · December 27

The signed test package for that round used [fc0b300](https://github.com/RyuNinja00/Glimmer-Assistant/tree/fc0b300f418854c36e05d5efbcba41c91d377264). See the [paired results, test coverage and release limits](RC5-SMALL-TASKS.md). At the time of those trials the installed source was still on the preceding pilot. Its customizations survived a separate update and rollback rehearsal.

The first learning call on a fresh database became faster. Repeat reads were effectively unchanged. Previously an interrupted migration could leave partial tables, and restoring an older file under a running helper could skip migration. Both failure paths are covered. The other corrections cover duplicate receipt data and deletion counts. Consumers of the duplicate check and hash in small project replies should read the inline manifest or use `full=true` on the original request.

The new signed package passed all 31 Windows suites. Compare the timing components as well as overall time. Record whether samples have warm prefixes and how much draft text the provider accepted. Repeated examples are favorable to speculation. Keep the 27 tools, existing inference settings and owner preferences. The next independent test needs a new Windows profile and an operator for first setup, registered graphical upgrade and rollback, real downloads, reboot, offline launch and trust prompts. A physical 16 GB test remains open. Keep the source updater and signed app workflows separate.

## Previous pilot · December 27

Start with the [Windows pilot results and remaining checks](RC5-PILOT.md). The installed source and local self-signed test package use [41ad89d](https://github.com/RyuNinja00/Glimmer-Assistant/tree/41ad89d75c59b75596a0c7adbf0a86cbbb4a3f60). The report adds documentation and updates the manifest. Use the executable hash to distinguish local builds. Keep stable 1.6.3 available.

Windows passed 31/31 suites. The two full live comparisons favored RC5 on large project counts and continuity. The extra small-task comparisons showed longer elapsed time despite fewer calls. Recheck short responses under controlled load before changing defaults. File-only restore exposed stale discovery twice. The corrected registered lifecycle passed twice, and the separate graphical restore showed the pending discovery step on a copy with no registration.

Limit distribution to a small pilot. A fresh Windows account still needs a complete signed first run and registered graphical upgrade and restore, including actual downloads, desktop chat, reboot, offline launch and trust prompts. Test physical 16 GB hardware separately. Desktop approval succeeded. The owner opted out of the desktop Deny trial. Leave saved permissions untouched. Keep snapshots, chats, installer builds and signing material private.

## Earlier installed RC5 and signed test build · December 27

The [earlier deployment report](RC5-DEPLOYMENT.md) covers [d78d7a6](https://github.com/RyuNinja00/Glimmer-Assistant/commit/d78d7a690a553b66e7e4d9649dcdb6220e44cf28).

The three Windows runs passed 30/30 each. A Node.js case found that even a correct answer could leave a failed package marked verified in learning. Check both the task receipt and stored procedure after repeated suite passes. Keep the ordinary suite path free of extra history scans. API decisions and desktop cancellation were exercised separately.

## Project stop and multi-step builds · December 27

Use the latest RC5 source or its own signed test executable for this round. Earlier RC5 builds lack the Activity stop control. Keep signed 1.6.3 and older RC5 packages separate. See [how to stop a project command](RC5.md#checking-an-edit) and the [capability record](CAPABILITIES.md). The source updater and executable updater are separate paths. Neither updates an existing RC5 executable to a newer RC5 executable.

Run the [Windows stop test](../tests/harness_stop.py) with the Unsloth Studio Python and the [complete suite](../tests/run_all.py). The stop test uses a real loopback MCP request, an isolated helper and a delayed command. Confirm the last stop independently of the most recent command. A quick recovery can finish before the next display refresh. Previously, retrying the suite alone could mark the whole task as verified in learning. Check both the stored record and the task receipt when a required second step did not run.

## Project verification recovery · December 27

The [comparison and failures](RC5-VERIFICATION.md) cover the earlier `fbbb343` runtime. It adds explicit disclosure of unstarted checks to the `fb95974` project fixes and skips reading unrelated history on ordinary passes. The [recovery replay](RC5.md#reproduce-an-unavailable-verification-step) gained a real missing-command case in `510a907`. Use both replay modes alongside the original transfer trials. Review the final answer as well as the grade. A closed task alone cannot prove verification. Keep approvals and all original command capabilities in place. The [capability record](CAPABILITIES.md) describes the recovery fields and rollback.

The Windows API tests used isolated projects, the existing uncensored 30B model and real MCP. The final runtime passed 12/12 changing-rule cases compared with 9/12 on `952c332`, all 29 Windows suites and six controlled recovery cases. Two failed launches during the final comparison recovered successfully. Confirm a required secondary check, a multi-step project and desktop approval behavior next. A full scan may still be slow when an actual retry or explicit history request needs evidence in a crowded Results folder. Do not grant verification based only on the saved pending folder.

## RC5 Windows follow-up · December 27

Use [the Windows report](RC5-WINDOWS.md) for the earlier release checks, failures and desktop evidence. The local signed candidate was built from `9c2f616`. The later source and tests have their own manifest. Preserve the signed artifact separately. Public stable remains 1.6.3.

Keep the owner's local uncensored target, automatic speculation, 49,152 context, one slot and existing reasoning preference. DFlash-2 worked on the original target via a standalone backend but cost more time on the 12 GB machine. Do not put a draft file next to the normal model for routine tests. Check the actual mode independently of the requested mode. There is no 16 GB result.

Prioritize a repeatable test of mixed command outcomes on one staged copy. Preserve independent checks of the delivered manifest, modified tests and stale results. Use the documented and original challenges separately. Keep approval decisions in Unsloth Studio and verify new registrations with a fresh chat. The Activity window cannot infer the reason for idle time.

</details>

<details>
<summary>December 26 · CSV, vision lifecycle and recovery</summary>

## CSV follow-up · December 26

The `summarize_csv` description now shows how to quote column names with
spaces. The [capability record](CAPABILITIES.md) includes the live
comparison. Verify the hint and calculation through `tests/harness_context.py`.
Restart the Workshop helper when testing a new export so the client sees the
current tool descriptions.

## RC5 Windows validation branch · December 26

`codex/rc5-validation` builds on `194aa3d`. See the
[capability record](CAPABILITIES.md) for the live failure, changes,
timings, limits and rollback. The two new visual checks concern named fields
in browser screenshots and counts in generated CAD projections. Browser
connections are now scoped to a single render. No profile update is required.
The live OCR and CAD pass needs the optional local CPU model and projector.
The ordinary offline suite alone did not catch the original failure.

## RC5 managed vision unload race follow-up · December 26

Development branch `codex/rc5-vision-unload-fence`, based on `194aa3d`.
Two previously failing event-gated regressions reproduced old image preparation
restarting a managed worker after unload, and a buffered old success publishing
a new observation/cache entry after unload. The inspection generation now
starts before image preparation and follows an entire multi-image, browser
preview, screenshot or CAD vision operation. Unload invalidates managed
prewarm, worker start/retry and result publication, and an outstanding old
request cannot hold a new worker resident past its idle expiry. An unmanaged
endpoint and ordinary completed-cache or pixel-only results keep their existing
behavior. No defaults, model settings, prompts, tools, permissions or hardware
configuration changed. On Linux, all 20 vision and seven visual/CAD/screenshot
fixture tests passed (27 total); see [capability record](CAPABILITIES.md).
No Windows Studio or real GPU measurement; the owner installation is unchanged.
The [physical connector checks](VISION.md#verify-the-running-studio-connector-releases-memory)
remain required before making performance or memory claims.

## RC5 recipe and vision lifecycle follow-up · December 26

Development branch `codex/rc5-recipe-vision`, based on RC5 `a8ce0d1`.
An undo of a genuinely applied change now retires only the finished recipe
linked to that exact backup receipt, rather than the most recent unrelated
recipe for the same project. Legacy unlinked recipes are not guessed. Vision
status adds owned process identity and explicit exit confirmation, prevents
older prewarm/request retries from restarting after unload, and retains a
process handle when exit is unconfirmed. No tool schema, default profile,
model settings or permission changes. See [capability record](CAPABILITIES.md)
and [same-connector lifecycle trial](VISION.md#verify-the-running-studio-connector-releases-memory).
Use RC5's existing 12-run held-out trial with the actual owner model; physical
Windows/GPU timings remain pending. The owner's installation is unchanged.

## RC5 source candidate · December 26

The owner approved changes to the existing installation and prioritized learning and meaningful comparisons. The historical installation hold is superseded. [RC5](RC5.md) is on `codex/rc5`. The owner's physical PC was unavailable. A files-only upgrade and restore on a temporary copy of `36db0a2` preserved five synthetic customizations and nine settings or private items, then restored all 352 original files and tool definitions. This rehearsal did not contact Studio.

The [capability record](CAPABILITIES.md) covers the changes and reversal. RC5 keeps the audited RC4 hard graders, prompt, tool inventory and defaults. It adds a repeatable learning trial and a separate changing-rule challenge. The [original benchmark](../tests/harness_hard.py) remains available. The paired runner compares exactly the same tasks across conditions and reports missing or unmatched data. Simulated Studio responses exercised both builds through all 12 changing-rule runs and the report comparison. There is no new live language model score.

The [first full 27-suite Windows pass](https://github.com/RyuNinja00/Glimmer-Assistant/actions/runs/51968244321) preceded the journal optimization and terminal color fix. See the [latest Windows runs](https://github.com/RyuNinja00/Glimmer-Assistant/actions/workflows/source-checks.yml?query=branch%3Acodex%2Frc5) for the selected revision. Check the Studio job separately, including the temporary profile removal. The standalone registration job lacks CAD. The suites job includes it.

Use **Try RC5.cmd** in a prepared source folder. The quick check is scripted. The optional live trials run programs with user permissions. Use an isolated test account. Before promoting RC5, check the owner's actual model, favorite, project workflow, learning retention and errors. The source archive contains no signed executable.

</details>

<details>
<summary>December 25–26 · RC4 audits, test evidence and release planning</summary>

## RC4 run evidence branch · December 26

`codex/rc4-run-evidence` builds on the December 25 audit. See [the capability record](CAPABILITIES.md#rc4-run-history-and-test-evidence--december-26-2026) for command privacy, test evidence, task history and rollback. Existing private records stay on disk. The 27 tools, prompt and settings are unchanged. See the RC5 authorization above.

The Linux run passed 21 of 24 suites. Windows credential support and the Windows Python launcher were unavailable. Separate checks passed 18 portable regressions and the capability fixtures with the Windows controls import isolated. The focused RC3, RC4 and proof suites passed 83 tests after the added assertions. All 26 benchmark self-tests passed with Chromium and CAD, including the five stricter graders. These checks used scripted solutions. A separate 12-topic probe through three MCP tools preserved the text and requested search mode in all 36 calls on each of main and this branch. Providers were fixtures.

The [Windows run](https://github.com/RyuNinja00/Glimmer-Assistant/actions/runs/51963947579) passed both jobs at runtime commit `d6e1866`. The suites job passed all 24 suites with CAD installed and compiled the unsigned launcher. The Studio job discovered all 27 tools twice and removed its temporary profile. It skipped the CAD test because that job has no CAD environment. Later changes only affect tests, documentation and release hashes. Live model performance, desktop chat, provider coverage, the owner's installation and signing remain untested here.

## RC4 audit branch · December 25

Review [the audit and remaining limits](CAPABILITIES.md#rc4-search-browser-and-csv-audit--december-25-2026) on `codex/rc4-audit`, based on `9e87c77`. It corrects browser false positives, short text retrieval, generated search lengths, topic URLs, tool argument repair and CSV results. Workshop SafeSearch remains off by default. Native Unsloth Studio search has a separate moderate default. No installation, stable release or model settings changed. Before promotion, test with the actual model and live providers, compare desktop image and text delivery, and check any provider-side limitations separately. See the RC5 authorization above.

## Where things stand

| Item | State |
| --- | --- |
| `main` | **2.0.0-rc.4**, a preliminary source release with 27 tools. It includes the December 24 updates below. |
| Stable download | Signed [1.6.3](https://github.com/RyuNinja00/Glimmer-Assistant/releases/tag/workshop-v1.6.3) with 21 tools. No signed RC3 or RC4 exists. |
| Owner's PC | Last recorded source installation at RC4 `36db0a2`. All 27 tools connected and a test call worked at that time. The owner is open to updating it. Check its actual version first. |
| Model | Muse-Glimmer 1.5 30B Uncensored IQ3_XXS on a 12 GB RTX 4070 Ti, 49,152 context. See [the profile](RECOMMENDED.md). |

**The owner's goal.** One local assistant for coding, CAD, documents, research, shopping and project continuity, as close to Astra's capabilities as local hardware allows. Uncensored defaults, user control and honest verification come first. See [what the owner wants](HARNESS-DEVELOPMENT.md#what-the-owner-wants).

## Recent changes

| Change | Commit | Record |
| --- | --- | --- |
| RC3: run code, apply with undo, saved plans, GitHub import, readable errors | `6e32fa9` | [RC3](RC3.md) |
| RC4: learning from outcomes, call repair, edit and run in one call, speed test | `22bd817` | [RC4](RC4.md) |
| Speed test no longer reports timing noise as a gain | `36db0a2` | [Speed test](RC4.md#speed-test-on-the-4070-ti--december-23-2026) |
| Updater keeps files the owner edited | `7670423` | [Capability record](CAPABILITIES.md#updater-keeps-edited-files--december-24-2026) |
| `break_code` proves tests, `summarize_csv` filters and totals exactly | `4cb98ac` | [Weakest tasks](RC4.md#weakest-tasks--december-24-2026) |

**What the measurements say.** RC3 and RC4 [tied on the hard benchmark](RC4.md#rc4-against-rc3--december-23-2026), and learning showed no clear gain yet. The December 24 update made filtered CSV totals about ten times faster. It passed all 60 benchmark runs, so that benchmark is now too easy to show further progress.

**Windows check.** The manual [Windows check](../.github/workflows/source-checks.yml) [passed on `main`](https://github.com/RyuNinja00/Glimmer-Assistant/actions/runs/51899455771) at `ae571e4` on December 25, with every change above included. Run it again after behavior changes. Read both jobs, because the run still shows green if only the Unsloth Studio job fails.

## Next, in order

1. **Try RC5 on the owner's PC when available.** Follow [the update steps](SETUP.md#update-a-source-installation). Five files there hold the owner's own paths or wording, including `outputs/Start-Glimmer.cmd` and `outputs/Start-Glimmer-64K.cmd`. Keep them when the updater asks. Then run a full chat in the Unsloth Studio window with a synthetic project, including `run_project` and `apply_project` preview.
2. **Check learning in daily use.** After about a week, compare the failure rate by week in **Learning.cmd**.
3. **Build, sign and test an installer.** Only the owner's key can sign. See [the build steps](MANUAL.md#windows-app-build).

Suggested to the owner and not approved: a harder benchmark based on their own projects, and starting the helper with Windows.

## Known limits and untested paths

- **Not tested:** a signed RC3 or RC4, a first installation of RC4 from source on a clean PC, other graphics cards including the 5070 Ti, and weeks of real use with learning on.
- **Small samples:** benchmarks used synthetic projects on one PC with two to four runs per task. They show large changes only.
- **`run_project` is not a sandbox.** It runs programs as the Windows user and they can reach the internet.
- **The helper does not start with Windows.** Run **Start Glimmer.cmd** after each restart.
- **Web access:** the tested Reddit thread was denied by site rules and Amazon showed a challenge. Signed-in browsing, purchases and CAPTCHAs are outside the reader. Authenticated Reddit access is unverified.
- **Documents and CAD:** no OCR in the document reader and no spreadsheet recalculation. Geometry checks do not prove physical fit or strength.
- **Older open work** on browser images, memory and long context is in [the history](HANDOFF-HISTORY.md#open-work-in-order) and the [development record](HARNESS-DEVELOPMENT.md#next-engineering-work).

## Rules that protect the design

- **Keep defaults.** Do not change uncensored defaults, permissions, sampling or the tuned model profile without the owner's approval. Never add a filter or refusal.
- **Keep the tool list under 10% of the context window.** Past that Unsloth Studio hides every tool behind a search step. The list takes about 3,524 tokens against a test limit of 3,530, so it is shown directly from about 36,000 tokens of context. The prompt is also at its budget of about 10,000 characters. Shorten something before adding anything.
- **Learned text goes only into tool results,** never the prompt or tool list. Changing those re-reads the whole chat. Learning must fail silently so it can never break a tool.
- **Look at the tool result that misled the model** before adding prompt text.
- **Leave private data out of Git:** the installed folder, chats, credentials, personal projects, backups and model weights.

## Code map

| Concern | Files |
| --- | --- |
| Tool catalog, files, errors, redaction, edits | [workshop.py](../outputs/Glimmer-Studio/workshop.py) |
| CSV questions | [csv_query.py](../outputs/Glimmer-Studio/csv_query.py) |
| Running code and proving tests | [project_run.py](../outputs/Glimmer-Studio/project_run.py), [Run settings.json](../outputs/Glimmer-Studio/Run%20settings.json) |
| Apply, undo, linked folders, GitHub import | [project_apply.py](../outputs/Glimmer-Studio/project_apply.py), [link_project.py](../outputs/Glimmer-Studio/link_project.py) |
| Saved plans | [project_tasks.py](../outputs/Glimmer-Studio/project_tasks.py) |
| Learning and call repair | [learning.py](../outputs/Glimmer-Studio/learning.py), [learning_admin.py](../outputs/Glimmer-Studio/learning_admin.py), [call_repair.py](../outputs/Glimmer-Studio/call_repair.py) |
| Speed test | [speed_tune.py](../outputs/Glimmer-Studio/speed_tune.py) |
| Project memory and optional Pi | [project_memory.py](../outputs/Glimmer-Studio/project_memory.py), [pi_advice.py](../outputs/Glimmer-Studio/pi_advice.py), [pi-memory.mjs](../outputs/Glimmer-Studio/pi-memory.mjs) |
| Project search and local vision | [project_rag.py](../outputs/Glimmer-Studio/project_rag.py), [vision_worker.py](../outputs/Glimmer-Studio/vision_worker.py) |
| Documents | [document_text.py](../outputs/Glimmer-Studio/document_text.py), [bring_files.py](../outputs/Glimmer-Studio/bring_files.py) |
| Research, shopping and browser | [research_tools.py](../outputs/Glimmer-Studio/research_tools.py), [browser_reader.py](../outputs/Glimmer-Studio/browser_reader.py), [browser-read.cjs](../outputs/Glimmer-Studio/browser-read.cjs), [browser-check.cjs](../outputs/Glimmer-Studio/browser-check.cjs) |
| CAD | [cad.py](../outputs/Glimmer-Lab/cad.py), [cad_preview.py](../outputs/Glimmer-Studio/cad_preview.py), [reference hashes](../outputs/Glimmer-Studio/dependencies.json) |
| Prompt and settings | [Instructions.txt](../outputs/Glimmer-Studio/Instructions.txt), [defaults.json](../outputs/Glimmer-Studio/defaults.json), [preferences.py](../outputs/Glimmer-Studio/preferences.py) |
| Helper, connection and health | [bridge.py](../outputs/Glimmer-Studio/bridge.py), [controls.py](../outputs/Glimmer-Studio/controls.py), [health.py](../outputs/Glimmer-Studio/health.py), [studio_admin.py](../work/studio_admin.py) |
| Install and update | [install.py](../work/install.py), [source_update.py](../work/source_update.py), [Glimmer.cs](../work/windows/Glimmer.cs), [windows_model.py](../work/windows_model.py) |

**Adding or renaming a tool** also means updating `health.py`, `controls.py`, `work/install.py`, `work/deferral/catalog.py`, `work/deferral/check.py`, the launcher text in `work/windows/Glimmer.cs`, the count assertions in `tests`, the prompt and the user guides.

## Test and publish

1. Run `tests/run_all.py` with the Unsloth Studio interpreter. It runs every offline suite. [Setup for developers](MANUAL.md#1-prepare-the-workstation).
2. For behavior changes, compare with the previous version using [tests/harness_hard.py](../tests/harness_hard.py). Keep failed runs in the record.
3. Record the change, side effects and how to reverse it in [the capability record](CAPABILITIES.md).
4. Stage only intended files and check them for private paths and IDs. Run `tests/verify_release.py --refresh-from-index`, stage [SHA256SUMS](../SHA256SUMS) and run `tests/verify_release.py` again. Documentation edits need this too, because the installer and updater check every listed file.

Results behind each claim are in the [evidence index](../evidence/README.md).

</details>

<details>
<summary>December 22 · RC3 and the earlier harness</summary>

## RC3 · December 22, 2026

RC4 is built on **2.0.0-rc.3**. Read [AGENTS.md](../AGENTS.md), then [the RC3 record](RC3.md). It lists every change, limit and untested path. The signed stable download is still 1.6.3. The owner's installed copy has not been updated.

RC3 gives Glimmer a work loop: map, edit, **run**, read the failure, fix, **apply with undo**, and a saved plan. It also makes tool errors readable. Uncensored defaults, permissions, sampling and the tuned model profile are unchanged. Keep them that way.

**Next, in order**

1. On the owner's PC run `tests/run_all.py`, then **Update Glimmer.cmd**. Try `run_project` and `apply_project` in a desktop chat.
2. Run `tests/harness_hard.py --repeat 3` for a first competence score. Then compare `--effort high`. Change a default only if the pass rate improves beyond its 95% range.
3. Work on the weakest tasks first. Look at which tool result misled the model before adding prompt text. The prompt is at its 10,000-character budget, so replace wording rather than append.
4. Build, sign and test an installer.

| Area | Files |
| --- | --- |
| Running code | [project_run.py](../outputs/Glimmer-Studio/project_run.py), [Run settings.json](../outputs/Glimmer-Studio/Run%20settings.json) |
| Apply, undo, linked folders, GitHub import | [project_apply.py](../outputs/Glimmer-Studio/project_apply.py), [link_project.py](../outputs/Glimmer-Studio/link_project.py) |
| Saved plans | [project_tasks.py](../outputs/Glimmer-Studio/project_tasks.py) |
| Error text, file rules, redaction, edits | [workshop.py](../outputs/Glimmer-Studio/workshop.py): `explain`, `filename`, `redact`, `_near_match` |
| Updating a source install | [source_update.py](../work/source_update.py), [Update Glimmer.cmd](../Update%20Glimmer.cmd) |
| Tests | [harness_rc3.py](../tests/harness_rc3.py), [harness_hard.py](../tests/harness_hard.py), [run_all.py](../tests/run_all.py), [manual Windows workflow](../.github/workflows/source-checks.yml) |

**Keep the tool list under 10% of the context window.** Past that Unsloth Studio hides every tool behind a search step. `tests/harness_rc3.py` enforces the budget. The list takes about 3,524 tokens, so it is shown directly from about 35,000 tokens of context. A new tool must be added to the lists in `health.py`, `controls.py`, `work/install.py`, `work/deferral/catalog.py`, `work/deferral/check.py`, the launcher text in `work/windows/Glimmer.cs` and the count assertions in `tests`.

## Before RC3 · December 22, 2026

The latest [Windows timing and vision study](WINDOWS-PROMPT-REUSE.md) follows the [first visual validation](WINDOWS-VISUAL-VALIDATION.md). Read [AGENTS.md](../AGENTS.md) and the [capability record](CAPABILITIES.md) before editing. The installed 21-tool profile and the 23-tool development source are still separate. Keep the owner's customized favorite, model, permissions and search preferences intact.

The baseline for this pass was `29538b4`. In eight matched streaming tasks the revised source needed 26 model turns, down from 28. The seeded runs went from 237.21 to 205.04 seconds. Repeating the revised tasks without the fixed seed took 111.81 seconds with 94.4% reported prompt reuse. Omitting the seed changes sampling. Never enable this by silently changing an installed profile. Explicitly benchmark with `--unseeded` where appropriate. The hard-coded arithmetic example remains ambiguous and task ordering still varies. Retain failed cases in the evidence.

Next, measure real desktop cache behavior with disposable profiles and repeat in reverse order. Investigate unnecessary project lookups and test varied image labels. Preserve the visual worker's actual verdict alongside deterministic panel evidence. Before deploying, back up the installed helper, settings and favorite and rehearse upgrade and rollback on a separate profile. Stable 1.6.3 and RC2 remain unchanged. Keep the Windows workflow manual.

</details>

<details>
<summary>December 21 and earlier · Browser, installation and tool experiments</summary>

## Earlier handoff · December 21, 2026

Read [AGENTS.md](../AGENTS.md) and the [Harness V2 development record](HARNESS-DEVELOPMENT.md) before editing. The owner wants Glimmer to get as close as practical to Astra's capabilities on local hardware. Prioritize uncensored defaults, user control, independent multi-step work, accurate verification and easy graphical setup. Preserve the working model, all 21 Workshop tools, private state and the owner's custom favorite. Do not reapply the original proposal.

The latest runtime is `61ba146` on `codex/harness-v2`. The development PC has the browser and search updates. The signed RC2 executable is older. Keep stable 1.6.3 available. This handoff documents the latest retest without changing the runtime.

**Next task.** Reproduce the [desktop findings](HARNESS-DEVELOPMENT.md#what-the-owner-retest-exposed) with synthetic fixtures in `tests/browser_images.py`. Correct transparent placeholders and misleading attachment counts first. Then verify label-based selection, duplicate handling across calls, browser diagnostics and search recovery. Test both the MCP result and what the desktop tells the user. The [ordered work list](HARNESS-DEVELOPMENT.md#next-engineering-work) describes acceptance checks and optional vision and retrieval work.

## Browser follow-up after RC2

Development continues on `codex/harness-v2`. See [the capability record](CAPABILITIES.md#browser-images-and-search-recovery) for the changes, test results and recovery. The signed RC2 build stays separate. The modified Workshop helper, favorite and connector were checked on an existing Windows installation. Keep private backups, local customizations and chat data out of the export.

Start a fresh chat from the updated favorite. Ask for three book covers from https://books.toscrape.com/ and a source link, then ask for two more titles only, then their covers. Check the tool cards, actual titles, attachment counts and panel activity. Run `tests/browser_images.py` with the Unsloth Studio interpreter and Workshop Chromium dependencies for the controlled cases. A saved favorite can retain older instructions during a normal upgrade. Check its browser guidance separately from the registered schema.

The owner completed a separate three-response retest. [Aggregate evidence](../evidence/browser-follow-up.json) records the observed failures. Repeat after the next fixes. Different clients and a clean Windows installation still need testing. Native panel hangs and tool-history errors need separate Unsloth Studio investigation if they recur.

## RC2 search and installer changes

Continue on `codex/harness-v2`. See [search defaults and tests](CAPABILITIES.md#search-defaults-in-rc2). The owner requested the least filtered available defaults. RC2 is Windows 2.0.0.2 and uses a separate build directory. The stable download stays at 1.6.3. Keep the original signed releases for rollback. Use the matching download to reverse an upgrade. The updater has no RC1-to-RC2 migration.

The customized source installation received the project context changes and a separate, backed-up search update. Two desktop chats verified paging, cross-chat continuity, project editing, Chromium and CAD before the search change. RC2 search checks use the API and MCP. Repeat desktop routing on a clean installation before promotion. Avoid publishing personal prompts, exports, logs and rollback archives.

## Historical snapshot after RC1 · December 21, 2026

The [project context change](PROJECT-CONTEXT.md) builds on RC1 commit `cf71e39`. The intermediate development build still carried the RC1 launcher version.

The customized source installation was backed up and upgraded to RC1 after the original candidate record below. Its real desktop chat passed CAD, math, project search, clipped-line continuation, memory, shopping, revision and browser checks with owner approvals. The project changes were first tested with temporary data and subsequently verified in the installed assistant, including map continuation. Preserve the installed favorite, registration and active model. Use a fresh backup before the next deployment.

Run `tests/harness_context.py` in addition to the existing suites. Keep `work/deferral/scale.py` and the full-manifest assertions intact. They cover the complete local interfaces. The new suite covers MCP paging, link previews, escaped text, change summaries and recovery. Timing alone cannot establish correctness. Check tool calls, readbacks and all staged hashes.

## Harness V2 candidate · December 21, 2026

Continue on **codex/harness-v2** from development base <code>d0f4eab</code>. The signed public 1.6.3 baseline is <code>workshop-v1.6.3</code> at <code>f3f0a58</code>. Do not replay the original proposal. The [candidate record](HARNESS-V2.md) covers integration, opt-in access, test results and rollback. See [measured trial data](../evidence/harness-v2.json) for individual runs. The static instructions, portable configuration, hardware profiles and manual-only Windows workflow remain unchanged from the development base.

At the time of the RC1 comparison the installed card had 21 enabled tools, earlier schemas and a personal prompt. The temporary registration test used a separate backend and loopback port. The model trials used local API requests with externally dispatched, isolated MCP calls. Later desktop tests and targeted upgrades are recorded above.

Before stable promotion, verify a clean first run and an actual update and restore in disposable Windows accounts, including restart, tool refresh and a new chat. Repeat the matched tasks in the desktop app, check the 16 GB GPU profile on hardware and verify Reddit only with authorized app access. Keep 1.6.3 available. Never include the private working directory, logs, credentials, attachments, signing material or rollback copies in a public export.

## Earlier development context

**Continue the existing Glimmer Workshop favorite inside Unsloth Studio.** The owner wants one local assistant for coding, CAD, documents, research, comparison shopping and project continuity. Preserve the working 4070 Ti profile and make common workflows automatic. The active implementation is in [outputs/Glimmer-Studio](../outputs/Glimmer-Studio). Desk, Lab and the native CAD pilot are separate research history. The Workshop still uses the Lab CAD engine.

Read the [owner's development rules](../AGENTS.md) before editing. Obtain approval before introducing a new limitation outside the request. Record capability changes, test them and keep rollback available. Protect existing projects, credentials, the model profile, drivers, BIOS and clocks. The rules also live in the Workshop folder and the saved prompt includes the disclosure requirement.

## Start in the right place

| Situation | First action |
| --- | --- |
| Original workstation | Run **Check Workshop.cmd** inside the installed Workshop with Unsloth Studio open. Compare the saved profile and settings with the [observed environment](../evidence/workshop-environment.json). Use the existing assistant. |
| New PC | [Windows app](SETUP.md) and [GPU options](NVIDIA.md). Use the original launcher for an existing registration. |
| Upgrade, troubleshooting or rollback | Read [operations](OPERATIONS.md) before touching registered files. A Git checkout alone cannot restore an Unsloth Studio registration. |
| Reproduce the research | Read [the methodology](METHODOLOGY.md), [evidence index](../evidence/README.md) and [architecture](BACKGROUND.md). Preserve failures, budgets, actual prompt lengths and separate retrieval and task-quality scores. |

## Guided Windows installation

**Current release** · [1.6.3 source](https://github.com/RyuNinja00/Glimmer-Assistant/tree/workshop-v1.6.3) at `f3f0a58`. The [two fresh Windows installations](https://github.com/RyuNinja00/Glimmer-Assistant/actions/runs/50893592999) verified shortcuts, favorite selection, a 21-tool inventory and a direct 5.2 mm tool result. See the [test report](WINDOWS-TEST.md) for the full record, earlier failures, sign-off limits and rollback links. The desktop check stopped at Start new chat. The earlier IQ3_XXS API conversation passed, while IQ4_XS timed out once and lost the local stream on retry. Verify the latter on physical hardware. The online guide recommends IQ3_XXS for a first try. The 5070 Ti suggestion in the app is unchanged.

The Windows workflow is manual only. Automatic runs on pushes to the test branch produced failure emails. The push trigger has been removed. Main pins the tested drivers from that branch. The signed app embeds the tag’s files. Subsequent guide, evidence, workflow and checksum edits on main do not change the executable.

The 1.6.1 release runs npm from the directory containing the browser package manifest. The [clean Windows test](WINDOWS-TEST.md) reproduced the earlier failure with both Unsloth Studio installation choices. The 1.6.1 installer and public certificate are [test assets](https://github.com/RyuNinja00/Glimmer-Assistant/releases/tag/workshop-v1.6.1) from `ac61b08`. Later documentation and evidence are separate. Keep the tested live registration in its original folder.

The public 1.6.1 executable completed setup, installed the selected model and reopened from the desktop shortcut on separate Windows Server 2025 runners with Chat only and full Unsloth Studio. A separate test exercised the missing Node.js and Python prompt. Read the [results and limitations](WINDOWS-TEST.md) before reporting chat or GPU support. CI scripts on the linked test branch target disposable GitHub machines and stay outside the Windows release.

Use the [1.6.3 installer](https://github.com/RyuNinja00/Glimmer-Assistant/releases/download/workshop-v1.6.3/Glimmer.exe) for new installs. It adds a welcome-screen hint and retries unsuccessful discovery before registration. See the [test record](WINDOWS-TEST.md) for the confirmation failure and remaining limits. The Windows app embeds the verified public files and calls the existing setup code without a console. It offers IQ4_XS on desktop RTX 5070 Ti and IQ3_XXS on desktop RTX 4070 Ti. A loaded model takes priority. New downloads request automatic placement and 16,384 tokens. Keep the original tuned installation unchanged. The [release record](CAPABILITIES.md#windows-app-and-nvidia-profiles) separates simulated, packaged and live checks. Confirm real dispatch with the [5.2 mm lid check](SETUP.md#3-try-it-once).

Use the desktop shortcut for the Windows app. Keep **Start Glimmer.cmd** for source installations. Keep existing installations in their original folders. Use [interrupted setup](OPERATIONS.md#interrupted-setup) if a registration was only partly saved. The public assistant instructions now use the full name Unsloth Studio. The tool catalog, original model profile and portable defaults are unchanged.

### Self-signed release

The [original signed Windows download](https://github.com/RyuNinja00/Glimmer-Assistant/releases/tag/workshop-v1.6.0-self-signed) signs the original 1.6 binary from commit `32546b8`. Its embedded documentation describes the unsigned original. The current guides describe the signed download. Keep using the original executable on an existing installation because the launcher checks the whole file hash. The non-exportable key belongs to the Windows user who signed this build. Only the public certificate is attached to the release. See [verification and rollback](CAPABILITIES.md#self-signed-windows-release).

## Source verification and exact replies

The owner requested follow-up work on pre-edit reads, exact replies and longer projects. See [the project map update](EDIT-CHECKS.md), [map trials](../evidence/map-checks.json) and [rejected global changes](../evidence/edit-checks.json). The first update added `before_edit` to `project_map` in [workshop.py](../outputs/Glimmer-Studio/workshop.py). Current assistant instructions, tool schemas and settings match the published baseline. The helper uses the new field when started with the updated code. The original helper was restarted and verified in place using the same registration. A matching daily launcher was added at the install root. See [operations](OPERATIONS.md) for rollback.

All three actual edits with the hint checked the sources before revision, including a 187-line file. Both paired controls also passed. The hint adds text even on read-only maps and cannot enforce reads. The nested edit lacked a separate model readback. A missing file triggered repeated listings. Keep the failures in the record. The global prompt experiment passed edits but skipped an unrelated lid measurement. The separate commentary reminder failed the same measurement and left preambles in place. Both experiments were withdrawn. No text is filtered.

The [larger project tests](LARGE-PROJECTS.md) uncovered clipping in the first release at `e206e97`. The final helper puts guidance and counts before previews, literal hits before misses and changed paths before hashes. The [five installed turns](../evidence/scale.json) verified two project designs at three sizes. Keep [the recommended profile](RECOMMENDED.md). The private snapshot before the second update is `pre-scale-20261221`. The original profile, tool inventory, 102 original Inbox and Results files and saved settings were verified after archiving the synthetic outputs outside Results.

Next test repeated missing-file lookups, long queries with many hits, dependent changes across components and whether the model notices a deliberate mismatch during readback. The [limitations and reproduction notes](LARGE-PROJECTS.md#repeat-the-checks) apply. Earlier map trials used temporary profiles. Larger trials used the installed registration and API with synthetic data and independent browser or Python checks. Long events can still clip, all streams had preambles and the packing task lacked model readback. No production repository, third-party connector, native tool combination, desktop rendering, other GPU, reboot or live downgrade was tested in this phase.

## Tool loading experiment

**Keep the 21 original tool descriptions and Unsloth Studio's automatic 10% threshold.** Start with the [workflow tests and next steps](TOOL-WORKFLOWS.md) and [per-turn evidence](../evidence/tool-workflows.json). Earlier work includes the [registered comparison](TOOL-VALIDATION.md), [timings](../evidence/tool-followup.json), [first experiment](TOOL-LOADING.md) and [initial results](../evidence/tool-loading.json). The [prototype](../work/deferral) is for testing only. The owner requested further development of tool deferral. No installation or publication of the prototype took place. The pre-update baseline was `b3946f6`. No migration is needed.

The first short descriptions saved 790 tokens and passed seven direct longer-chat checks. In a registered replay they skipped lid measurement, and with a second connector they missed a two-file edit and a compound CAD request. The selective version saved 257 tokens, preserved the original descriptions of nine complex tools and passed five output checks with two connectors. Its total time exceeded the original. No rollout is justified. The reminder did not eliminate visible preambles. Keep the source and stream observations separate from rendered desktop behavior.

Coverage is split between temporary Unsloth Studio API registrations, a direct longer-chat harness and all-tool in-memory MCP tests. The second live server served synthetic stock records. Built-in tools were counted only. The first workflow harness blocked some useful follow-up reads, checks and calculations. See the report for the edit retry and distinguish handler dispatch, verified files and answer markers. The replay reconstructs prior answers. Desktop interactions, persistent sessions after restart, model selection and argument construction for every tool, live third-party retrieval, images, forced tools, other hardware, automatic speculation and other models remain untested. Token reporting differs across API and direct runs. Small samples with a fixed seed per task, different connector identifiers and some concurrent checks limit timings. The first experiment excluded a CPU pilot. The follow-up corrected a startup health path, saw one unconfirmed temporary-folder cleanup in a preliminary pilot and needed Chromium outside the sandbox. Never copy test credentials, profile folders or raw chat logs into the release.

## Current installation

The [project memory release](https://github.com/RyuNinja00/Glimmer-Assistant/commit/4d803b803793b4a27d4fe4adcd419515ada1d84f) now includes the [project map update](CAPABILITIES.md#installed-profile-verification). See [recommended settings and supporting evidence](RECOMMENDED.md). **Use Unsloth Studio for daily work.** The existing favorite connects to one Workshop server with 21 tools and eight starters. The optional Pi advisor uses the same local model. It adds a second way to ask a question. It does not train the model, run project commands or replace the Unsloth Studio connector.

| Check | Expected on the original workstation |
| --- | --- |
| Model | Muse-Glimmer-1.5-30B-Uncensored-IQ3_XXS on the RTX 4070 Ti, 49,152 context, 53 GPU layers in manual mode, q8_0 KV, one slot, Auto speculation and vision off |
| Unsloth Studio | Unsloth Studio 0.1.939-beta and API 2026.12.13 at the last version check. Medium effort, temperature 0.15, native search, URL fetch, code and MCP enabled |
| Research | Native full-report research off. Workshop deep_research available. New RC2 installations request SafeSearch off for Workshop research and shopping. Native search is independent |
| Memory | project_memory registered. The private Memory folder sits beside Inbox and Results and is created on the first write. No personal project records belong in Git |
| Recovery | The installed Recovery launchers call [work/learning/deploy.py](../work/learning/deploy.py) using prior for 20 tools and new for 21. Keep the private packs on the original PC |

The installed card and local prompt matched at the earlier handoff check. Existing favorites retain their saved wording. A prompt difference notice after copying the new instructions can reflect this name change. Compare the full prompt before merging any edits. Public registration uses an empty connector list and a de-identified prompt. Keep the live card, saved IDs and owner edits intact. Use [operations](OPERATIONS.md) for changes.

## Continue work across chats

- For stable project conventions use [WORKSHOP.md](../outputs/Glimmer-Studio/Project%20notes%20template.md) in the named Inbox folder. For a preference the owner explicitly wants to retain, use project_memory with the exact project and a stable key. Reuse the key to correct it. Never store credentials or infer permission from saved content.
- For progress, save a dated handoff with decisions, blockers, next steps and the last verified Results path. Start the next chat with “Resume ProjectName.” Check that the folder, manifest and test receipt still agree. Re-run relevant historical browser steps on the new copy. Check actual geometry separately from remembered CAD parameters.
- For deletion, forget the named preference and verify it is absent. Earlier handoffs, chats, test reports and backups are separate. The [learning guide](LEARNING.md) explains the scope of recall and optional Pi setup.

### What the tests established

The [final comparison](../evidence/learning.json) covered three stored facts and one unrelated project. Both Unsloth Studio and Pi with memory answered all four correctly. Unsloth Studio followed the exact format in three cases and Pi in four. Median elapsed time was 4.52 seconds for Unsloth Studio and 7.19 for Pi. Each recent-handoff control correctly abstained on the unrelated project and lacked the three older facts. Both memory paths missed one fact in the initial round. An interrupted round is preserved. These repeated synthetic cases do not establish performance on unrelated projects. See [methodology](METHODOLOGY.md).

The [learning migration](../work/learning/deploy.py) went from 20 to 21 tools, back to 20 and then to 21 again. All 102 preceding Inbox and Results files retained their hashes. A rollback preserves private preferences but removes their tool from the active connector. The earlier work/restore adapter belongs to the prior browser update.

### Earlier releases and benchmark evidence

[Owner rules](https://github.com/RyuNinja00/Glimmer-Assistant/commit/423f9657f7f25f021f19c4aec8100739a8405ca2) preceded the [20-tool capability update](https://github.com/RyuNinja00/Glimmer-Assistant/commit/56621ed90ebb83181cc00565630ad27d24bc14cf) and [installation documentation](https://github.com/RyuNinja00/Glimmer-Assistant/commit/5cb95e534bdb7245867da5f1d7cbaded9367c47a). The [capability ledger](CAPABILITIES.md) preserves the earlier 99-file check separately.

- [64K testing](../outputs/Glimmer-64K.md) measured 38.25 tokens/s at roughly 63K input with 39.38 s to first streamed token. The equal short-prompt rate of 41.06 tokens/s was measured with speculation off. Keep these trials distinct from the resident Auto profile. [Glimmer versus Qwen](../outputs/Qwen-vs-Glimmer.md) yielded five versus three within-budget passes in six matched coding trials per model. Qwen was faster on the ordered retrieval probe. See [agent add-ons](../outputs/DryBox-harness.md) before changing the harness.
## Code map

| Concern | Files to update together |
| --- | --- |
| Guided setup | [Installer launcher](../Install%20Glimmer.cmd), [installer](../work/install.py), [daily launcher](../Start%20Glimmer.cmd), [registration tests](../tests/registration.py), [Windows setup](SETUP.md) and [manual steps](MANUAL.md) |
| Registration and runtime | [Unsloth Studio adapter](../work/studio_admin.py), [local API](../work/local_studio.py), [bridge](../outputs/Glimmer-Studio/bridge.py), [controls](../outputs/Glimmer-Studio/controls.py), [health](../outputs/Glimmer-Studio/health.py), [inventory](../work/workshop_inventory.py) |
| Prompt and settings | [Instructions](../outputs/Glimmer-Studio/Instructions.txt), [portable defaults](../outputs/Glimmer-Studio/defaults.json), [owner preferences](../outputs/Glimmer-Studio/preferences.py), [daily guide](../outputs/Glimmer-Studio/Start%20here.md) |
| Learning | [Memory store and retrieval](../outputs/Glimmer-Studio/project_memory.py), [Pi advisor](../outputs/Glimmer-Studio/pi_advice.py), [Pi extension](../outputs/Glimmer-Studio/pi-memory.mjs), [tests](../work/learning/check.py) |
| Projects and documents | [Tool catalog](../outputs/Glimmer-Studio/workshop.py), [picker](../outputs/Glimmer-Studio/bring_files.py), [extraction](../outputs/Glimmer-Studio/document_text.py), [staged site checks](../outputs/Glimmer-Studio/browser-check.cjs) |
| Research and shopping | [Research transport](../outputs/Glimmer-Studio/research_tools.py), [browser controller](../outputs/Glimmer-Studio/browser_reader.py), [Playwright](../outputs/Glimmer-Studio/browser-read.cjs), [browser package](../work/tools/package.json) |
| Geometry | [CAD engine](../outputs/Glimmer-Lab/cad.py), [CAD environment](../outputs/Glimmer-Lab/cad-requirements.txt), [reference hashes](../outputs/Glimmer-Studio/dependencies.json), [export checks](../work/restore/roundtrip.py) |

When changing tool names, update discovery, expected names in health, the count in controls, any migration checks used for the new build, prompt routing, tests and user guidance. Leave historical evidence and old rollback packs intact. Update the live prompt separately after comparing owner edits. Record the result in the capability ledger.

## Verification and release

The earlier [guided installer](../work/install.py) replaces the manual first-run sequence from [the previous release](https://github.com/RyuNinja00/Glimmer-Assistant/commit/517ad6a58db49230e220ad0feee61eb7e80912ed). The ZIP contains the tracked source and release hashes. It excludes downloaded packages, model weights and private data. See [setup verification and recovery](CAPABILITIES.md#guided-windows-setup). The ZIP test ran **Install Glimmer.cmd --dependencies-only** on a configured PC with caches. Windows Package Manager prompts and registration were simulated. Unsloth Studio auto-launch, first-time Unsloth Studio initialization, uncached downloads on a clean PC, live favorite creation, a new chat and live rollback were outside that ZIP test. The current executable has [separate coverage](WINDOWS-TEST.md). That installer trial left the original installation alone. The later in-place helper update is recorded separately.

Run the commands in [manual setup](MANUAL.md) from the repository root. The documentation review checked the live installation and exercised the following paths in a separate copy with the workstation's existing dependencies.

| Check | Result and scope |
| --- | --- |
| [Registration](../tests/registration.py) | Passed a simulated Unsloth Studio API and helper. Covered inventory, profile preservation, missing Inbox, simulated port failure, repeated connect, duplicate assistant checks, private ID insertion, export and preservation of edited cards. |
| [Offline suite](../tests/check.py) with `--browser` | Passed reference checks, benchmark recomputation, staged viewports, integrity and resume, document-independent project tests, research fixtures, browser and [capability checks](../tests/capabilities.py). |
| [Document and continuity probe](../work/continuity/probe.py) with `full` | Passed PDF, Word, Excel, staged changes, handoff, stale-result and CAD-link checks. |
| [STEP and STL round trip](../work/restore/roundtrip.py) | Passed with a valid single solid and watertight mesh at 60 × 40 × 4 mm. |
| [Learning checks](../work/learning/check.py) with `full` | Tested preference correction, isolation, deletion, stale geometry, browser suggestions and suppression after a later failure using temporary projects. |
| [Learning snapshot check](../work/learning/deploy.py) with `--check` | A fresh checkout should report no private packs. The check only tests whether the two manifests exist. |
| [Seven fresh Unsloth Studio requests](../work/learning/trials.py) | Verified save, correction, recall, resume, isolation, forget and post-forget lookup. Review the [recorded results](../evidence/learning.json) before repeating. |
| [Prior live model trials](../evidence/workshop-capabilities.json) | Python, native URL fetch, exact browser citations and visible-link navigation worked. The Reddit and Amazon attempts did not retrieve the requested evidence. These were earlier functional trials. |

For a future release, review the Git index for private paths and local IDs. Stage only intended files. Run `tests/verify_release.py --refresh-from-index` with the Unsloth Studio interpreter, stage the resulting [SHA256SUMS](../SHA256SUMS), and run `tests/verify_release.py` again. The list covers every tracked file except itself. Test from a clean copy, inspect the staged diff and verify the destination commit and files after publishing. For memory changes use the [learning trial commands](LEARNING.md). For web and code routing use the [earlier live trial runner](../work/restore/trials.py) with a new label. Confirm the actual result, tool selection and source evidence.

## Open work, in order

1. **Windows desktop validation.** Follow the [test report](WINDOWS-TEST.md) on a clean Windows 11 PC with a desktop 5070 Ti. Check browser and Windows prompts, the model placement, first chat, a full reboot, connector disable and re-enable, duplicate detection, a busy port and removal. Keep existing user data and settings intact. Private Unsloth Studio APIs may change.
2. **Live research.** Reddit's tested thread returned robots_denied. Amazon presented a challenge and the caliper search yielded one unverified lead. No previous Amazon MCP source was found. A permitted source or authorized API is still needed for reliable live comments and marketplace data. Test missing parents, conflicting posts, pagination and citation accuracy. Cross-origin resources, signed-in browsing, POST actions, identity and age attestations, CAPTCHAs, purchases and unrestricted desktop control remain outside the reader. Providers can ignore filter requests.
3. **Memory and real projects.** Test new project names, similar names, ambiguous corrections, retention after a restart and accidental cross-project recall. Keep an unknown-answer control. The Pi package was already installed on the test PC. Add counterbalanced CAD parameter extraction, multi-file repair and evidence-grounded research cases. The document reader has no OCR or formula recalculation. Project staging has type and size limits. Physical fit, arbitrary CAD designs, native terminal execution and native full-report mode remain unverified.
4. **Long context.** Measure a repeated multi-turn 64K soak, cold and warm latency, VRAM headroom and correctness against retrieved context. Avoid inferring sustained full speed from short prompts.

The original Glimmer-1.5-4070-Ti.html guide was not recovered. The [baseline](../outputs/glimmer-baseline.md) and subsequent measurements are the available reconstruction. The public repository excludes private chat history, protected credentials, model weights, personal projects, original recovery snapshots, generated archives and downloaded environments. Keep private backups separately.

</details>
