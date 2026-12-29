# RC5 Windows pilot decision · December 27, 2026

**Historical pilot.** The recommendation at this stage was limited testing on matching 12 GB hardware, keeping 1.6.3 stable. The main gains here were a shorter path back to saved work and correct file accounting after large edits. Small edits still varied. This pilot used a local test build. The later [public RC5 installer](RC5-INSTALLER.md) has a different checksum. Follow [Windows setup](SETUP.md) for the current preview.

The executable, installed source update and live RC5 comparison used [41ad89d](https://github.com/RyuNinja00/Glimmer-Assistant/tree/41ad89d75c59b75596a0c7adbf0a86cbbb4a3f60). The report and its links came later. The [earlier deployment](RC5-DEPLOYMENT.md) used a different executable with the same version label. The Workshop handlers and instructions match that round. The new code changes Windows setup, restore, discovery and test cleanup. It leaves model selection, content access, prompts, permission defaults and the 27 tools unchanged.

## Live comparison with signed 1.6.3

Two passes per version, eight tasks per pass. **RC5 met all requested outcomes in 16/16 attempts, 1.6.3 in 14/16.** Both produced correct files in all six editing attempts per version. Answer review caught a repeated failure after successful file verification.

| Across both passes | 1.6.3 | RC5 |
| --- | ---: | ---: |
| Elapsed seconds, sum of tasks | 256.74 | 204.48 |
| Model requests including final answers | 59 | 51 |
| Tool calls including expected errors | 54 | 35 |
| Expected errors recovered | 4/4 | 4/4 |
| Other tool errors or human interventions | 0 | 0 |
| Prompt tokens, including repeated prefixes | 439,174 | 369,695 |
| Reported cached prompt tokens | 391,295 | 349,551 |
| Cached fraction by token | 89.10% | 94.55% |
| Prompt tokens less reported cached tokens | 47,879 | 20,144 |
| Completion tokens | 8,909 | 6,658 |
| Reported reasoning tokens within completions | 2,871 | 2,030 across 49 of 51 requests |
| Full tool reply characters | 159,812 | 52,286 |
| Characters forwarded after per-reply cap | 113,202 | 52,286 |

RC5 used **20.4% less elapsed time, 35.2% fewer tool calls, 13.6% fewer model requests and 15.8% fewer prompt tokens** in this set. The cache fraction includes initial requests. First requests alone reused 80,195 tokens on 1.6.3 and 102,587 on RC5. Cache warmth, schema size, changing generation lengths and concurrent machine activity affect these numbers. Two missing reasoning counts prevent a complete reasoning comparison. Tool responses above 16,000 characters were clipped equally by the driver. Four stable replies reached that cap and no RC5 replies did.

Each entry below gives **seconds / tool calls**.

| Case | 1.6.3 A | 1.6.3 B | RC5 A | RC5 B |
| --- | ---: | ---: | ---: | ---: |
| `lid` | 14.57 / 1 | 10.63 / 1 | 8.93 / 1 | 10.15 / 1 |
| `typo_retry` | 9.96 / 3 | 10.55 / 3 | 7.85 / 2 | 7.61 / 2 |
| `shop` | 14.73 / 1 | 14.65 / 1 | 14.14 / 1 | 13.12 / 1 |
| `map_clear` | 16.66 / 3 | 10.38 / 3 | 13.34 / 2 | 11.80 / 2 |
| `edit` | 13.72 / 4 | 7.86 / 4 | 11.93 / 3 | 17.67 / 4 |
| `large_counts` | 39.81 / 7 | 33.62 / 7 | 28.79 / 4 | 22.68 / 4 |
| `resume` | 21.05 / 5 | 17.18 / 5 | 7.14 / 1 | 5.16 / 1 |
| `recover` | 13.73 / 3 | 7.64 / 3 | 13.90 / 3 | 10.27 / 3 |
| Total | 144.23 / 27 | 112.51 / 27 | 106.02 / 17 | 98.46 / 18 |

### What passed and what failed

- Both versions measured the lid at 5.2 mm, recovered the mistyped filename and returned IRIS-901, identified Birch at $30 delivered before tax and $3 per unit with Cedar shipping unknown, and linked the page and script to 4 × 7 = 28.
- Both preserved the original inputs. Each edit created exactly one verified copy and supplied its path. The small project changed the multiplier to 9 and heading to Scale. The retry changed only the footer to green after an intentionally ambiguous patch. Both versions recovered from that error and the missing filename without help.
- Both read the two estimator sources, revised once, checked the staged files and reported 19 and Freight. Both stable answers reported 120 staged files, 86 unchanged text files and 118 unchanged files overall. The fixture contained **120 text files plus 32 images**. RC5 correctly reported 152 staged, 2 changed, 118 unchanged text files, 32 unchanged images and 150 unchanged overall. The stable map and revision replies were both clipped in each pass. This experiment cannot separate the effect of truncation from the model's interpretation.
- Both retrieved the 0.73 mm per-side gap, missing caliper and hinge measurement. RC5 needed one call per pass. Stable needed five. RC5 also combined reads of related files. It took an extra file listing on the slower small edit in B.

### Conditions for repetition

Windows 11 Home, RTX 4070 Ti 12 GB, Muse-Glimmer-1.5-30B-Uncensored-IQ3_XXS in Unsloth Studio. Context 49,152, 53 GPU layers, one slot, q8_0 KV, native vision off, Auto speculation reporting ngram, medium effort, temperature 0.15, up to 2,048 tokens per request. No fixed seed or cache reset. Pass A ran RC5 then 1.6.3 in table order. Pass B reversed both orders. Other validation overlapped portions of the run. These results describe this sample on one machine.

Use [the RC5 driver](../tests/harness_live.py) against separate temporary copies of the two extracted payloads. Pass the copy with `--tree` and use `--stream --unseeded --cases lid typo_retry shop map_clear edit large_counts resume recover` for A. Reverse the case list for B. The driver uses the local inference API and each build's in-memory MCP server and tool definitions (21 versus 27), with isolated inputs. Check actions, originals, copies, paths and final answers separately. This measures API tasks. The following desktop checks have their own scope.

### Follow-up on variable small tasks

Two additional passes isolated the three variable cases. Same settings and version order, fresh copies, with the task order reversed in B. These 12 attempts are separate from the eight-task comparison above. Both versions passed 6/6 including the expected retries.

| Seconds / calls | 1.6.3 A | 1.6.3 B | RC5 A | RC5 B |
| --- | ---: | ---: | ---: | ---: |
| `edit` | 16.36 / 4 | 6.42 / 4 | 16.25 / 3 | 9.06 / 3 |
| `recover` | 13.36 / 3 | 8.08 / 3 | 13.20 / 3 | 11.13 / 3 |
| `map_clear` | 13.39 / 3 | 8.22 / 3 | 11.89 / 2 | 8.98 / 2 |
| Total | 43.11 / 10 | 22.72 / 10 | 41.34 / 8 | 29.17 / 8 |

RC5 made 16 tool calls against 20, but both made 22 model requests. Stable sometimes requested two tools together. RC5 took 70.51 s against 65.83 s, **7.1% longer**. It used 151,926 prompt tokens against 129,678, with nearly equal uncached totals (6,377 and 6,327). The initial prompt was 1,000 tokens longer on RC5 for each of these cases. Its tool replies totaled 13,932 characters against 11,196, and completions used 2,780 tokens against 3,082.

Generation time varied sharply. Stable generated 1,519 tokens in 38.9 s of reported prediction time in A and 1,563 in 19.3 s in B. RC5 generated 1,392 in 36.5 s and 1,388 in 24.8 s respectively. Inspect brief patch and revision receipts for repeated information next. Keep paths, error context, accurate counts and read-back evidence. Repeat under controlled load before changing defaults or claiming a small-task speedup.

## Windows tests and corrections

| Check | Observation |
| --- | --- |
| Release export | All 365 files in the GitHub export matched the tested build source. The executable contained 364 entries plus the release manifest. |
| Signed build and dependency installation | Build smoke passed. Extracted stable and RC5 installers both completed dependency-only setup. CAD, Node.js and Chromium checks passed. The 12 and 16 GB selection paths were exercised using simulated detection. |
| File updater | The busy helper blocked replacement without edits. The signed application updater exercised an update, repeated update, restore and a second full cycle on a disposable copy. Original and synthetic files were compared. |
| Graphical signed upgrade and restore | On this PC the signed launcher upgraded a disposable 1.6.3 installation with saved sample state. All 368 expected app files matched after upgrade and all 282 originals matched after restore. This copy deliberately had no matching registration. The launcher reported the unresolved discovery step and offered **Refresh 21 tools** when reopened. |
| Isolated Unsloth Studio lifecycle | Clean RC5 registration and restart returned 27 tools. Stable registration and restart returned 21. Two complete transitions from 21 to 27 and back to 21 passed on the same test account after the fix. Each check found a single matching registration and measured the lid at 5.2 mm through MCP. |
| Installed source upgrade | Encrypted pre-update snapshot verified. Fifteen release files updated. All five local customizations, the favorite, model settings and 241 protected files survived this update. All four source backups in this rollout were restored in reverse order on a copy. |
| Repeat launch | The installed setup worker found all 27 tools with the active model and existing dependencies. A second pass restricted the Python worker's DNS and socket connections to loopback. The existing backend, subprocesses and OS were outside this restriction. |
| Desktop approval | In the installed Unsloth Studio chat the operator approved staging. One receipt appeared. Project resume and a separate read confirmed its path and contents. The host saved a permission. Desktop Deny was skipped at the operator's request. The [earlier API decision tests](RC5-DEPLOYMENT.md) remain separate. |
| Stop and concurrency | Two overlapping MCP runs, once with a normal child and once with a detached child. The selected run stopped in 0.13 s and 0.22 s respectively. Its tracked child exited, remaining work was skipped and the peer completed. Arbitrary descendant processes remain unproven. |

### Earlier failures and scope

Restoring 1.6.3 files initially left **27 cached tools** in Unsloth Studio twice. Each restored health check failed until manual discovery recovered 21. Setup also accepted stale schemas on a source copy without an executable backup. The failing regression prompted a check of names and project schemas, with one refresh for stale discovery. The Windows launcher now finishes the file operation before starting the restored helper, verifies the existing registration and checks the actual tool set. Offline or missing registration can leave this step pending. A retry does not switch files again. Disabled connectors stay disabled. See [Windows recovery](SETUP.md#restoring-the-signed-test-app).

The isolated backend ran in a temporary application home with alternate loopback ports and a real authentication flow. The test supplied the loaded-model precondition to registration, adapted the legacy fixed bridge port in memory and reused installed CAD dependencies. A misplaced test CAD path failed on the first attempt. Correcting the fixture allowed the real tool check. A database handle also prevented temporary cleanup after an otherwise successful clean run. Collecting closed backend objects before removal fixed that failure. Repeated teardown passed with cleanup errors still visible. The isolated test used no second inference model. It exercised the registered backend separately from the graphical file replacement.

The desktop receipt used the preceding build's identical Workshop code. A background status still appeared busy after the human decision. Foreground inspection and independent retrieval confirmed completion. The elapsed interval included time waiting for the operator. It is excluded from model performance figures.

<details>
<summary>All 31 Windows suites passed on the tested source export, zero skipped</summary>

Reported whole seconds from the suite runner. A zero is a short completed test.

| Suite or command | Seconds |
| --- | ---: |
| `tests/verify_release.py` | 0 |
| `tests/harness_rc3.py` | 44 |
| `tests/harness_rc4.py` | 47 |
| `tests/harness_rc5.py` | 55 |
| `tests/learning_trial.py` | 12 |
| `tests/transfer_cases.py` | 11 |
| `tests/verification_recovery.py --self-test` | 9 |
| `tests/verification_recovery.py --self-test --missing-tool --reverse --seed 107` | 9 |
| `tests/harness_proof.py` | 11 |
| `tests/harness_hard.py --self-test` | 21 |
| `tests/source_update.py` | 1 |
| `tests/harness_v2.py` | 1 |
| `tests/harness_context.py` | 8 |
| `tests/harness_rag.py` | 6 |
| `tests/harness_vision.py` | 10 |
| `tests/harness_visual_checks.py` | 4 |
| `tests/harness_turn_savings.py` | 1 |
| `tests/harness_browser_stack.py` | 1 |
| `tests/harness_windows_audit.py` | 4 |
| `tests/harness_regression.py --browser` | 24 |
| `tests/windows_setup.py` | 0 |
| `tests/registration.py` | 2 |
| `tests/windows_restore.py` | 0 |
| `tests/check.py --browser` | 22 |
| `tests/browser_images.py` | 38 |
| `tests/harness_windows_visual.py` | 20 |
| `work/learning/check.py full` | 14 |
| `work/continuity/probe.py full` | 8 |
| `work/restore/roundtrip.py` | 16 |
| `work/deferral/scale.py --browser` | 11 |
| `tests/harness_stop.py` | 8 |

</details>

## Identifying the pilot and recovering

The local Windows x64 build is **2.0.0-rc.5**, file version **2.0.0.5**. Use hashes to distinguish it from earlier RC5 builds. The small-group ZIP contains the application, a first-run guide and its executable checksum. No executable, private configuration, signing material, raw chat or backup is part of the source publication.

| Artifact | SHA-256 |
| --- | --- |
| Glimmer-Workshop-2.0.0-rc.5-41ad89d-Windows-x64.zip | `1431cc79caf9be675f74047c106f60c1918e9f475f50eb2791b2ef8709b9388e` |
| Glimmer.exe | `a7e2cc61a7f6c2ff96e686f60eabceb8ddc0d509a189cdce7be3fdcbfa7be14c` |
| Embedded SHA256SUMS | `430593492135a2cc5b8f15bccc388e74988a74cb8ac5d02cd5abe93f605e7304` |

The expected self-signed identity, executable digest, signature integrity and one timestamp countersignature verified. Windows reported `UnknownError` for the untrusted root. No trust settings changed or keys were exported. Keep Windows protections enabled. Verify the source and hash before running a shared package. SmartScreen on another PC remains untested.

Keep the signed 1.6.3 download. Use the same RC5 download for [app restore and discovery](SETUP.md#restoring-the-signed-test-app). For [source installations](SETUP.md#update-a-source-installation) keep the source archives, saved favorite instructions and private settings. Restore source changes newest first and keep later projects. The executable cannot upgrade a source installation or replace a previous RC5 executable of the same version.

## Before promotion

1. On a fresh Windows profile, exercise signed setup with real prerequisite and model downloads, registration, an actual first chat and shortcut launch after reboot. Repeat with the network disconnected after setup.
2. Test a registered signed 1.6.3 installation through the full graphical upgrade and restore on that account. Verify tool discovery, favorite, user edits and project hashes together. Exercise desktop denial only with a willing operator in a separate test account.
3. Run the 16 GB IQ4_XS profile on a physical RTX 5070 Ti. Check trust prompts on a separate machine. Keep real accounts, keys, prompts and logs private.
4. Retain the [previous limits and hardware evidence](RC5-WINDOWS.md). This pilot adds no evidence for live Reddit OAuth, a new vision model or a different inference engine.
