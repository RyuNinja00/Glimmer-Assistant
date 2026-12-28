# RC5 small-task investigation · December 27, 2026

> Earlier RC5 measurements. For the current Windows download, use [Windows setup](SETUP.md). Check the [signed build and hashes](RC5-INSTALLER.md) before comparing packages.

**Keep RC5 in a limited Windows pilot.** The new build fixes learning database recovery and incorrect deletion counts. It cuts first-use work and reduces tool output. Model generation dominated overall time. Neither the short workload nor the broader trial established a consistent end-to-end speedup. Medium remains the general reasoning preference.

The seven comparisons below contain **104 live API task attempts** across stable, the earlier pilot, an intermediate experiment and the selected build. They produced 64 verified single-copy edits, 28 intentional tool errors followed by successful recovery, and no unplanned tool errors. All attempts finished with the expected outcomes on these fixtures. These repeated examples are a regression check. They do not measure the success rate on unseen assignments.

## How the comparison worked

The [previous pilot](RC5-PILOT.md) is the installed RC5 at [41ad89d](https://github.com/RyuNinja00/Glimmer-Assistant/tree/41ad89d75c59b75596a0c7adbf0a86cbbb4a3f60). The new signed package uses [fc0b300](https://github.com/RyuNinja00/Glimmer-Assistant/tree/fc0b300f418854c36e05d5efbcba41c91d377264). Stable is the signed 1.6.3 payload. Each run used a private copy of that build's Workshop, its actual MCP catalog and fresh temporary project folders. No chat history, production inputs, personal learning data or external offers went to the test model.

The Windows machine ran Muse-Glimmer-1.5-30B-Uncensored-IQ3_XXS on a 12 GB RTX 4070 Ti, 49,152 context, 53 GPU layers, q8_0 KV, one slot, native vision off and automatic n-gram speculation. The [synthetic driver](../tests/harness_live.py) sent streaming Unsloth Studio API requests without a seed, with temperature 0.15, medium effort unless specified and 2,048 maximum tokens per request. Private copies used an in-memory MCP transport. No desktop chat timings are included.

For reproduction pass `--tree` with an extracted copy, `--stream --unseeded` and `--cases edit recover map_clear`. Run A then B, reverse both the build and case order for the second pass. Check stopped answers, actual calls, requested reads, counts and the reported copy path separately. File verification alone can miss a bad answer. The two deliberate errors are an initial ambiguous replacement in `recover` and a misspelled filename in `typo_retry`. The separate `delete_counts` case leaves a text file and an image after deleting two text files. It checks the manifest, retained bytes, removed paths and original inputs. Keep raw reports private.

### What took time

Each pair below covers two passes per build. Durations are summed seconds. Tool time includes MCP dispatch and local learning. Generation uses the provider's prediction time. Wall time also includes prompt processing, HTTP and client work. Prompt totals include reused prefixes. Uncached is prompt tokens minus reported cached tokens. Characters count full tool results before the driver's 16,000-character per-reply limit.

| Build and comparison | Tasks | Wall | Generation | Tools | Requests | Calls | Reply chars | Prompt | Uncached | Completion |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Original stable 1.6.3 | 6 | 37.59 | 30.91 | 0.19 | 22 | 20 | 11,196 | 129,682 | 5,787 | 3,102 |
| Pilot RC5, initial control | 6 | 39.18 | 30.46 | 1.35 | 22 | 16 | 13,932 | 152,002 | 6,396 | 2,701 |
| Pilot RC5, first comparison | 6 | 32.84 | 24.31 | 1.34 | 22 | 16 | 13,932 | 151,977 | 6,372 | 2,750 |
| Experimental extra option | 6 | 43.63 | 32.31 | 0.61 | 22 | 16 | 12,028 | 151,113 | 12,100 | 2,839 |
| Pilot RC5, with deletions | 8 | 101.10 | 88.20 | 1.81 | 32 | 26 | 20,174 | 224,138 | 9,591 | 4,377 |
| Experimental extra option, with deletions | 8 | 117.20 | 106.43 | 0.88 | 30 | 24 | 16,812 | 207,308 | 8,281 | 4,401 |
| Pilot RC5, unchanged catalog comparison | 6 | 35.35 | 26.54 | 1.38 | 22 | 16 | 13,932 | 151,967 | 6,424 | 2,652 |
| Selected RC5, unchanged catalog | 6 | 36.77 | 28.80 | 0.61 | 22 | 16 | 12,290 | 151,042 | 5,816 | 2,675 |

1. Repeating the earlier small tasks reproduced a smaller slowdown against stable, 39.18 s against 37.59 s. Both made 22 model requests. Stable sometimes asked for two reads at once. Fewer tool calls alone did not save a generation turn.
2. The first experiment added a `full` option to `patch_copy` and condensed replies. Its first request reused zero tokens. The pilot started with 6,456 cached. That gave the experiment a cold start penalty. A further comparison with warm prefixes and the deletion task also varied widely. The pilot made an extra project map call after each deletion. Both answers were correct despite incorrect counts in the pilot's tool response.
3. The selected version keeps the pilot's 27 tool definitions. It keeps single-file patch fields and removes repeated checks and hashes only in default small project revision replies. The [compatibility notes](PROJECT-CONTEXT.md) explain how to request duplicate fields. The unchanged-catalog trial reduced returned characters by 11.8% and tool time by 0.77 s. Model generation took 2.26 s longer. Total time went up 4.0% in this pair.

The amount of reusable draft text varied. For example, in the first experimental comparison, two pilot blocks generated 1,435 and 1,315 tokens, with 1,011 and 986 accepted draft tokens reported. In the following warm comparison, the last pilot block generated 2,144 tokens with only 157 accepted reported. Some requests lacked draft counters. Compare reported subsets and avoid treating missing counters as zero. The driver now exposes timing components, counts of reporting requests and generated tokens per second. Repeating familiar prompts can favor speculative reuse.

Across 88 medium-effort trials in these and the broader comparisons, 247 of 311 requests reported accepted drafts. In the 112 requests where accepted drafts made up at least half of generated tokens, the measured rate was 132 tokens/s (14,509 tokens in 109.91 s of prediction). The other 135 with counters averaged 43.7 tokens/s (18,538 in 424.31 s). This is a descriptive split chosen after seeing the traces. Repeated prompts, response content and generation length also differ. The results support tracking both speculative reuse and prompt reuse when a chat feels slow.

Under at least 90% GPU utilization the unchanged-catalog comparison sampled 2,790–2,820 MHz, 55–69 °C and 11,598–11,629 MiB used. There was no sustained clock drop visible in those one-second samples. They cannot isolate every competing process. The first broader comparison also overlapped Windows validation. These observations do not establish a general change in inference speed or justify a model reload, a smaller context or new speculation settings.

### Two broader passes with the signed builds

Both versions completed **18/18** tasks in this comparison. Pass A ran the new build first. Pass B ran the pilot first and reversed the task order. Each cell gives seconds / calls. Each build made exactly one verified copy for every requested revision or patch, preserving the source. Both recovered the two expected errors in each pass without operator intervention.

| Case | Pilot A | Pilot B | New A | New B |
| --- | ---: | ---: | ---: | ---: |
| `lid` | 9.00 / 1 | 8.55 / 1 | 9.35 / 1 | 8.46 / 1 |
| `typo_retry` | 7.50 / 2 | 6.87 / 2 | 7.08 / 2 | 6.97 / 2 |
| `shop` | 12.76 / 1 | 11.51 / 1 | 13.42 / 1 | 11.35 / 1 |
| `map_clear` | 12.43 / 2 | 10.60 / 2 | 5.64 / 2 | 11.11 / 2 |
| `edit` | 11.48 / 3 | 16.36 / 3 | 7.31 / 3 | 12.70 / 3 |
| `large_counts` | 27.43 / 4 | 27.10 / 4 | 26.14 / 4 | 26.83 / 4 |
| `resume` | 6.64 / 1 | 6.48 / 1 | 5.35 / 1 | 5.20 / 1 |
| `recover` | 13.42 / 3 | 12.73 / 3 | 13.05 / 3 | 13.04 / 3 |
| `delete_counts` | 18.47 / 4 | 15.42 / 4 | 17.08 / 4 | 27.21 / 5 |
| Total | 119.13 / 21 | 115.62 / 21 | 104.42 / 21 | 122.87 / 22 |

| Both passes | Pilot | New signed RC5 |
| --- | ---: | ---: |
| Total seconds | 234.75 | 227.29 |
| Generation seconds | 197.40 | 192.63 |
| Prompt processing seconds | 18.55 | 17.41 |
| Tool seconds | 13.12 | 11.55 |
| Model requests | 58 | 59 |
| Tool calls | 42 | 43 |
| Tool response characters | 56,920 | 54,819 |
| Prompt tokens | 419,026 | 423,898 |
| Uncached prompt tokens | 22,830 | 21,387 |
| Completion tokens | 7,895 | 8,053 |

The new build was 14.71 seconds faster on A and 7.25 seconds slower on B. The combined gain of 3.2% is smaller than the observed variation. In B the new build made an extra map request to verify the deletion. This was useful confirmation and cost another turn. It explains why the total prompt count rose even with smaller tool results.

Verified outcomes included a 5.2 mm lid, IRIS-901 after the misspelled lookup, Birch at $30 and $3 per unit with Cedar's shipping unresolved, a button producing 28, a Scale heading and multiplier 9, and an unchanged blue header with a green footer. The large project staged 152 files including 32 images, with only two edits and 150 files unchanged. Both values were read back. The saved gap, blocker and next action matched the synthetic notes. Deletion answers named the two requested files and counted both retained files. The underlying pilot deletion-count defect remained reproducible in direct tests even when the final answer was correct.

### Fresh and repeat MCP reads

For each signed build, 40 fresh SQLite stores received the same four reads through the MCP client. Each store reported four successful calls and passed its integrity check. The first result includes schema creation. The remaining 120 reads per build measure reuse. Two 20-store blocks per build ran in opposite orders.

| Median time per read | Earlier pilot | New signed RC5 |
| --- | ---: | ---: |
| First call, new database | 148.35 ms | 37.70 ms |
| Repeated calls | 16.60 ms | 16.74 ms |

An earlier experiment before the restore identity fix measured 154.51 → 38.14 ms on first use and 17.02 → 17.07 ms on repeat reads. Creating the schema in one transaction consistently saved about 0.11 s on first use. Existing installations already have this database. Because the live driver isolates every task, it pays that startup cost more often than a desktop user would.

### Reasoning effort on the same signed build

Four cases ran in the order `map_clear edit recover delete_counts`, first low then medium. Both the effort and task order were reversed in the second pass. The API request supplied the effort. Saved settings were unchanged.

| Requested effort | Correct | A | B | Total | Generated tokens | Reported reasoning tokens |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Low | 8/8 | 49.53 s | 47.79 s | 97.32 s | 3,345 | 562 |
| Medium | 8/8 | 54.73 s | 49.57 s | 104.30 s | 4,204 | 1,183 |

Both issued 30 requests and 24 calls, returned 16,958 tool characters and spent 0.87 s executing tools. Low used 20.4% fewer completion tokens and finished 6.7% sooner. Low started with zero cached tokens in A. Medium started with 5,929. This is a small repeatable benefit for these routine tasks under these conditions. It says little about difficult engineering, debugging or multi-step planning. Leave medium as the general preference and treat low as an option for simple work.

## Windows and release evidence

| Check | Outcome |
| --- | --- |
| Earlier defects reproduced | The interruption test found committed partial tables. Replacing a live database with an older copy produced a missing evidence column. The mixed edit and deletion test returned an incorrect unchanged total. All three regressions passed after correction. |
| Windows suite runner | All 31 selected suites passed on the exported tree, including registration, recovery, stop, Chromium and CAD checks. No suites skipped. |
| Signed executable | Payload matched all 365 protected entries plus SHA256SUMS. The expected local signing identity, PE digest, embedded signature and one timestamp countersignature verified. The root remains untrusted on Windows (Authenticode reported `UnknownError`). No certificate was installed or exported. |
| Tool inventory | All 27 handlers passed over MCP with full, short and revised descriptions, including failed reads and recovery. External provider responses were fixtures in this check. |
| Installer smoke | Form, simulated card selection, conflicts, extraction, retry and dependency setup passed, including Chromium, project memory and a sample CAD build. This smoke mode skips registration. |
| Isolated registration | Clean RC5 registration and restart returned 27 tools. Two signed 1.6.3 → RC5 → 1.6.3 cycles returned 21 → 27 → 21 each time with one registration and a preserved favorite. CAD measured the lid at 5.2 mm throughout. The separate API tests found no duplicate registration. |
| Authenticated HTTP MCP | On both clean launches and both upgrades, the disposable backend handled a batch read, ambiguous patch, line-scoped retry and a revision that edited one file, deleted another and kept an image. Staged bytes, manifest, counts and originals passed. Temporary homes closed and were removed. |
| Customized source rehearsal | The first disposable copy lacked the registration marker and the updater correctly declined. With a synthetic marker and representative projects the updater changed 13 files, kept all five existing customizations and left settings intact. Repeating the update made no changes. Rollback restored the earlier files and preserved an item added later. The real installed source, assistant, preferences and tool permissions were compared without replacing them. |

The isolated registration trial used private loopback ports, the actual backend and authenticated requests, a fixture for the loaded-model prerequisite, and the existing CAD environment. It supplied the stable helper's port in memory. The live model comparison ran separately. The [previous pilot's graphical installer and desktop approval](RC5-PILOT.md) apply to the previous build. The new results do not establish complete first use on another Windows account.

<details>
<summary>Windows suites on the exported candidate, elapsed whole seconds</summary>

| Suite | Seconds |
| --- | ---: |
| `tests/verify_release.py` | 0 |
| `tests/harness_rc3.py` | 36 |
| `tests/harness_rc4.py` | 35 |
| `tests/harness_rc5.py` | 44 |
| `tests/learning_trial.py` | 11 |
| `tests/transfer_cases.py` | 12 |
| `tests/verification_recovery.py --self-test` | 8 |
| `tests/verification_recovery.py --self-test --missing-tool --reverse --seed 107` | 8 |
| `tests/harness_proof.py` | 8 |
| `tests/harness_hard.py --self-test` | 18 |
| `tests/source_update.py` | 1 |
| `tests/harness_v2.py` | 1 |
| `tests/harness_context.py` | 9 |
| `tests/harness_rag.py` | 6 |
| `tests/harness_vision.py` | 10 |
| `tests/harness_visual_checks.py` | 4 |
| `tests/harness_turn_savings.py` | 1 |
| `tests/harness_browser_stack.py` | 1 |
| `tests/harness_windows_audit.py` | 4 |
| `tests/harness_regression.py --browser` | 23 |
| `tests/windows_setup.py` | 0 |
| `tests/registration.py` | 2 |
| `tests/windows_restore.py` | 0 |
| `tests/check.py --browser` | 22 |
| `tests/browser_images.py` | 37 |
| `tests/harness_windows_visual.py` | 19 |
| `work/learning/check.py full` | 12 |
| `work/continuity/probe.py full` | 8 |
| `work/restore/roundtrip.py` | 14 |
| `work/deferral/scale.py --browser` | 10 |
| `tests/harness_stop.py` | 8 |

</details>

### Package identification

The self-signed x64 application still reports 2.0.0.5. Identify it by hash and [source commit fc0b300](https://github.com/RyuNinja00/Glimmer-Assistant/tree/fc0b300f418854c36e05d5efbcba41c91d377264). The local package contains just Glimmer.exe, START HERE.txt and SHA256SUMS.txt. The repository contains source and verification evidence only.

| Artifact | SHA-256 |
| --- | --- |
| Glimmer-Workshop-2.0.0-rc.5-fc0b300-Windows-x64.zip | `fa584c390981a18cfcb4f39965e9220460199c1a7de7cec2c0f44f31d511f6bd` |
| Glimmer.exe | `1fe95a3affe41d784357ea6a5f9c3055bfeae544b54d9e812620d1f400c57595` |
| Embedded SHA256SUMS | `09bd8b34882917b0c9adc13b61f7aebbbdef72dfe346e2a998921e3cdb343aa0` |

Keep the prior package. Follow the matching [signed application recovery](SETUP.md#restoring-the-signed-test-app) or [source rollback](SETUP.md#update-a-source-installation) instructions. Existing RC5 executable installations cannot use the 1.6.3 updater to move between same-version builds. Keep Windows protections enabled.

Before a wider release, test real prerequisite and model downloads on a fresh Windows profile, a registered graphical upgrade and restore in that profile, a cold shortcut launch after reboot, disconnected operation and a physical 16 GB RTX 5070 Ti. Check trust warnings on another PC. Desktop Deny remains intentionally untested on the owner's installation. The [earlier limitations](RC5-PILOT.md#before-promotion) still apply.
