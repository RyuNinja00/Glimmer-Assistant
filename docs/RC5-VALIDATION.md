# RC5.2 Windows release candidate

December 27, 2026 · Windows x64 · Local validation

**The public [RC5 preview](RC5-INSTALLER.md) remains the download for the current pilot.** This report covers the next local candidate. The [Windows setup guide](SETUP.md) describes the public app. Stable remains [1.6.3](https://github.com/RyuNinja00/Glimmer-Assistant/releases/tag/workshop-v1.6.3). Use one installation per Windows account.

RC5.2 uses file version 2.0.0.7. A new configuration allows up to 120 seconds for Qwen startup. It proceeds immediately on readiness and reports a timeout if the worker never becomes ready. Existing vision settings, including a saved 45-second limit, are preserved. The installer now titles the switch dialogs. The local RC5.1 build remains separate and has its own backup name.

## What changed

- A new installer recognizes the original 1.6.3 and public RC5 executable and manifest pairs. It saves the changed files in a separate archive and verifies which download made it. This keeps an existing 1.6.3 recovery path intact. A fresh installation and an upgrade from 1.6.3 offer Qwen by default. The update from RC5 leaves the checkbox clear to respect an earlier decision to skip it. Existing models and settings stay in place.
- Source updates preserve a disabled connector, check for active work when supported, and check the favorite again before replacing its instructions. Two rapid updates can each keep a backup. A damaged manifest no longer looks like a legacy folder with no manifest.
- When a write fails, project and updater recovery check for intervening edits before replacing files. They recover independent files where possible. A failed project apply no longer hides the previous successful undo record. A conflict still requires reviewing the affected file and the backup. Avoid editing the same files in two apps during an update.
- The 27 tools, chat instructions, model profiles, tool permissions and search defaults carry over from public RC5. Glimmer requests SafeSearch off by default for its own searches. A provider or a separate Unsloth Studio tool may behave differently.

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

Use the [manual Windows workflow](../.github/workflows/windows-first-run.yml). **public-rc5** downloads the signed release, **source** builds from the selected checkout, **candidate** builds the pinned RC5.2 source and **upgrade** installs public RC5 and exercises the pinned update and restore. **stable** keeps the older 1.6.3 test separate. Use **chat** for the smaller Unsloth Studio installation with IQ4_XS and missing prerequisites, or **full** for IQ3_XXS. Both use disposable Windows Server images on CPU. No workflow runs automatically on push.

The runners use a hash-verified official Unsloth Studio 0.1.942-beta installer. The website returned HTTP 403 to a scripted request on the runner. A direct official download worked. This does not establish what someone sees in their browser.

For local verification use [manual setup and developer checks](MANUAL.md). Run `tests/run_all.py` from the clean export, then `tests/windows_chain.py STABLE PUBLIC CANDIDATE` with three verified extracted app directories. Run `tests/harness_workers_live.py --cold-recovery MODEL PROJECTOR` with the verified Qwen pair to simulate one startup failure and perform two real cold starts. Keep private settings, raw logs and recovery files outside the repository. The Windows updater recognizes exact predecessor pairs. Recheck supported pairs, version and backup names before signing a future build.
