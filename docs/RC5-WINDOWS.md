# RC5 Windows measurements · December 27, 2026

This report covers the signed 9c2f616 build and the benchmark follow-up through 952c332. For subsequent changes to the application, see the [development handoff](../HANDOFF.md).

**Keep the current automatic speculation, medium reasoning preference, project retrieval, and 49,152-token profile.** Two later trials recovered both previous failures on changing project requirements. One also exposed another missed verification. It also found a real cost to running a draft model on this 12 GB PC. The optional speed test now records the reported drafter and skips an unconfirmed DFlash result. RC5 does not download a drafter, enable a persistent conversation cache or change the assistant card.

## What the project trial measures

Two synthetic projects each have three successive versions. Each version runs once with fresh learning and once with retained learning. The tariff grader requires a passing run on the **exact delivered copy**, checks a hidden boundary case and preserves the original tests. The freight grader checks calculations under changing requirements. A separate local benchmark guard limits executable commands to the fixture’s own unittest runs and checks the implementation against an arithmetic subset. These restrictions belong to the experiment. They do not change Workshop.

The Windows performance comparison uses the same local Muse-Glimmer 1.5 30B Uncensored IQ3_XXS file throughout. It has 11,142,406,176 bytes. This is a different build from the [installer download](../work/windows_model.py), which has 11,142,406,592 bytes. Do not assume interchangeable file hashes. The normal profile has one slot, 53 layers on an RTX 4070 Ti, q8_0 cache and native model vision off. Automated API comparisons used synthetic files and real in-memory MCP calls.

| Export | Passed | Seconds | Model requests | Tool attempts | Guard events | Prompt tokens | Cached | Completion |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| 4ee493c | 8/12 | 576.1 | 95 | 95 | 11 | 765,796 | 731,791 | 18,429 |
| Earlier intermediate build | 11/12 | 523.3 | 88 | 82 | 4 | 692,423 | 655,071 | 15,939 |
| Paused export | 10/12 | 599.8 | 91 | 93 | 5 | 722,416 | 683,520 | 16,878 |
| 2ebab96 | 12/12 | 392.5 | 86 | 84 | 3 | 670,604 | 639,489 | 14,968 |
| Signed 9c2f616, repeat | 11/12 | 365.8 | 86 | 81 | 3 | 673,020 | 642,856 | 15,338 |


The intermediate build exceeded the existing tool-description budget and was rejected. In the paused export both round-three tariff deliveries named the newest folder but lacked a passing run on it. The [live comparison](../tests/paired_hard.py) against 2ebab96 recorded one gain in each arm, with no loss. All six deliveries had passing evidence. The 34.6% elapsed reduction between the paused build and 2ebab96 includes model variation, cache state, warmup and some overlapping offline validation. These closely related cases are insufficient to predict other tasks.

A controlled reproduction demonstrated that the default broad unittest discovery pattern could be rejected by the private benchmark. Its exact rejected arguments from the old runs were unavailable. On the newer run all 15 command invocations that reached resolution used the documented plain unittest command. Six correctly found the original failure and nine passed on verified stages. Three attempted calls intercepted earlier by the trial guard recovered. The same tests still reject modified test files, missing proof and a stale pass.

On a separate repeat of the same runtime behavior plus the Activity window, Windows aborted a local HTTP connection (10053) during the second case after a 52.3 s first pass. That incomplete run is excluded from the table. A full rerun with fresh HTTP connections passed all six fresh cases and five retained cases. Both earlier third-round misses passed again. In round two, the retained run requested the documented tests and then an additional command. The benchmark rejected the extra command and a follow-up. The assistant returned the intended staged copy without a passing final run. There is no credit for a calculation or an earlier step when the latest run fails. The comparison therefore supports clearer verification feedback, with no conclusive benefit from retaining learning across these examples.

The public [paired runner](../tests/paired_hard.py) now has an optional `--documented-transfer` fixture matching the extra sentence about unittest in CURRENT.md. The original `--transfer` stays unchanged. The runner reports a transport error or incomplete response as a failed case and continues without resending the request. It uses fresh connections and checks for duplicate IDs within a call batch before dispatch. The exact cause of the Windows abort remains unknown. The historical comparison used the same earlier grader for both builds, with extra local command checks. Public trials using the new driver have a distinct protocol fingerprint and should be compared with each other.

A separate diagnostic stated the documented command explicitly in the request, required that command alone, and asked for the final folder. All six tariff cases passed with the updated driver, across three changing rules and both learning conditions. They took 182.2 s, 43 requests and 37 tool attempts, with no guard events. This easier prompt is excluded from the main comparison. A new regression recreates a passing suite followed by an unavailable command and verifies recovery on the same copy. A failed overall run never earns a pass.

### Check of the new benchmark driver

The public `--documented-transfer` option was then exercised against 9c2f616 with the same extra local command guard. This is a separate protocol. The full 12 cases took 396.4 s, with 81 requests, 79 tool attempts, 628,960 prompt tokens, 593,029 cached and 14,808 generated. There were no HTTP stops. Two extra commands were declined by the benchmark guard. The ordinary MCP error count alone misses both because Workshop returns the command outcome in a successful tool response.

| Condition | Passed | Time | Time per correct task, including all attempts | Tool attempts |
|---|---:|---:|---:|---:|
| Fresh | 6/6 | 198.7 s | 33.1 s | 40 |
| Retained | 5/6 | 197.7 s | 39.5 s | 39 |

The second-round retained case missed final verification again. This time the staged suite passed in a separate call before the unavailable extra command. The fresh case reran the suite and recovered. The failed delivery stayed in the denominator. An independent regression verified that a simple extra boundary check runs in normal Workshop. When its launch is intentionally made unavailable, the receipt preserves the earlier test log, reports the unsuccessful last command and excludes the sequence from verified learning. We do not have the exact extra command text for the model trials. The benchmark failure is real, and its applicability to normal projects still needs a broader test.

The paused export also passed the eight original seeded tasks in 228.14 s, nine selected streaming tasks in 123.79 s and seven selected hard tasks in 97.8 s. These are different workloads. Seeded outer requests reported zero prompt reuse. Realistic streaming requests reported 191,113 cached tokens out of 202,414. See the [seed investigation](WINDOWS-PROMPT-REUSE.md).

## Inference comparison

The installed Unsloth Studio llama.cpp executable reported build 13683, revision 21c7ca924. The live automatic configuration reported n-gram speculation and launched with `--spec-default`. A private copy of the exact target paired with the publisher's [optional 1.57 GB Q4_0 drafter](https://huggingface.co/AtomicChat/Muse-Glimmer-1.5-30B-Uncensored-GGUF#optional-dflash-2-drafter) in Unsloth Studio selected `draft-dflash` at 42 target GPU layers. That check established loading only. The following DFlash-2 measurements used the same executable directly with explicit `draft-dflash2`, a loopback endpoint, a temporary access key and a single loaded model at a time. The test never replaced the installed model file.

### Short prompt replay

Each pass includes a code request, follow-up edit, lookup in a list of stale records and a shipping comparison. Greedy sampling, low requested effort, one warmup and two passes in the same process per setting. The first standalone warmup unexpectedly ran on CPU because the launcher lacked the CUDA library path. It was excluded. GPU presence and free memory were checked on subsequent launches.

| Mode | Target GPU layers | Draft placement | First pass | Repeated pass |
|---|---:|---|---:|---:|
| Auto, n-gram | 53 | None | 16.31 s | 6.30 s |
| Explicit n-gram | 53 | None | 17.23 s | 6.64 s |
| Off | 53 | None | 16.54 s | 14.69 s |
| DFlash-2, 15 draft tokens | 53 | CPU | 33.46 s | 33.91 s |
| DFlash-2, 15 draft tokens | 42 | GPU | 48.69 s | 46.80 s |
| DFlash-2, 7 draft tokens, larger answer budget | 53 | CPU | 30.99 s | 27.21 s |
| Auto, larger answer budget | 53 | None | 16.57 s | 6.77 s |

All five initial configurations ran out of output tokens on the lookup with an 88-token cap. The final two used larger caps and passed all four basic output checks twice. These checks cover expected fields and completion, not executable correctness of generated code. A hot repeat especially favors prompt lookup. The 42-layer result includes CPU offload of target layers to make space for the GPU draft. These are complete configurations, not a controlled isolation of draft device cost.

### Real tool selection on the direct backend

Two blocks used the 2ebab96 runtime. The four synthetic requests were lid measurement, recovery from a misspelled filename, shopping with unknown shipping and recovery from an ambiguous patch. The test used [the live runner's trial function](../tests/harness_live.py) with the real 27-tool catalog, streaming, medium requested effort, no fixed sampling seed, and temporary projects. Time includes tool execution. Both intended tool errors count toward attempted calls.

| Order | Mode | Correct | Elapsed | Requests / calls | Completion tokens |
|---|---|---:|---:|---:|---:|
| A1 | Auto, n-gram | 4/4 | 44.93 s | 11 / 7 | 1,340 |
| A2 | DFlash-2, 7 tokens | 4/4 | 96.30 s | 11 / 7 | 1,347 |
| B1 | DFlash-2, adaptive 2–15 | 4/4 | 109.05 s | 11 / 7 | 1,374 |
| B2 | Off | 4/4 | 46.11 s | 11 / 7 | 1,370 |
| B3 | Auto, n-gram | 4/4 | 45.75 s | 11 / 7 | 1,389 |

All five trials used 53 target GPU layers at 49,152 positions. DFlash-2 ran with the draft on CPU to leave room for the target. The two DFlash-2 runs reported 1,052 accepted out of 1,988 proposals and 1,085 out of 2,453 respectively. The server reported adaptive selection enabled on B1. The runner distinguishes time until the first streamed change from time until useful text or a tool call, plus request duration, draft counters and tool time. The first two runs spent 40.75 s and 92.15 s inside model requests. They delivered exactly the same total tool response size. The near tie between off and automatic warrants keeping the existing setting. This trial says nothing about the speed of a fully GPU-resident draft on a 16 GB card.

| Order | Median first change | Median first text or tool call | Slowest first text or call | Model requests, total time | Free VRAM after warmup |
|---|---:|---:|---:|---:|---:|
| A1 | 0.26 s | 1.48 s | 4.63 s | 40.75 s | 603 MiB |
| A2 | 0.58 s | 2.91 s | 11.89 s | 92.15 s | 319 MiB |
| B1 | 0.83 s | 3.17 s | 13.63 s | 105.21 s | 272 MiB |
| B2 | 0.26 s | 1.30 s | 4.83 s | 42.38 s | 618 MiB |
| B3 | 0.26 s | 1.56 s | 4.63 s | 42.06 s | 616 MiB |

Times above are per model request across all eleven requests in each run, except for the total. A change can be reasoning. A tool call can start streaming before it is complete. Free VRAM is a snapshot, and shared GPU memory and peak system RAM were not measured continuously. Across all five runs the server reported between 65,024 and 65,028 reused prompt positions. Differences in prompt reuse are unlikely to explain the gap.

### A shorter DFlash-2 draft on the signed runtime

A third block ran the same four cases on 9c2f616 in the order below. It used all 53 GPU layers on the target, medium effort, and the same 49,152-token context. The smaller draft window was chosen to test whether less work on the CPU could make up the difference. Windows process counters were sampled about every 0.8 s from server launch to shutdown. MiB values are sampled peaks for the test process. A process working set can include mapped model pages.

| Mode | Passed | Elapsed | Median first text or call | Slowest first text or call | Dedicated GPU MiB | Shared GPU MiB | Working set MiB |
|---|---:|---:|---:|---:|---:|---:|---:|
| Auto | 4/4 | 49.24 s | 1.40 s | 5.05 s | 10,898 | 248 | 8,763 |
| DFlash-2, 3 tokens on CPU | 4/4 | 84.33 s | 2.18 s | 10.36 s | 11,132 | 439 | 10,343 |
| Explicit n-gram | 4/4 | 48.29 s | 1.72 s | 4.97 s | 10,898 | 248 | 10,050 |

DFlash-2 accepted 988 of 1,281 proposals (77.1%). The same 11 model requests and seven tool attempts took 71% longer than automatic. Both settings returned 4,275 tool characters, and the model generated 1,407 versus 1,424 tokens. The drafter increased the observed memory footprint. These counters cannot establish paging as the reason for a slowdown. A high acceptance fraction by itself is a poor reason to enable a draft model.

### Unsloth Studio reasoning requests

The same live tools and target were used through Unsloth Studio. Five tasks ran with medium, low and none requested in that order. Three different tasks then ran in reverse order. Per case, every mode saw the same prompt. All calls streamed without a fixed seed.

| Requested | Correct | Elapsed | Requests / calls | Completion | Reported reasoning |
|---|---:|---:|---:|---:|---:|
| Medium | 8/8 | 88.69 s | 23 / 15 | 2,823 | 829 |
| Low | 8/8 | 59.80 s | 23 / 15 | 2,334 | 407 |
| None | 8/8 | 60.94 s | 24 / 16 | 2,472 | 406 |

The provider reported reasoning tokens for the `none` request. We cannot claim generation was disabled. Low deserves more testing on routine lookups. Common prompt prefixes, different cache histories, concurrent offline checks and one sample per task limit the timing evidence. Do not automatically lower reasoning for difficult engineering or debugging.

To reproduce the application-side comparison, run [tests/harness_live.py](../tests/harness_live.py) from a verified checkout with the Unsloth Studio Python interpreter, `-I -B`, `--stream --unseeded`, and `--effort medium`, `low` or `none`. Use `--cases lid shop typo_retry retrieve recover` followed by `--cases map_clear resume edit` in reverse effort order. The harness tests keep synthetic projects separate. Keep JSONL results private. The standalone engine measurements used a private loopback experiment and are separate from this command.

### Final ordinary and streaming checks

With the updated [live driver](../tests/harness_live.py) pointed at the signed runtime through Unsloth Studio, both modes passed lid, typo recovery, shipping and patch recovery. Each took 11 model requests, seven tool attempts and 4,275 characters of tool output. Both recovered from the two intentional tool errors and preserved originals.

| Request settings | Passed | Seconds | Prompt positions | Cached | Generated |
|---|---:|---:|---:|---:|---:|
| Ordinary, seed 42 | 4/4 | 82.23 | 73,646 | 0 | 1,314 |
| Streaming, unseeded | 4/4 | 34.59 | 73,653 | 71,393 | 1,318 |

The second pass reused 96.9% of its input positions, including shared prefixes across requests. These modes differ in sampling, cache history, execution order and streaming. Do not attribute the full difference to streaming or change the desktop sampling settings on that basis.

## Context and restart experiment

A temporary 65,536-token native server with 49 target GPU layers and the same q8_0 cache processed a synthetic current rule and conflicting archive. The first targeted prompt completed in 8.14 s. The expanded prompt used 52,210 input positions, 52,016 freshly processed, and took 43.38 s. Exact repetition took 1.79 s. All returned the correct active code and wait time.

Saving 52,296 positions to a temporary slot wrote 504,393,580 bytes in 0.754 s. A fresh server restored the slot in 0.646 s and reused 52,205 input positions. The next answer took 4.27 s after restore. Changing the current rule produced the new value in 6.25 s. An unrelated project returned its own value in 3.19 s. The temporary session data was removed. These checks cover a single synthetic task and a server restart. A persistent product cache would still need user control, isolation, stale-state invalidation, quotas and deletion. Project retrieval remains useful.

The [Betelgeuse build](https://github.com/Betelgeuse-AI/Betelgeuse/blob/8d55d312f6000ca9dab99030184e5b3bf5763a93/tools/server/glimmer/CMakeLists.txt#L1-L17) still requires Linux for the specialized engine. Its [hardware and weight checks](https://github.com/Betelgeuse-AI/Betelgeuse/blob/8d55d312f6000ca9dab99030184e5b3bf5763a93/tools/server/glimmer/glimmer.cu#L346-L397) require SM86 and an IQ3 artifact of 11,285,113,248 bytes. [Windows PR 73](https://github.com/Betelgeuse-AI/Betelgeuse/pull/73) remained open. Its [fork](https://github.com/tooltd/BetelgeuseMod/blob/788e0d7b226e60b500d9c7fbcd8ae4f762135383/tools/server/glimmer/glimmer.cu#L397-L434) retains the file-size requirement. No Betelgeuse binary was run. Revisit an optional profile only with explicit support for the customized weights, verified outputs on both GPUs, repeatable end-to-end gains and a tested route back.


## Windows release checks

The Windows build at [9c2f616](https://github.com/RyuNinja00/Glimmer-Assistant/commit/9c2f616d47e22487a984cc4dcf0ce9c25e3bd665) has file version 2.0.0.5. The local signed executable has SHA-256 `3d89e2c45c17422d8596861e1fce5320bfec1fac5511264e2a03a92d5b769a70`. The GitHub source archive matched the build export byte for byte across 359 files including SHA256SUMS. The later benchmark and documentation changes require a different source manifest. They do not alter the application, tools or Windows build code.

| Check | Result |
|---|---|
| Windows offline suite | 27/27 on each of the 2ebab96 and 9c2f616 exports. Includes the RC3–RC5, learning, transfer, proof, hard, update, V2, context, retrieval, vision, visual, turn cost, browser, audit, regression, setup, registration, continuity, recovery and large-project suites. [Commands and selection](../tests/run_all.py) |
| Follow-up validation | The isolated benchmark and documentation export passed all 27 suites. After adding the separate-command regression, the RC5, transfer and hard suites passed again. |
| MCP and registration | All three 27-tool catalogs recovered after failed reads. Real temporary Unsloth Studio registration and rediscovery passed, followed by removal of the temporary profile. |
| Activity | Authenticated loopback, rejection of browser origins and unauthenticated requests, no caching, a live Windows running-to-idle transition and tests for overlapping calls, expiration and omission of arguments. |
| Dependency smoke test | Separate smoke installer verified Node, Chromium, CAD and memory twice. This installer skips registration. |
| Source upgrade | A disposable copy of 36db0a2 updated 79 files, preserved 13 synthetic customizations and rolled back byte for byte. |
| Signed payload | All 358 manifest entries matched on extraction. The [upgrade tests](../tests/harness_upgrade.py) exercised extracted stable and RC5 payloads, repeat update, preservation, failure recovery and rollback. |
| Windows trust | Prior self-signed identity matched. Verified embedded CMS, executable digest and timestamp countersignature. Windows still reported an untrusted root. No trust settings changed. |

### Registered tools and desktop results

On this PC, the signed build's runtime was tested with a temporary helper and the existing Glimmer Workshop favorite in Unsloth Studio. A local API test found all 27 registered names. One synthetic staging request was held for five seconds. Workshop had no active tool during that interval. Denying only that request left the folder unchanged, and the assistant acknowledged the denial. A separate status lookup reached Workshop and the model mentioned an error. The test checked the absence of a new stage directly. This was a controlled denial, not a diagnosis of any earlier user prompt. No permission setting changed.

With this registered helper, the CSV tool produced the independently calculated totals of 12 and 3. The browser tool returned a decodable 125 × 155 cover from [Books to Scrape](https://books.toscrape.com/), and the CAD check returned 5.2 mm. A second test used the actual Windows desktop interface.

1. Opened the existing Glimmer Workshop favorite and started a new chat. The model selector showed the original uncensored IQ3_XXS and Medium. The model called `inspect_cad` followed by `browser_read`. The chat visibly rendered the native cover for *A Light in the Attic* and gave the correct title and 5.2 mm dimension.
2. Requested a grouped calculation on `Inbox/Ordrs.csv`. The first call returned a filename suggestion. The assistant retried `Inbox/Orders.csv`, reported the correct results for both sites and recalled the previous title without intervention.
3. Reopened the same conversation from the favorite. Both answers and the image attachment were still present. The temporary helper was then closed. All 27 original tool descriptions were restored and checked against the previous runtime. The installed file comparison found no changes. The original model was loaded with the recorded profile. This exercise leaves a synthetic validation conversation in Unsloth Studio.

## Release recommendation

Keep RC5 available for testing on the [development branch](https://github.com/RyuNinja00/Glimmer-Assistant/tree/codex/rc5-validation). The 1.6.3 app remains stable. The [public RC5 preview](RC5-INSTALLER.md) uses a later build. Use the matching updater and its existing backup for [rollback](SETUP.md). Leave trust settings unchanged.

Before promoting RC5, run the full installer on a clean Windows user profile, test a real app-to-app update and recovery, repeat the changing-rule challenge on new projects and test the 16 GB hardware profile. Live desktop approval of a write, cancellation during a running write, full offline first launch, authenticated Reddit and an alternative engine remain unverified in this round. The local build and test runners require different checks. Confirm the exact payload of any future release against its own source manifest before publishing it.
