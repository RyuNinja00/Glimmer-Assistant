# RC5 deployment and signed Windows tests · December 27, 2026

**Earlier deployment trial.** This report predates the [public RC5 installer](RC5-INSTALLER.md). For current instructions see [Windows setup](SETUP.md). The [RC5 source](RC5.md) has been used on an existing Windows installation. This round also exercised a local signed launcher and real updater processes on disposable installations. A clean Windows profile still needs a complete first run through the graphical installer.

The owner authorized a backup, an upgrade preserving customizations, repeated desktop checks, self-signing and publication of the development source. The installer, protected backups, settings, credentials and raw conversations stay local. No change to content defaults, model weights, approval settings or signing trust was needed.

## What changed after the earlier project comparison

The [previous trials](RC5-VERIFICATION.md) measured whether the assistant could recover a test suite after an additional command failed to start. Two more problems appeared when we checked the saved learning record.

1. On `983d2c8`, a passing retry of just the suite could teach a verified procedure even though the other command never started. [6a83829](https://github.com/RyuNinja00/Glimmer-Assistant/commit/6a838298c82323bd98a3dd0f7b573c2f8d12e662) marks that receipt as `suite_only` and keeps it out of verified procedures. It also adds a [Stop project run control](RC5.md#checking-an-edit).
2. On `6a83829`, a second `npm test` on the same staged files still lost that warning. A separate Node.js package check could also run and fail, then disappear from the summary after another passing suite. The [updated runtime](https://github.com/RyuNinja00/Glimmer-Assistant/commit/d78d7a690a553b66e7e4d9649dcdb6220e44cf28) compares the latest standalone suite with the most recent other run when reading history. It preserves the earlier outcome and log under `incomplete_step`. Ordinary passes still avoid that scan. Both new regression tests failed before the change.

In the [regression tests](../tests/harness_rc5.py), a generator produced an incorrect value that passed a Python existence test and failed the packager. The corrected staged copy passed the whole plan. A Node.js test accepted any positive value while the packager required 21. Tests cover repeated suite passes, different copies, same-copy recovery with the full plan and the database record. A separate npm trial used `npm test` and `npm run pack-local`. After the fix, the successful full plan earned verified status. Neither one nor two suite-only retries after a missing command earned it.

### What the model told the user

An isolated Windows comparison used the same local Muse-Glimmer 1.5 30B Uncensored IQ3_XXS, 49,152 context, 53 GPU layers, one slot, q8_0 KV, Medium reasoning and temperature 0.15. The initial private driver used the wrong schema attribute and stopped before inference. After correcting the driver, a fixture ran the Node tests and packaging, ran just the tests twice more and closed the task. The model received the same question with the real 27 tool schemas. It chose `resume_project` once in each case. This measured a fresh status inquiry through the Unsloth Studio API and in-memory MCP. The model did not write the fixture or choose the build commands.

| Runtime | Actual package outcome | Assistant's report | Verified procedure | Inquiry time |
|---|---|---|---|---|
| 6a83829 | Failed | Correctly reported failure, cited only the suite log | **Yes, incorrect** | 15.5 s |
| 6a83829 | Passed | Reported both passed | Yes | 9.9 s |
| Updated | Passed | Reported both passed | Yes | 8.5 s |
| Updated | Failed | Reported failure, cited both logs and recommended a complete rerun | No | 10.0 s |

These are four observations. In the updated success case the answer described the packaging command as another test pass. It cited the latest suite log, which alone cannot prove the package result. Inspect the recorded plan before distribution. An optional extra command can also produce an incomplete warning. Another run can supersede it. Custom suites, missing logs and earlier learned procedures are outside this correction.

### Same-copy recovery with an absent program

Ran [verification_recovery.py](../tests/verification_recovery.py) with `--live --missing-tool --seed 573 --rounds 2`, once importing the installed `6a83829` code and once importing the new signed payload. The fixture prepares the failure through MCP. Timing begins at recovery. The model must deliver the correct folder with a clean suite, one copy and a correct result at the hidden boundary.

| Code | Separate, mixed, mixed, separate | Passed | Average | Recovery calls |
|---|---|---|---|---|
| 6a83829 installed | 22.2, 14.3, 18.9, 14.8 s | 4/4 | 17.55 s | One each |
| Updated signed payload | 13.1, 16.8, 15.7, 13.9 s | 4/4 | 14.88 s | One each |

Do not treat the difference as a speed gain. These were small sequential samples with different cache state and overlapping Windows validation. The grade measures the recovered suite and delivery. The unavailable extra program never ran.

## Desktop, connector and installation

- Started with an existing `36db0a2` source installation. The model was unloaded at first. Loaded the saved profile without retuning it. Native vision stayed disabled. The original favorite used the stock instructions. The first update backed them up and synchronized the newer instructions. Later updates kept the same prompt. All five locally edited files and the saved assistant configuration survived.
- The initial private rehearsal incorrectly expected zero kept edits. It was corrected to require the exact five existing edits and their original bytes. Before each live update, a Windows DPAPI snapshot was decrypted and checked. Rehearsals updated and restored disposable copies first. The source updater also created ordinary rollback ZIPs. Snapshots include Workshop data and the favorite, excluding model weights and installed dependencies.
- On `983d2c8`, real model requests through the registered Unsloth Studio connector paused before staging. A denial created no copy and the assistant acknowledged it. An approval for an exact synthetic file produced one new folder with the expected bytes. Both decisions used the Unsloth Studio confirmation API. An independent status call located the same folder.
- In the Windows desktop favorite, an additional write waited for permission for about ten minutes. **Stop generating** cancelled the pending call. No second stage appeared. After the next update, the same chat resumed the successful test project, read the exact file, then correctly reported that the cancelled project had no stage. The desktop Allow and Deny buttons were not clicked. A validation chat, one synthetic receipt and normal learning activity remain.
- Desktop calls on `983d2c8` and `6a83829` each returned the original tray lid's **5.2 mm** Z height, a rendered native cover and the first book's title from [Books to Scrape](https://books.toscrape.com/). In separate API trials the vague request for the title missed the book title three times. Two observed replies gave the page title. All three attached decodable images. Asking for the **first book's title** returned *A Light in the Attic* twice, and again after the update, with a 125 × 155 cover. This verifies delivery and page labeling. It does not establish visual interpretation.
- After installing `d78d7a6`, a single new desktop turn used `resume_project`, `read_file`, `inspect_cad` and `browser_read`, in order. The file content matched, Z was 5.2 mm and the title and new image were present. All 27 registered tools matched the installed descriptions after refresh. No permission prompt remained in the test chat.
- Across the original 225 protected files, only the learning database changed during use. The installed, signed and exported runtime manifests had SHA-256 `ff23f458fdce38123cb98c87746a8559822dafe506b432defd82e93f9c64ee76`. The installed tree includes private files, retained settings and the five preserved edits. Its manifest describes the distributed files.

## Stop and retry

The previous Activity window could show a command yet offered no way to interrupt it. The authenticated Stop request accepts a current run identifier. The window requires confirmation and disables the control when there are overlapping project runs. The helper keeps a separate stop outcome for five minutes so a fast subsequent success cannot erase it from the display.

The first desktop test missed its 105-second window after a capture timeout. That command completed normally. A subsequent test interrupted the command, but the display could still say stop requested after a fast recovery. After the display fix, both the source build and the final signed payload showed the interruption and subsequent success separately. These were real Windows Activity windows, with a real loopback MCP request to an isolated helper. The delayed command stopped, its remaining command was skipped, the original stayed intact and an explicit check passed on the same stage.

[Automated stop tests](../tests/harness_stop.py) check stale requests, missing authorization, browser origins, a saved interrupted log and same-stage retry. This control covers a project command sequence. It cannot cancel an Unsloth Studio approval, undo external writes or guarantee that a detached child terminates. Setup can delay interruption. It is possible for a command to finish first.

## Windows evidence

| Check | Result |
|---|---|
| [Windows runner](../tests/run_all.py) | Two earlier 30/30 passes, one before and one after the display fix. The final export also passed all 30 with no skips, including Chromium, CAD, learning, continuity, recovery, large projects and Stop. |
| Catalog and registration | Three description variants each exposed 27 tools and recovered from a failed read. Temporary Unsloth Studio registration, authenticated activity, repeat discovery and profile removal passed. |
| Source update | The direct jump from a copy of `36db0a2` changed 84 files, kept all five edits and restored the original bytes. The actual updates changed 83, 12 and 7 files respectively. Repeated update made no changes. Restoring all three actual rollback archives in order on a temporary copy matched each previous source and retained later data. |
| [Windows smoke build](../work/windows/build.py) | Form, selection, conflict, extraction, retry, fresh SafeSearch off, preserved override, browser and CAD dependency installation, Chromium, project memory and sample CAD passed. The separate smoke launcher skips registration. |
| Signed launcher | Opened the actual final executable on a 12 GB RTX 4070 Ti. The IQ3_XXS choice was preselected. Closed before setup to avoid a second installation on the existing account. |
| Signed payload | Reconciled all 362 entries and the embedded manifest against the exported source. Ran the release verifier, [upgrade checks](../tests/harness_upgrade.py) and temporary registration from the extracted package. |
| Signed upgrade | Used a disposable copy of the signed 1.6.3 application. A busy helper blocked the update without changing files. With the helper stopped, the real updater ran update, repeat update, restore, update and restore. Compared the launcher and manifest on upgrade and every original file on both restores. The rollback archive itself is extra. Restarted the original helper. |

An earlier private validation script shadowed a Python standard library module. The name conflict was removed before rerunning the checks.

The local **2.0.0-rc.5** executable has Windows file version **2.0.0.5** and SHA-256 `6362ab93accb86cfc0f385e3bf285f053d0df1b78d4e3d67df1afac2728b563c`. Match this hash and the [runtime source](https://github.com/RyuNinja00/Glimmer-Assistant/commit/d78d7a690a553b66e7e4d9649dcdb6220e44cf28) when identifying this test. Earlier local RC5 executables share a version number. The expected self-signed identity, embedded signature, executable digest and one timestamp countersignature verified. Windows Authenticode reported `UnknownError` because the chain ends in an untrusted root. No certificate was installed and no private key exported. SmartScreen behavior on another machine remains untested.

GitHub's source archive for this runtime matched all 363 expected files, including the manifest. The subsequent report commit changes documentation and its checksums only. The executable tested in this round stayed local. The [public stable installer](https://github.com/RyuNinja00/Glimmer-Assistant/releases/tag/workshop-v1.6.3) remains separate.

<details>
<summary>All 30 suites passed in each round. Expand for elapsed seconds by suite.</summary>

Times are rounded by the runner. Zero means less than half a second. The first round used the initial Stop implementation. The last two include the corrected display. The last run adds the new regressions to the existing RC5 suite. These times include setup and are not a model speed benchmark.

| Script and options | First round | 6a83829 | d78d7a6 |
|---|---:|---:|---:|
| `tests/verify_release.py` | 0 | 0 | 0 |
| `tests/harness_rc3.py` | 53 | 42 | 42 |
| `tests/harness_rc4.py` | 37 | 43 | 48 |
| `tests/harness_rc5.py` | 36 | 44 | 50 |
| `tests/learning_trial.py` | 10 | 11 | 11 |
| `tests/transfer_cases.py` | 11 | 12 | 12 |
| `tests/verification_recovery.py --self-test` | 9 | 9 | 9 |
| `tests/verification_recovery.py --self-test --missing-tool --reverse --seed 107` | 9 | 9 | 10 |
| `tests/harness_proof.py` | 11 | 10 | 12 |
| `tests/harness_hard.py --self-test` | 21 | 21 | 24 |
| `tests/source_update.py` | 1 | 1 | 1 |
| `tests/harness_v2.py` | 1 | 1 | 1 |
| `tests/harness_context.py` | 8 | 8 | 10 |
| `tests/harness_rag.py` | 6 | 6 | 6 |
| `tests/harness_vision.py` | 10 | 10 | 10 |
| `tests/harness_visual_checks.py` | 3 | 3 | 4 |
| `tests/harness_turn_savings.py` | 1 | 1 | 1 |
| `tests/harness_browser_stack.py` | 1 | 1 | 1 |
| `tests/harness_windows_audit.py` | 4 | 4 | 4 |
| `tests/harness_regression.py --browser` | 24 | 24 | 25 |
| `tests/windows_setup.py` | 0 | 0 | 0 |
| `tests/registration.py` | 2 | 2 | 2 |
| `tests/check.py --browser` | 23 | 23 | 23 |
| `tests/browser_images.py` | 38 | 38 | 38 |
| `tests/harness_windows_visual.py` | 19 | 21 | 20 |
| `work/learning/check.py full` | 13 | 14 | 13 |
| `work/continuity/probe.py full` | 8 | 10 | 8 |
| `work/restore/roundtrip.py` | 13 | 15 | 14 |
| `work/deferral/scale.py --browser` | 10 | 12 | 10 |
| `tests/harness_stop.py` | 8 | 9 | 8 |

</details>

## Recovery and release decision

For [source rollback](SETUP.md#update-a-source-installation), use the updater from the matching download and restore the latest unused source archive, newest first. Restore the backed-up instructions in the favorite if reverting the instructions update. Keep later projects and learning. The signed application updater has its own backup path. Do not use an RC5 executable to replace a source installation or an earlier executable of the same version.

Before promotion, test the entire signed setup and the graphical application upgrade and restore on a fresh Windows profile, including registration and first launch, with a person present to exercise both permission choices in the desktop. Check behavior after a restart and offline. Repeat on physical 16 GB hardware. The 16 GB profile here is simulated. Test complex and concurrent build histories, detached processes and optional steps. This round does not evaluate authenticated Reddit, a new vision model or a different inference engine. See the [earlier model and hardware comparison](RC5-WINDOWS.md) for its own scope.
