# Workshop capability changes and verification

This is a dated engineering record. For setup, use the [documentation index](README.md). For what runs today, see the [handoff](../HANDOFF.md). Older tool counts, local paths, unshipped changes and open decisions describe their own dates.

[Project reliability](#project-reliability--december-28-2026) · [CAD](#cad-corrections-after-rc52--december-27-2026) · [Windows preview](#rc52-release-candidate--december-27-2026) · [Installed profile history](#installed-profile-verification)

## Owner update · December 29, 2026

The owner approved all seven [follow-up](WORKSHOP-FOLLOWUP.md) decisions, including installation and publication of source, aggregate evidence and portable CI. Runtime `75f4550` keeps the model, sampling, command permissions and tool counts unchanged.

- After alias repair, tools marked as writers now reject unknown top-level fields before dispatch. This includes read modes on mixed tools. A harmless extra name can cost a retry. Reads on read-only tools still warn. CAD validation stays strict. [Tests](../tests/workshop_followup.py) replace the old warning-only write assertion with refusal, absence of side effects and corrected retry.
- The same suite replaces blanket denial for four public references with exact HTTPS path checks, including the AWS canonical redirect. Queries on these paths, other action routes, credentials, unsafe redirects and private addresses remain excluded. Remove an entry from `PUBLIC_REFERENCES` if a route changes purpose. All four pages were retrieved and reopened. The first AWS request stopped at the redirect. The exact scoped search had no usable matches. A plain-word query found the official TanStack page once and returned none on a later automatic retry.
- Prefer explicit Workshop [personal memory](LEARNING.md#personal-preferences) for equipment. Neither store was migrated. [Synthetic collection](LEARNING.md#synthetic-examples) is offline, optional and reviewed. Tests covered disabled, discard, invalid and saved cases using disposable data. [MIT scope](LICENSING.md) covers only the owner's original software.
- The first Windows run passed 39/40 suites. An earlier [context test](../tests/harness_context.py) expected conflicting search options to run. Its replacement checks rejection without provider access or output, followed by a successful retry. All 40 suites passed across the run and retest. Classic and compact registration were checked in temporary Studio profiles. Three disposable IQ3_XXS chats passed on filtered CSV, printer pin conflict and a failing Python test. These checks do not measure broad model improvement.
- Use the [source restore procedure](SETUP.md#update-a-source-installation) and restore the saved favorite separately. For development, `658c6ff` restores the earlier argument, web and prompt behavior. Keep private backups and review the [remaining gaps](WORKSHOP-FOLLOWUP.md#remaining-work). No installer or model release is included.

## Workshop follow-up · December 28, 2026

[Behavior, evidence and recovery](WORKSHOP-FOLLOWUP.md) cover the owner-requested reliability work on a local branch from `0d5ff2f`. [Measured results](../evidence/workshop-followup.json) distinguish offline suites, historical repair attempts and everyday model tasks. Default model, prompt, 27 handlers, 22-tool compact view, command permissions, personal memory scope and web destinations are unchanged. No deployment or publication is implied. The installed profile and signed downloads remain at their [earlier versions](../HANDOFF.md).

## Source publication and search settings · December 28, 2026

The owner requested publication to `main` and a documentation review. The [current guides](README.md) separate source, installed features and signed downloads. They replace the older branch ZIP links in source setup and distinguish project undo from installer recovery. The authorized publication covers source, tests, documentation and sanitized evidence. The signed installers and model settings stay unchanged. Account data and private benchmark cases stay outside Git.

- The owner installation moved from RC5.2 source to `8f9d879` and then `a2357ba` with compact discovery and updated favorite instructions. A first verification attempt rolled back after a helper startup appended a log line. The retry verified the specific append and preserved customizations and protected data. See [update and restore](SETUP.md#update-a-source-installation).
- Checking the documented `project_rag.py --status` command exposed an import failure under Python `-I`. The MCP process already had the Workshop directory on its path. The standalone script imported `project_files` too early. At `a33c84e` the script adds its own directory first, preserving isolated execution, search behavior and settings. The [regression test](../tests/harness_rag.py) failed before the fix and passed afterward. The real **RAG settings.cmd** accepted unchanged defaults in a disposable copy. The installed copy still needs this source update for the standalone launcher.
- A clean export of `a33c84e` passed all 38 offline Windows suites without skips. The parallel runner selected one recovery variant in two groups. Both runs passed. An initial count check expected one run per suite, so the logs were checked by distinct suite name against [the inventory](../tests/run_all.py). The learning timing check ran separately. Live model trials belong to the earlier runtime below.
- Reverting the launcher fix restores the startup failure on affected builds. Use the source updater’s backup for recovery. New Windows builds still require separate versioning and validation.

## Owner upgrade · December 28, 2026

The owner approved all six pending decisions in the earlier handoff. See [usage, test limits and recovery](OWNER-UPGRADE.md) and [results](../evidence/owner-upgrade.json) for the follow-up to source `8f9d879`. These results predate the installation and publication checks above.

- Compact discovery merges five pairs while retaining direct calls by earlier names. Classic mode remains available. The final compact model comparison tied at 8/8 and used fewer calls. First-pass compact instructions used extra turns and were revised.
- Personal memory stores only explicit cross-project facts under a separate local key space. Existing project preferences remain scoped. No personal notes were seeded into the owner's installation. GitHub.cmd provides checkout and branch operations, with a fresh interactive decision for every push and draft PR.
- Public documentation paths and policy lookups follow the updated reader behavior. The original test that treated a 403 on robots.txt as a page denial was replaced with separate policy, server error and page denial cases. Policy-host redirects retain destination checks.
- The private historical benchmark has a revision-separated evaluation set and stays outside the source release. The public test suite adds owner control checks and synthetic model tasks. No external publication or model change was performed.

## Project reliability · December 28, 2026

The owner requested independent improvements using the December 28 plan. Development was local on `dev/project-reliability` from `6a2be65`. The [change guide](PROJECT-RELIABILITY.md) covers behavior, configuration, exceptions, test scope and rollback. See the [measurements](../evidence/project-reliability.json) and [subsequent decisions](OWNER-UPGRADE.md).

- An earlier insertion could silently retarget an edit. Changes now use original positions. Overlaps and ambiguous whole-file combinations require separate revisions. Damaged staged copies cannot silently turn a missing tracked file into a requested deletion.
- A linked deletion used to block unrelated work. Apply now preserves drift, recommends retesting and stops on a conflicting destination. Refresh supports tracked deletions with backup and undo. Pre-existing links need confirmed pairs before deletion inference.
- Ordinary Windows project names, real source in commonly generated folders, Windows text formats and more test runners work across staging, search and execution. Added faster warm search, README-tolerant repair suggestions, guarded project notes and optional dependency isolation. Linked-file hashes and dependency caches remain private.
- Improved CSV, Office and already eligible web page extraction. The reader's network policy, 27 tools, model, prompt and personal settings remain unchanged from the starting source. No deployment or publication took place.
- Windows passed 36 suites after one isolated timing retry on `d5d2552`. A separate disposable Unsloth trial compared 2/5 with 5/5 on five targeted cases. A repeated candidate scored 24/25. The [guide](PROJECT-RELIABILITY.md#validation) keeps failures and coverage limits visible. Use the [source rollback procedure](SETUP.md#update-a-source-installation) to restore a prior installation.

## CAD corrections after RC5.2 · December 27, 2026

Available in the source on `main`. The [signed RC5.2 preview](https://github.com/RyuNinja00/Glimmer-Assistant/releases/tag/workshop-v2.0.0-rc.5.2) predates these changes. See the [examples](../outputs/Glimmer-Studio/Start%20here.md#examples) and [source update and rollback instructions](SETUP.md#update-a-source-installation).

- `calculate` accepts a numeric XY or XYZ result such as `(5+3, -sqrt(9))`, or up to 100 rows of the same width such as `[(1,2), (3,4)]`. Flat batches stay flat. Rectangular arrays preserve up to six levels of grouping, with at most 100 rows and 2 to 300 numbers in total. Results are JSON arrays in source order, with no guessed grouping. Use parentheses or brackets. Omit thousands separators. The 2,000-character limit and scalar arithmetic rules still apply to the expression. This adds no code execution, indexing or vector operators.
- `check_fit` accepts rectangular XY or XYZ dimensions in mm. Supply `yaw_deg` for a sweep from negative to positive yaw about center Z. For each axis, `part_tolerance_mm`, `space_tolerance_mm` and `center_drift_mm` are independent nonnegative ± amounts. The calculation uses the largest part, smallest pocket, worst center offsets, clearance per side and maximum projected spans anywhere in the sweep. Z does not rotate. A negative `margin_per_side_mm` means insufficient clearance. `increase_space_mm` gives the required increase in **full** nominal pocket size. `max_yaw_deg` measures the continuous safe range from zero. Null means aligned fit fails and 90 means all orientations fit. Plain aligned XYZ calls retain their earlier response. `inspect_cad` still checks aligned bounds. Neither tool simulates physical contact between arbitrary solids.
- `build_cad` accepts optional `parameters.hole_transform` on a plate. Give the **original** centered [x, y, diameter] rows once. The tool negates the selected coordinates (`flip_x`, `flip_y`), rotates counterclockwise about +Z (`rotate_deg` or `cos_sin`), adds `translate_mm`, then inverts a 2×2 `process_matrix` mapping CAD centers to finished centers. Use `diameter_add_mm` for a separate additive diameter correction. For example, `{"flip_x":true,"rotate_deg":90,"translate_mm":[2,3],"diameter_add_mm":0.2}` takes [4, 1, 5] to [1, -1, 5.2]. Blank dimensions stay unchanged. Transformed builds save the original `source-spec.json` and effective `spec.json` beside the parts folder. Reuse only one specification per build to avoid double correction. Existing wall, spacing and solid checks still apply.

MCP could silently ignore an extra argument, including a misplaced plate transform. For plates, Workshop can now move a single top-level `hole_transform` under `parameters` and recognize `thickness` as `height` and `corner_radius` as `radius`. Duplicated forms and unrecognized top-level fields in `build_cad`, `check_fit` and `inspect_cad` give correction guidance before a result is reported. If an older caller sent unused metadata, remove those fields and retry.

The stock Engineering and CAD instructions now recommend these options. The CAD tool descriptions and short evaluation catalog also changed. All 27 tools remain available. No change to permissions, model selection, content settings or the saved favorite. [Regression tests](../tests/harness_cad_math.py) call Workshop through MCP and independently measure both faces of an exported STEP plate and check the STL mesh.

<details>
<summary>December 27 · Windows releases, Qwen and RC5 deployment checks</summary>

## RC5.2 release candidate · December 27, 2026

The [published RC5.2 preview](https://github.com/RyuNinja00/Glimmer-Assistant/releases/tag/workshop-v2.0.0-rc.5.2) supports upgrades from both original signed Windows releases, 1.6.3 and RC5. Use [Restore previous](SETUP.md#restoring-the-signed-test-app) with its own backup. Source installations use a separate updater. The owner requested a backed-up source upgrade and a 120-second Qwen startup limit. [Installed desktop checks](RC5-VALIDATION.md#desktop-upgrade-and-published-download) confirmed CAD, on-demand CPU vision, cross-turn calculation, idle exit, unchanged favorite and permissions, and recovery on a copy. This one installation explicitly changed its prior 45-second setting. Other upgrades keep saved values. No search, content or prompt defaults changed for this publication.

[Final candidate checks](RC5-VALIDATION.md#rc52-checks) cover the exact signed source. The clean Windows setup passed, including cold Qwen loads of 57.46 and 53.45 seconds. The registered update and restore passed. The upgrade job still failed two earlier public RC5 vision checks. A saved 45-second limit can remain in place on upgrade. [Recovery instructions](VISION.md#repeated-startup-timeouts-after-an-upgrade-to-rc52) distinguish untouched and custom settings. No model, content or tool-permission change.

A public RC5 cold start hit the 45-second deadline on a clean Windows runner. The retry loaded in 37.6 seconds. Fresh RC5.2 configurations give the local vision process up to 120 seconds to become ready. The worker returns as soon as it is ready. A genuinely stalled worker may take longer to report failure. Saved values take priority, including a 45-second setting on upgrade. The per-image request timeout remains 60 seconds. For a custom installation, back up Vision settings.json and set startup_timeout_seconds to 45 to restore that older limit. No change to content handling. Windows upgrade and error confirmations have visible titles. The RC5.2 launcher uses a separate version and backup from RC5.1.

## RC5.1 release candidate · December 27, 2026

The owner requested deeper clean-install and upgrade testing. See [RC5.1 validation](RC5-VALIDATION.md) for the exact signed build, hosted and local checks, failed attempts, model timing and remaining limits. The separate [manual workflow](../.github/workflows/windows-first-run.yml) can run a published app install, a source build, the pinned RC5.1 candidate, an upgrade round trip or the original stable test. No new automatic runs. The opt-in [worker test](../tests/harness_workers_live.py) can exercise a simulated readiness timeout and retry with the real Qwen pair. No change to the 27 tool definitions, installed model profile, assistant instructions, search defaults or permissions.

## Public Windows installer · December 27, 2026

**Subsequent RC5.1 development.** The owner requested upgrades from both public Windows packages. The updated launcher checks the previous executable and manifest as a pair, protects the prior recovery archive and binds its new backup to the incoming binary. It verifies the restored 21 or 27 tool catalog as appropriate. Fresh setup and 1.6.3 upgrades still offer Qwen by default. An existing RC5 user must explicitly select the checkbox to add it, preserving an earlier skip. No prompts, model settings or search preferences change. Local file-switch tests include interrupted writes and chained restores. See [the handoff](../HANDOFF.md) for version and test limitations.

**Recovery under failure.** The owner requested another round of upgrade and conflict testing. The source updater preserves an intentionally disabled connector, checks task status when supported and rereads the saved instructions before applying an accepted proposal. A damaged file list or backup stops the affected operation. Restore a known good copy before retrying. Project writes and updates keep newer edits during recovery and continue recovering independent files. If an edit conflicts, review the affected paths and backup before retrying. Nine [recovery tests](../tests/recovery_conflicts.py) exercise these cases. Previous code failed five of the original fault injections. The connector and favorite tests simulate responses. No change to the model, permissions or prompt defaults.

The owner requested a straightforward public download for the RC5 preview. The [RC5 release](https://github.com/RyuNinja00/Glimmer-Assistant/releases/tag/workshop-v2.0.0-rc.5) offers the self-signed app from `f791d57` and a guide ZIP containing the same binary. The [Windows guide](SETUP.md) distinguishes fresh setup, the original 1.6.3 app upgrade, restore and the independent source updater. The [build report](RC5-INSTALLER.md) lists the matching hashes, tests and remaining limits. Older RC5 app builds share a version label but have different hashes. The supported app upgrade checks exact release files and can decline a customized installation. Keep that installation and its backup.

This publication changes distribution and instructions only. The runtime, model profiles, permission choices and search defaults remain those of the signed build. Version 1.6.3 remains stable. Restoring its files requires the matching RC5 download and the backup created by the upgrade.

## RC5 installer downloads Qwen · December 27, 2026

The [signed Windows build report](RC5-INSTALLER.md) identifies the exact executable, checksums, download measurements, real image tests, upgrade trials and remaining validation.

The owner requested automatic vision setup for friends. Previously each user had to obtain two files and place them in the discovery folder. The new Windows launcher preselects a 1.93 GB download for initial setup and the supported upgrade. Clearing the box skips it. A normal start does not initiate the transfer unless the user selects the setup option. Interactive source setup and update ask first. Dependency-only tests, file-only updates and restoration skip the download.

`work/qwen_setup.py` uses a fixed Qwen revision and the existing public Hugging Face download transport. The pair is checked against [published sizes and hashes](../evidence/qwen-vision.json). Neither weight is embedded in the executable. The installer keeps alternative vision configurations and never overwrites existing model files. A conflicting file can prevent automatic setup even if it works with a different model. See [retry and removal](VISION.md#if-vision-setup-pauses). The optional step follows successful chat setup or the signed file switch, so a download failure leaves the base installation usable.

Windows checks covered an interrupted public download, resume, reuse, two-file verification, saved settings, a disabled worker and the graphical default. Offline fixtures cover denied downloads, low space, mismatched content, redirects, linked partial files and interrupted transfers. Keep the [earlier CPU measurements](VISION.md#installed-windows-results) separate from installation timing. No new text-model, permission or content setting is required.

## On-demand Qwen in the installed Workshop · December 27, 2026

The owner requested CPU vision on demand and a reproducible GitHub setup. The installed connector previously returned pixel statistics for ordinary images because the optional model was missing. With the verified [Qwen model and projector](VISION.md#set-up-qwen-on-windows) in `Models/Vision`, the same connector reported configured while stopped. A new process also discovered both files. No user settings, prompts, tool permissions or product defaults changed.

The [installed measurements](../evidence/qwen-vision.json) cover a transparent placeholder, a correct match, rejection of a wrong color, OCR, a cached answer and confirmed automatic process exit. An empty folder reproduced the previous unconfigured state. Keep each model with its own projector. If multiple pairs share one folder, automatic selection can mix files. [Removal and existing configurations](VISION.md#existing-configurations) explain recovery. This evidence covers one Windows PC, one compact model and synthetic images.

## RC5 vision cancellation on Windows · December 27, 2026

The owner requested integration of `daefa86` into `15283f5`. Explicit unload now cancels older managed vision work even during image preparation or after the response arrives. RC5 keeps its screenshot field recognition and CAD checks. No catalog, prompt, permission, model default or hosting change is required. See [vision setup and verification](VISION.md).

All 31 suites in `tests/run_all.py` passed on the merged Windows runtime. The same vision fixtures ran against the previous runtime and the integration. Subprocess tests use synthetic model replies. Three additional checks cover unload during CAD inspection, part generation and browser capture, including OCR fields on both screenshots. They require geometry and previews to survive, with no unsupported vision claim.

| Windows suite | Previous RC5 | Integrated RC5 |
| --- | ---: | ---: |
| Worker lifecycle, registered image batches and browser images | 14/20 | 20/20 |
| CAD, screenshots and layout checks with cancellation coverage | 8/11 | 11/11 |

**Real CPU model.** Two isolated, authenticated Workshop HTTP connectors used Qwen3-VL-2B-Instruct Q4_K_M with its F16 projector. During a two-image request, unload stopped the first worker. The old runtime then started a replacement for the second image, returned a verdict and cached the result. The integrated connector reported two unverified cancellations, no active worker and zero cache entries. A fresh call correctly identified a red rectangle, rejected the same claim for green, read `KITE 27` and reused a completed result. The process exited after a 12-second test timeout. A cached answer left it stopped, a new image started a new process, and explicit unload confirmed process exit. The default idle timeout remains 300 seconds.

**Real Chromium and CAD.** The Windows MCP suite with `--vision` passed interactive layout at three widths, labelled and unlabelled OCR at two widths, plate generation, four-hole counting, incorrect claims, panel identity, aspect checks and unchanged part hashes. These are selected synthetic tasks. Neither general model accuracy nor VRAM savings were measured. The optional CPU worker is separate from the chat model. External endpoints retain control of their own processes.

## Installed RC5 desktop validation · December 27, 2026

At the owner's request the backed-up Windows source installation moved from `41ad89d` to `fc0b300`. No default, model, favorite, permission or tool changes were needed during deployment. The [desktop report](RC5-DESKTOP.md) covers six paired workflows, timings, an incomplete permission-dependent trial, a Markdown display issue and five tested restore points.

## RC5 small edits and restored learning · December 27, 2026

The [Windows results](RC5-SMALL-TASKS.md) include timing by component, unsuccessful tests, corrected counts, signing evidence and upgrade rehearsal. A verified rollback archive preserves the preceding pilot.

The owner requested further performance and reliability work after the [pilot](RC5-PILOT.md). A fresh learning database previously synchronized each table change independently. A failed migration could leave partial tables, and a replaced file at the same path could miss later migrations. Setup now makes one transaction with the existing sync setting and checks file identity and schema version before trusting an earlier migration. Existing rows and the older schema's named columns are preserved.

A project with images and deletions could report too few unchanged files. The revision now counts deletions once and computes staged totals from the files actually kept. Default small revision replies report each check and digest once in the inline manifest. See [output compatibility](PROJECT-CONTEXT.md) for `full=true`. Maps omit the explanatory scope only when there is no saved information to interpret. Reads and single-file patches use compact JSON. The tool catalog, instructions, permission defaults, content access and model configuration are unchanged.

The Windows checks cover migration interruption and retry, legacy row preservation, restoration during a running session, exact staged files, deletion totals, memory, full and short replies. The live driver adds an optional `delete_counts` case and separates model generation, prompt processing, draft counters and tool execution. To revert, use the prior [pilot source](https://github.com/RyuNinja00/Glimmer-Assistant/tree/41ad89d75c59b75596a0c7adbf0a86cbbb4a3f60) and the matching [source backup](SETUP.md#update-a-source-installation). Keep the current learning data and projects.

## RC5 Windows pilot · December 27, 2026

The [pilot report](RC5-PILOT.md) records the owner-authorized source update and backup checks, signed graphical upgrade and restore, real discovery on an isolated backend, desktop approval and 44 live API tasks. RC5 got the staged counts right twice where 1.6.3 missed the images. Short tasks showed mixed timings. All 31 Windows suites passed. The signed test build remains local. The report changes no runtime behavior or permissions.

## RC5 Windows tool discovery after restore · December 27, 2026

The owner requested wider Windows validation. Restoring 1.6.3 files twice left 27 tools cached in Unsloth Studio. Both restored app launches failed on a list mismatch. Manual discovery recovered the original 21. The RC5 launcher now separates [file recovery and discovery](SETUP.md#restoring-the-signed-test-app). It checks the restored launcher, manifest, helper and existing registration before refreshing the enabled connector. An offline or disabled connector can leave discovery pending. The download provides a retry without switching files. The offline file operation stays available.

The RC5 setup worker also checks cached names and project schemas without relying on the presence of an executable backup. Stale responses get one refresh. Valid listings and authorization failures do not trigger one. No new tool, permission default, filter or prompt change. Keep the earlier signed download to reproduce its file-only recovery on an isolated installation.

## RC5 installed Windows verification · December 27, 2026

The owner authorized upgrading the existing source installation and testing the self-signed package. The installed runtime is `d78d7a6`. The first update synchronized stock instructions, retaining the saved model profile, custom edits and original projects. The next two updates left the instructions unchanged. All 27 tools were discovered after each upgrade. A separate working copy restored the three actual source archives in sequence. See [measurements, unsuccessful attempts, approval scope, signed installer identity and remaining checks](RC5-DEPLOYMENT.md). The stable release, system trust and permission defaults remain unchanged.

## RC5 repeated suite checks · December 27, 2026

On `6a83829` a second successful `npm test` after an unavailable packaging check dropped the first retry's warning and stored a verified procedure. The owner requested further verification and recovery work. During existing history reads, Workshop now compares the newest recognized standalone suite with the latest other run on the same project, folder and manifest. An unstarted, failed or interrupted extra command can produce `incomplete_step` with its outcome and log. A `suite_only` task receipt cannot certify a whole procedure. The one-time retry prompt and ordinary execution path stay unchanged.

Python and Node regressions check repeated passes, packaging failure, a different copy, a complete rerun and stored learning. A failed optional command can also cause this warning. Another run can replace it. Missing logs, custom suite commands and the project's true requirements remain outside this comparison. Inspect the evidence and repeat the required plan. Existing learned procedures are unchanged. No new tool, approval, assistant instructions or content defaults. Use the [source backup](SETUP.md#update-a-source-installation) to revert.

## RC5 project stop and multi-step verification · December 27, 2026

The owner requested desktop cancellation, repeated Windows validation and an upgrade with custom settings retained. Earlier builds displayed activity but had no way to stop a running project command from that window. Closing chat could leave work running.

- **Stop project run** uses the existing authenticated loopback connector and an identifier valid only during the current command sequence. It accepts no process ID, path or command. Stale requests, missing credentials and browser origins cannot signal a different run. The window asks for confirmation and disables Stop for overlapping project runs.
- The runner uses its existing timeout cleanup for detected processes. A cancelled run reports an interruption, leaves its log and staged copy available, skips later commands and advises against automatic retries. External side effects and detached processes can survive. A stop request can arrive too late. Check the actual outcome. See [the controls and limitations](RC5.md#checking-an-edit).
- A reproduced failure let a passing suite retry mark the entire task as verified when an additional command never started. The current task receipt now distinguishes a suite-only retry. That immediate receipt can still report a passing suite, but cannot teach a verified whole-task procedure. An optional extra check can also produce this conservative result. Check required steps together on the intended copy. The helper cannot infer every requirement or permanently track all earlier attempts.
- No new model tool, permission default, content filter or assistant setting is introduced. Use the matching source updater and backup to [return to the earlier version](SETUP.md#update-a-source-installation).

## RC5 recovery after an additional check · December 27, 2026

The owner requested a fix for repeated incomplete project verification. At `952c332`, Workshop correctly recorded an unsuccessful launch after passing tests but gave generic retry advice. It could also tell the model to report a tested copy without pointing out a more recent revision. See the [live comparisons, Windows results and remaining gaps](RC5-VERIFICATION.md).

- An unstarted follow-up can now return `retry_check` with only the folder and a previously successful root-level suite. This also works when the two commands were submitted together. The same advice is available in matching history, task and change previews. The original failure remains recorded. No automatic command, repeated edit or approval change is involved.
- After a real missing-program test, both versions reported suite success but omitted the earlier launch failure. On the exact successful retry the returned advice now asks the model to mention this gap. The retry receipt stores `prior_launch_log`, a relative link to the failed run, without copying its arguments. It is available in the latest result and task delivery while that retry remains current. Another run supersedes it. A removed log may leave a stale link. Confirm the outcome directly in the project when needed.
- Command suggestions require a matching staged manifest, active tests, a recognized standalone command and no supplied standard input for the test. A run record stores whether input was supplied, without the input itself. Older receipts without that flag, custom commands, setup sequences and directory changes can lack a suggestion. You can still run the project's actual command directly. Check any required extra steps separately.
- Task state remembers the most recently staged folder independently of a plan. A successful check on an earlier related copy can warn about the newer folder. This hint does not select a deliverable. It can be absent if the later receipt is missing or unrelated, or irrelevant if the older copy was intentional. Explicitly choose and test the intended copy.
- To avoid reading every run on ordinary passes, task state also remembers up to 40 folders per project where this version offered a retry. This hint only triggers a check of the actual run records. A missing, older or evicted hint can omit the reminder on the later pass. Failed launches and recovery of matching history can still scan prior results. No commands are stored in this list.
- Closing an open task with the same goal preserves its start time, steps, notes, stage and backup records. Repeating the text used to clear those records just before checking the delivery. A new task, a changed goal or a clipped or redacted match does not inherit proof. Omit the goal when closing a task if the wording may have changed.
- The user can ignore these hints. To revert the code, restore the previous source installation from its update backup. No project, saved model, tool list, assistant instructions or search defaults need to change.

## RC5 verification, activity and inference · December 27, 2026

The owner requested continued RC5 development, comparisons with the current uncensored model and investigation of a stalled permission request. [Windows evidence and release limits](RC5-WINDOWS.md) covers the 4ee493c starting point, paused work, corrections at 2ebab96 and signed candidate at 9c2f616.

- A project command can finish without running tests. Workshop now distinguishes a failed start, interruption, empty discovery, command result and active tests. It ties evidence to the staged manifest, preserves the folder on retry and reports earlier test evidence separately. A changed file, skipped suite or failed final step can leave a real fix unverified. Run the project's documented tests again on the exact delivered folder. Keep originals untouched.
- Standard project documentation can move a plain unittest command ahead of broad discovery. An example in a document may be irrelevant. Review the suggested checks or select your own. Discovery still works. Workshop does not execute suggestions automatically.
- Navigation checks include same-page changes and late challenges. CAD preview evidence distinguishes a measured feature from a model observation. Overlapping outlines and hidden details can make a projected count uncertain. Check the solid and other views. The installer also preserves customized preferences and refreshes the tool connection during tested updates.
- The optional Activity window shows elapsed time, active tool names and a recent result. It omits arguments and expires past results. Waiting for approval can look idle because the request is still in Unsloth Studio. Check the chat there. Closing the window leaves Workshop running.
- The optional speed comparison records the reported speculation mode. An unavailable or unconfirmed drafter does not qualify for a DFlash speed result. The ordinary model, search behavior, assistant instructions, tool inventory and permission choices remain unchanged in this round. Streaming measurement, effort selection and the additional documented-command fixture are developer tests.

To undo the update, close the helper and use the backup from the matching source or app updater. Retain project folders and the earlier installer. To undo just a speed trial, restore the saved model configuration and verify the loaded settings. There is no new draft download or persistent session cache in the release payload.

</details>

<details>
<summary>December 26 · CSV, RC5 validation, vision and learning</summary>

## Grouped CSV calculations · December 26, 2026

The Windows comparison of the RC5 validation branch with main uncovered a
recoverable formula syntax error. On the same live 260-row grouping task,
three of four runs with the original tool needed a retry for a spaced column
name. A short description example using `Unit cost` in backticks eliminated
those retries in four alternating trials. All eight final totals were correct.
This is one repeated task, so do not generalize the timing. Appending the
full hint exceeded the tool listing budget (3541 vs the 3530 ceiling). The
first compact version fit the budget but still needed two retries across
four trials. The selected version keeps a quoted text filter and puts a
backtick-quoted header in the value formula. In a separate four-run trial
it needed nine calls with no errors, versus 11 calls and three errors for
the original. Elapsed time was 99.5 versus 95 seconds. This is a syntax
improvement on one task, with no demonstrated speed gain. The parser,
function arguments and permissions are unchanged. The MCP context test checks both the error and corrected
totals. Restore the previous tool description from `e69e7bd` to reverse
this hint. No profile change is needed.

## Windows validation of RC5 · December 26, 2026

Baseline `194aa3d` on `codex/rc5-recipe-vision`. This branch addresses
observed browser latency and visual verification errors. It leaves the 27
tool schemas, assistant instructions, search defaults, learning settings,
permissions, model files and installer settings unchanged.

* **Browser**. Previously each document or resource paid for a separate TLS
  connection. `browser_read` can now reuse a connection during one Chromium
  render. Every request still checks the public destination and uses the
  selected IP with the same hostname, SNI and certificate validation.
  Pacing, robots handling, resource budgets, timeouts and redirect handling
  remain in force. No cookie jar is introduced. A failed or unfinished
  response discards that connection. All pools close when the render ends,
  including on error. A server can close a connection early. A later page
  starts independently.
* **Screenshots**. The compact CPU vision model added UNLABELED to labelled
  fields when that word was in the missing-label hint. For a simple named
  OCR request such as "Read the channel and connection status", Chromium
  now checks visible colon labels separately at each screenshot width.
  If all requested labels appear, the model gets the original question.
  Otherwise it still gets the missing-label hint. The check supplies no
  field values to the model. Offscreen and hidden examples are tested.
  Overlapping content, split DOM text, repeated labels, canvas and unusual
  typography can still confuse the check. Inspect the saved PNG when in doubt.
* **CAD**. On a plate with four openings the original worker could confirm
  an incorrect claim of three. For simple exact counts in one named
  orthographic view, the worker now sees that panel without either number.
  An independent check counts enclosed, approximately circular background
  gaps on the full-resolution renderer output. The result includes the
  projection evidence and the model reading. If the mesh was sampled, the
  count is ambiguous, or the two disagree, a model observation alone cannot
  verify the count. Other questions keep the existing path. A projection
  can hide geometry, and rounded shapes can resemble holes. This is
  visual evidence only. Use part measurements or geometry for engineering.

**Checks**. RC5's ordinary offline suite passed even though live CPU vision
failed the negative count check. Tests now reject the contradictory label
and check the model reading and projection separately. Qwen3-VL-2B Q4_K_M
with the F16 projector was tested on Windows with actual Chromium and CAD.
A prompt-only experiment on eight generated plates reached at most four
correct counts per prompt. The projection check counted all eight fixtures.
The public Books to Scrape catalog returned identical decoded cover hashes
and continuation positions in two orders. Mean elapsed time across six
calls per build fell from 7.17 to 4.73 seconds on this machine. These calls
tested one website with text only, two attachments and one continuation.
Site traffic, connection behavior and other workloads can change timings.
The measurements apply to Workshop's `browser_read` only.

**Recovery**. To roll back this source change, run the earlier `194aa3d`
tree separately or restore its matching Workshop source from a backup
with the helper closed. Reopen Glimmer Workshop and verify tool discovery.
Keep projects and settings in place. No state migration is needed.

## RC5 managed vision unload race follow-up · December 26, 2026

Baseline `194aa3d` on `codex/rc5-recipe-vision`; the owner explicitly
prioritized on-demand vision, low VRAM residency and development after RC5.
Two synthetic event-gated tests failed before the fix: unload while an older
inspection was preparing its image still spawned a child; unload after a
buffered successful HTTP reply still returned verified output and populated
cache. A managed vision operation now captures its generation at entry,
shares it across the full registered batch and browser/CAD/screenshot
preparation, checks it before start/retry and under lock at publication.
Cancelled work returns honest pixel-only `vision_error` when applicable.
Old finalizers neither pin the replacement worker's idle expiry nor reset
its activity timestamp or error. New calls can load normally. Already
completed cache entries, deterministic pixel-only paths and externally
owned endpoints are not invalidated. A socket already in flight may unwind
later; unload is not a remote interruption command.

Seven additional vision tests cover those races, old prewarm configuration,
multi-image tool invocation, browser download, independent unmanaged
endpoint and expiry of a replacement worker while old work is still
buffered. All 20 vision and seven visual-check fixture tests passed using
the registered tool fixture and real loopback subprocess, plus release
hash verification. CAD and screenshot ordinary behavior remained covered
by the seven visual-check tests. The owner's hardware, Windows Studio
integration, real latency and VRAM were not measured; no configuration
or installation changed. Rollback is the prior candidate `194aa3d`.

## RC5 recipe/vision follow-up · December 26, 2026

Baseline `a8ce0d1` on `codex/rc5`. Reproduced two recipe regressions through
the local MCP transport: undoing A after finishing an unrelated B retired B
and left A active; undoing an unlinked apply retired a legacy recipe. The
helper records exact backup receipts in an open task and copies them into
the finished recipe. Undo by receipt retires only linked recipes, including
when undone before finishing. Additive migration retains older rows. A
legacy record without a receipt is not guessed; owners can retire it using
Learning.cmd. The old direct-helper retirement assertion now tests the
actual staged apply and undo instead.

Vision has no new tools or changes to model settings. The manager exposes
PID/active request count and the last stopped PID; unload reports exit
confirmation. A failed stop retains its process handle for cleanup, and
older async work cannot start a new owned worker after unload. GPU mode's
explicit no-expiry setting now warns without silently changing it. An
externally managed endpoint is still owned by its own service. Existing
request limits, cache, permission model, tool catalog and prompts remain.

The [same-connector lifecycle steps](VISION.md#verify-the-running-studio-connector-releases-memory)
describe the matched text and vision timing and OS memory checks on physical
hardware. No new live VLM accuracy, VRAM release or speed result is claimed.
Verification on a Linux cloud worker: the RC5 (25), RC4 (31), RC3 (28,
one CAD check skipped), proof (24) and vision (13) suites ran successfully
(120 passes, one skip). The learning trial and changing-rule cases passed.
For RC3–RC5 and proof, a disposable compatibility shim mapped the locally
available Python MCP SDK's names and timeout format onto the Studio SDK
interface; the actual MCP transport was used. Vision used its existing
registered-tool fixture and real loopback subprocess; RC5 additionally
tested process identity through the in-memory MCP connector. Initial
Linux attempts lacked the Studio MCP module, urllib3 and requests, and
exposed SDK naming differences; these were resolved in the disposable
test environment, not in the release. No new official Windows workflow
or owner's GPU trial was executed.

The owner authorized continued development; no deployment was done. Revert
to RC5 code via the existing source updater/backup; additive SQLite columns
and task receipt metadata can remain without changing older named-column
reads. Back up private Tasks and Learning folders with the helper stopped
for exact state rollback.

## RC5 learning and comparison · December 26, 2026

The owner requested continued development, prioritized learning, authorized an installation change and asked to keep the harder comparisons meaningful. The baseline is audited RC4 at `d21fd59`. Its hard tasks, hidden checks, scoring, prompt, 27 tools, model configuration and execution permissions are unchanged.

| Reproduced behavior | RC5 behavior |
| --- | --- |
| A new failure could earn a repair. An assertion without a specific exception could be missed. | For code suggestions, look for a failed test and a passing rerun on a direct revision with matching commands, runner counts and unchanged test files. Match the target and tests again before suggesting the small edit. No automatic application. |
| A version query could outrank tests. Directory changes were dropped. | Prefer plans with active passing tests. Preserve working directory changes. Distinguish successful tool delivery from the project outcome, including skipped suites and wrappers that return zero despite reported failures. |
| A failed revision could be hard to distinguish from a prior success. | Report the run tied to the staged manifest in previews and distinguish an older passing run on resume. |
| Repeated argument corrections kept costing turns. Similarity missed matching steps. | Learn one renamed argument after two matching corrections on selected local read tools. Conflicts stay manual and two failed uses deactivate a mapping. Include steps when matching earlier procedures. |

The first ten RC5 checks on audited RC4 had five failures, four missing-result errors and one pass. An initial RC5 ranking change also failed the RC4 credential regression when a legacy timestamp was empty. The ranking now accepts missing dates without returning private commands. The [learning trial](../tests/learning_trial.py) exercises both Python and JavaScript repairs through MCP. The [paired driver](../tests/paired_hard.py) checks completion, model and task alignment. Its integration test uses simulated Studio replies. No inference gain has been established.

Learning adds SQLite columns and an argument mapping table on first use. Earlier records stay available. Owner controls in **Learning.cmd** include inspecting entries, deleting individual IDs, switching learning off and clearing history. Back up the private Learning directory with the helper stopped before a trial if its exact previous state is needed. Restore source files with `Update Glimmer.cmd --restore` from the new download. Source rollback leaves the private database in place.

The changing-rule challenge caught a defect in the first RC5 build. An edit could still be offered when the written contract changed but the code and tests did not. That regression failed first. RC5 now compares the entire mapped text fingerprint. This can suppress a valid suggestion after an unrelated document change. It does not cover excluded files, images or changes described only in chat. The [six extra cases](../tests/transfer_cases.py) are scored separately, including a former solution that passes the visible tests and fails a hidden boundary.

The [first Windows run](https://github.com/RyuNinja00/Glimmer-Assistant/actions/runs/51967553885) passed Studio registration and 25 of 26 suites. The original RC4 logging test measured 29.66 ms per call against a limit of 25 ms. The cause cannot be isolated from runner variation. RC5 now reuses an empty SQLite rollback journal to avoid creating and deleting a file per call. Every call is still committed immediately. A regression checks visibility from another connection, write rollback and clearing the journal. The timing limit and the original test are unchanged.

The [changing-rule build](https://github.com/RyuNinja00/Glimmer-Assistant/actions/runs/51968244321) passed all 27 Windows suites and Studio registration even before the journal change. The next [Studio download](https://github.com/RyuNinja00/Glimmer-Assistant/actions/runs/51968854534) returned HTTP 503 before registration. Keep this separate from helper behavior. In a Linux test with pytest 9.2, forced terminal colors initially hid the failure from mutation verification while the same failure appeared in the displayed text. The helper now strips the same terminal formatting for both checks and treats stopped runs as inconclusive. Six synthetic threshold repairs were recalled and passed a rerun, including two with forced colors. The helper withheld suggestions on all 18 changed rule, code or test variants.

The runner reads recognized summaries. Logs can imitate those formats, and custom or truncated output can hide outcomes. A candidate is advice about an earlier test, never authority to change files. Review ambiguous arguments, paths and suggested code. The paired live benchmark executes real programs with account permissions and can take hours. See [the trial guide](RC5.md) for results, limits and recovery.

</details>

<details>
<summary>December 23–26 · RC4 test evidence, learning, search and updates</summary>

## RC4 run history and test evidence · December 26, 2026

The owner requested a harness review and continued development. The review compared `c1f81de` with `main` at `9e87c77`. The development branch `codex/rc4-run-evidence` includes the prior search and CSV audit at `0877d4b`. The following changes leave the prompt, tool signatures, search choices, execution permissions and saved model settings alone.

### Reproduced failures and corrections

| What happened on RC4 | What changed |
| --- | --- |
| A synthetic password in a command reached the MCP reply, run log, saved command record and learned suggestions. | `run_project` passes the original arguments to the program and masks recognized credential arguments in command displays, including skipped commands. It masks their exact values in the command's output. Learning leaves private command plans out of reusable checks. Resume and suggested checks also screen older commands. |
| A setup command exited with code 2 before any test ran on the changed copy. The harness claimed the tests caught the bug. Editing both the code and a test could also earn credit. | `break_code` reports which command failed and looks for a test failure in its output. Ambiguous failures are inconclusive. Changes to recognizable test files belong in `edits`, even when the deliberate bug also touches production code. A failed second attempt preserves the first result. |
| A task finished without a run could inherit a previous task's passing command, even a version check. Short lowercase argument values could enter hints. | New plans record their start time. A recipe takes the latest run recorded during that plan and describes a command result. Older open plans without a start time have no associated evidence. Hints describe text arguments by type. |
| Five benchmark graders counted a successful tool exchange even when the command failed. Skipping CAD still counted it in the self-test total. A misspelled suite selector could print success after running nothing. | The graders check the latest result against the graded copy's manifest. The self-test counts actual checks, reports skips and fails an empty run. The suite runner reports selections, surfaces skips and rejects unknown selectors. |

### Limits and recovery

Credential matching is best effort. A harmless option such as `--token` may hide the command. Avoid secrets in arguments, program output and generated files. Existing logs, tasks, recipes and databases are left intact. Treat them as private. The owner can use **Learning.cmd** to clear learning separately from saved results. A process still runs with the user's access.

Proof depends on file names and runner output. Custom formats, fixture errors or hard-to-classify failures can require manual review. A script can print a misleading summary. A passing command alone cannot demonstrate test quality or prove it addressed the task. Projects with overlapping tasks can share run history.

The regression cases are in [harness_proof](../tests/harness_proof.py), [harness_rc4](../tests/harness_rc4.py) and [harness_rc3](../tests/harness_rc3.py). The latter also checks four runtime defaults omitted from compact tool schemas. The [benchmark](../tests/harness_hard.py) self-test exercises scripted solutions and empty submissions. See [the handoff](../HANDOFF.md) for results. To reproduce the earlier behavior, use a separate checkout of `0877d4b`, or `9e87c77` to omit both audits. No installation was changed.

## RC4 search, browser and CSV audit · December 25, 2026

The owner requested a check for errors and unintended content restrictions. The baseline was GitHub `main` at `9e87c77`, 17 commits ahead of `codex/harness-v2`. The fixes are on `codex/rc4-audit`. To undo them in source, revert the audit commit or use the baseline in a separate checkout. The audit did not deploy an update, change the 27 tools, edit instructions or alter saved settings, permissions or model profiles.

### Content and access

- The review found no new subject blacklist or topic-based refusal instruction in the reviewed changes. Workshop still requests SafeSearch `off` by default for `deep_research` and `shop_compare`. The saved setting and an explicit per-call override still work. The call handler now recognizes an unambiguous `safeSearch` or `safesearch` spelling. The canonical key wins.
- The favorite directs routine searches to Workshop and reserves native `web_search` for explicit requests. It instructs the model to respect site decisions and have users answer real age checks themselves. Unsloth Studio's installed native text path calls DDGS without a mode, which defaults to `moderate` in 9.14.4. Its native image lookups explicitly request `moderate`. Workshop settings do not change these paths. This was a local source inspection. It does not show which providers enforce a preference or how the model will respond.
- Account and action URLs, nonpublic destinations, credentials, project ownership and robots rules still have checks. Privacy checks can flag ordinary text. For example, `token interoperability` looks like a token followed by a long value. Sensitive filenames and credential-shaped sample strings can also be masked. Use a public description without private values and inspect the original locally if a preview is redacted. Short excerpts and relevance ranking can omit useful text. Page headings can still resemble prompts.

### Failures reproduced and changes

- Chromium treated `Verify package integrity` as an age prompt and a human verification message mentioning a page as an age prompt. JavaScript alerts now distinguish whole words and report the challenge type. A first regression rerun exposed a separate failure where a visible paragraph under 20 characters produced `no_readable_content`. Short passages now count when no longer relevant excerpt exists. Real prompts still stop automated navigation.
- A valid 180-character topic failed before search when Workshop appended its own keywords. Store prefixes and generated suffixes now have separate space. User terms and questions keep their privacy and length checks. Non-Amazon `tag` parameters now reach the original site because they can select a topic. A site could also use them for attribution. Amazon referral tags and known tracking parameters are still dropped.
- JSON-encoded lists of edits can now use the same nested field aliases as native lists. This repair does not change edit targets or authorize writes.
- The original CSV calculation rounded `1000000000000000001`, used a real `column_0_` header as a temporary identifier and exposed part of a synthetic credential in examples. Summaries and formulas now preserve decimal inputs, use distinct identifiers and mask recognizable credentials before shortening displayed values. The original cells still drive comparisons and grouping. This does not detect every unlabeled secret. Keep private exports out of Inbox.
- Large integers stay integers when practical. Decimal results that would lose digits in a float can be returned as text. Formula arithmetic uses 40 significant digits and sums use up to 2,100. An extra probe found an internal overflow on `1e1000000`. Out-of-range totals and impossible rounding precision now give calculation errors. Recurring means and standard deviations remain approximate.

### Evidence and scope

The original 24 Windows suites passed before the new cases were added. All 24 passed on the audit run. The final overflow handling was added during that run. After that edit, `harness_proof`, `harness_v2`, the hard benchmark self-test and the tool inventory were run again and passed. The 27-tool MCP inventory passed in all three description modes, including recovery after failed reads. An isolated Unsloth Studio registration check discovered the tools twice and removed its temporary profile. The public Muse-Glimmer tokenizer measured 3,529 tokens for tools and 2,003 for instructions.

A separate local probe exercised 12 synthetic topics through `read_file`, `deep_research` and `shop_compare` over MCP. All 36 calls passed, including adult art history, sexual health and political topics. Chromium was real. Page bytes and search providers were fixtures. Another probe checked 300 seeded CSV tables against Python fractions and statistics. No live search completeness, live model responses, desktop chat rendering, signed build or upgrade of the owner's installation was tested in this audit.

## Proving tests and exact CSV answers · December 24, 2026

**Approval.** The owner asked for the two weakest benchmark tasks to be improved. See [the findings](RC4.md#weakest-tasks--december-24-2026).

- **Added.** `break_code` on `run_project`: after the commands pass, they run once more on a temporary copy with a deliberate bug, and the result says whether the tests caught it. `where`, `value` and `group_by` on `summarize_csv`: exact filtering, formulas and totals by group. `calculate` accepts 2,000 characters instead of 300, and says what to do beyond that. No tool was added or removed.
- **Side effects.** `break_code` takes a second run within the same time limit. A bug that stops the code from loading counts as no proof. `summarize_csv` refuses to order dates such as 31/12/2026, and reports skipped cells and near-identical spellings.
- **Permissions.** Unchanged. The bug exists only in a temporary copy. CSV formulas are read by a small parser and never run as code.
- **Reverse it.** Restore the previous version with `Update Glimmer.cmd --restore`, or check out `7670423`.

## Updater keeps edited files · December 24, 2026

**Approval.** The owner asked for this after an update replaced five files that held their own paths or wording.

- **Changed.** **Update Glimmer.cmd** compares each installed file with the installed `SHA256SUMS`. A file the owner edited stays when the release did not change it. If both changed it, the updater asks and keeps the owner's version by default. It lists what it kept and replaced.
- **Side effects.** A kept file can miss a fix in the new release. A folder without a `SHA256SUMS` list cannot show edits, so those files are still replaced and backed up.
- **Tests.** `tests/source_update.py` covers kept and declined edits, interruption, repeat and restore.
- **Reverse it.** Use the updater from `36db0a2`. Any update can be undone with [the restore steps](SETUP.md#update-a-source-installation).

## RC4 learning, call repair and speed tuning · December 23, 2026

**Approval.** The owner asked for self-learning, smart tool calling and speed on a 12 GB RTX 4070 Ti. See [the RC4 record](RC4.md).

- **Added.** A private log of tool outcomes with hints, repairs, remembered commands and recipes. `edits` on `run_project` and `lesson` on `track_task`. Owner-only **Learning.cmd** and **Speed test.cmd**. No tool was added or removed.
- **Fixed.** **Speed test.cmd** repeats an apparent gain before keeping it, so timing noise is no longer reported as a faster setting. It takes longer. See [the measurements](RC4.md#speed-test-on-the-4070-ti--december-23-2026).
- **Side effects.** Failed calls can carry one extra sentence. Finished plans can carry up to two earlier examples. A learned hint can be wrong and costs a few tokens until it is retired.
- **Permissions.** `run_project` with `edits` stages a copy and runs it under the approval `run_project` already asks for. `revise_project` still never runs anything.
- **Reverse it.** Switch learning off or delete it in **Learning.cmd**. Remove the Learning folder to erase all of it. `Update Glimmer.cmd --restore` returns to the version you updated from.

</details>

<details>
<summary>December 22 · RC3, Windows performance, vision and local search</summary>

## RC3 competence tools and visible errors · December 22, 2026

**Approval.** The owner asked for everything needed to make RC3 a competent assistant, without changing its uncensored nature or adding blocks. The [RC3 record](RC3.md) covers behavior, tests and gaps.

- **Added.** `run_project`, `apply_project`, `track_task` and `import_github`. File creation, rewriting and deletion in `revise_project`. Owner-only **Link project.cmd** and **Update Glimmer.cmd**. No tool or parameter was removed.
- **Loosened.** Project size limits, file names and types, the 500-folder limit, whole-file refusals over a possible credential and the plate edge rule.
- **Side effects.** `run_project` executes programs with the owner's Windows permissions and can use the network. `apply_project` changes files in Inbox and in folders the owner linked. `track_task` and tool results write short activity notes to a private Tasks folder. Chats are never read.
- **Protections kept.** Credential values stay out of chat, index and logs. Sensitive file names, links, private network addresses, site decisions and account actions are handled as before.
- **False positives.** Redaction can hide a harmless value such as `password: required` in a text file. The file itself is unaffected. An edit that includes the `[redacted]` marker is refused so it cannot overwrite the real value.
- **Reverse it.** Set `"enabled": "off"` in Run settings.json to stop project runs. Restore the previous version with `Update Glimmer.cmd --restore`, or check out `c1f81de`.

## Windows prompt reuse and visual accuracy · December 22, 2026

The owner requested follow-up work on caching, turns and visual accuracy. See the [timings, unsuccessful attempts and recovery](WINDOWS-PROMPT-REUSE.md). Fixed-seed benchmarks remain the default. The optional unseeded comparison allows prompt reuse. The assistant guidance distinguishes file recovery, operands and CAD measurement from design checks. Batch reads can return 300 lines within the existing character budget. Individual reads retain their cursor at 180. Resume results cite the full action source, preserve multiline bullets and flag clipped lists. A continued Markdown paragraph may now appear with its preceding bullet.

Generated CAD previews supply deterministic panel names alongside model observations. Repeated contradictory answers prompted a change from temperature 0.05 to greedy decoding for generated CAD views alone. An incorrect answer can repeat. Verify geometry independently. Explicit screenshot reading requests use the transcription prompt with a missing-label instruction. Mixed visual checks can require a separate layout or transcription question. All 23 tools and existing settings remain available. No installation, model, search, browser permissions or content defaults changed. Export `29538b4` separately to return to the previous code and instructions.

## Windows visual validation · December 22, 2026

The owner requested Windows validation and correction of observed errors. The [benchmark and recovery notes](WINDOWS-VISUAL-VALIDATION.md) cover the exact GitHub revision and subsequent fixes. Browser guidance now distinguishes titles from pictures and resets pagination when ranking changes. The optional vision worker records evidence before its final verdict to reduce false matches. Unrecognized verdicts can yield uncertainty. Legacy labels remain supported. All 23 tools, search behavior, user permissions, model settings and installer defaults are unchanged. The installed assistant was left intact. Use a separate export of `fa2bf5d` to reproduce the earlier behavior.

## Visual self-verification for `test_page` and CAD (`inspect_cad` / `build_cad`)

At the owner's request, `codex/harness-v2` adds optional visual self-verification to `test_page`, `inspect_cad`, and `build_cad` with **zero new tools** (catalog remains **23 tools**), **zero new dependencies** beyond Python stdlib + Pillow, and **zero modifications** to hash-pinned `outputs/Glimmer-Lab/` assets or `dependencies.json`:

- **Visual `test_page`:** [browser-check.cjs](../outputs/Glimmer-Studio/browser-check.cjs) accepts optional `capture_screenshots` and captures viewport PNG screenshots at `390px` (mobile) and `1280px` (desktop). [workshop.py](../outputs/Glimmer-Studio/workshop.py) `test_page` adds optional `screenshots: bool = False`, `vision_question: str = ''`, and `vision_detail: str = ''`, calls `vision_worker.prewarm_async()` before launching Chromium when `vision_question` is set, strips `_screenshot_b64` before saving `Results/Check-.../browser.json` (preserving the 220 KB cap for `saved_tests()` and `project_memory.rechecks()`), saves `screen-390.png` and `screen-1280.png` beside `browser.json`, and runs `vision_worker.inspect_bytes(..., mode='ui')` when requested.
- **4-view STL renderer & visual CAD verification:** New helper [cad_preview.py](../outputs/Glimmer-Studio/cad_preview.py) renders binary and ASCII STL meshes into an 800×800 shaded 4-view PNG (`FRONT (X-Z)`, `RIGHT (Y-Z)`, `TOP (X-Y)`, `ISOMETRIC`) with signed-volume backface culling, subtle depth shading, and mm extent labels in ~0.24–0.64 s on real Workshop STLs. `inspect_cad` adds optional `vision_question`/`vision_detail` using an in-memory render with **zero disk writes** (preserving `readOnlyHint=True`) and an honest `stl_required` fallback for `.step` inputs. `build_cad` adds optional `preview: bool = False` and `vision_question`/`vision_detail`, saving `preview-<stem>.png` directly under `Results/CAD-.../` (sibling to `parts/`, preserving `parts/` and `checks.json` SHA-256 integrity).
- **Installer & health checks:** [health.py](../outputs/Glimmer-Studio/health.py) verifies `cad_preview.py`, [work/install.py](../work/install.py) `current_project_tools` and [tests/registration.py](../tests/registration.py) check the new `test_page`, `inspect_cad`, and `build_cad` schema parameters before reusing cached connectors, and [Instructions.txt](../outputs/Glimmer-Studio/Instructions.txt) adds concise guidance (8,995 chars total).
- **Tests run & remaining checks:** [tests/harness_visual_checks.py](../tests/harness_visual_checks.py) (5/5 — including real rendering of all 4 hash-pinned STLs: `Bracket/part.stl`, `Plate/plate.stl`, `DryBox-Tray/body.stl`, `DryBox-Tray/lid.stl`, plus ASCII STL, inverted winding, corrupt input, read-only `inspect_cad`, `.step` fallback, `build_cad` sibling preview + `latest_summary()` integrity, and `test_page` screenshots + `saved_tests()` compatibility), `tests/harness_turn_savings.py` (3/3), `tests/harness_vision.py` (9/9), `tests/harness_browser_stack.py` (5/5), `tests/harness_rag.py` (5/5), `node --check browser-check.cjs`, `py_compile`, and `tests/verify_release.py` all passed offline. Live Windows verification of `browser-check.cjs` Playwright screenshot capture, real `cad-env` `build_cad(..., preview=True)`, and live VLM inspection with a compact 2B–4B GGUF remains to be run on Windows hardware.
- **Rollback:** Restore `outputs/Glimmer-Studio/workshop.py`, `browser-check.cjs`, `health.py`, `Instructions.txt`, `work/install.py`, and `tests/registration.py` from `0cf6d20`, remove `outputs/Glimmer-Studio/cad_preview.py`, and refresh the Workshop connector.

## Turn-reduction upgrades & KV-cache investigation

Following the [Windows audit](WINDOWS-AUDIT.md), investigation of `"cached": 0` in [evidence/windows-audit.json](../evidence/windows-audit.json) showed that real Unsloth Studio registered sessions ([evidence/map-checks.json](../evidence/map-checks.json), using `stream=True` + `thread_id`) already achieve **96.9–99.2% KV prefix cache hits** with static prompts and tool schemas, whereas `tests/harness_live.py` sent non-streaming `stream=False` requests without `thread_id`/`stream_options` and stripped `reasoning_content` across turns. To reduce multi-turn round-trips and measure KV prefix reuse cleanly without adding new tools (catalog remains **23 tools**):

- **Batch `read_file`:** [workshop.py](../outputs/Glimmer-Studio/workshop.py) `read_file` now accepts optional `files: list[str]` (1–6 paths, optional `path:start-end` suffix) with fair-share per-file budgeting inside a 13,200-char MCP cap, up-front `locate` + `screen` checks, and `unread_files` overflow reporting. Existing single-file calls remain byte-compatible.
- **Line-scoped edits:** `patch_copy` (`start_line`/`end_line`) and `revise_project` (optional `start_line`/`end_line` per edit dict) now share `_apply_unique_edit`, allowing first-try disambiguation of repeated lines while still requiring exactly one exact match inside the target range and returning file-adjusted line numbers on failure. [work/install.py](../work/install.py) `current_project_tools` and [tests/registration.py](../tests/registration.py) check the new parameters before reusing cached connectors.
- **KV-cache benchmark flags:** [tests/harness_live.py](../tests/harness_live.py) adds opt-in `--stream` (`stream=True`, `thread_id`, `stream_options={"include_usage": True}`) and `--keep-reasoning` flags plus `timings.cache_n` fallback while keeping its default mode apples-to-apples with earlier runs.
- **Tests run & remaining check:** `tests/harness_turn_savings.py` (3/3), `tests/harness_vision.py` (9/9), `tests/harness_browser_stack.py` (5/5), `tests/harness_rag.py` (5/5), and `tests/verify_release.py` passed offline (`Instructions.txt` at 8,785 chars). Live Windows runs of `tests/harness_live.py` (both default and `--stream`), `tests/harness_v2.py`, and `tests/registration.py` under Unsloth Studio Python remain to be measured on hardware.
- **Rollback:** Restore `outputs/Glimmer-Studio/workshop.py`, `Instructions.txt`, `work/install.py`, and `tests/harness_live.py` from `9b372b8` and refresh the Workshop connector.

## Prompt & schema overhead optimization and CPU vision size guidance

Following the [Windows audit](WINDOWS-AUDIT.md) (which measured +1,012 prompt tokens/turn on `f471f03` relative to the 21-tool baseline `c3d6a82`), `codex/harness-v2` deduplicates [Instructions.txt](../outputs/Glimmer-Studio/Instructions.txt) and tightens only the three new/expanded tool descriptions (`browser_read`, `inspect_image`, `search_project`), leaving all 20 original tool descriptions, all parameter schemas, all section headings (`work/deferral/catalog.py`), and all safety/capability rules intact.

- **Measured text reduction:** [Instructions.txt](../outputs/Glimmer-Studio/Instructions.txt) dropped from 13,376 to **8,705 chars** (−4,671 chars vs `f471f03`; −2,809 chars vs `c3d6a82`). Combined tool docstrings dropped from 6,317 to **5,573 chars** (`browser_read` 859 → 405, `inspect_image` 329 → 196, `search_project` 359 → 202; all 20 other tools unchanged). Total prompt + docstring text fell from 19,693 to **14,278 chars** (−5,415 chars, ~−1,354 tokens/turn vs `f471f03`, and −2,451 chars below `c3d6a82` even with 23 tools).
- **Non-blocking CPU vision size warning:** [vision_worker.py](../outputs/Glimmer-Studio/vision_worker.py) `status()` now reports `model_size_gb` and emits an advisory `latency_warning` when a CPU model+mmproj pair exceeds 6 GB (without blocking or restricting any model), pointing to compact 2B–4B VLMs or a second GPU.
- **Tests run & remaining check:** `tests/harness_vision.py` (9/9), `tests/harness_browser_stack.py` (5/5), `tests/harness_rag.py` (5/5), `Instructions.txt` capability/section-layout invariants (`Disclose proposed restrictions` + `catalog.py` `scoped_prompt`), and `tests/verify_release.py` passed offline. Re-running the matched 9-task live model comparison (`tests/harness_live.py`) on Windows is required to confirm actual prompt-token reduction and unchanged 9/9 task accuracy on Muse-Glimmer 1.5.
- **Rollback:** Restore [Instructions.txt](../outputs/Glimmer-Studio/Instructions.txt), [browser_reader.py](../outputs/Glimmer-Studio/browser_reader.py), [vision_worker.py](../outputs/Glimmer-Studio/vision_worker.py), and [project_rag.py](../outputs/Glimmer-Studio/project_rag.py) from `f471f03` and refresh the Workshop connector.

## Windows follow-up on the 23-tool branch

The [Windows audit](WINDOWS-AUDIT.md) supersedes the offline validation below. The owner requested an independent review, fixes and comparison before promotion. Ordinary page reads now skip automatic image downloads. If a site needs image load events, retry with `load_page_images=true`. Explicit attachment requests still work. Image attachment, visual inspection and a matching verdict are distinct. The separate CPU image worker requests low reasoning effort for Muse-Glimmer and reports incomplete answers. The main assistant settings are unchanged. Search now checks folder and memory scope, filters disabled sources before ranking and invalidates changed model files. See the audit for false positives, recovery and remaining gaps.

See [installation and model configuration](SETUP.md), [operations and rollback](OPERATIONS.md) and the [current handoff](../HANDOFF.md). The release includes a [simulated registration test](../tests/registration.py). No runtime defaults changed during the documentation review.

The owner requested permanent change rules, removal of unintended restrictions, tests, recovery and publication. The [development rules](https://github.com/RyuNinja00/Glimmer-Assistant/commit/423f9657f7f25f021f19c4aec8100739a8405ca2) were published before these implementation changes. The root and installed AGENTS.md files carry those rules. The saved assistant also receives the disclosure and testing instruction. The rules guide future work. They cannot enforce decisions by every human, client or model.

## Local Hybrid RAG (Priority 6)

At the owner's request, development on `codex/harness-v2` adds a local, reversible, hash-verified Hybrid RAG engine ([project_rag.py](../outputs/Glimmer-Studio/project_rag.py), [RAG settings.json](../outputs/Glimmer-Studio/RAG%20settings.json), [RAG settings.cmd](../outputs/Glimmer-Studio/RAG%20settings.cmd)) exposed via the read-only `search_project` tool, bringing the Workshop catalog from 22 to **23 tools**. See [docs/RAG.md](RAG.md) for architecture, optional embedding GGUF setup, benchmark details and rollback.

- **Old vs. new behavior.** Previously, locating relevant passages across large multi-file codebases, PDF/DOCX/XLSX documents, `WORKSHOP.md`, saved handoffs, and `project_memory` relied on exact/literal `project_map` scans and manual `read_file` paging. Now `search_project` builds a per-scope SQLite FTS5 + subword (and optional CPU loopback neural embedding) index under gitignored `outputs/Glimmer-Studio/Index/`, returns line-accurate chunks (~1–1.5 KB per reply) with `score`, `matched_by`, `sha256_prefix`, and static `related_files` neighbors, and incrementally syncs SHA-256 hashes before every query so edited or deleted files produce fresh results in the tested cases.
- **Preserved defaults and boundaries.** `project_map`, `read_file`, `project_memory`, `find_handoffs`, the active Muse-Glimmer 1.5 text profile (`disable_vision=True`, 49,152 context, Q8_0 KV, Auto speculation), SafeSearch `off` default, and all original project files remain untouched. Sensitive filenames (`.env`, `token.json`, etc.), symlinks/hardlinks, and files matching `w.screen` credential patterns are excluded before indexing and never stored in SQLite. Optional `llama-server --embedding` workers default to CPU (`-ngl 0`, 0 MiB main-GPU VRAM), bind only to `127.0.0.1` with an env-only random `LLAMA_API_KEY`, strip unrelated child env vars, reject non-loopback endpoints, and auto-unload after 300 s idle.
- **Tests run.** `tests/harness_rag.py` passed all 5 offline suites (Python 3.12 + SQLite FTS5 + real loopback mock embedding subprocess): Python AST / PDF page-marker structural chunking; 125-file 7-query benchmark showing strict progression (`lexical_bm25` 5/7 MRR 0.714 → `hybrid_subword` 6/7 MRR 0.857 → `hybrid_neural` 7/7 MRR 1.000, ~1.06–1.27 KB avg reply, 0 chunk re-embeds on repeat queries); JS import + HTML script `related_files` dependency augmentation; immediate zero-stale-result re-index after live edit & deletion; stale-PDF purge on failed re-extraction; Windows backslash path normalization; cache-preserving `include_docs`/`include_memory` toggling; native GGUF pooling (`--pooling` omitted) + `-b 2048 -ub 2048`; strict Alpha/Beta cross-project isolation across code, memory and handoffs; sensitive-file/secret exclusion verified against raw SQLite bytes; non-loopback rejection; reversible `status`/`rebuild`/`clear` lifecycle; and `w.Feedback` / 23-tool MCP registration. `tests/harness_browser_stack.py` (5/5, including WHATWG `srcset` comma-in-URL parsing, `<picture>` non-SVG source selection, `allow_duplicates=True` traversal reset, and uppercase host handling in `allowed()`), `tests/harness_vision.py` (7/7, including CPU `-fa` omission, animated `seek(0)` before EXIF transpose, startup-unload guard, and HTTP 4xx warm-worker preservation), `Vision settings.cmd` / `RAG settings.cmd` CRLF checks, `project_rag.py --status`, `vision_worker.py --status`, `node --check`, `py_compile`, and `tests/verify_release.py` all passed.
- **Untested / remaining paths.** Real Windows `llama-server.exe --embedding` with real embedding GGUFs (`bge-small-en-v1.5` / `nomic-embed-text-v1.5`), real `pypdf`/`python-docx`/`openpyxl` document extraction inside `search_project`, live Unsloth Studio 23-tool connector refresh (`tests/registration.py`, `tests/harness_registration.py`, `tests/harness_context.py`, `tests/harness_live.py` with Unsloth Studio Python), scaling/latency benchmarks on 1,000+ file repositories, and `SHA256SUMS` refresh after staging.
- **Rollback.** Call `search_project(folder=..., action="clear")` or delete `outputs/Glimmer-Studio/Index/` to remove indexes immediately; set `"mode": "lexical"` in `RAG settings.json` to disable vector scoring; or restore the pre-RAG `outputs/Glimmer-Studio/` files from backup / `61ba146`, delete `project_rag.py`, `RAG settings.json`, `RAG settings.cmd`, and refresh the Workshop connector.

## Browser image stack and research diagnostics (Priorities 1–4)

At the owner's request, development on `codex/harness-v2` addresses the four browser and research issues exposed by the post-RC2 desktop retest across [browser-read.cjs](../outputs/Glimmer-Studio/browser-read.cjs), [browser_reader.py](../outputs/Glimmer-Studio/browser_reader.py), [research_tools.py](../outputs/Glimmer-Studio/research_tools.py), [Instructions.txt](../outputs/Glimmer-Studio/Instructions.txt), [work/install.py](../work/install.py), [tests/browser_images.py](../tests/browser_images.py), and [tests/harness_browser_stack.py](../tests/harness_browser_stack.py).

- **Lazy sources and transparent placeholders.** `browser-read.cjs` now groups lazy attributes (`data-original`, `data-src`, `data-lazy-src`, `data-lazy`, `data-url`, `data-srcset`, `srcset`, `<picture> source`) and standard `src` into a single per-element candidate with ordered `fallbacks`, prioritizing real sources ahead of placeholder `src`. `browser_reader.py` detects fully transparent decoded placeholders (`_is_fully_transparent`), falls back to the element's next source if available, skips standalone placeholders, and keeps scanning to fill the requested batch (`max(12, count * 4)` window). Direct image URLs, valid small icons (e.g., 16×16), and explicit pixel/transparency focus queries remain accessible without blanket size or content exclusions.
- **Honest counts, SVG formats, and independent statuses.** `previews()` now reports `candidates_total`, `batch_start`, `batch_end`, `candidates_examined`, `exhausted`, `attempted_count`, `attached_count`, `visually_verified_count`, `duplicate_count`, `placeholder_skipped_count`, `unsupported_format_count`, `failed_count`, `shortfall`, `bytes_downloaded`, `network_requests`, and structured `omissions`. `.svg` URLs are rejected before download and `image/svg+xml` MIME responses are classified explicitly as `unsupported_format`. Image delivery `status` (`images_attached`, `no_images_attached`, or page error) is now independent of `text_status` (`rendered`, `no_readable_content`, `direct_image`).
- **Metadata paging and scoped cross-call deduplication.** Ordinary `browse()` reads now report `image_labels_total` and page `image_labels_in_page_order` via `next_label_offset` without fetching image bytes. `previews()` maintains bounded, TTL-scoped cross-call deduplication (`TRAVERSAL_STATE`) per `(source_url, focus)` across paged `start_image > 0` calls, detects dynamic reordering (`page_order_changed: true`), resets cleanly at `start_image=0` for fresh chats, and supports deliberate mid-traversal repeats via `allow_duplicates=True`.
- **Browser phase errors and redirect/policy diagnostics.** `browser-read.cjs` tracks the active operation phase (`launch`, `goto`, `initial_check`, `follow_link`, `search_form`, `expand_replies`, `scroll`, `extract`), retries transient post-load `Execution context was destroyed` errors once, strips `#hash` on redirect matching, and reports `browser_timeout` vs `browser_error` with `phase` and `error_name` without logging URLs, credentials or raw page contents. `research_tools.py` distinguishes `robots_unavailable` (robots.txt HTTP errors, missing Location, cross-site/loop redirects, HTML policy replies) from `redirect_missing_location` (e.g. HTTP 307 without `Location`), `redirect_blocked` (cross-site/root/disallowed targets), and `redirect_loop`, and records per-query `elapsed_ms`, `queries_with_matches`, `queries_empty`, and partial vs full `search_recovery` in `discover()`.
- **Tests run.** `tests/harness_browser_stack.py` passed all 5 offline suites covering lazy fallbacks, transparent placeholders, valid 16×16 icons, explicit pixel requests, all-placeholder shortfalls, the 26-candidate desktop retest reproduction (21 usable + 1 transparent + 4 SVG), 30-label metadata paging, cross-call dedup, order changes, deliberate repeats, synthetic redirect chains, robots policy failures, Chromium phase errors, and partial/exhausted `discover()` recovery. `tests/harness_vision.py` (7/7), `node --check outputs/Glimmer-Studio/browser-read.cjs`, and `py_compile` all passed.
- **Untested / remaining paths.** Real Chromium + MCP execution of the extended [tests/browser_images.py](../tests/browser_images.py) and `tests/harness_regression.py --browser` on Windows (Unsloth Studio Python + Playwright), fresh desktop catalog & user-directed retests to verify final model wording against the updated `Instructions.txt`, and `SHA256SUMS` refresh after staging.
- **Rollback.** Restore `outputs/Glimmer-Studio/browser-read.cjs`, `browser_reader.py`, `research_tools.py`, and `Instructions.txt` from `61ba146` and refresh the Workshop connector.

## On-demand local vision (Option A)

At the owner's request, development on `codex/harness-v2` adds a separate on-demand local vision worker ([vision_worker.py](../outputs/Glimmer-Studio/vision_worker.py), [Vision settings.json](../outputs/Glimmer-Studio/Vision%20settings.json), [Vision settings.cmd](../outputs/Glimmer-Studio/Vision%20settings.cmd)) and the read-only `inspect_image` tool, bringing the Workshop catalog from 21 to **22 tools**. See [docs/VISION.md](VISION.md) for setup, latency design, benchmarking and rollback.

- **Old vs. new behavior.** Previously, Workshop could attach web images as MCP blocks via `browser_read` with `vision` disabled on the main model, and had no local visual inspection or pixel-level blank detection for `Inbox`/`Results` images. Now `inspect_image` provides <5 ms deterministic Pillow stats (including fully transparent placeholder fast-path while preserving valid small icons and explicit pixel queries) plus an optional warm-on-demand loopback `llama-server` worker (`-ngl 0 --no-mmproj-offload` by default for 0 MiB main-GPU VRAM impact, idle auto-unload after 300 s, CPU thread capping, `fast`/`balanced`/`high` resolution and token budgets, thinking suppression, and an in-memory LRU cache). `browser_read` also accepts optional `vision_question` and `vision_detail` with `image_count` to prewarm the worker during page fetch, verify attachments in the same turn, and always report `visually_verified_count` separately from `attached_count`.
- **Preserved defaults and boundaries.** The active Muse-Glimmer 1.5 text profile (`disable_vision=True`, 49,152 context, Q8_0 KV, Auto speculation), all 21 existing tools, SafeSearch `off` default, and owner preferences remain intact. No vision model weights are downloaded automatically. The worker binds strictly to `127.0.0.1` with a per-process env-only `LLAMA_API_KEY`, strips unrelated child environment variables, rejects non-loopback endpoints, and restricts `inspect_image` paths via `w.locate(..., ASSETS)`.
- **Tests run.** `tests/harness_vision.py` passed all 7 unit and real-subprocess loopback integration tests on Linux (Python 3.12 + Pillow): deterministic pixel/blank analysis, 1×1 transparent placeholder fast-path, small 16×16 icon and explicit transparent-pixel false-positive checks, non-loopback rejection, cold start → warm reuse → LRU cache hit, resolution/token budgeting (`448`/`768`/`1280` px), thinking suppression, env-var secret stripping, overlapped `prewarm_async()` without double-spawn, worker crash recovery, idle watchdog auto-unload, HTTP 500 error reporting, 2nd-GPU flag generation (`--device CUDA1`), `openai_loopback` endpoint mode, and Workshop 22-tool + `browser_read` integration. All modified Python modules passed `py_compile`.
- **Untested / remaining paths.** Real `llama-server.exe` + real multimodal GGUF weights (`Qwen3.5-2B` / `Qwen3-VL-2B` / `Gemma-4-E2B`) on physical Windows 11 hardware, actual CPU/2nd-GPU cold and warm latencies, accuracy on match/near-miss/uncertain visual fixtures, Unsloth Studio 22-tool live connector refresh (`tests/registration.py`, `tests/browser_images.py`, `tests/harness_context.py`, `tests/harness_registration.py` with Unsloth Studio Python), and `SHA256SUMS` refresh after staging. Historical 21-tool scripts under `work/deferral/` were left intact.
- **Rollback.** Set `"enabled": "off"` in `Vision settings.json` to disable neural inference instantly, or restore the pre-update `outputs/Glimmer-Studio/` files from `61ba146` and refresh the Workshop connector.

## Owner retest after browser deployment

The [development record](HARNESS-DEVELOPMENT.md) describes the owner's goals, history, tests, rollback and proposed fixes. The [three-response follow-up](../evidence/browser-follow-up.json) used the installed runtime at `61ba146`. The owner asked for an investigation and public handoff. This documentation update changes no tools, instructions, permissions, preferences or installed files.

The follow-up produced 25 saved image blocks. Two were the same fully transparent 1×1 PNG. The final source had 26 candidates, including four unsupported SVG files and one occurrence of the blank PNG. Glimmer reached the end of the list but overstated what it had checked. Vision was off. Accurate subject matching remains unverified. One Chromium action failed after the document was received. The previous native navigation wait and HTTP 400 errors did not recur in the observed interval. No fix for those upstream issues is established.

The next test should retain explicit access to small graphics while avoiding placeholders in photo results. Check duplicate handling across calls, selection by metadata, failure explanations and the final response against actual returned files. See [acceptance checks](HARNESS-DEVELOPMENT.md#next-engineering-work). The catalog trial below is a separate, successful control.

</details>

<details>
<summary>Earlier browser, search defaults and project context</summary>

## Browser images and search recovery

The owner requested fixes for blocked web pictures, repeated calls and slow interactive browsing. At `3870c8d`, Workshop returned text and links. The tested Unsloth Studio chat blocked remote Markdown images. A browser panel waiting for permission could also look like a slow page. These observations alone do not establish a source-site denial.

The development branch after RC2 extends the existing read-only `browser_read` tool. Ordinary reads include up to 24 distinct page image labels within 1,100 characters and up to three ranked image links. Labels come from the page and can be incomplete or inaccurate. For pictures, request `image_count` from 1 to 4 on a public page or direct image URL. The text receipt includes `attached_count`, sources and failures. The picture bytes travel in MCP image blocks. For more, pass `next_image` as `start_image` with the same URL and focus. Changing focus can reorder the list. Scrolling, lazy loading and changing pages can change results between calls.

Preview reads defer image loading until after the page checks. Workshop checks up to eight candidates per batch and can contact a separate public image host without cookies or credentials. It checks public HTTPS destinations, site rules, size, MIME type and decoding. Preview files are limited to 1,800,000 bytes and 16 megapixels each. Redirects, unsupported formats, login requirements and challenges can leave valid pictures out. A normal source link remains available. Offline copies stay offline. Display depends on the client. Attaching images does not enable model vision.

The default assistant instructions favor Workshop reads for public pages, labels for text requests, one browser call at a time and plain source links. Interactive navigation remains available. The installer checks for both new parameters before reusing a cached connector. Existing favorites can retain their saved wording. No changes to model parameters, permissions, tool count, native browser timeouts or the Unsloth Studio renderer.

Workshop searches combine duplicate phrases regardless of case and try another provider when every hit fails the existing relevance, store or variant checks. For off and on, DuckDuckGo is an additional final provider after the RC2 list. Extra attempts can take longer and send the public query to another provider. All-empty searches suggest a shorter query or a known URL. In an installed MCP trial with four public Python documentation phrases, one was a case duplicate. One distinct query exhausted all providers without usable links. Two others found ten matches each via Bing, and the one-page trial read a page. This does not establish filtering behavior or reliable coverage.

**Desktop comparison.** Two new Glimmer Workshop chats used the same public catalog, first two prompts and local 30B model at Medium. Times are the saved response durations, one observation per cell. The first build already had native image support.

| Request | Initial attachment implementation | With labels and paging |
| --- | --- | --- |
| Three covers and source | 35.64 s, one call, three covers | 33.67 s, one call, three covers |
| Two more titles only | 51.63 s, four calls including an unnecessary four covers, navigation and snapshot | 35.05 s, one read, correct titles, no attachments |
| Show those two covers | Untried | 23.15 s, one read at offset 3, Sharp Objects and Sapiens |

The desktop showed all five requested results without blocked placeholders in the final chat. Separate live MCP checks returned three catalog images and a direct PNG. Chromium and MCP tests with a simulated transport cover duplicate images, paging, mismatched data, private destinations, challenges, redirects, denial, timeout, missing images and recovery. The existing browser, regression, registration, context and inventory suites passed. The installed favorite, export, connector, 21 tools, search choice, model profile and 104 original file hashes passed verification. The public source omits personal instructions, local settings and backups.

**Limits and recovery.** The original private chat was preserved. These tests do not establish performance on its sites. Native webview errors, pending decisions, and inference errors with adjacent assistant messages can still occur. Workshop routing reduces exposure to them. For an existing installation, restore the matching pre-change helper files and favorite from backup together, refresh the Workshop connector and start a new chat. For a source comparison use a separate checkout at `3870c8d`. The new changes have no signed installer or clean-PC validation yet.

## Search defaults in RC2

At the owner's request, new Glimmer Workshop installations and the missing-file fallback request SafeSearch **off**. Before RC2, both used moderate and quick lookups favored native search. The favorite now directs ordinary searches to `deep_research` and shopping to `shop_compare`. Omit `safe_search` to use the saved choice. Direct URLs and offline offers do not run a search. Both model downloads use Muse-Glimmer Uncensored. The installer keeps a loaded model, existing tool permissions, all 21 Workshop tools and the native search, fetch and code options. Native full-report research remains an independent workflow.

The installed Unsloth Studio 2026.12.13 native search schema exposes no SafeSearch parameter. Its text path uses provider defaults and its image searches request moderate. The launcher leaves that software and other favorites alone. Explicit native search stays available. A model can still choose another tool. Search engines, networks, indexing, site policies, sign-ins and real access challenges can limit results. Off cannot guarantee complete retrieval or a particular model response.

Workshop requests the selected mode through Brave, Bing, Startpage and Google for off and on. The [Bing parameter mapping](https://github.com/searxng/searxng/blob/master/searx/engines/bing.py) uses `adlt`. Bing and Google receive explicit parameters because the installed DDGS text adapters ignored the option or only set `filter`. Moderate retains automatic provider fallback. Check `safe_search_requested` and each query's `backends` in sources.json. A failed request or no usable links cannot establish that a topic was filtered. Relevance ranking, result budgets, private data checks and site permissions still apply. A descriptive “Age verification: policy research” heading previously stopped the reader. It now returns the article while a visible verification dialog still produces `age_check`. Unusual wording can still be misclassified.

**Checks.** The first live documentation query returned no usable links from the three previous providers. A separate DuckDuckGo check returned HTTP 202 with no links. After adding Bing, an installed MCP call for Python pathlib documentation requested off, reported a Brave error, found ten matching links via Bing and read one page. That query checks operation, not provider enforcement. Four tool-selection trials each with the public and customized instructions on the local model selected research, shopping, a requested on override and explicit native search respectively. These were API selection trials with native and MCP schemas. The live MCP request was separate. No new desktop chat or clean-PC trial was performed for this change.

The initial sandbox run blocked hard links and Chromium. All 15 regression tests then passed on Windows, as did the browser, MCP, registration, setup and temporary Unsloth Studio favorite checks. Synthetic provider requests cover on, moderate, off, timeouts, a failed fallback and offline behavior. The first private MCP probe used the wrong stream count and was corrected before the live call. The local update backed up the affected files and applied only the routing edit to the personalized instructions. Personal wording and exports stay private. The profile, 21 tools and original project files matched after deployment.

The initial installer smoke test changed its own search setting before the clean package check. The verifier correctly rejected that edit. The retry test now uses a second extraction so the dependency installation can verify a pristine package.

**Recovery.** Choose moderate or on in **Workshop settings.cmd** or request one mode for one search. Upgrades retain the existing preference and favorite, so older instructions can still prefer native search. For an older favorite ask for `deep_research` explicitly. Restoring the [matching backup](HARNESS-V2.md#update-and-restore) restores the old code. Keep later projects intact. The historical workstation measurement in the environment record remains distinct from the RC2 release default.

## Project context after RC1

The owner requested continued V2 work after the performance comparison. RC1 sent large maps and manifests into a client that could cut them off. The [development protocol and evidence](PROJECT-CONTEXT.md) cover the new MCP defaults, tests and remaining limitations. Large maps page automatically. Large revision receipts link to the saved manifest. Clients needing every row or hash inline can set `full=true` on the initial call. Existing local Python map and revision functions still return complete listings and manifests. Static links are hints and may miss dynamic paths or match comments.

Resume previews now show 600 characters per handoff. The old 3,600-character preview remains in `find_handoffs`. Read the named file for the complete note. Literal filters, file protections, tool permissions, all 21 tool names, the assistant prompt, search defaults and model profiles are preserved. The installer checks for the new schema fields on the existing 1.6.3 upgrade path. No permission changes or automatic model switches were added. To revert the protocol, use the saved RC1 sources and refresh the connector. Keep newer user projects and settings.

## Harness V2 candidate

The owner requested this integration, explicit alternative searches, credential filename protection, optional Reddit access, comparison trials, friend-friendly Windows setup, self-signing and a separate review branch. The [candidate record](HARNESS-V2.md) documents changes relative to 1.6.3, remaining gaps, failed checks and recovery. No permanent change to the installed favorite, active model or stable release is part of this candidate.

- Literal pipes retain their meaning. The new alternative list rejects empty or overlong terms, more than six alternatives and mixing the two modes. Existing literal-only calls need no migration.
- Credential-like files previously exposed by a broken name pattern are excluded consistently, with generic omissions. This can hide harmless examples called token.json or tokens.txt. Put a redacted copy under a descriptive name in Inbox. Existing dotfile, content, ownership and link protections remain. No file is deleted. Returning to 1.6.3 also returns its earlier name checks.
- Browser setup and readers use the same per-user Chromium cache as the existing page tester. A custom Playwright cache alone may need a fresh setup download. The browser checks challenge text in independent page regions. A page headed “Robot check” can trigger manual review. Use the original site or an offline copy when that happens.
- Reddit access defaults off. A configured read sends app credentials only to the official token endpoint and uses a bearer token only at the official API. No arbitrary URLs or credential-bearing redirects. Remove locally saved access in the launcher. Public-only and offline browsing continue without credentials.
- CAD messages, project warnings, numerical operations, exact-key memory, note summaries and shopping totals change tool responses. Tool descriptions and schemas cost additional context. Static instructions, model defaults, approval boundaries, tool count, user projects, search preference and server address are preserved. No automatic model tuning, login, registration takeover or trust-store modification.
- The 1.6.3 installer declined every different build. The new launcher explicitly offers an offline, checked backup and switch for the exact signed release. Existing edits and linked or unrelated targets stop the switch. Use the same download to restore. Check the saved tool list after either switch.

</details>

<details>
<summary>Earlier Windows installs, editing checks and tool loading</summary>

## Windows first run

The owner requested an end-to-end installation check from public GitHub. The signed 1.6 app correctly detected a missing prerequisite. Unsloth Desktop 0.1.940-beta required an explicit Get Started click. Both [full](https://github.com/RyuNinja00/Glimmer-Assistant/actions/runs/50879097740) and [Chat only](https://github.com/RyuNinja00/Glimmer-Assistant/actions/runs/50879461214) reached chat and then failed at browser setup. A [clean npm reproduction](https://github.com/RyuNinja00/Glimmer-Assistant/actions/runs/50880179322) found that npm 10.9.9 on Node 22.24.0 looked for package.json at the installation root despite the prefix argument. The original cached machine test did not reveal this.

Version 1.6.1 runs npm with work/tools as its working directory, checks for npm and the package manifest, and explains Get Started in the launcher. The installer preserves disabled package scripts and the original browser and CAD requirements. No prompt, model, data, registration, tool or permission defaults changed. The [test report](WINDOWS-TEST.md) covers disposable Windows Server runners, including a separate case with Node removed and the hosted Python hidden. Initial vendor installation is automated, so standard Windows desktop permission prompts still need human validation.

At the owner’s request, 1.6.2 removes obsolete guidance for a failed trial from the first-run instructions and the embedded guide. It keeps the setup logic from 1.6.1. Installation data, permissions and model defaults are unchanged. The [operations guide](OPERATIONS.md) covers maintenance and rollback.

In a [1.6.2 first-run test](https://github.com/RyuNinja00/Glimmer-Assistant/actions/runs/50889967813/attempts/1), setup reached tool discovery and failed a confirmation check before saving a connector. The exact assertion was not logged. To improve the requested first-run reliability, 1.6.3 distinguishes the helper, access, discovery and duplicate checks. When Unsloth Studio reports unsuccessful tool discovery, it retries just the discovery test after two and five seconds. Each retry requires a fresh helper identity check. There is no automatic retry of registration writes. Prompt, tool access, model defaults and existing installs are unchanged. [Simulated tests](../tests/registration.py) cover a temporary failure, exhausted retries, failed identity and access checks, duplicate prevention and successful registration. See the [test record](WINDOWS-TEST.md) and [maintenance guide](OPERATIONS.md) for limits and rollback.

Both [1.6.3 Windows jobs](https://github.com/RyuNinja00/Glimmer-Assistant/actions/runs/50893592999) passed installation, shortcut, tool inventory, direct CAD inspection and opening the favorite. The tests did not report which discovery attempt succeeded. The online guide recommends IQ3_XXS for a first trial because the separate IQ4_XS CPU conversation timed out and the retry lost its local connection. The GPU suggestions in the app and all model settings are unchanged. The [test report](WINDOWS-TEST.md) includes the manual workflow, earlier failures and remaining hardware and chat checks.

## Windows app and NVIDIA profiles

At `f37ad31`, a new installation required ZIP extraction, a command window and a manually loaded model. The owner requested a graphical setup for friends and a four-bit option for a desktop RTX 5070 Ti. [Glimmer.exe](SETUP.md) extracts the verified public checkout to a new private folder, offers to install missing prerequisites, runs the existing checks and registration and offers a desktop shortcut. The original command files remain available. The GUI asks before adding missing software or fetching the selected model. An existing loaded model takes priority. New profiles use [these settings](NVIDIA.md). Existing profiles, assistant instructions, permissions and all 21 tools remain unchanged. This release does not replace the original workstation installation.

The original compiler invocation failed with misplaced target flags. After correcting their order the Windows harness rendered the form and verified first extraction, repeat use and refusal to overwrite an unrelated folder. In a disposable copy on an already configured PC, dependencies, Chromium, memory and sample CAD checks passed with caches available. Offline fixtures covered 5070 Ti desktop and laptop names, a different desktop card, declined consent, unavailable models, unsafe redirects, interruption, resume, corrupt content, competing model loads and unexpected model identity. [Registration simulations](../tests/registration.py) cover conflict and recovery. On the live PC, the backend identity and load-request fields matched. The model publisher returned the expected first and last 32-byte ranges for both pinned links.

The original executable was unsigned. The subsequent signing change is recorded below. SmartScreen reputation, clean-machine prerequisites, Windows elevation dialogs, shortcut creation, full model downloads, a new live favorite, GPU fit and inference with the new profiles and restart behavior were unverified in the initial 1.6 tests. See the [1.6.1 results](#windows-first-run) for subsequent coverage. Installer verification cannot guarantee model responses. The earlier 4070 Ti results used separate settings. Follow [stop and removal](SETUP.md#stop-or-remove-glimmer) for a new install. Keep the original launcher for existing registrations. Keep private state and weights outside the public export.

## Self-signed Windows release

The owner requested self-signing the published Windows app. The [new asset](https://github.com/RyuNinja00/Glimmer-Assistant/releases/tag/workshop-v1.6.0-self-signed) uses the same source and embedded content as the [original unsigned build](https://github.com/RyuNinja00/Glimmer-Assistant/releases/tag/workshop-v1.6.0) at `32546b8`. Only Authenticode signing fields and the signature were added or updated. The public setup links now point to the signed copy. Tool availability, prompts, settings and the existing installation are unchanged.

Windows created a non-exportable RSA 3072 code-signing key in the signing user’s personal store. The certificate expires December 21, 2029. SHA-256 file and signature checks, the DigiCert countersignature, the unchanged original image digest, an altered-byte negative control and the exported public certificate passed verification. The signing certificate was absent from the user and machine trusted roots and trusted publishers. Windows reported an untrusted root, as expected. The timestamp provides no independent publisher identity. Fresh-machine SmartScreen behavior remains untested.

Both versions remain available. Keep using the original launcher on previously registered machines. The whole-file check treats the signed file as a different build. To revert distribution, restore the original download links. No installation or certificate store changes are required on recipients’ PCs.

## Checking source files before edits

The owner authorized investigating skipped reads, unnecessary commentary and longer project edits. At `b3946f6`, `project_map` returned previews and the general instructions asked for relevant source reads. Glimmer sometimes edited directly from the preview. The [updated helper](../outputs/Glimmer-Studio/workshop.py) adds one field, `before_edit`, to successful project maps. It explains how to read the intended sources, continue through long files and stage exact replacements. This adds some text to every map response, including read-only lookups, and can increase the number of reads. It adds no permission, filter or prerequisite. A direct tool call can still skip these steps.

The [test report](EDIT-CHECKS.md) covers both [the rejected global prompt changes](../evidence/edit-checks.json) and [the scoped comparison](../evidence/map-checks.json). One global version missed an unrelated lid measurement. The global template was restored to its original SHA-256. The formatting reminder also missed that measurement and did not reliably remove preambles. All original tool names and schemas, prompts, approval flows, installer settings and model settings remain intact. The saved favorite stays private and the portable template remains de-identified. The change applies when the helper loads the new source. See [operations and rollback](OPERATIONS.md).

## Installed profile verification

The owner requested that the best supported setup be applied and published. The original favorite was enabled, its helper was offline and no model was loaded. After backing up the installed folders, registration, favorite, model state and recovery packs, we started the original helper and loaded the [reference profile](RECOMMENDED.md). A first test client expected three streams from this MCP version. It stopped before deployment. The corrected two-stream client confirmed the old map lacked the hint. We disabled the helper, updated workshop.py and the private 21-tool recovery copy and checksum, then enabled it. A temporary one-file project confirmed the new field over authenticated MCP. A matching Start Glimmer.cmd was added at the installation root.

At the first deployment the helper SHA-256 was `f5d4aeb8287dee98ab63eeb14ecf17c169dadced7f50fe4c1f121e90ee57c234`. Of 143 existing Workshop files only workshop.py changed. All 102 original Inbox and Results files, registration files and prior recovery pack kept their hashes. All 21 tool records matched, including descriptions and schemas. The saved prompt, favorite, connector selection and settings were unchanged. A fresh API turn using the favorite and Workshop alone invoked inspect_cad, measured 5.2 mm and gave the correct final answer with a preamble. This checked inference and dispatch, excluding desktop rendering and native tools.

The public export includes the matching helper and daily launcher. It omits credentials, connector IDs, project data, personal wording and recovery packs. The existing installation keeps its local support scripts and older labels. No clean reinstall, reboot test or live downgrade was performed. See [recovery](OPERATIONS.md#safe-upgrades-and-rollback).

## Larger project verification

The owner requested larger projects after publication. At `e206e97`, the 120-file project map lost its trailing guidance in Unsloth Studio. Both estimator sizes still passed. The new helper puts counts and guidance before previews, sorts literal matches ahead of other files without dropping rows and places the revision summary ahead of the complete manifest. This changes response order and adds counts. Search hits can include irrelevant archive copies. Confirm the active source. No model, prompt, tool definition, access rule, registration, file limit or client setting changed.

[Results and limits](LARGE-PROJECTS.md) cover all five installed turns and [repeatable checks](../work/deferral/scale.py). The final installed and public helper SHA-256 is `02ebe346f4ff5a0ceb9c69094ac9e17de5af7ed78f24bda867f5fec0c8f2c19a`. After a second verified backup, restart and check, all 21 catalog records matched, the reference profile remained loaded and a fresh CAD turn returned 5.2 mm with a preamble. Five synthetic copies and four browser receipts were archived privately. All 102 original project files matched the initial backup. The current recovery pack reported active. We restored each earlier helper and its matching recovery files in scratch folders and checked their hashes. No live downgrade was attempted. See [operations](OPERATIONS.md#safe-upgrades-and-rollback).

## Tool loading experiment

The owner asked to develop and assess deferred tool loading. The [comparison](TOOL-LOADING.md) uses the original 21-tool catalog from `b3946f6` as a baseline. The [experimental code](../work/deferral) compares earlier search, shorter descriptions and task-specific instructions with real local inference on synthetic projects. The separate MCP check verifies discovery, read-only calls and restoration. The [results](../evidence/tool-loading.json) include unsuccessful format checks.

The owner's request to continue authorized [follow-up measurements](TOOL-VALIDATION.md) in temporary profiles. The initial baseline showed all 21 original descriptions. In the registered comparison, shorter descriptions saved 790 tokens while retaining the same tools and schemas. Conditional guidance was evaluated separately. The model added unwanted text in all three conditions. The revised candidate restored examples and improved the ranking of previously missed intents. A fixed five-tool list still caused extra searches in the longer direct conversation. See the [evidence](../evidence/tool-followup.json) for case results, source identities, simulated connector load and retained failures.

The owner requested the next validation steps. The [registered workflow checks](TOOL-WORKFLOWS.md) show why the original descriptions remain the default. Shortened wording saved tokens but allowed an unsupported lid answer, a failed two-file edit and an invalid compound part request. The selective experiment restored the original guidance on nine tools. Tests covered a second authenticated fixture service, approval denial, a formatting reminder and a rerun with broader access to temporary project copies. The [records](../evidence/tool-workflows.json) preserve failed checks alongside the successes. The first edit harness blocked useful fixture reads. This was a benchmark limitation.

Those earlier tool-loading comparisons left release runtime files, owner registrations, saved prompts, tools, permissions and install defaults unchanged. Only the test processes substituted descriptions or instructions, used synthetic projects and restricted execution to fixture operations. The temporary profile checked the favorite against the published defaults. Exiting restores the original listing and ends the test servers. Existing installations require no migration. The separate project-map update above is the only later helper change.

## Guided Windows setup

The owner requested fewer manual steps and clearer installation instructions. At `517ad6a` a new user needed Git, PowerShell, separate package commands, folder creation and multiple registration commands. [Install Glimmer.cmd](../Install%20Glimmer.cmd) now works from an extracted ZIP. [The installer](../work/install.py) checks prerequisites, offers missing Node.js and Python 3.12 through Windows Package Manager, installs and exercises Chromium and CAD, and reuses the existing Unsloth Studio registration code. The root **Start Glimmer.cmd** forwards to the daily launcher. The defaults, model settings, 21 tools and registration export format are unchanged.

The owner requested the full name **Unsloth Studio** wherever the abbreviated product name could confuse users. The guides, installer messages, settings labels and public assistant instructions now use the full name. **Unsloth Desktop** is the Windows app that opens it. Existing favorites retain their saved prompts. New registrations use the revised wording. The wording review checked all Markdown and text files, local guide links, the single prompt edit and unchanged Python logic. File paths, API identifiers and recorded test inputs and responses are preserved. To restore the previous wording, use the matching files from the earlier release and keep any owner edits.

The extracted ZIP passed dependency setup on Windows with existing Unsloth Studio, Node, Python, cached Chromium and some cached wheels. The browser suite needed normal Windows process access after Chromium closed in the restricted test environment. The document, memory and CAD checks passed, including the 5.2 mm lid measurement. [Registration tests](../tests/registration.py) use the actual local tool catalog and a simulated Unsloth Studio and helper. They cover a blocked port, a failed download, no model, duplicate tools, recovery with a saved connector, repeated setup, owner edits and conflicting IDs. No existing installation was upgraded. Fresh system package installs, live registration, live rollback and a new chat still need a disposable machine.

For recovery, keep the matching folder and Unsloth Studio data. See [interrupted setup](OPERATIONS.md#interrupted-setup). The original [manual commands](MANUAL.md) remain available. Disable Workshop to disconnect a completed installation. This leaves the local packages and private files in place.

</details>

<details>
<summary>First memory release and earlier 20-tool build</summary>

## Project memory update

The owner requested investigation and improvements to learning using Pi or other add-ons. The [learning report](LEARNING.md) describes the new project_memory tool, automatic recall, privacy, evidence, remaining limits and rollback. This brings the current total to 21 tools. The current [release](https://github.com/RyuNinja00/Glimmer-Assistant/commit/4d803b803793b4a27d4fe4adcd419515ada1d84f) passed the 20 → 21 → 20 → 21 tool migration with all 102 previous Inbox and Results files unchanged. The [seven fresh-chat checks](../evidence/learning.json) covered saving, correcting, recalling, resuming, isolating and forgetting a preference, followed by a lookup after deletion. The original release figures below remain historical.

## Earlier 20-tool release

| Area | Earlier behavior | Current behavior and checks |
| --- | --- | --- |
| Public access | A domain check locally refused Reddit and Amazon. An overly broad match also affected Amazon-hosted infrastructure. | Each URL goes through site policy, HTTPS, DNS, redirect and response checks. Synthetic allow and deny tests cover both domains. The NOAA S3 explorer opened live. A page response, a site policy decision and a local limit have separate outcomes. |
| Browser | Chromium rendered supplied HTML with limited static assets. | The existing browser_read MCP tool now navigates with Playwright, follows a matching visible link, scrolls, expands replies and can submit a requested public GET search. Its checked transport supplies document and same-origin GET responses including JavaScript and fetch/XHR. Local saved files keep scripts and networking off. |
| Challenges | Keywords and dormant markup could prevent reading ordinary documents or saved copies. | Live checks distinguish prompts from articles, hidden dialogs and ordinary alerts. Tests cover six age prompts and benign mentions. No automated age statement, identification, login or CAPTCHA submission was added. For a challenge, continue personally or provide a redacted copy. Detection is heuristic and can miss unusual wording, overlays or languages. |
| Search | The provider preference was fixed. Ordinary terms and filenames such as Secret Santa could be mistaken for private data. | Workshop settings.cmd controls on, moderate or off. The same values work as safe_search on deep_research and shop_compare. The original default was moderate. RC2 requests off. Non-default modes request providers with explicit filter parameters. Tests inspect the submitted parameter. Results depend on the provider, including whether it honors the request. Native Unsloth Studio search is separate. Actual credential patterns, private addresses and account action URLs remain protected. |
| Autonomy | Native fetch and code tools were off. Instructions constrained task selection. | Web search, URL fetch, code tools and MCP are enabled on the saved assistant. The settings launcher controls all three native capabilities and full Deep Research. The latter remains off by default because it changes routing of ordinary factual questions. Workshop deep_research remains available. Unsloth Studio controls confirmations. Treat tool input from web pages as untrusted. |
| Projects | 40 text files and under 450,000 characters. Common manifests could be dropped. | Up to 120 supported text files under 1,200,000 characters, plus 32 images totaling up to 8 MB. package.json, requirements.txt and setup.py can travel as data. No automatic installation or execution of project hooks. A test verified a 50-file project including these manifests. A review found the old 72-entry resume check. The corrected reader verifies all 152 entries and detects one changed image. Originals stay untouched. |
| Public source | Two historical command paths exited unconditionally and the public admin helper omitted local operations. | Continuity verification has a portable suite when private history is unavailable. The historical browser adapter checks for its matching snapshots. Both migration adapters support --check. The admin script includes first, batch, verify, rollback-test, process and url. Setup stays explicit and first runs separately. The test allowlists apply only to their test cases. |

## Evidence from the 20-tool release

[Measured Unsloth Studio results](../evidence/workshop-capabilities.json) include unsuccessful retrievals. The installed Windows system ran single functional checks through the Unsloth Studio streaming endpoint with the saved prompt, selected native tools and the registered Workshop connector. Elapsed times include the model. These trials do not establish repeatability, throughput or superiority over another model.

- Python returned 42. The native web tool fetched Python statistics documentation by URL. The browser tool independently supplied two passages quoted exactly by Glimmer. It followed Tipping the Velvet to the correct product URL on the demo store. A direct reader run also loaded JavaScript-generated text at quotes.toscrape.com/js/.
- The tested Reddit thread returned robots_denied. No live comments were recovered. Review [Reddit's access requirements](https://support.reddithelp.com/hc/en-us/articles/42728983564564-Responsible-Builder-Policy) before adding an authorized data source. A synthetic live page produced a reply from JavaScript and a same-origin data request. A separate offline fixture tested ten comments, pagination, parents and blocked scripts.
- Amazon product B07DC3XFYW showed a Continue shopping prompt. The caliper search found one indexed ASIN B0CQ1SZ14Z and the product read also required review. There was no verified price, stock or seller. No pre-existing Amazon MCP server was located or integrated. The shopping and browser tools use the Workshop connector.
- The model used inspect_cad and tray_report to report lid height 5.2 mm, assembly height 25 mm and clearance 0.35 mm per side. A separate two-hole plate test generated STEP and STL, re-opened both at 60 × 40 × 4 mm and checked volume, a valid single solid and a watertight single mesh. Physical fit was not evaluated.
- The public copy passed the core, Chromium, synthetic access, preference and document checks using installed dependencies. The previous tests that required local Amazon refusal were replaced with explicit allow and deny policies. Closed and open dialogs are tested separately. An initially mis-escaped policy fixture was corrected and the suite rerun.
- The earlier local build switched to the previous build and back. Each had 20 tools and eight starters. The final health check found one assistant and one connector. All 99 prior Inbox and Results files were preserved. The 49,152-token model, q8_0 cache, 53 GPU layers, one slot and Auto speculation settings were unchanged. No new 64K, tuning, driver or hardware test is claimed.

## Reproduce and recover the earlier Workshop

Follow [Windows setup](SETUP.md). With the Unsloth Studio Python interpreter defined in [manual setup](MANUAL.md) and the documented dependencies installed, run these from the repository root.

~~~powershell
& $studioPython -I -B tests/check.py --browser
& $studioPython -I -B work/continuity/probe.py
& $studioPython -I -B work/restore/roundtrip.py
& $studioPython -I -B work/learning/check.py full
& $studioPython -I -B work/learning/deploy.py --check
~~~

Only after local registration, the following optional trials use model time, contact public websites and can save new reports. Use a distinct group name for each run. Review the tool events and evidence as well as the answer. The trial runner reports transport failures separately from task outcomes.

~~~powershell
& $studioPython -I -B work/restore/trials.py review01 calc plain fetch follow reddit amazon shop
& $studioPython -I -B work/studio_admin.py batch combo
~~~

Use **Workshop settings.cmd** to change individual preferences. Start a fresh chat after Unsloth Studio changes. On the installed PC, keep Unsloth Studio idle with the helper enabled. In Recovery use **Restore previous build.cmd** or **Return to unified Workshop.cmd**. The scripts require the matching private snapshots and verify stored files before replacing the selected Workshop components. Keep the installation and its work folder together. Private exports, IDs, keys, input files, chat history and recovery snapshots are excluded from Git. Public instructions omit the personal name and local assistant link. Registration binds the empty public connector list locally.

## Remaining boundaries

Public browser sessions are disposable, HTTPS only, with a single optional navigation, up to 28 same-origin resource requests, 9 MB of resource data and a 39-second session budget. Some requests may fail and some pages may be incomplete. No authenticated profile, arbitrary POST, cross-origin embeds, downloads, checkout, messaging or unrestricted desktop control. Robots decisions are cached for 15 minutes. The parser, content heuristics and sensitive-data checks can be conservative. Saved copies contain only what was supplied. No authenticated marketplace or Reddit API is bundled.

Project tools operate on supported files and copies. Hidden and generated trees, interpreter startup files, unsupported formats, oversized projects and private values can still be omitted or rejected. Unsloth Studio code tools have their own permissions. The optional native full-report workflow, terminal execution, new-machine registration, an external account session, every provider's filter enforcement and every possible site or project were not validated. Historical reports describe their original versions. The final resume limit change was checked by the portable suite and installed health and recovery checks. The model trials preceded that isolated correction.

</details>
