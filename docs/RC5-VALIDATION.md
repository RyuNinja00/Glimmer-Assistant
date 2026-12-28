# RC5.2 Windows release candidate

December 27, 2026 · Windows x64 · Published prerelease

**[Download RC5.2 and check the release notes](https://github.com/RyuNinja00/Glimmer-Assistant/releases/tag/workshop-v2.0.0-rc.5.2).** See the [Windows setup guide](SETUP.md) for installation, updates and recovery. In this report, “public RC5” means the [original RC5 app](RC5-INSTALLER.md), file version 2.0.0.5. Stable remains [1.6.3](https://github.com/RyuNinja00/Glimmer-Assistant/releases/tag/workshop-v1.6.3). Use one installation per Windows account.

RC5.2 uses file version 2.0.0.7. A new configuration allows up to 120 seconds for Qwen startup. It proceeds immediately on readiness and reports a timeout if the worker never becomes ready. Existing vision settings, including a saved 45-second limit, are preserved. The installer now titles the switch dialogs. The local RC5.1 build remains separate and has its own backup name.

## What changed

- A new installer recognizes the original 1.6.3 and public RC5 executable and manifest pairs. It saves the changed files in a separate archive and verifies which download made it. This keeps an existing 1.6.3 recovery path intact. A fresh installation and an upgrade from 1.6.3 offer Qwen by default. The update from RC5 leaves the checkbox clear to respect an earlier decision to skip it. Existing models and settings stay in place.
- Source updates preserve a disabled connector, check for active work when supported, and check the favorite again before replacing its instructions. Two rapid updates can each keep a backup. A damaged manifest no longer looks like a legacy folder with no manifest.
- When a write fails, project and updater recovery check for intervening edits before replacing files. They recover independent files where possible. A failed project apply no longer hides the previous successful undo record. A conflict still requires reviewing the affected file and the backup. Avoid editing the same files in two apps during an update.
- The 27 tools, chat instructions, model profiles, tool permissions and search defaults carry over from public RC5. Glimmer requests SafeSearch off by default for its own searches. A provider or a separate Unsloth Studio tool may behave differently.

## Identify RC5.2

The published Windows x64 package was built from [a297d18](https://github.com/RyuNinja00/Glimmer-Assistant/tree/a297d187182cea0fb7cc6312bd542a8ca78145f2). Compare a received copy against the hash of the matching file. The executable and the ZIP are different files. The GitHub release tag points to that exact commit.

| Item | Value |
| --- | --- |
| Product and file version | `2.0.0-rc.5.2` and `2.0.0.7` |
| Signed Glimmer.exe SHA-256 | `a910f4f07529d37816df9acd4fa44e1efc626f3995f842bd84588c7bdc68c61b` |
| Glimmer-Workshop-2.0.0-rc.5.2-a297d18-Windows-x64.zip SHA-256 | `0b9713dfe3bfb1f60af5fe4c96262e088a9cda77bfbbce3bfa9059758a5ba71d` |
| Embedded SHA256SUMS SHA-256 | `bd622ce70e0fa644e9a8f5de08d1262fccc26ff654378d5b654a03ddec231fe2` |
| Certificate thumbprint | `EAD9677C90E5EE0445A2F4686F8E7BB748720F82` |

Both the standalone file and the ZIP copy passed the signed image digest, signature and DigiCert timestamp checks. Windows reported **UnknownError** because the self-signed certificate has an untrusted root. No root certificate was installed. Keep Windows protections on. Do not proceed if unsure of the sender or file identity. Later changes to the test driver or this report change the source manifest. For this build, verify against the exact commit above.

## Identify the earlier RC5.1 build

The following hashes belong to the superseded [RC5.1 build](https://github.com/RyuNinja00/Glimmer-Assistant/tree/fc866f1a924e2f58a84d30426f0b6b5547bdb130). It is retained for comparison. Use public RC5 or original 1.6.3 as the starting point for any Windows upgrade.

| Item | Value |
| --- | --- |
| Product and file version | `2.0.0-rc.5.1` and `2.0.0.6` |
| Signed Glimmer.exe SHA-256 | `c1864cc6a038a1f56247caf2272be0279801c89afaf84bd43c66fae2cd3744ef` |
| Glimmer-Workshop-2.0.0-rc.5.1-fc866f1-Windows-x64.zip SHA-256 | `a35a3452675156680560b6188ec5a87df10b6216c94267182cbf2eb9bb704bc3` |
| Signing certificate thumbprint | `EAD9677C90E5EE0445A2F4686F8E7BB748720F82` |

The original public app has different [hashes](RC5-INSTALLER.md#identify-the-build). Keep the two downloads in separate folders. The RC5.1 bundle contains only Glimmer.exe, START HERE.txt and SHA256SUMS.txt. The embedded Authenticode signature, image digest and DigiCert timestamp verified. Windows returned **UnknownError** because the self-signed certificate ends in an untrusted root. Keep Windows protections enabled. No root certificate was installed. If unsure about the sender or the file, stop.

## Update and recovery for this build

1. If you use **Start Glimmer.cmd**, follow [source updates](SETUP.md#update-a-source-installation). Keep earlier pilot apps or locally modified installations separate. The Windows candidate supports the two original published apps.
2. Back up your work and keep your current installer. Finish active tasks and restart Windows. Open Unsloth Studio and wait for chat. Before opening Workshop, open the new RC5.2 download and choose **Update Glimmer**. If interrupted, keep the backup and retry from that same download.
3. Once the update verifies, use the installed shortcut and choose **Start Glimmer**. Check the model, settings and your project. In Unsloth Studio choose **More → Assistants → Glimmer Workshop → Start new chat** and try the [sample](SETUP.md#3-try-it-once).
4. To undo this update, finish work and restart Windows. Wait for Unsloth Studio to be ready and reopen the same RC5.2 download. Choose **Restore previous**. Keep **Backup-before-2.0.0-rc.5.2.zip** in the installation folder. If registration could not be checked, use **Refresh tools** in the download. Expect 27 tools for public RC5 or 21 for 1.6.3.
5. For two upgrades, go back one version at a time. After restoring public RC5, use its original download and **Backup-1.6.3.zip** to [return to 1.6.3](SETUP.md#restoring-the-signed-test-app) if desired. A fresh installation has no earlier version to restore. Project files, settings and model downloads stay on disk.

## RC5.2 checks

| Check | Result |
| --- | --- |
| Repository and package | All 379 entries matched between the GitHub archive, clean build export and both signed extractions. Checked tracked paths, manifest, merge markers, Python and JavaScript, workflows, PowerShell, JSON and documentation links. Selected error checks passed. Broader lint review still reports style and maintenance issues in older scripts, including wildcard imports and unused variables. |
| Windows suites | All 33 passed without a reported skip. See [the results and timings](../evidence/rc52-validation.json). Real Chromium, CAD, setup and registration checks used temporary folders. The smoke launcher installed dependencies and checked the forms. A separate disposable Unsloth Studio profile discovered the 27 tools twice and was removed. All three MCP inventories passed including recovery after failed reads. |
| Signed upgrades | All three busy-port guards left the test installation unchanged. Both published starters upgraded and rolled back on temporary copies. Repeated update, corrupt backup, interruption, concurrent edit and failed final replacement checks passed. Two successive updates rolled back through public RC5 to the exact 1.6.3 files. The 45-second vision setting survived even though the new default is 120. |
| Source updater | Three exported source versions updated and restored byte-for-byte. All retained the synthetic private files. Deliberate post-update edits stopped restoration until resolved. This trial left the personal installation unchanged. Its subsequent upgrade is recorded below. |
| CPU vision | Verified the downloaded Qwen pair. Positive and negative color checks, OCR and cache reuse passed. The worker stopped after an injected readiness failure. On the next two real cold starts the model loaded in 2.86 and 2.69 seconds. Inference took 3.34 and 2.91 seconds. Verified both exits. |
| [Clean RC5.2 first run](https://github.com/RyuNinja00/Glimmer-Assistant/actions/runs/52202758350) | **Passed.** A fresh Windows runner built the pinned source. Full Unsloth Studio setup, IQ3_XXS on CPU at 49,152 context, optional Qwen downloads, shortcut, one favorite, one connector, 27 tools, 5.2 mm lid and two cold image checks all passed. Worker loads took 57.46 and 53.45 seconds, both longer than the old 45-second deadline. Inference took 9.41 and 9.44 seconds. Both process exits were confirmed. The driver opened Start new chat and read back the sample without sending it. |
| [Registered graphical update and rollback](https://github.com/RyuNinja00/Glimmer-Assistant/actions/runs/52202662700) | **The overall job failed because the public app failed vision checks before the upgrade.** The two initial RC5 starts timed out at 45.52 and 46.32 seconds. A separate diagnostic run succeeded. The driver continued and both graphical switches **passed**, including restart, original executable identity on restore, saved registration, a custom search setting, a project and model file size and timestamps. CAD, cold Qwen inference and confirmed worker exit passed after the update and again after restoration. The assistant opened and the copied question was verified. |

The two hosted tests used an unsigned build of the exact candidate source. The starting public app was the signed release. Download trust, a restart of Windows and a human-sent chat on that new installation remain separate checks. On the upgrade runner, available memory rose from about 2.2 GiB before the first timeout to about 9.7 GiB after the switch. The subsequent fast starts do not prove that the preserved 45-second setting will suffice under memory pressure. See [first-image recovery](VISION.md#if-the-first-image-takes-too-long).

## Desktop upgrade and published download

The following checks used the installed source edition and separate downloads of the signed app. The signed Windows updater has its own tests above.

| Check | Result |
| --- | --- |
| Backup and recovery | Before changing the source installation at `5e78a09`, verified a Windows-encrypted snapshot of 622 files, the favorite and a separate settings record. The learning database passed its integrity check. Rehearsed update and reversal on a copy. The actual source rollback archive plus the original timeout restored all originals on another copy. |
| Upgrade to `a297d18` | Updated 55 files and preserved five local edits. Changed only the requested Qwen startup setting from 45 to 120 seconds. Verified both model files by hash, 60-second request timeout, 300-second idle shutdown, favorite, connector permissions and chat model profile. All 27 tools matched after refresh. Repeat startup passed. |
| Unsloth Studio desktop | A new Glimmer Workshop chat used **inspect_cad** to measure the included lid at 5.2 mm. Starting with the CPU worker stopped, **inspect_image** recognized a red circle and read the unseen text “WEST 62”. **calculate** then used both prior answers to return 322.4 mm. Removed the unchanged temporary image. The only subsequent change to protected originals was the learning database. |
| Idle shutdown | Confirmed the Qwen model, projector, CPU placement, natural process exit and stopped status with vision still configured. A private monitoring script initially referenced an absent test variable. Corrected the monitor and verified the same running worker. An earlier isolated Python import failed before backup and was corrected before deployment. |
| Public release | Downloaded both assets without signing in. Both SHA-256 values matched the table above. The ZIP contained the identical executable, START HERE.txt and SHA256SUMS.txt. Verified signature integrity, timestamp, 378 files plus the manifest against the tag archive. Stable 1.6.3 and original RC5 remained available with unchanged asset hashes. |

## RC5.2 live comparison

The signed ZIP extraction ran the same ten tasks in each mode on the same RTX 4070 Ti settings described below. All 20 passed. They preserved originals and returned verified staged copies where requested. The two expected tool errors in each set were the typo and an ambiguous patch. Both recovered.

| Mode | RC5.2 total | Public RC5 total | RC5.2 calls / turns | Prompt / completion / reasoning tokens | Tool response characters |
| --- | --- | --- | --- | --- | --- |
| Streaming | 251.03 s | 250.20 s and 256.71 s | 23 / 32 | 228,925 / 4,257 / 1,277 | 30,704 |
| Non-streaming | 259.14 s | 268.16 s | 24 / 33 | 236,877 / 4,413 / 1,396 | 31,565 |

No prompt cache hits were reported in these seeded trials. RC5.2 was within the observed streaming range. The non-streaming run used two fewer calls, with one project map after deletion in place of three file listings. Use these numbers for comparison only. A small sequence of runs cannot establish a general speed improvement.

## Release decision

Keep this as a candidate. The clean IQ3_XXS install passed and rollback worked on a registered test installation. Before stable release, test the exact signed archive from a consumer Windows download, trust prompts, reboot, disconnected reopening and a real first conversation on a separate account. Repeat clean setup on a desktop RTX 5070 Ti with IQ4_XS. Validate cold vision on upgraded machines that keep the old setting. Keep the current public stable and preview downloads available for rollback.

## Windows checks through RC5.1

| Check | Observation |
| --- | --- |
| Source and packaging | GitHub archive for `fc866f1`, clean export, signed payload and extracted bundle agree on 375 release files plus SHA256SUMS. Later commits change test automation and documentation. Build from the pinned commit to inspect the candidate. |
| Local regressions | All 33 [registered suites](../tests/run_all.py) passed on the recovery build and again on the clean candidate export. No reported skips. These cover Windows setup, registration, recovery, learning, memory, CAD, browser images, Chromium, large projects and stopping a running job. |
| Repository review | Checked tracked file hashes and paths, merge markers, command targets, Python compilation, JavaScript parsing, JSON duplicates, workflow syntax, PowerShell parsing, selected high-severity Ruff checks and Markdown links. These checks cannot prove every path correct. |
| Recovery faults | Five failures reproduced on the previous code. All nine [recovery tests](../tests/recovery_conflicts.py) pass, including a disabled connector, a favorite changed during confirmation, interrupted writes, damaged archives and failed undo. Connector and favorite changes here use simulated responses. |
| Local Windows build | Compiled the launcher. Smoke tests covered fresh and registered forms, card selection, optional vision, preservation of existing settings, conflict handling, extraction, real Chromium and CAD dependencies. A disposable Unsloth Studio profile verified registration and repeat discovery. All three in-memory MCP inventory variants returned 27 tools and recovered from failed reads. |
| First hosted attempt | [Stopped before Glimmer installation](https://github.com/RyuNinja00/Glimmer-Assistant/actions/runs/52194407416). The old Win32 checkbox read returned zero for both states. UI Automation now reads the actual toggle and checks it against the expected default. |
| Public RC5 on a fresh hosted Windows runner | [Passed](https://github.com/RyuNinja00/Glimmer-Assistant/actions/runs/52195321671). Full Unsloth Studio setup, signed public RC5, IQ3_XXS on CPU, 49,152 context, both Qwen downloads, desktop shortcut, one favorite, one connector, 27 tools, a real MCP lid measurement of 5.2 mm and cold CPU vision followed by worker shutdown. The old UI script found the favorite but stopped before proving a paste. |
| Signed RC5.1 file switches | Passed the original signed 1.6.3 → RC5.1 and signed RC5 → RC5.1 paths, repeats, conflicts, corrupt archives, an interruption after replacing the manifest, and a failed final replacement. The two-step path from 1.6.3 through public RC5 to RC5.1 rolled back in reverse order and preserved the earlier archive. These are local tests of the file transaction on disposable app copies. |
| Source update and restore | Ran `source_update.py --files-only` from the signed payload against exported source at `f3f0a58`, `5e78a09` and `f791d57`. All three kept 15 synthetic private files, including five settings, in a folder with spaces and non-ASCII characters. Repeating was a no-op, a later edit prevented rollback, and resolving it allowed byte-exact restore. This test did not change the real favorite. |
| Local Unsloth Studio GUI | The existing installation from `5e78a09` called inspect_cad and reported 5.2 mm. It then used inspect_image to read “NORTH 84” and identify a blue rectangle in a previously unseen sample. The temporary image was removed. The personal installation was left in place. |
| Qwen on the local CPU | Confirmed a true and a false color claim, read KITE 27, and retrieved a cached result. In an independent test using the default CPU time limits for real inference, the two cold starts took 2.46 and 2.33 seconds to load, with 3.23 and 2.71 seconds of inference. Both helpers exited. A simulated unavailable readiness endpoint before those trials exercised automatic cleanup and retry on the same image. |
| First RC5.1 Windows install | [Partial result](https://github.com/RyuNinja00/Glimmer-Assistant/actions/runs/52197204768). The Chat only runner had Node removed and system Python hidden from the installer. Windows Package Manager installed the requested prerequisites, IQ4_XS loaded with 49,152 context, both Qwen files verified, the shortcut reopened and the CAD measurement passed. The cold vision assertion failed about 52 seconds after CAD. No detailed failure reason was captured. |
| First graphical upgrade attempt | [Stopped before switching](https://github.com/RyuNinja00/Glimmer-Assistant/actions/runs/52198207551). The same error appeared on public RC5 with IQ3_XXS about 50 seconds after CAD. The original cleanup test also expected a live process to be available for unload. A worker can already have exited after a failed start. The revised driver records startup, inference and shutdown separately. |
| Direct signed updater while busy | All three switch modes refused to change the disposable copy while the personal connector was running. The personal health check still reported 27 tools, CAD and browser dependencies. Concurrent write tests preserved edits during both file switches and restored independent files. |
| [Repeat clean IQ4_XS install](https://github.com/RyuNinja00/Glimmer-Assistant/actions/runs/52199310310) | The hosted test timed out while the 15.2 GB model was still downloading. It reached 20% with a partial file on disk. No registration or vision request occurred on that runner. |
| [Independent public app checks](https://github.com/RyuNinja00/Glimmer-Assistant/actions/runs/52199890318) | Qwen missed the startup deadline at 45.52 seconds, shut down, then succeeded on a second cold start with 37.61 seconds to load and 7.91 seconds of inference. A separate diagnostic start loaded in 2.32 seconds. The updater test missed the confirmation dialog and could not establish the result. The desktop test reached Start new chat but could not verify a paste. These failures count. The RC5.2 test now recognizes untitled dialogs and independently reads the pasted text back after clearing the clipboard on the disposable runner. |

## Live comparisons through RC5.1

All comparisons used the resident Muse-Glimmer 1.5 30B IQ3_XXS model on an RTX 4070 Ti, 49,152 context, 53 GPU layers, one slot, seed 42 and medium requested effort. The test used a local API client and real MCP schemas and handlers in temporary projects. The ordered 27-tool catalog, assistant instructions and defaults matched across the public build, intermediate recovery build and pinned candidate. No model reload or profile change was requested. The comparison did not enable a new drafter.

Each ten-task run covered the lid, typo recovery, known delivered prices, project understanding, two-file changes, a 152-file staged project, saved work, a failed patch, cross-file retrieval and deletions. File checks included original preservation, a single delivered folder and exact staged outputs. A deliberate bad filename and an ambiguous patch count as tool errors even when the assistant recovers. The [per-task evidence](../evidence/rc51-validation.json) gives measurements and task outcomes without private requests or answers.

| Order and build | Completed | Total seconds | Tool seconds | Model request seconds | Tool calls | Turns |
| --- | --- | --- | --- | --- | --- | --- |
| Streaming, public RC5 first | 10/10 | 250.20 | 5.84 | 244.37 | 23 | 32 |
| Streaming, intermediate RC5.1 second | 10/10 | 288.14 | 6.09 | 282.07 | 23 | 32 |
| Streaming, pinned RC5.1 first | 10/10 | 288.85 | 6.18 | 282.67 | 24 | 33 |
| Streaming, public RC5 second | 10/10 | 256.71 | 5.68 | 251.02 | 24 | 33 |
| Non-streaming, public RC5 first | 10/10 | 268.16 | 5.72 | 262.43 | 26 | 35 |
| Non-streaming, signed RC5.1 second | 10/10 | 263.17 | 5.88 | 257.30 | 24 | 33 |

The two ten-task streaming comparisons favored public RC5. The difference in tool execution was at most half a second per ten tasks. The larger difference came from the local model requests. During the pinned candidate run prompt processing moved from roughly 1,540 to 1,740 tokens per second. The first pair overlapped other development work. The second pair ran after the full suite. Neither pair showed prompt cache hits or fewer turns.

The non-streaming pair finished 4.99 seconds sooner on RC5.1. The public run used three follow-up file listings after the deletion. The candidate used one project map. The difference in those two turns accounts for the lower call count. The result is specific to that run.

Repeating three short tasks in RC5.1, public RC5, public RC5, RC5.1 order gave **53.87, 45.07, 40.32 and 40.87 seconds**. All 12 passed with four tool calls and seven turns per set. Accepted draft tokens varied from 17 to 557. These small sequential samples cannot isolate run order, prompt repetition or hardware load. There is no demonstrated speed improvement. Keep the current model settings and investigate throughput separately.

Four [live recovery trials](../tests/verification_recovery.py) also passed, each with one follow-up tool call. Two used a simulated unavailable check. Two used a real missing executable. Both separate and combined test sequences checked the staged folder and recovered on that same copy. They measured recovery after a prepared failure. The fixture supplied the initial edit.

## Reproduction and limits

Use the [manual Windows workflow](../.github/workflows/windows-first-run.yml). **public-rc5** downloads the original signed RC5 release, **source** builds from the selected checkout, **candidate** builds the pinned RC5.2 source and **upgrade** installs public RC5 and exercises the pinned update and restore. **stable** keeps the older 1.6.3 test separate. Use **chat** for the smaller Unsloth Studio installation with IQ4_XS and missing prerequisites, or **full** for IQ3_XXS. Both use disposable Windows Server images on CPU. No workflow runs automatically on push.

The runners use a hash-verified official Unsloth Studio 0.1.942-beta installer. The website returned HTTP 403 to a scripted request on the runner. A direct official download worked. This does not establish what someone sees in their browser.

For local verification use [manual setup and developer checks](MANUAL.md). Run `tests/run_all.py` from the clean export, then `tests/windows_chain.py STABLE PUBLIC CANDIDATE` with three verified extracted app directories. Run `tests/harness_workers_live.py --cold-recovery MODEL PROJECTOR` with the verified Qwen pair to simulate one startup failure and perform two real cold starts. Keep private settings, raw logs and recovery files outside the repository. The Windows updater recognizes exact predecessor pairs. Recheck supported pairs, version and backup names before signing a future build.
