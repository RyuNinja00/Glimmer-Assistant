# Glimmer Workshop development handoff

Updated December 27, 2026. Read [AGENTS.md](AGENTS.md) before editing. Older handoffs are in [the history](docs/HANDOFF-HISTORY.md).

## CAD fixes on main after RC5.2 · December 27

The owner requested a fix for rejected XY pairs and other issues from the CAD comparison. The [capability record](docs/CAPABILITIES.md#cad-corrections-after-rc52--december-27-2026) covers arrays, rectangular sweeps, compensated plates and argument handling. Stock CAD instructions and tool descriptions changed. The personal installation and signed RC5.2 download were left alone. Use the [source update and rollback procedure](docs/SETUP.md#update-a-source-installation) for a source installation. Copying only workshop.py would omit the new cad_math.py dependency.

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

**Current source for the signed candidate is [a297d18](https://github.com/RyuNinja00/Glimmer-Assistant/tree/a297d187182cea0fb7cc6312bd542a8ca78145f2).** See the [build hashes and release decision](docs/RC5-VALIDATION.md) and [record of 33 suites and 20 live tasks](evidence/rc52-validation.json). The [fresh Windows run](https://github.com/RyuNinja00/Glimmer-Assistant/actions/runs/52202758350) passed both cold vision tests with startup times above 45 seconds. The [upgrade job](https://github.com/RyuNinja00/Glimmer-Assistant/actions/runs/52202662700) remained red because public RC5 failed both initial cold starts. The registered upgrade and restore, subsequent CAD, vision and shortcut checks, and first-question readback all passed. Keep both results visible. An older 45-second limit can survive an upgrade. Use the [vision recovery steps](docs/VISION.md#repeated-startup-timeouts-after-an-upgrade-to-rc52) if needed.

The [RC5.2 prerelease](https://github.com/RyuNinja00/Glimmer-Assistant/releases/tag/workshop-v2.0.0-rc.5.2) points to the signed build source. Later reports, tests and guides change the manifest. The public executable and ZIP were downloaded without authentication, and all 379 files matched the tag. Keep original RC5 and stable 1.6.3 available for recovery. Before promoting stable, check download trust, reboot, disconnected use and the first desktop conversation on a separate consumer Windows account, then test the 16 GB profile on hardware.

The personal source installation was backed up and updated from `5e78a09` to `a297d18`. Only the Qwen startup timeout changed by request. The [desktop checks](docs/RC5-VALIDATION.md#desktop-upgrade-and-published-download) cover the actual favorite, CAD, cold Qwen, cross-turn calculation, idle exit and rollback rehearsal. Keep private snapshots and chats outside the repository.

RC5.2 supersedes the local RC5.1 build. Windows file version 2.0.0.7 has its own Backup-before-2.0.0-rc.5.2.zip. The supported previous Windows apps remain original signed 1.6.3 and public RC5. Do not install the two test builds on top of one another. New vision configurations allow up to 120 seconds for local worker startup after the 45-second deadline expired on a clean hosted runner. Existing values and the 60-second request timeout are unchanged. The launcher labels switch dialogs, including errors. See the [current test record](docs/RC5-VALIDATION.md).

## RC5.1 validation history · December 27

Read the [validation report](docs/RC5-VALIDATION.md) for the current results, unresolved failures, checksums, upgrade paths and next decisions. Signed candidate source is [fc866f1](https://github.com/RyuNinja00/Glimmer-Assistant/tree/fc866f1a924e2f58a84d30426f0b6b5547bdb130). Later test and report commits have a different manifest. Keep the exact signed binary with its recovery archive. No additional stable release or public binary replacement was made. That trial left the personal installation unchanged.

## Public RC5 Windows preview · December 27

The [initial graphical upgrade trial](https://github.com/RyuNinja00/Glimmer-Assistant/actions/runs/52198207551) stopped at the same cold-start assertion on **public RC5** before updating. That job cannot establish a regression in the new installer. Collect pre-update, post-update and restored tool results separately, retain each failure and run the UI check independently after a successful shortcut launch. A diagnostic with a separate 120-second startup setting never substitutes for the normal checks. On Windows, run `tests/harness_workers_live.py --cold-recovery MODEL PROJECTOR` with the official Qwen files for the local timeout, cleanup and retry exercise. No installed settings change.

The [first IQ4_XS trial](https://github.com/RyuNinja00/Glimmer-Assistant/actions/runs/52197204768) with the RC5.1 source verified initial setup, missing prerequisites, registration, restart and CAD. A cold vision assertion failed. The cleanup assertion also failed and no inference timing or failure category was recorded. The manual **candidate** target uses the pinned source and a revised measurement driver. Both cold starts must return the expected observation and confirm process exit. A successful retry cannot erase the first failure.

The older hosted UI check proved the favorite was visible but did not require the sample to be pasted. Unsloth Studio showed **Start new chat**. The RC5 driver now recognizes that button and requires the copied question to appear in the editor. It does not send a message. The pinned stable job is unchanged.

**Development after publication.** The initial follow-up candidate was 2.0.0-rc.5.1. Its launcher recognizes the signed 1.6.3 and public RC5 executable and manifest pairs. Keep the new download and its own Backup-before-2.0.0-rc.5.1.zip for **Restore previous** and **Refresh tools**. An existing Backup-1.6.3.zip belongs to the original RC5 download. Roll back in reverse order. Previous pilot builds and source installations still use their matching recovery methods.

**Recovery checks.** The source updater now checks the saved connector and active tasks before stopping it. Leave a disabled connector disabled. If someone edits the favorite while choosing whether to update it, preserve their edits and the proposed text. The updater checks existing manifests and recovery data, and gives each backup a unique path. Project apply and undo keep the most recent successful recovery record when a write fails. Reproduce interrupted writes, damaged backups, concurrent edits and connector state with `tests/recovery_conflicts.py`. Run `tests/windows_chain.py` with three separate extracted app directories in release order. These tests never require the owner's settings.

The first [public RC5 hosted run](https://github.com/RyuNinja00/Glimmer-Assistant/actions/runs/52194407416) reached Unsloth Studio but stopped before starting the Glimmer install. A Win32 checkbox read returned zero for both states. On the signed app and the new build, the accessibility toggle matched the Windows Forms property for both fresh and registered forms. The test now checks that value without changing it. The first hosted request to the Unsloth website returned HTTP 403. The pinned official installer downloaded and verified separately.

The [second public install](https://github.com/RyuNinja00/Glimmer-Assistant/actions/runs/52195321671) passed on a fresh hosted Windows runner with the full Unsloth Studio setup, IQ3_XXS, Qwen and a real registration. The manual workflow has an **upgrade** option for the published app and a pinned build of [RC5.1](https://github.com/RyuNinja00/Glimmer-Assistant/tree/fc866f1a924e2f58a84d30426f0b6b5547bdb130). It runs both graphical switches on the disposable runner and checks the existing shortcut, registration, settings, projects, models and tools on both sides. It compiles the candidate from source without a private signing key.

The owner requested publication of the tested [RC5 app](https://github.com/RyuNinja00/Glimmer-Assistant/releases/tag/workshop-v2.0.0-rc.5). The release tag points to `f791d57` on the history of `main`, the exact source embedded in the signed app. The release offers **Glimmer.exe** and the same app in a ZIP with the guide. Match both hashes against the [build report](docs/RC5-INSTALLER.md). The development branch and `main` have moved on to RC5.1. A rebuild from those files will differ.

Keep [setup](docs/SETUP.md) and the README in sync on `main` and `codex/rc5-validation`. The signed 1.6.3 app opens help on the former and RC5 on the latter. Keep [1.6.3](https://github.com/RyuNinja00/Glimmer-Assistant/releases/tag/workshop-v1.6.3) as the stable release. Use the [signed upgrade](docs/SETUP.md#upgrade-the-163-app) only for original 1.6.3 app installations. [Source updates](docs/SETUP.md#update-a-source-installation) have their own backup. Earlier RC executables share version numbers and cannot be upgraded by this signed switch.

Before stable promotion, test the signed package on an independent Windows PC including trust prompts, reboot, offline reopening, a new desktop chat and image reading. Repeat on a desktop RTX 5070 Ti. The reports below describe specific earlier snapshots and decisions.

## RC5 installer with automatic Qwen setup · December 27

Use [the signed build report](docs/RC5-INSTALLER.md) to identify the `f791d57` ZIP, reproduce the checks and see what still needs a clean PC. The report commit changes documentation and the manifest only. The executable contains the earlier manifest from the linked build commit. The public 1.6.3 installer has not changed.

The Windows test app now offers Qwen on the first screen and during a supported signed 1.6.3 upgrade. Keep [setup and retry instructions](docs/VISION.md#set-up-qwen-on-windows) with the app. The latest source installer and interactive updater offer the same download. The desktop default is checked for setup and upgrade, unchecked on ordinary starts. The source prompt needs a Yes. The running assistant, main model profiles, saved instructions and tool approvals are unchanged.

The installer baseline is `5e78a09`. Keep the previous test packages and the public 1.6.3 release. RC5 builds share the same Windows version, so verify the executable hash and use the matching download for rollback. Earlier signed RC5 editions cannot be upgraded in place by the 1.6.3 file switch. Repeat the [installed connector checks](docs/VISION.md#verify-worker-shutdown-in-unsloth-studio) on clean Windows systems and on the 16 GB profile before stable promotion.

## On-demand Qwen vision · December 27

The installed RC5 connector at `30ec4bf` detected the Qwen3-VL-2B-Instruct Q4_K_M model and matching F16 projector without a restart or profile change. The [Windows guide](docs/VISION.md#set-up-qwen-on-windows) links the tested files. [Measurements and hashes](evidence/qwen-vision.json) cover the real CPU worker and its five-minute idle shutdown. Keep GGUF files, local settings and chat logs out of releases.

This update adds documentation, evidence and regression coverage. It leaves the runtime, tool catalog, default settings and signed downloads unchanged. Fresh PC setup, end-to-end desktop chat timings for these prompts, general OCR accuracy and GPU memory savings remain unverified. To undo the optional automatic setup, unload the worker and move only the added pair out of `Models/Vision`. A source rollback preserves local models.

## Managed vision integration · December 27

RC5 now includes the [vision unload fix](docs/VISION.md) from `daefa86` on top of `15283f5`. The updated screenshot path keeps field recognition. The earlier Linux results below describe the original branch. Use the source updater's restore option with the archive for this update to return to the previous installation. The signed test packages described below predate this integration.

See [Windows results](docs/CAPABILITIES.md#rc5-vision-cancellation-on-windows--december-27-2026) for the two-image failure, corrected behavior, CPU inference and CAD checks. The real-model comparison used synthetic inputs through isolated connectors. It did not exercise a physical secondary GPU, measure VRAM recovery or validate desktop chat permission behavior. Existing RC5 pilot limitations remain open.

## Installed desktop comparison · December 27

The [Windows desktop comparison](docs/RC5-DESKTOP.md) upgraded the source installation from `41ad89d` to `fc0b300` with customizations and all 27 tools preserved. Both builds passed six paired tasks. The updated build took less time in one pass. Repeat in alternating order before making a speed claim. The Markdown exponent issue persists, an extra desktop revision was cancelled at the permission prompt and desktop denial remains untested. Five restores passed on a disposable copy. Keep the [earlier limitations](docs/RC5-SMALL-TASKS.md) open and retain stable 1.6.3.

## Small-task follow-up · December 27

The signed test package for that round used [fc0b300](https://github.com/RyuNinja00/Glimmer-Assistant/tree/fc0b300f418854c36e05d5efbcba41c91d377264). See the [paired results, test coverage and release limits](docs/RC5-SMALL-TASKS.md). At the time of those trials the installed source was still on the preceding pilot. Its customizations survived a separate update and rollback rehearsal.

The first learning call on a fresh database became faster. Repeat reads were effectively unchanged. Previously an interrupted migration could leave partial tables, and restoring an older file under a running helper could skip migration. Both failure paths are covered. The other corrections cover duplicate receipt data and deletion counts. Consumers of the duplicate check and hash in small project replies should read the inline manifest or use `full=true` on the original request.

The new signed package passed all 31 Windows suites. Compare the timing components as well as overall time. Record whether samples have warm prefixes and how much draft text the provider accepted. Repeated examples are favorable to speculation. Keep the 27 tools, existing inference settings and owner preferences. The next independent test needs a new Windows profile and an operator for first setup, registered graphical upgrade and rollback, real downloads, reboot, offline launch and trust prompts. A physical 16 GB test remains open. Keep the source updater and signed app workflows separate.

## Previous pilot · December 27

Start with the [Windows pilot results and remaining checks](docs/RC5-PILOT.md). The installed source and local self-signed test package use [41ad89d](https://github.com/RyuNinja00/Glimmer-Assistant/tree/41ad89d75c59b75596a0c7adbf0a86cbbb4a3f60). The report adds documentation and updates the manifest. Use the executable hash to distinguish local builds. Keep stable 1.6.3 available.

Windows passed 31/31 suites. The two full live comparisons favored RC5 on large project counts and continuity. The extra small-task comparisons showed longer elapsed time despite fewer calls. Recheck short responses under controlled load before changing defaults. File-only restore exposed stale discovery twice. The corrected registered lifecycle passed twice, and the separate graphical restore showed the pending discovery step on a copy with no registration.

Limit distribution to a small pilot. A fresh Windows account still needs a complete signed first run and registered graphical upgrade and restore, including actual downloads, desktop chat, reboot, offline launch and trust prompts. Test physical 16 GB hardware separately. Desktop approval succeeded. The owner opted out of the desktop Deny trial. Leave saved permissions untouched. Keep snapshots, chats, installer builds and signing material private.

## Earlier installed RC5 and signed test build · December 27

The [earlier deployment report](docs/RC5-DEPLOYMENT.md) covers [d78d7a6](https://github.com/RyuNinja00/Glimmer-Assistant/commit/d78d7a690a553b66e7e4d9649dcdb6220e44cf28).

The three Windows runs passed 30/30 each. A Node.js case found that even a correct answer could leave a failed package marked verified in learning. Check both the task receipt and stored procedure after repeated suite passes. Keep the ordinary suite path free of extra history scans. API decisions and desktop cancellation were exercised separately.

## Project stop and multi-step builds · December 27

Use the latest RC5 source or its own signed test executable for this round. Earlier RC5 builds lack the Activity stop control. Keep signed 1.6.3 and older RC5 packages separate. See [how to stop a project command](docs/RC5.md#checking-an-edit) and the [capability record](docs/CAPABILITIES.md). The source updater and executable updater are separate paths. Neither updates an existing RC5 executable to a newer RC5 executable.

Run the [Windows stop test](tests/harness_stop.py) with the Unsloth Studio Python and the [complete suite](tests/run_all.py). The stop test uses a real loopback MCP request, an isolated helper and a delayed command. Confirm the last stop independently of the most recent command. A quick recovery can finish before the next display refresh. Previously, retrying the suite alone could mark the whole task as verified in learning. Check both the stored record and the task receipt when a required second step did not run.

## Project verification recovery · December 27

The [comparison and failures](docs/RC5-VERIFICATION.md) cover the earlier `fbbb343` runtime. It adds explicit disclosure of unstarted checks to the `fb95974` project fixes and skips reading unrelated history on ordinary passes. The [recovery replay](docs/RC5.md#reproduce-an-unavailable-verification-step) gained a real missing-command case in `510a907`. Use both replay modes alongside the original transfer trials. Review the final answer as well as the grade. A closed task alone cannot prove verification. Keep approvals and all original command capabilities in place. The [capability record](docs/CAPABILITIES.md) describes the recovery fields and rollback.

The Windows API tests used isolated projects, the existing uncensored 30B model and real MCP. The final runtime passed 12/12 changing-rule cases compared with 9/12 on `952c332`, all 29 Windows suites and six controlled recovery cases. Two failed launches during the final comparison recovered successfully. Confirm a required secondary check, a multi-step project and desktop approval behavior next. A full scan may still be slow when an actual retry or explicit history request needs evidence in a crowded Results folder. Do not grant verification based only on the saved pending folder.

## RC5 Windows follow-up · December 27

Use [the Windows report](docs/RC5-WINDOWS.md) for the earlier release checks, failures and desktop evidence. The local signed candidate was built from `9c2f616`. The later source and tests have their own manifest. Preserve the signed artifact separately. Public stable remains 1.6.3.

Keep the owner's local uncensored target, automatic speculation, 49,152 context, one slot and existing reasoning preference. DFlash-2 worked on the original target via a standalone backend but cost more time on the 12 GB machine. Do not put a draft file next to the normal model for routine tests. Check the actual mode independently of the requested mode. There is no 16 GB result.

Prioritize a repeatable test of mixed command outcomes on one staged copy. Preserve independent checks of the delivered manifest, modified tests and stale results. Use the documented and original challenges separately. Keep approval decisions in Unsloth Studio and verify new registrations with a fresh chat. The Activity window cannot infer the reason for idle time.

## CSV follow-up · December 26

The `summarize_csv` description now shows how to quote column names with
spaces. The [capability record](docs/CAPABILITIES.md) includes the live
comparison. Verify the hint and calculation through `tests/harness_context.py`.
Restart the Workshop helper when testing a new export so the client sees the
current tool descriptions.

## RC5 Windows validation branch · December 26

`codex/rc5-validation` builds on `194aa3d`. See the
[capability record](docs/CAPABILITIES.md) for the live failure, changes,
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
fixture tests passed (27 total); see [capability record](docs/CAPABILITIES.md).
No Windows Studio or real GPU measurement; the owner installation is unchanged.
The [physical connector checks](docs/VISION.md#verify-the-running-studio-connector-releases-memory)
remain required before making performance or memory claims.

## RC5 recipe and vision lifecycle follow-up · December 26

Development branch `codex/rc5-recipe-vision`, based on RC5 `a8ce0d1`.
An undo of a genuinely applied change now retires only the finished recipe
linked to that exact backup receipt, rather than the most recent unrelated
recipe for the same project. Legacy unlinked recipes are not guessed. Vision
status adds owned process identity and explicit exit confirmation, prevents
older prewarm/request retries from restarting after unload, and retains a
process handle when exit is unconfirmed. No tool schema, default profile,
model settings or permission changes. See [capability record](docs/CAPABILITIES.md)
and [same-connector lifecycle trial](docs/VISION.md#verify-the-running-studio-connector-releases-memory).
Use RC5's existing 12-run held-out trial with the actual owner model; physical
Windows/GPU timings remain pending. The owner's installation is unchanged.

## RC5 source candidate · December 26

The owner approved changes to the existing installation and prioritized learning and meaningful comparisons. The historical installation hold is superseded. [RC5](docs/RC5.md) is on `codex/rc5`. The owner's physical PC was unavailable. A files-only upgrade and restore on a temporary copy of `36db0a2` preserved five synthetic customizations and nine settings or private items, then restored all 352 original files and tool definitions. This rehearsal did not contact Studio.

The [capability record](docs/CAPABILITIES.md) covers the changes and reversal. RC5 keeps the audited RC4 hard graders, prompt, tool inventory and defaults. It adds a repeatable learning trial and a separate changing-rule challenge. The [original benchmark](tests/harness_hard.py) remains available. The paired runner compares exactly the same tasks across conditions and reports missing or unmatched data. Simulated Studio responses exercised both builds through all 12 changing-rule runs and the report comparison. There is no new live language model score.

The [first full 27-suite Windows pass](https://github.com/RyuNinja00/Glimmer-Assistant/actions/runs/51968244321) preceded the journal optimization and terminal color fix. See the [latest Windows runs](https://github.com/RyuNinja00/Glimmer-Assistant/actions/workflows/source-checks.yml?query=branch%3Acodex%2Frc5) for the selected revision. Check the Studio job separately, including the temporary profile removal. The standalone registration job lacks CAD. The suites job includes it.

Use **Try RC5.cmd** in a prepared source folder. The quick check is scripted. The optional live trials run programs with user permissions. Use an isolated test account. Before promoting RC5, check the owner's actual model, favorite, project workflow, learning retention and errors. The source archive contains no signed executable.

## RC4 run evidence branch · December 26

`codex/rc4-run-evidence` builds on the December 25 audit. See [the capability record](docs/CAPABILITIES.md#rc4-run-history-and-test-evidence--december-26-2026) for command privacy, test evidence, task history and rollback. Existing private records stay on disk. The 27 tools, prompt and settings are unchanged. See the RC5 authorization above.

The Linux run passed 21 of 24 suites. Windows credential support and the Windows Python launcher were unavailable. Separate checks passed 18 portable regressions and the capability fixtures with the Windows controls import isolated. The focused RC3, RC4 and proof suites passed 83 tests after the added assertions. All 26 benchmark self-tests passed with Chromium and CAD, including the five stricter graders. These checks used scripted solutions. A separate 12-topic probe through three MCP tools preserved the text and requested search mode in all 36 calls on each of main and this branch. Providers were fixtures.

The [Windows run](https://github.com/RyuNinja00/Glimmer-Assistant/actions/runs/51963947579) passed both jobs at runtime commit `d6e1866`. The suites job passed all 24 suites with CAD installed and compiled the unsigned launcher. The Studio job discovered all 27 tools twice and removed its temporary profile. It skipped the CAD test because that job has no CAD environment. Later changes only affect tests, documentation and release hashes. Live model performance, desktop chat, provider coverage, the owner's installation and signing remain untested here.

## RC4 audit branch · December 25

Review [the audit and remaining limits](docs/CAPABILITIES.md#rc4-search-browser-and-csv-audit--december-25-2026) on `codex/rc4-audit`, based on `9e87c77`. It corrects browser false positives, short text retrieval, generated search lengths, topic URLs, tool argument repair and CSV results. Workshop SafeSearch remains off by default. Native Unsloth Studio search has a separate moderate default. No installation, stable release or model settings changed. Before promotion, test with the actual model and live providers, compare desktop image and text delivery, and check any provider-side limitations separately. See the RC5 authorization above.

## Where things stand

| Item | State |
| --- | --- |
| `main` | **2.0.0-rc.4**, a preliminary source release with 27 tools. It includes the December 24 updates below. |
| Stable download | Signed [1.6.3](https://github.com/RyuNinja00/Glimmer-Assistant/releases/tag/workshop-v1.6.3) with 21 tools. No signed RC3 or RC4 exists. |
| Owner's PC | Last recorded source installation at RC4 `36db0a2`. All 27 tools connected and a test call worked at that time. The owner is open to updating it. Check its actual version first. |
| Model | Muse-Glimmer 1.5 30B Uncensored IQ3_XXS on a 12 GB RTX 4070 Ti, 49,152 context. See [the profile](docs/RECOMMENDED.md). |

**The owner's goal.** One local assistant for coding, CAD, documents, research, shopping and project continuity, as close to Astra's capabilities as local hardware allows. Uncensored defaults, user control and honest verification come first. See [what the owner wants](docs/HARNESS-DEVELOPMENT.md#what-the-owner-wants).

## Recent changes

| Change | Commit | Record |
| --- | --- | --- |
| RC3: run code, apply with undo, saved plans, GitHub import, readable errors | `6e32fa9` | [RC3](docs/RC3.md) |
| RC4: learning from outcomes, call repair, edit and run in one call, speed test | `22bd817` | [RC4](docs/RC4.md) |
| Speed test no longer reports timing noise as a gain | `36db0a2` | [Speed test](docs/RC4.md#speed-test-on-the-4070-ti--december-23-2026) |
| Updater keeps files the owner edited | `7670423` | [Capability record](docs/CAPABILITIES.md#updater-keeps-edited-files--december-24-2026) |
| `break_code` proves tests, `summarize_csv` filters and totals exactly | `4cb98ac` | [Weakest tasks](docs/RC4.md#weakest-tasks--december-24-2026) |

**What the measurements say.** RC3 and RC4 [tied on the hard benchmark](docs/RC4.md#rc4-against-rc3--december-23-2026), and learning showed no clear gain yet. The December 24 update made filtered CSV totals about ten times faster. It passed all 60 benchmark runs, so that benchmark is now too easy to show further progress.

**Windows check.** The manual [Windows check](.github/workflows/source-checks.yml) [passed on `main`](https://github.com/RyuNinja00/Glimmer-Assistant/actions/runs/51899455771) at `ae571e4` on December 25, with every change above included. Run it again after behavior changes. Read both jobs, because the run still shows green if only the Unsloth Studio job fails.

## Next, in order

1. **Try RC5 on the owner's PC when available.** Follow [the update steps](docs/SETUP.md#update-a-source-installation). Five files there hold the owner's own paths or wording, including `outputs/Start-Glimmer.cmd` and `outputs/Start-Glimmer-64K.cmd`. Keep them when the updater asks. Then run a full chat in the Unsloth Studio window with a synthetic project, including `run_project` and `apply_project` preview.
2. **Check learning in daily use.** After about a week, compare the failure rate by week in **Learning.cmd**.
3. **Build, sign and test an installer.** Only the owner's key can sign. See [the build steps](docs/MANUAL.md#windows-app-build).

Suggested to the owner and not approved: a harder benchmark based on their own projects, and starting the helper with Windows.

## Known limits and untested paths

- **Not tested:** a signed RC3 or RC4, a first installation of RC4 from source on a clean PC, other graphics cards including the 5070 Ti, and weeks of real use with learning on.
- **Small samples:** benchmarks used synthetic projects on one PC with two to four runs per task. They show large changes only.
- **`run_project` is not a sandbox.** It runs programs as the Windows user and they can reach the internet.
- **The helper does not start with Windows.** Run **Start Glimmer.cmd** after each restart.
- **Web access:** the tested Reddit thread was denied by site rules and Amazon showed a challenge. Signed-in browsing, purchases and CAPTCHAs are outside the reader. Authenticated Reddit access is unverified.
- **Documents and CAD:** no OCR in the document reader and no spreadsheet recalculation. Geometry checks do not prove physical fit or strength.
- **Older open work** on browser images, memory and long context is in [the history](docs/HANDOFF-HISTORY.md#open-work-in-order) and the [development record](docs/HARNESS-DEVELOPMENT.md#next-engineering-work).

## Rules that protect the design

- **Keep defaults.** Do not change uncensored defaults, permissions, sampling or the tuned model profile without the owner's approval. Never add a filter or refusal.
- **Keep the tool list under 10% of the context window.** Past that Unsloth Studio hides every tool behind a search step. The list takes about 3,524 tokens against a test limit of 3,530, so it is shown directly from about 36,000 tokens of context. The prompt is also at its budget of about 10,000 characters. Shorten something before adding anything.
- **Learned text goes only into tool results,** never the prompt or tool list. Changing those re-reads the whole chat. Learning must fail silently so it can never break a tool.
- **Look at the tool result that misled the model** before adding prompt text.
- **Leave private data out of Git:** the installed folder, chats, credentials, personal projects, backups and model weights.

## Code map

| Concern | Files |
| --- | --- |
| Tool catalog, files, errors, redaction, edits | [workshop.py](outputs/Glimmer-Studio/workshop.py) |
| CSV questions | [csv_query.py](outputs/Glimmer-Studio/csv_query.py) |
| Running code and proving tests | [project_run.py](outputs/Glimmer-Studio/project_run.py), [Run settings.json](outputs/Glimmer-Studio/Run%20settings.json) |
| Apply, undo, linked folders, GitHub import | [project_apply.py](outputs/Glimmer-Studio/project_apply.py), [link_project.py](outputs/Glimmer-Studio/link_project.py) |
| Saved plans | [project_tasks.py](outputs/Glimmer-Studio/project_tasks.py) |
| Learning and call repair | [learning.py](outputs/Glimmer-Studio/learning.py), [learning_admin.py](outputs/Glimmer-Studio/learning_admin.py), [call_repair.py](outputs/Glimmer-Studio/call_repair.py) |
| Speed test | [speed_tune.py](outputs/Glimmer-Studio/speed_tune.py) |
| Project memory and optional Pi | [project_memory.py](outputs/Glimmer-Studio/project_memory.py), [pi_advice.py](outputs/Glimmer-Studio/pi_advice.py), [pi-memory.mjs](outputs/Glimmer-Studio/pi-memory.mjs) |
| Project search and local vision | [project_rag.py](outputs/Glimmer-Studio/project_rag.py), [vision_worker.py](outputs/Glimmer-Studio/vision_worker.py) |
| Documents | [document_text.py](outputs/Glimmer-Studio/document_text.py), [bring_files.py](outputs/Glimmer-Studio/bring_files.py) |
| Research, shopping and browser | [research_tools.py](outputs/Glimmer-Studio/research_tools.py), [browser_reader.py](outputs/Glimmer-Studio/browser_reader.py), [browser-read.cjs](outputs/Glimmer-Studio/browser-read.cjs), [browser-check.cjs](outputs/Glimmer-Studio/browser-check.cjs) |
| CAD | [cad.py](outputs/Glimmer-Lab/cad.py), [cad_preview.py](outputs/Glimmer-Studio/cad_preview.py), [reference hashes](outputs/Glimmer-Studio/dependencies.json) |
| Prompt and settings | [Instructions.txt](outputs/Glimmer-Studio/Instructions.txt), [defaults.json](outputs/Glimmer-Studio/defaults.json), [preferences.py](outputs/Glimmer-Studio/preferences.py) |
| Helper, connection and health | [bridge.py](outputs/Glimmer-Studio/bridge.py), [controls.py](outputs/Glimmer-Studio/controls.py), [health.py](outputs/Glimmer-Studio/health.py), [studio_admin.py](work/studio_admin.py) |
| Install and update | [install.py](work/install.py), [source_update.py](work/source_update.py), [Glimmer.cs](work/windows/Glimmer.cs), [windows_model.py](work/windows_model.py) |

**Adding or renaming a tool** also means updating `health.py`, `controls.py`, `work/install.py`, `work/deferral/catalog.py`, `work/deferral/check.py`, the launcher text in `work/windows/Glimmer.cs`, the count assertions in `tests`, the prompt and the user guides.

## Test and publish

1. Run `tests/run_all.py` with the Unsloth Studio interpreter. It runs every offline suite. [Setup for developers](docs/MANUAL.md#1-prepare-the-workstation).
2. For behavior changes, compare with the previous version using [tests/harness_hard.py](tests/harness_hard.py). Keep failed runs in the record.
3. Record the change, side effects and how to reverse it in [the capability record](docs/CAPABILITIES.md).
4. Stage only intended files and check them for private paths and IDs. Run `tests/verify_release.py --refresh-from-index`, stage [SHA256SUMS](SHA256SUMS) and run `tests/verify_release.py` again. Documentation edits need this too, because the installer and updater check every listed file.

Results behind each claim are in the [evidence index](evidence/README.md).
