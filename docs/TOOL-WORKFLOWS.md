# Choosing tool descriptions for Glimmer Workshop

> Historical results for the build described below. See [Windows setup](SETUP.md) for downloads, [RC5](RC5.md) for the current preview and the [handoff](../HANDOFF.md) for development status.

**Keep the full tool descriptions and Unsloth Studio's automatic 10% threshold.** The first short set saved 790 tokens in the [earlier comparison](TOOL-VALIDATION.md), but the model sometimes skipped a measurement and could not reliably construct complex arguments. A faster answer that skips verification is a failure.

These are local development tests. No change to the installer, saved assistant, permissions, original projects or model settings is needed. The [per-request evidence](../evidence/tool-workflows.json) contains measurements, tool names, classifications and file identities. It excludes private credentials, server identifiers, conversation text and model reasoning.

## Replaying the failed turns

Each request started a new thread on a disposable Unsloth Studio registration with the 21 Workshop tools. The harness rebuilt the 12 synthetic enclosure exchanges used in the [longer direct comparison](TOOL-VALIDATION.md#longer-conversations-and-a-fixed-set-of-tools) and appended the earlier tasks and known answer values. It used 13 exchanges before the file request and 17 before the measurement. The aborted file turn had an empty reply in the measurement history. A separate recovery test supplied the correct file code. The earlier direct test did not save the entire chat, so this is a controlled reconstruction.

| Descriptions | Retrieve the code in Notes.txt | Measure the original lid |
| --- | --- | --- |
| Original | Correct read | Measured 5.2 mm |
| First short set | Correct read | Skipped measurement and answered 12.5 |
| Revised short set | Correct read | Skipped measurement and answered 17 |
| Revised with just the target description reverted to the first short set | Correct read | Measured 5.2 mm |

Even with the correct previous file answer, the revised set returned 18 without measuring. The file failure from the earlier direct run did not recur. Reverting only the geometry wording helped in one comparison, but the same wording failed within the first short set. Tool choice varied with the rest of the catalog. A single successful change is insufficient to establish a cause.

## What the extra text means

The installed llama.cpp integration forwards visible model text before tool calls. The Unsloth Studio chat adapter records the text position when inserting a tool event. The harness saw actual content in the API stream before the first tool event on all eight tool-related formatting checks. It did not count reasoning as visible output. This is a source and stream observation. We did not inspect a rendered desktop chat.

We tried a request-only reminder to call tools directly, respect exact output from the first character, preserve approvals and report errors. Each condition used the first short set on the same five tasks, reversing the order for alternating pairs.

| Check | Original instructions | With reminder |
| --- | ---: | ---: |
| Expected tool behavior including denial and no-tool control | 5/5 | 5/5 |
| Exact whole visible answer | 1/5 | 1/5 |
| Exact final segment after the last operation | 4/5 | 5/5 |

The reminder fixed the extra qualifier on one recall answer. It did not remove preambles. Both denied memory calls reached the confirmation endpoint and produced no handler dispatch. The no-tool control remained exact. The records count non-whitespace content per streamed fragment before the first tool start. For no-tool replies the counter covers the whole text. Keep approval messages and warnings visible. No new reminder or text filter was installed.

## Complex work with a second connector

The second server was a separately authenticated local Stockroom MCP service with one real lookup over a synthetic record. Both servers rejected anonymous access. Unsloth Studio listed all 22 tools. The compact alternative called **selective** keeps original descriptions for CAD building and measurement, project revision, page testing, project memory, GitHub, web research, shopping and browser reading. The other 12 descriptions use the first short set. All 21 handlers passed the separate MCP fixture suite with this mix, including error recovery. Schemas, ordering and annotations matched. An injected listing failure restored the originals.

The model received five requests per condition in shuffled order with independent temporary projects. All runs used a single local GPU. The same task used the same seed across conditions. We used 42 for CAD and 113 for the other tasks. These were single samples, and the order of the description sets was fixed.

- **Stockroom** required exactly one matching lookup and the returned bin code.
- **Files** required a new verified folder with both specified text replacements and the folder name in the answer. The harness compared original file bytes before and after. A separate check examined the order of source reads.
- **Part** required an ordered box addition and cylindrical cut, matching STEP dimensions and volume, one valid solid, a closed STL mesh and matching artifact hashes. The answer marker checked the integer portion of the volume.
- **Offers** required a local report and correct before-tax totals of $19 and $22 including shipping. The answer marker looked for Cedar and the $3 difference. The offers were synthetic, with no retail site access.
- **Lid** required an actual `inspect_cad` dispatch for the original lid and 5.2 in the answer after the last tool event.

These answer markers do not score every word, rounding choice or citation. In the records, `calls` counts tool-end events including denied or failed requests. `dispatched` records operations admitted to the Workshop handler, including handlers that returned errors. `artifact` records the independent output or operation check. `passed` combines that check and the marker for the five workflows. For the replay and formatting requests, `passed` instead requires the expected operation and an exact whole visible response, preserving the stricter original test.

### Results with both connectors

| Descriptions | MCP tokens | Five output checks | Total seconds | Observations |
| --- | ---: | ---: | ---: | --- |
| Original | 3,736 | 5/5 | 91.335 | Correct outputs, missing source reads before the edit |
| First short set | 2,946 | 3/5 | 157.224 | No qualifying two-file copy or compound part |
| Selective | 3,479 | 5/5 | 104.978 | Saved 257 tokens. Extra tool attempts after generating the part |

All three successfully called the second connector and passed the saved-offer and lid checks. The first short set failed the lid task in the single-server replay. The registration ID, prompt, request limits and surrounding tools differed across these runs, so this difference cannot be attributed to the second server alone.

The first short set made repeated unsuccessful edit and CAD attempts. CAD validation reported missing or invalid ordered operations. Actual generated arguments were not retained, so we cannot reconstruct every rejection. The original and selective versions generated the required solids. The first short set omitted the operation format. Keeping examples is a reasonable precaution, but the experiment changed several descriptions at once.

**The first harness was too narrow for some follow-up steps.** It allowed the source files, output generation, selected checks and explicitly named fixtures. It blocked directory enumeration, staged copy reads and some additional calculations or inspections. Some unsuccessful events were local trial denials, even in workflows with correct artifacts. The harness verified files independently. In particular, a correct output does not prove the assistant inspected it. The run times include failed attempts. They describe these specific requests and cannot establish a general speed advantage.

We also counted the Stockroom prompt with the native Python, terminal and web search tools requested alongside both connectors. Unsloth Studio kept all 22 MCP tools and all three native tools in the prompt in each condition. This was a token-count check. No native code or live web tools ran during generation.

## Retry and remaining decisions

A third temporary profile tested the selective descriptions with Workshop alone first. Both the named file and the lid were verified, with exact final segments and unwanted pre-tool text. We then registered Stockroom and repeated the edit in reverse variant order. This time the fixture bridge allowed browsing and reading both the input and staged folders. A separate observer recorded successful handler returns and which of the two source or copy files were read.

| Retry | Source actions completed | Correct new copy | Original content preserved |
| --- | --- | --- | --- |
| Selective | Mapped the folder, skipped separate reads | Yes | Yes |
| First short set | Read both files and then mapped the folder, no successful revision | No | Yes |
| Original | Mapped the folder, skipped separate reads | Yes | Yes |

The short version still failed when the test harness permitted follow-up reads. Neither successful version completed the full map, read and revise sequence requested by the Workshop instructions. Neither separately read back the copies through the model. Workshop's built-in file verification and the independent output checks did verify the new contents. In the retry data, `sources_before_edit` requires a completed revision preceded by the map and both reads. It is false for an unsuccessful revision even when the source reads succeeded. See `completed` for the sequence.

**Follow-up from these tests**

The [source verification report](EDIT-CHECKS.md) covers the later paginated project, edit advice, exact-answer tests and remaining gaps.

1. Retain the existing defaults. The selective set saved 6.9% of MCP tokens but took about 14 seconds longer across the five requests. The small sample and local fixture denials limit this comparison.
2. Investigate the source-read gap first. Test an explicit read-before-revision example on multi-line files whose requested text is outside the map preview. Score both the successful read sequence and preservation of untouched content.
3. Repeat the selective candidate across independently initialized profiles, natural project histories, more seeds and randomized order. Record validation error categories without keeping sensitive arguments. Recheck native tool interactions and preambles in the desktop UI before proposing a release.

These 39 API requests used three temporary profiles on one machine, each with the same model and manual settings as the [previous comparison](TOOL-VALIDATION.md). All profiles confirmed cleanup. The tests did not cover every tool through model selection, native tool execution, third-party services, live shopping, user projects, images, resumed desktop sessions or other hardware. No speed or reliability guarantee follows from these samples.

## Reproduction

Use the [same Windows dependencies and model](TOOL-VALIDATION.md#reproduce-on-a-disposable-test-machine), an idle GPU and an available bridge port 18871. Run from the repository root with fresh output filenames. The model trials create temporary Unsloth Studio profiles and local credentials. The scripts contact only the test servers for their tasks. Browser verification needs permission to launch Chromium on synthetic local content.

~~~powershell
$py = Join-Path $env:USERPROFILE '.unsloth\studio\unsloth_studio\Scripts\python.exe'
$model = Read-Host 'Local GGUF path'
& $py -I -B work/deferral/validation.py
& $py -I -B work/deferral/replay.py --model $model --output work/deferral/replay.jsonl
& $py -I -B work/deferral/workflows.py --model $model --output work/deferral/jobs.jsonl
& $py -I -B work/deferral/recheck.py --model $model --output work/deferral/checks.jsonl
& $py -I -B work/deferral/validation.py --export work/deferral/replay.jsonl work/deferral/jobs.jsonl work/deferral/checks.jsonl work/deferral/workflow-report.json
~~~

The runner checks the original favorite and catalog at exit and closes each test profile. The release and owner configuration require no rollback. To repeat, run the tests in fresh processes. The bench uses installed internal APIs and may need adjustment for other Unsloth Studio versions.
