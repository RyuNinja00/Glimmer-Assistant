# Benchmark methodology

## Current Workshop checks

Start with [offline Windows checks](MANUAL.md#3-install-browser-and-cad-dependencies). The [project trials](PROJECT-RELIABILITY.md#validation) score exact edits, test evidence, preservation of originals and requested answer fields. The [profile comparison](OWNER-UPGRADE.md#comparison-on-the-local-model) records calls, errors and elapsed time. Each uses temporary projects. Keep scripted checks, model attempts and actual deployment results separate.

For the private historical tasks, 45/45 describes reproduction of each failure and success with its reference fix. No model score is available. Use the revision-separated development set first and reserve held-out cases until the grader, prompt, runtime and model settings are frozen. Keep cases and raw logs outside Git.

## Reproduce the question before comparing numbers

Use a spare local Unsloth Studio session and record the model build, file integrity, tokenizer, context, cache, GPU placement, slots, batch settings, speculation, reasoning, output budget, prompt and verifier hashes, background load and available system memory. Store private snapshots outside Git. The original runs used Windows, an RTX 4070 Ti with 12,282 MiB, driver 621.47 and local Unsloth Studio APIs. Model weights and environment-specific preflight state must be supplied locally.

The Glimmer reference is Muse Glimmer 1.5 30B IQ3_XXS at 49,152 tokens, 53/53 layers on GPU, Q8_0 KV, one parallel slot, flash attention on, vision off, batch 2,048 and micro-batch 512. The working runtime used Auto speculative decoding. The long coding configuration requested 65,536. The agent output cap was 8,128. That leaves at most 57,408 tokens for the combined input, including history and tool overhead.

### Retrieval and speed

1. Warm the loaded model. Generate deterministic sensor rows with three seeded release tags placed near the beginning, middle and end. Score the exact ordered sequence in visible output. Use temperature zero, speculation off, three measured rounds per cell and report medians.
2. Match the same input across Glimmer window sizes. Use 20 rows for short input, 2,501 for the longer matched input and 3,700 for the 64K near-capacity probe. Keep the [initial calibration](../work/context.py) separate from the [ordered benchmark](../work/retrieval.py).
3. Count time to first token from the first streamed content or reasoning event. Estimate generation as completion tokens minus one divided by the time between first and last streamed token events. Retain prompt tokens, completion tokens, chunk count, total time and retrieval accuracy. Streaming chunks can contain multiple tokens.
4. Compare against a 5% generation-rate tolerance at matched prompt lengths. Track prompt processing separately. At 42,355 tokens, 48K and 64K produced 38.87 and 38.86 tokens/s. At 63,032 the 64K result was 38.25 tokens/s. Ordered tag recovery does not demonstrate unrestricted reasoning across a full context.
5. Analyze the [Auto probe](../outputs/auto-speed.csv) separately. Repetition and draft acceptance can inflate throughput compared with coding. The original Auto telemetry had an incomplete buffered tail.

The [Qwen experiment](../outputs/Qwen-vs-Glimmer.md) used the local Qwen4-35B-A3B-abliterated UD-IQ4_XS build with automatic placement and host memory. Compare equal rows as well as approximately equal token counts. The same 2,501 rows occupied 42,355 Glimmer tokens and 57,906 Qwen tokens. The 64K Qwen near-capacity input used 2,710 rows. Its retrieval result was faster, with a large memory cost. System-wide free physical memory dipped to about 0.03 GiB and remaining commit to about 0.27 GiB. Avoid repeating that pressure on a busy machine. Set memory stop criteria before loading another large model.

### Autonomous project trials

Use fresh workspaces. Keep the same text prompts, response limit, Medium reasoning, OpenCode permissions and independent checks. The tested OpenCode version was 2.6.4. [BoxTurtle](../work/BoxTurtle-02/PROMPT.txt) is a new single-file dashboard build. [DryBox](../work/DryBox-original/TEXT-PROMPT.txt) starts with a broken offline app. The original checker for each has ten checks. The agent can edit index.html and execute the specified verifier. Keep diagnostic hooks local to the child process.

- Start timing at agent invocation. Record checker writes and app SHA-256 alongside GPU memory, utilization, temperature and power approximately once per second. Sampling can miss very rapid writes. GPU energy integrates sampled whole-GPU power.
- Report first passing time and final agent duration separately. Agent duration excludes model load and the independent recheck. Hash the final file and verify that the checkers are unchanged. Run the original verifier again outside the agent and recheck the file hash.
- Treat the initial build or baseline as round zero. Count repairs by consecutive distinct file hashes observed at checker writes. Rechecking an unchanged file adds no repair. A pass requires normal completion within three repairs and independent 10/10 verification of the final file. Retain missing apps, interrupted runs, output caps, and later over-budget passes as separate outcomes.
- The paired score selects two repeats each of BoxTurtle control, DryBox control and DryBox diagnostics per model. One Glimmer diagnostic repeat has suffix 1b. The full comparison CSV also carries other variants. Do not use every row as a matched pair.
- Glimmer and Qwen were run in separate batches. Evidence supports a workstation-specific choice. The next experiment should counterbalance model order and include unrelated fixtures.

### Agent add-ons

The DryBox extension compared diagnostics alone, a source outline, a reviewed project note, and both additions. The base and combined conditions each had four trials. Single additions had two each. Six independent extra checks covered sorted edits, duplicate timestamps, negative outside RH, five-column CSV with zero RH, reordered columns and 360 px layout. All 16 passed within budget on 1/4 baseline and 3/4 combined attempts. These extra checks are reported separately from the original ten. The note was fixed and the outline generated from source. Neither is evidence of autonomous learning.

### Project memory and Pi

Use the [learning guide](LEARNING.md) for commands, [comparison script](../work/learning/compare.py) for inputs and [archived observations](../evidence/learning.json) for results. The question here is whether saved project facts can be recovered after newer handoffs displace them.

1. Construct four isolated projects. Correct the first project's saved value, then add three unrelated progress handoffs per project. Ask about a gap, a mobile viewport, a package quantity and a value missing from the selected project.
2. Compare the two most recent handoffs alone with the same handoffs plus scoped memory. Run both inputs through the Unsloth Studio API and the local Pi advisor. Reverse the four-condition order on alternating cases. Unsloth Studio uses medium thinking at temperature 0.15. Pi uses thinking off and includes startup time. These settings make each within-client comparison more informative than a direct speed comparison between clients.
3. Preserve the original answer. Score the requested number or UNKNOWN after the harness strips surrounding spaces, newlines, asterisks and periods. Separately credit “0.62 mm” for factual accuracy while recording the extra unit as a formatting failure. The unknown control only passes when the answer abstains. Include all four elapsed times for each condition in its median.
4. Keep both complete rounds and the interrupted one. The archive has 16 initial, eight partial and 16 final observations. The middle run stopped when an assertion searched a filename as well as the handoff text. The final runner checks the content and normalizes file labels. Do not pool incomplete and complete rounds. The same cases were reused after changes.
5. Check actual tool routing separately through [seven fresh requests](../work/learning/trials.py). Review the tool names, arguments, saved state and returned answer. Confirm the corrected value survives a fresh chat and does not appear in the other project or after the live key is forgotten. Inspect every printed verification result. The process exit code alone is insufficient.

Use unused project names, changed values, delayed restarts and similar project names for the next evaluation. No real user records are needed. The historical reach of a retrieval test depends on which evidence the control received.

## Earlier OpenCode reproduction commands

Start with the [offline checks](MANUAL.md#1-prepare-the-workstation). Only the following optional experiments change the active model or create agent workspaces. Run from the root with Unsloth Studio open, no competing work, a private rollback plan and a verified 49,152 Auto Glimmer session. Do not proceed on a failed assertion. The research scripts expect the historical configuration and use internal Unsloth Studio APIs. Use new output names. Do not overwrite previous evidence.

```powershell
$studioPython = Join-Path $env:USERPROFILE '.unsloth\studio\unsloth_studio\Scripts\python.exe'
& $studioPython -B work/local_studio.py
& $studioPython -B work/retrieval.py sweep1 49152/0/q8_0 65536/0/q8_0
```

The retrieval script expects a new sweep1 directory and restores 49,152 Auto in its finally block. Confirm the observed profile afterward, including cache, model and GPU layers. Keep its original.json private. The agent runners use this snapshot. Verify the OpenCode binary, the [permission file](../work/fixture-policy.jsonc) and fixture paths first. The historical script names are significant because they select the task and options.

```powershell
& $studioPython -B work/agents64.py box64-control1 dry64-control1 dry64-diag1b
& $studioPython -B work/agents64.py dry64-diag2 dry64-control2 box64-control2
& $studioPython -B work/htest.py dry64h-diagbase1 dry64h-diagmapmemo1
node work/extra.cjs dry64h-diagbase1 dry64h-diagmapmemo1
```

The final two commands are examples of one cell per condition. Repeat the full matrix in [DryBox-harness.csv](../outputs/DryBox-harness.csv) before comparing aggregate results. For Qwen inspect [qbench.py](../work/qbench.py) and [qdirectbench.py](../work/qdirectbench.py) before use. Their shard-size assertions, memory requirements, prompt sizes, model-specific parameters and automatic reloads are deliberate. No Qwen run or full GPU sweep is part of the publication tests.

## Assistant-level verification

Use temporary synthetic inputs and inspect tool arguments and completed tool outputs independently of the generated summary. Test missing projects, stale browser evidence, unknown shipping, wrong variants, gated pages, partial citations and document locations. [Browser](../work/browser/trials.py), [research](../work/research/trials.py) and [continuity](../work/continuity/trials.py) runs exercise the Unsloth Studio streaming API. Review their case-specific approval code before running. Use a disposable instance for these live cases. Some cases create Results files or send public queries. Keep machine-specific model output, tool traces and logs private.
