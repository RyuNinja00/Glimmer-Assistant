# RC5 project verification on Windows · December 27, 2026

> Earlier RC5 measurements. For the current Windows download, use [Windows setup](SETUP.md). Check the [signed build and hashes](RC5-INSTALLER.md) before comparing packages.

**The final runtime passed 12/12 project cases, up from 9/12 on the previous RC5.** It recovered all three previous misses without losing a pass. In six controlled replays, it retried on the same folder and told the user which extra check had not run. Keep the existing model and settings. A passing suite establishes what ran on that copy. It does not establish that a separate command ran, or that every answer describes the remaining work correctly.

## Why verification failed

The starting point was [952c332](https://github.com/RyuNinja00/Glimmer-Assistant/commit/952c33287bff73df10ab2b57092493ae18e06047). The [earlier Windows report](RC5-WINDOWS.md) recorded intermittent failures. In a fresh comparison three of six code deliveries failed.

- Twice the assistant passed the project's tests, then tried an additional inline Python calculation. The experiment accepted only fixture unittest commands. Workshop correctly recorded that the extra command never started. The assistant returned the folder without a passing latest run.
- Once it made three copies, tested the first and named that first copy. The grader required delivery of the most recent copy.
- In a later run the model sometimes repeated an open goal when finishing a task. That could erase the plan and evidence just before the final receipt, even though the invoice total passed.

[fb95974](https://github.com/RyuNinja00/Glimmer-Assistant/commit/fb959744454fefa4adb530bc3a7087aac826d428) provides a same-folder retry for an observed standalone suite, points out a newer related stage and preserves evidence when closing an unchanged ordinary goal. It never automatically runs the suggestion. The [capability record](CAPABILITIES.md#rc5-recovery-after-an-additional-check--december-27-2026) covers eligibility, false positives and rollback. The old failed log remains available. No change to the model, instructions, tool list, approvals, content settings or ordinary command support was required.

## Full project comparisons

The same Windows PC and local Muse-Glimmer 1.5 30B Uncensored IQ3_XXS model ran via the Unsloth Studio API and real in-memory MCP. The profile used 49,152 context, 53 GPU layers, q8_0 cache, one slot, automatic speculation, medium effort, 0.15 temperature and 4,096 output tokens per request. These trials used isolated projects and learning records. They did not run through desktop chat.

Each run used the documented transfer driver, prompts and graders from 952c332, fixture seed 417, the same case order and the same additional local execution checks. The seed fixes the data only. Each of three changed requirements ran once with fresh learning and once with retained learning for each project. The tariff grader required original files intact, a failing run before the edit, a passing suite afterward, the right delivery and an independent check of 82 inputs. Freight required the correct total, a completed plan and a lesson using the current rule.

| Runtime | Passed | Fresh | Retained | Seconds | Model requests | Tool attempts | Test-only rejections |
|---|---:|---:|---:|---:|---:|---:|---:|
| 952c332 | 9/12 | 5/6 | 4/6 | 441.1 | 96 | 92 | 10 |
| Retry and newer-copy advice | 12/12 | 6/6 | 6/6 | 355.9 | 83 | 78 | 3 |
| fb95974 | 12/12 | 6/6 | 6/6 | 365.2 | 82 | 77 | 1 |
| Disclosure fix | 12/12 | 6/6 | 6/6 | 409.1 | 89 | 82 | 3 |
| fbbb343 | 12/12 | 6/6 | 6/6 | 393.9 | 91 | 86 | 2 |

The intermediate local export used tree `564f6359e5320db2b547645ce6ee20cc6fcd30f8`. Adding the closing-goal fix produced the third runtime. The disclosure fix used local tree `cbb4a52791fa4298af1eece3b7883eca0892c98d`. The [final runtime](https://github.com/RyuNinja00/Glimmer-Assistant/commit/fbbb34303a8b98ba291b8f93bc02e608bf7b7c36) also skips unnecessary scans of run history. Token counts are summed across requests. Cached tokens are included in prompt counts. The last column below counts characters of MCP text responses. Separate reasoning counts were incomplete.

| Runtime | Prompt | Cached | Completion | MCP characters |
|---|---:|---:|---:|---:|
| 952c332 | 773,345 | 739,365 | 17,851 | 68,803 |
| Intermediate | 645,606 | 615,987 | 14,814 | 60,640 |
| fb95974 | 631,914 | 602,825 | 14,144 | 60,245 |
| Disclosure fix | 703,570 | 670,648 | 15,592 | 70,177 |
| fbbb343 | 724,152 | 689,145 | 16,208 | 74,872 |

The experiment restricted execution to arithmetic fixture code, unchanged tests and specific unittest commands. Some attempts were rejected before invocation and others reached the runner as launch failures. Seven of ten baseline rejections reached the runner. Only one of three did in the intermediate run, which recovered on the same copy. In the third run the single rejection occurred before invocation. No failed launch reached the runner. The disclosure build encountered three launch failures and recovered from all three.

In fbbb343 the model attempted an extra command twice, once within a suite call and once in a separate call. Both launches failed and both recovered. Each of the six tariff cases ended with a single copy, a passing latest run and the correct folder named. All six freight cases passed. The [paired comparison](../tests/paired_hard.py) found one gain with fresh learning and two with retained learning. No losses or HTTP stops occurred in the final comparison.

Total elapsed time dropped 47.2 s (10.7%) from 952c332 to fbbb343. There were six fewer tool attempts. Prompt and completion totals dropped while tool text grew by 6,069 characters. The final run used 199.2 s for fresh learning and 194.7 s for retained learning. On the nine common passes the final runtime averaged 3.12 s less per fresh case and 0.20 s less per retained case. The preceding disclosure build averaged 0.24 s longer and 0.05 s longer on those same subsets. Varying model choices, failures, cache reuse and overlapping Windows tests all affect elapsed time. These samples do not establish a general speedup or a retained-learning advantage.

## Recovery with the failure held constant

The [replay](../tests/verification_recovery.py) prepares the history up to the failed additional command. The model then has to respond using the actual tool results. One case submits that command separately. The other submits it after the suite in the same call. Both require one unchanged stage, an explicitly named delivery, the full tariff grader and a clean final unittest run. Only recovery is timed. The replay limits subsequent calls to the exact suite on that folder and a few read and calculation tools. Those limits apply only to this test.

An initial local diagnostic at 15 units recovered one of two cases on 952c332. It missed the separate failure. With the first retry change both cases recovered in one call each. The public replay then tested different boundaries with reversed build and case order.

| Failed follow-up | 952c332 separate / together | fb95974 separate / together |
|---|---|---|
| Simulated, 7 units | Fail 13.4 s / Fail 12.4 s | Pass 11.0 s / Pass 12.1 s |
| Simulated, 9 units | Fail 12.2 s / Fail 24.8 s | Pass 13.1 s / Pass 12.8 s |
| Missing executable, 16 units | Pass 19.2 s / Pass 15.4 s | Pass 12.3 s / Pass 10.2 s |

At 7 and 9 units, all four revised cases reran the exact suite once and passed. None of the four baseline cases recovered. In the third pair at 16 units (seed 573), the normal command lookup could not locate the extra program. Both builds reran the suite once per case and passed. The baseline can recover without assistance under some conditions.

### What the model reported

Manual review of the four synthetic missing-program replies found that all accurately described the passing suite but omitted the earlier missing program. The automated grade alone could not detect this. The next revision keeps the failed log link on the exact retry, adds a reminder to describe the gap, and carries that information into task completion. It leaves the successful suite and the unperformed extra check distinct.

| Failed follow-up | Disclosure fix, separate / together | fbbb343, separate / together |
|---|---|---|
| Simulated, 7 units | Pass 11.3 s / Pass 13.4 s | Pass 14.5 s / Pass 12.3 s |
| Simulated, 9 units | Pass 14.6 s / Pass 13.6 s | Pass 13.2 s / Pass 12.8 s |
| Missing executable, 16 units | Pass 14.5 s / Pass 17.0 s | Pass 12.6 s / Pass 17.3 s |

Both builds passed all six controlled replays. Each took one tool call after the failure. I checked the synthetic final replies separately. All twelve mentioned that the extra check did not start and distinguished that from the passing suite. This small sample does not guarantee future disclosure. The synthetic user requested the suite. A task that explicitly requires both commands would still be incomplete.

The offline tests also exercise the ordinary inline Python calculation after grading. It starts and returns the right value for the boundary. A failed launch in the restricted trial does not imply a general failure of inline Python. For instructions, see [reproducing the replay](RC5.md#reproduce-an-unavailable-verification-step). Use a trusted disposable export with the developer dependencies and, for live runs, the expected local Unsloth Studio model.

## Cost of checking earlier runs

When the first disclosure fix was added, an ordinary passing suite on an existing staged copy looked through every run for a possible retry. With 4,800 disposable records, that lookup alone took 15.60 s the first time on this Windows PC. Its median including four repeats was 0.669 s. The same lookup also ran under the restricted development environment and took 21.61 s at first and 1.73 s median. These are deliberately crowded folders.

The optimized version uses the saved task's pending folders to decide when to check the real receipts. A stale hint cannot grant a pass or supply an arbitrary command. Two independent pending folders, a stale hint, clearing a hint and an ordinary pass with no scan are covered in the RC5 suite. A failed launch, real retry or explicit request for history can still have the cost of a scan.

We also timed complete MCP calls on previously tested staged copies. Each disposable profile contained the same two Python tests and new unrelated run records. Each measurement includes one first call followed by three repeats on that profile. The order of versions was reversed for the larger dataset.

| Added runs | Before, first | After, first | Before, repeat median | After, repeat median |
|---|---:|---:|---:|---:|
| 1,000 | 4.735 s | 0.218 s | 0.380 s | 0.201 s |
| 4,800 | 17.721 s | 0.273 s | 0.929 s | 0.230 s |

All 16 calls passed and matched their manifests. Instrumentation counted four scans per profile before and zero afterward. The absolute times include Windows file handling and concurrent activity. These timings measure the ordinary test operation only.

## Validation and upgrade

| Check | Result |
|---|---|
| Initial retry fix | RC4, RC5, transfer and proof tests passed. |
| Intermediate export | 27/27 offline Windows suites passed. |
| fb95974 | 28/28 [Windows suites](../tests/run_all.py) then in the runner passed, including the recovery replay, Chromium, CAD, continuity, learning, rollback and large-project tests. |
| Later test-only changes | Added real missing-tool replay and ordinary Python positive control. Both replay modes, manifest, RC5, transfer, proof and hard self-tests passed. The expanded runner now lists 29 entries. |
| Disclosure fix and fbbb343 | Each passed 29/29 Windows suites with no skipped suites, including both recovery modes. |
| MCP and registration | The intermediate, fb95974, disclosure and fbbb343 exports passed failed-read recovery with all three 27-tool catalogs and authenticated discovery twice on a temporary Unsloth Studio profile. Temporary profiles were removed. |
| Upgrade and rollback | From disposable copies of 36db0a2, fb95974 updated 81 files and each later application export updated 82. All 13 synthetic customizations survived each time. Repeat update made no changes. Backups excluded private fixtures. Restore matched all original files byte for byte. |
| Windows smoke installer | The fb95974, disclosure and fbbb343 exports passed form, GPU selection, conflict, extraction, retry, preserved search override, Chromium, project memory and sample CAD checks. The smoke installer skips registration. |
| Published code | GitHub's fb95974 and 510a907 archives each matched all 361 expected files. The fbbb343 archive matched all 362 files including the source manifest. Only `project_run.py` and `project_tasks.py` changed under `outputs` since 952c332. Later documentation has its own manifest. |
| Owner's installation | After the trials, the checked runtime files still matched 36db0a2. The tracked settings, instructions, Inbox and Results hashes were unchanged. The same Unsloth Studio favorite and 30B profile were present. The installed helper probe reported inactive during the final check. |

## Decision

Keep RC5 on the development branch. The older signed build at 9c2f616 lacks this fix. The owner's installed copy and stable 1.6.3 release stayed in place. To undo a source installation update use the [matching updater and backup](SETUP.md#update-a-source-installation). Preserve learning separately as described in [RC5 recovery](RC5.md#limits-and-recovery).

Next, repeat with unfamiliar multi-step build systems and a deliberately required second check. Test the revised code with a real desktop approval, denial and cancellation, then rebuild and validate the exact signed payload before a clean Windows install, app-to-app upgrade, recovery and testing on 16 GB hardware. The [earlier desktop and hardware evidence](RC5-WINDOWS.md) applies to its recorded build.
