# Glimmer Workshop tool loading

> Historical results for the build described below. See [Windows setup](SETUP.md) for downloads, [RC5](RC5.md) for the current preview and the [handoff](../HANDOFF.md) for development status.

**Keep all 21 original descriptions available by default.** The [follow-up in Unsloth Studio](TOOL-VALIDATION.md) confirmed a 790-token saving and compared revised descriptions, a fixed set of frequently needed tools and conditional guidance. The [later workflow tests](TOOL-WORKFLOWS.md) found regressions with compact descriptions. This page records the original direct tests. The installed assistant is unchanged.

## What was tested

The [original discussion](https://www.reddit.com/r/LocalLLaMA/comments/1ypqyn0/for_people_creating_custom_harnesses/) proposed loading tool definitions on demand. [Unsloth Studio already provides this](https://github.com/unslothai/unsloth/blob/main/studio/MCP.md#large-tool-catalogs). The installed backend compares the MCP catalog with 10% of the window, uses exact names and SQLite full-text ranking, and can preload up to five matches. It can also hold the first listing within a thread. A separate vector database was unnecessary for this experiment.

At 49,152 tokens, 10% is about 4,915 tokens. The original serialized Workshop definitions cost 2,705 tokens using the local GGUF tokenizer and a synthetic connector ID. The shorter definitions cost 1,915 tokens, a 29.2% reduction. These counts exclude chat formatting and the assistant instructions. Actual prompts below include both. If the backend cannot count tokens it can use a higher fallback estimate, so a live request can take a different path.

| Experiment | Initial tool definitions | Guidance |
| --- | --- | --- |
| Full | All original definitions. Baseline for this profile. | Complete Workshop instructions |
| Search at 5% | Unsloth Studio listing function with a 5% cutoff, search and ranked matches | Complete Workshop instructions |
| Short | Short descriptions at 5%. All definitions fit. | Complete Workshop instructions |
| Guided | Short descriptions at 3.5%, search and ranked matches | Common instructions plus sections for listed domains, refreshed after search |

The guided arm combines multiple changes. Its result cannot establish which change helped or hurt. A matching domain could be unrelated to the task. In the plain-text control the word “lid” still brought in CAD tools.

## Results

Glimmer completed 48 real-model trials across seven distinct prompts. The first run allowed prompt reuse between fresh tasks. The second ran a five-task subset in reverse variant order with no initial cache reuse. Both allowed reuse within a task after a tool call. The model stayed loaded. Timings include selection, inference, tool execution and the final reply. They exclude server startup.

| Variant | Checks passed | Median first prompt, tokens¹ | Median cached tokens¹ | Median seconds, reuse allowed¹ | Median seconds, uncached² |
| --- | ---: | ---: | ---: | ---: | ---: |
| Full | 12/12 | 5,823 | 5,803 | 3.845 | 7.093 |
| Search at 5% | 12/12 | 3,933 | 0 | 8.086 | 8.068 |
| Short | 12/12 | 5,033 | 5,013 | 3.850 | 6.689 |
| Guided | 10/12 | 3,034 | 0 | 7.714 | 7.725 |

¹ Seven prompts per variant. The first prompt count includes reused tokens. The tasks covered saved tray data, memory recall, CSV statistics, arithmetic, text extraction, live CAD inspection and a no-tool control.

² Five prompts per variant, excluding the two tray tasks. Compare variants within a column. The two columns have different task mixes. There was one observation per case and condition, with a fixed seed. The numbers are exploratory.

**Why shorter prompts could take longer.** Changing the first tool list across tasks lost the large reusable prefix. With reuse allowed, the 5% variant processed 30,858 fresh input tokens across all calls, compared with 7,379 for full and 6,593 for short. Both search variants missed the needed tool initially for arithmetic and text extraction. Glimmer recovered each time using tool search, followed by the correct call and answer. In the uncached subset, search reduced initial processing time but generated 884 tokens across the five tasks versus 679 for full.

**What worked.** The short variant saved 13.6% of the typical formatted prompt, about 1.6% of the entire 49,152-token window. Median latency with reuse was effectively unchanged. Without initial reuse, the short variant was faster in each of the five paired observations. The median fell by 0.404 seconds (5.7%). Avoid interpreting total run times as a speedup. The first CAD inspection took 21.03 seconds compared with 11.93 seconds in the short run, so initialization and ordering could dominate a total.

**What failed.** All 40 positive trials verified the requested operation. All eight plain-text trials avoided tools. The guided variant returned “0.73 mm per side” on both recall trials. The value was correct but the scorer required only the numeric value with optional mm. Both failures remain in the [per-task evidence](../evidence/tool-loading.json).

## Coverage and limits

- A case needed the expected operation, a verified result from the real Workshop function, and the requested value in the final answer. The plain-text control required an exact reply without tools. The output cap was 384 tokens per model call with up to four calls. Only the expected read-only operations on synthetic fixtures and fixed CAD references were executed. This is a benchmark safeguard. It does not change Workshop permissions.
- A separate set of 42 hand-written queries covered all 21 tools. The expected tool ranked first on 27 original and 29 shortened descriptions. It appeared among the first five on 40 and 41 respectively. “Where did we leave off?” improved from absent to first. “What is 17 times 27?” missed both sets. The shortened descriptions moved a lid measurement from first to third. Every exact name remained retrievable. These examples are development probes, not independent validation.
- The MCP test used a temporary in-memory client and server. All 21 names, schemas and annotations matched after replacing descriptions. Actual calculation, project recall and file reads worked through MCP. Exiting the test restored the original listing. An injected listing failure also restored the prior threshold and token counter.
- The generation trials used Glimmer on a separate local llama.cpp server with fresh synthetic messages and direct Workshop functions. They used the installed Unsloth Studio discovery and ranking code. The harness supplied the GGUF token count and returned matching schemas after search. It did not run the Unsloth Studio desktop chat, its native tools, approval UI, HTTP bridge, per-thread retention, result caps or exact search response formatting. Repeated chats in one thread could reuse more context than these fresh tasks.
- Only six distinct Workshop functions were exercised by the model. The trials excluded live browsing, shopping, code execution, project writes and long histories. Short descriptions omit some argument examples and usage instructions. Correct execution of all remaining tools is unproven. No change to generation speed, VRAM capacity or answer quality on arbitrary tasks is implied.

## Follow-up plan from the first experiment

See the [validation report](TOOL-VALIDATION.md) for completed work, remaining gaps and recommendations.

1. Compare full and short descriptions on a disposable Unsloth Studio registration. Capture the actual listed tools, prompt tokens, cached tokens, time to first token and end-to-end time. Alternate order across at least three repeats, with both fresh chats and a continuing thread.
2. Exercise every tool, especially overlapping pairs such as inspect_cad and tray_report. Include multiple calls, failed lookups, longer project histories and permission checks. Restore argument examples wherever shortening hurts correct use. Keep the original defaults if any important capability regresses.
3. Revisit the search threshold with additional connectors or smaller windows. Compare the built-in 10% behavior against earlier deferral while preserving a stable listing across turns. Test conditional guidance separately. Measure searches, failed calls and total processed tokens as well as initial prompt size.

## Reproduction

Use a test copy with the [Windows dependencies](MANUAL.md) installed. The offline check needs Unsloth Studio's Python, bundled backend and the repository. It does not load the model. Run these commands from the repository root.

~~~powershell
$py = Join-Path $env:USERPROFILE '.unsloth\studio\unsloth_studio\Scripts\python.exe'
& $py -I -B work/deferral/check.py --output work/deferral/ranks.json
~~~

For the optional generation trials use a trusted local GGUF and an idle GPU with sufficient memory. Set `$model` to the GGUF path. The script uses the Unsloth llama.cpp build under the user profile. Pass `--binary` for a different installation. It starts an authenticated loopback process with networking for model downloads disabled and stops that process on exit. Use fresh output filenames when repeating runs.

~~~powershell
& $py -I -B work/deferral/bench.py --model $model --output work/deferral/first.jsonl --warm
& $py -I -B work/deferral/bench.py --model $model --output work/deferral/cold.jsonl --modes guided short native full --cases plain read math csv recall
& $py -I -B work/deferral/report.py work/deferral/first.jsonl work/deferral/cold.jsonl --ranks work/deferral/ranks.json --output work/deferral/report.json
~~~

Tested on Windows with an RTX 4070 Ti, 12,282 MiB VRAM, driver 621.47, llama.cpp build 13171 (`368fbb730`), Muse Glimmer 1.5 30B Uncensored IQ3_XXS, 49,152 context, 53 requested GPU layers, one slot, Q8_0 KV, flash attention, 2,048 batch, 512 micro-batch, medium reasoning, temperature 0.15, seed 42 and speculation off. The daily profile uses Auto speculation. Model SHA-256 was `b4ffe46457d1746c25765d3e11732c4930bfbd653edaed261f45892078d55b12`. This identifies the local file tested, without establishing its publisher.

The initial pilot ran on CPU because the subprocess lacked CUDA libraries. A subsequent startup check exposed a missing import. Both were corrected before collecting the comparisons. The runner now adds the bundled Torch libraries to the child process path and checks CUDA availability. No machine-wide settings were changed.
