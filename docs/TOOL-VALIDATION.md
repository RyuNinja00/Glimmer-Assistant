# Tool loading in Unsloth Studio

> Historical results for the build described below. See [Windows setup](SETUP.md) for downloads, [RC5](RC5.md) for the current preview and the [handoff](../HANDOFF.md) for development status.

**Keep the current 21 tools and the built-in 10% search threshold.** Shorter descriptions improved one four-turn workflow by 2.69 seconds on this PC. The [later workflow checks](TOOL-WORKFLOWS.md) found failures on measurements, edits and CAD generation with shortened wording. Those findings supersede the candidate ranking below.

See the [earlier comparison](TOOL-LOADING.md), [per-turn measurements](../evidence/tool-followup.json) and [test code](../work/deferral). The experiments use synthetic projects and leave the installer, bridge source, tool handlers, model settings and saved favorite unchanged.

## Registered assistant

A fresh temporary Unsloth Studio profile on loopback started with no servers or model. It registered the actual authenticated Glimmer Workshop bridge, verified that anonymous access returned HTTP 401, created a favorite from the published instructions and defaults, then checked the saved settings. Every variant refreshed the server and verified all 21 advertised descriptions. The token-count endpoint confirmed all 21 tools in each request. The harness restored the original catalog, rechecked the favorite and shut down the temporary profile.

The comparison used the same local model and 49,152-token context as the [first experiment](TOOL-LOADING.md#reproduction). Three rounds ran full, short and conditional in that order, reversing the order in round two. Each started a fresh thread per variant. The following turns sent the visible chat history under the same thread ID. The four tasks were to recall a saved gap, get both the original tray slot count and the mean of a CSV, read a file code, then repeat a sentence without calling a tool. The model used the Workshop connector only. Built-in web and code tools were omitted from these requests. The favorite retained its original settings.

| Per variant, 12 turns | Full descriptions | Short descriptions | Conditional instructions |
| --- | ---: | ---: | ---: |
| MCP tokens reported by Unsloth Studio | 3,726 | 2,936 | 3,726 |
| Median initial prompt tokens | 5,989 | 5,200.5 | 5,358 |
| Median first streamed content, reasoning or tool delta, seconds | 3.668 | 3.248 | 3.341 |
| Median first visible text, seconds | 4.506 | 4.436 | 4.439 |
| Median complete four-turn time, seconds | 35.740 | 33.048 | 33.951 |
| Expected tools and results or correct no-tool behavior | 12/12 | 12/12 | 12/12 |
| Expected values present after last call | 12/12 | 12/12 | 12/12 |
| Exact final segment | 9/12 | 9/12 | 9/12 |
| Exact whole visible response | 3/12 | 3/12 | 3/12 |

Short descriptions saved 790 MCP tokens (21.2%) and 7.5% of median four-turn time. First visible text arrived just 70 ms sooner. Conditional instructions alone saved 5.0% of the four-turn time. This arm kept full tool definitions and selected instruction sections using the five highest ranked matches for the current question, retaining the common instructions and a short permissions reminder. Each arm had six approvals. The harness allowed only synthetic fixture operations. The tests included no actual user projects.

**The formatting failures matter.** The assistant narrated its work before giving each tool-assisted answer. Even after removing the narration, it gave “0.73 mm per side” when asked for just the value. Whole-response scoring counts all visible text. Final-segment scoring only counts text after the last tool event. Both use the original numeric tolerance for trailing zeros, optional mm and a final period. Value presence is a weaker check. Tool verification checks completion events, exact tool names and expected markers in the results. It cannot rule out every extraneous or contradictory statement.

The initial count comes from `/v1/chat/count_tokens` before generation. The streaming API's usage report includes prompt and cached tokens from tool processing. It sometimes reports more cached tokens than the initial prompt length. Do not subtract those values from the initial count to infer work saved. The evidence retains them separately. First delta is an observable proxy for time to first token. Registration, model loading, token counting, prompt selection and catalog refresh are outside the timer. The measurements include local confirmation requests, tool execution and streaming. Python repeated the three rounds with seed 42. These are four unique tasks on one system, with some concurrent fixture checks, so small timing differences need replication.

## All tools and search quality

The separate MCP test ran all 21 handlers with each of the original, short and revised descriptions. All 63 handler checks passed. Parameters, annotations, ordering and names matched. It verified invalid and missing file requests followed by a valid read, CAD dimensions and generated files, preservation of originals, a staged HTML check in Chromium, memory and handoff retrieval, and an offline discussion and offer. Research used a synthetic page at the fetch boundary. GitHub used three simulated HTTP responses. This tests real MCP dispatch and local processing. Live network retrieval, account access and model selection of all 21 tools remain untested.

[Revised wording](../work/deferral/candidate.py) restores the original page-test description, adds examples for edits and CAD, and clarifies Excel extraction, geometry, multiplication, offline offers and source handling. It costs 2,097 serialized tokens with the original synthetic server ID, saving 608 (22.5%) relative to 2,705. These raw counts exclude the chat template. Registration IDs can also change token counts.

| Search probes | Full | Short | Revised |
| --- | ---: | ---: | ---: |
| First choice on 42 development queries | 27 | 29 | 33 |
| Top five on those queries | 40 | 41 | 42 |
| First choice on 21 fresh queries | 7 | 13 | 14 |
| Top five on those queries | 14 | 19 | 19 |

The revised wording recovered all original first-place results, including the earlier regressions on Excel, STL and staged pages. The 42 queries informed the revision. A second set of 21 phrasings was written after the revision. Division phrased as “Compute 32 divided by 8” and finding a cheaper replacement motor still missed the revised top five. An exact tool name remained discoverable after a failed search.

## Longer conversations and a fixed set of tools

This comparison used a separate llama.cpp process with the same model. Each variant began with the same 12 synthetic exchanges about an enclosure, followed by seven new requests. The first request started cold. Later requests included the earlier user questions and visible answers. Only the current turn included tool messages. All variants kept the same initial list across turns. After a search, the returned schemas were added for the rest of that turn. The harness used the installed Unsloth Studio ranking and listing functions, real local Workshop functions and the original strict checks. It did not reproduce the entire Unsloth Studio tool loop, automatic match notes or persisted desktop history.

| Variant | Checks passed | Search calls | Median cached input at turn start | Total fresh input across all calls | Median seconds per turn |
| --- | ---: | ---: | ---: | ---: | ---: |
| Full, built-in 10% threshold | 7/7 | 0 | 6,919 | 8,435 | 5.080 |
| Short, built-in 10% threshold | 7/7 | 0 | 6,129 | 7,653 | 4.006 |
| Earlier search at 5%, held first matches | 7/7 | 6 | 0 | 39,244 | 11.169 |
| Earlier search at 5%, fixed five tools | 7/7 | 5 | 0 | 47,851 | 9.760 |
| Revised, built-in 10% threshold | 5/7 | 0 | 6,307 | 7,292 | 3.914 |

The first short version passed all seven checks, including the file read and lid measurement. It ran separately after the revised version failed. It is the leading candidate for further testing. The fixed five were `resume_project`, `project_memory`, `list_files`, `read_file` and `project_map`. These represent likely file and project workflows. No personal usage history was collected. The model still searched for `read_file`. Schema changes after search coincided with large cache misses even when the starting tools stayed constant. The fixed variant processed 5.7 times as many fresh input tokens as the baseline.

The revised variant first called `list_files` for a named file. The harness stops on unexpected calls, so it did not test whether the model could recover. Later it answered the lid-height question without calling `inspect_cad`. It received no credit for that answer. Failed steps can alter subsequent history and end early. The revised timing cannot support a speed claim. Each mode had one run, with no counterbalancing of these longer conversations. CAD startup cost and concurrent checks can affect individual times.

## Permission and CAD cross-check

In a second disposable registration, the original and revised descriptions each ran one four-turn conversation. Both denied a memory request through the actual confirmation endpoint. The bridge recorded zero handler dispatches on the denied turn. On a fresh request in the same thread, the harness approved recall and the model retrieved the saved preference. Both then used `tray_report` for 17 slots and `inspect_cad` for a 5.2 mm lid. This shows that the revised definitions can work on that shorter history. The longer direct failure remains unresolved. The profiles differed in runtime path, history and server identifier, so the experiment cannot isolate the cause.

Unsloth Studio counted 3,682 MCP tokens for full and 3,074 for revised in this registration. Compare each version to its own registered baseline. The revised variant returned all four final segments in the requested format. The original added “per side” on recall. Neither produced four exact whole responses because of narration. Both temporary registrations confirmed profile removal.

## Context size and additional tools

The installed listing function used the local model tokenizer. A simulation repeated the catalog under a second connector ID to test overlapping names. It performed no second-server calls. At the built-in 10% threshold, the following cases changed when search appeared.

| Context | One original catalog | One revised catalog | Two original catalogs | Two revised catalogs |
| --- | --- | --- | --- | --- |
| 16,384 | Search | Search | Search | Search |
| 24,576 | Search | All 21 | Search | Search |
| 49,152 | All 21 | All 21 | Search | All 42 |

All 24 combinations of mode, window and connector count held their first listing across a change from memory to CAD. Exact fully qualified names selected the expected connector even with ambiguous raw names. These simulations measure listing behavior only. The identical second catalog, synthetic IDs and absence of image or forced-tool requests limit generalization.

## Follow-up plan from this comparison

See [the registered workflow report](TOOL-WORKFLOWS.md) for the replay, second connector, complex arguments, formatting tests and remaining gaps.

1. Keep the published settings. The built-in threshold already adapts to catalog and context size. No evidence here supports an earlier threshold, custom router or extra installation dependency.
2. Replay the two longer-chat failures in the registered assistant with the same prior turns. Change only one tool description at a time. Record whether the file listing leads to a correct read and whether the lid answer comes from a measurement. Keep the existing strict score even when a later call recovers.
3. Test the short wording on more natural, previously unseen prompts. Include multi-file edits, plate and part arguments, page checks, ambiguous arithmetic and shopping requests, and explicit refusals of permission. Check actual tool parameters and source preservation. Compare complete workflows across seeds and randomized runs, including the desktop defaults and a genuine second connector.
4. Investigate the narration separately from loading. Check how the desktop client displays pre-tool messages before considering any prompt change. Preserve approval visibility and the original instructions during tool comparisons.

## Reproduce on a disposable test machine

Use the [Windows prerequisites](MANUAL.md), a trusted local copy of the same model, an idle GPU, a free bridge port 18871 and fresh filenames. Run in the repository root. The temporary backend uses installed Unsloth Studio internals which may vary by version. No benchmark is needed for everyday installation.

~~~powershell
$py = Join-Path $env:USERPROFILE '.unsloth\studio\unsloth_studio\Scripts\python.exe'
$model = Read-Host 'Local GGUF path'
& $py -I -B work/deferral/check.py
& $py -I -B work/deferral/inventory.py
& $py -I -B work/deferral/registered.py --model $model --output work/deferral/api.jsonl --modes full short conditional --cases recall multi read plain
& $py -I -B work/deferral/continuity.py --model $model --output work/deferral/history.jsonl
& $py -I -B work/deferral/registered.py --model $model --output work/deferral/cad.jsonl --rounds 1 --modes full revised --cases deny recall slots lid
& $py -I -B work/deferral/continuity.py --model $model --output work/deferral/short-history.jsonl --short-only
& $py -I -B work/deferral/followup.py work/deferral/api.jsonl work/deferral/history.jsonl work/deferral/cad.jsonl work/deferral/short-history.jsonl --output work/deferral/summary.json
~~~

The harness creates temporary profiles and credentials. It never needs the owner's API key. Run the model commands sequentially. The temporary client checks its home, backend identity and empty inventory, and the test bridge requires a new credential. Exiting closes the test servers. A startup pilot used the wrong health path. A model-only pilot could not immediately confirm temporary folder removal. The registered comparison confirmed removal. The first browser check failed under sandbox isolation, then passed with Chromium allowed to launch. An earlier four-turn connectivity pilot was excluded from the measured comparison. The source hashes identify the final reproduction scripts, which include the extra test modes added after the main run.
