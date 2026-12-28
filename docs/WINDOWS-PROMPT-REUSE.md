# Prompt reuse, tool turns and image checks on Windows

> Historical results for the build described below. See [Windows setup](SETUP.md) for downloads, [RC5](RC5.md) for the current preview and the [handoff](../HANDOFF.md) for development status.

December 22, 2026 · [Measurements](../evidence/windows-prompt-reuse.json) · [Earlier Windows checks](WINDOWS-VISUAL-VALIDATION.md)

## Why the previous cache counter stayed at zero

The comparison runner passed a fixed seed on every request. In the installed Unsloth Studio backend, `_apply_seeded_llama_request` in `core/inference/llama_cpp.py` sets `cache_prompt=False` for an explicit fixed seed unless the request is an internal continuation. Each outer MCP step in this benchmark starts a separate completion. Keeping a thread ID or streaming alone did not change this.

The benchmark still defaults to seed 42. The new `--unseeded` switch omits the key entirely. It leaves sampling temperature, reasoning effort, model settings and the real desktop favorite alone. A run with this switch is stochastic. It can reuse a prefix from an earlier task. The runner now reports that initial count separately from hits on later turns and preserves unavailable token counts as null.

A controlled probe replayed a single 3,276-token request twice per condition, generating 16 tokens each time. Both default and streaming calls reported zero hits with seed 42. Omitting the seed let both reuse 3,275 tokens. In the first trial elapsed time dropped from 2.33–2.65 s to 0.45–0.47 s on that exact repetition. These are warm duplicate prompts, not typical user tasks.

## Matched tasks

All runs used Muse-Glimmer-1.5-30B-Uncensored-IQ3_XXS on the same RTX 4070 Ti with 49,152 context, 53 GPU layers, Q8_0 KV, one slot, text-model vision off, temperature 0.15, medium reasoning and 2,048 maximum completion tokens per turn. Local completions used real MCP tool definitions and handlers and disposable projects. The baseline was the verified export of [29538b4](https://github.com/RyuNinja00/Glimmer-Assistant/commit/29538b4128af463083298fbd777fcacf389ac516), streaming first, then default. The eight original tasks and their order were unchanged. The earlier retrieval extension is separate.

| Source and API | Seed | Seconds | Prompt tokens | Reported cached | Turns | Calls |
|---|---:|---:|---:|---:|---:|---:|
| 29538b4 streaming | 42 | 237.21 | 202,033 | 0 | 28 | 20 |
| 29538b4 default | 42 | 230.54 | 201,991 | 0 | 28 | 20 |
| Intermediate default | 42 | 219.07 | 197,790 | 0 | 28 | 20 |
| Intermediate streaming | omitted | 98.55 | 180,654 | 170,538 | 26 | 18 |
| Revised streaming | 42 | 205.04 | 181,649 | 0 | 26 | 18 |
| Revised streaming | omitted | 111.81 | 181,364 | 171,175 | 26 | 18 |

**With streaming held constant on the revised harness**, omitting the seed cut elapsed time by 45.5% in this pair. Of 171,175 cached tokens (94.4% of reported input), 49,030 came on first requests and 122,145 on continuations. The two runs used identical total turns and calls but took different paths. Both recovered from the intended ambiguous patch. The unseeded run answered all eight tasks correctly, including the multiplier. The seeded run got seven fully correct and one partial. Every run preserved originals and produced one verified copy with a reported path on each edit task.

The fixed-seed streaming pair saved 20,384 prompt tokens (10.1%), two turns, two calls and 32.17 s (13.6%) for these tasks. Output from tools actually grew from 27,285 to 30,009 characters. The intermediate run used five turns to resume because the assistant revisited a note already summarized. Exposing the exact action source and whether actions were clipped reduced that to three on the revised seeded run. One unnecessary lookup remained. Changes during testing of visual tools did not alter the text benchmark inputs.

- **Lid.** Clearer descriptions distinguish measuring a single part from reading the assembly design. The model went directly to `inspect_cad` and returned 5.2 mm in two turns instead of three.
- **Large project.** The previous batch cap cut a 182-line source two lines from the end. Raising the batch ceiling to 300 lines per file within the shared character budget allowed one complete batch before and one after revision. The seeded streaming trial took 44.99 s and five turns versus 62.26 s and seven. The 120 text files and 32 images were independently checked. The single-file 180-line cursor is unchanged.
- **Ambiguity.** In both reference runs and the revised seeded run, the model identified the correct HTML and JavaScript and got 28. It called 4 the multiplier in the hard-coded expression `4 * 7`. The test expects 7. Count these as partial results. The revised unseeded run instead used a calculator and correctly identified 7. The separate `map_clear` control explicitly named 4 as input and the model gave 7. Preserve the original task for comparison.
- **Ordering.** The model sometimes listed files before attempting the supplied filename and read before making the deliberately ambiguous patch. The explicit typo control called the misspelled path first, used the error's suggestion and got IRIS-901, but included explanatory text despite a code-only request. Correct end states do not establish instruction-by-instruction compliance.

Cache counts include the shared instructions and tool catalog across cases. There was no server restart between trials. Unseeded outputs and tool paths vary. Each timing includes local tool runtime, possible contention with CPU, Chromium and regression checks, and ordinary system variation. No desktop chat speedup is established. Only the local API benchmark changed seed handling.

## What can be verified visually

The actual Windows test uses in-memory MCP, Playwright Chromium, cad-env and a local Qwen3-VL 2B Q4_K_M worker with F16 projector on CPU. The helper starts in a temporary workspace, uses only generated input and unloads the worker. The main model stays loaded with its existing settings.

- **CAD.** The renderer supplies the known panel positions to the worker. A repeated test showed that the model could correctly describe the bottom-left top view and then call it isometric. For direct panel identity claims, `panel_identity` now records the label, the renderer's verdict and any disagreement with the worker. The separate `vision` object preserves the actual model response. A false positive on a panel cannot increment the build's match count. Feature counts, compound questions and geometry do not qualify for this shortcut. Both CAD paths report how many triangles went into the preview. Use measured geometry for physical dimensions.
- **Screenshots.** The first worker returned both target strings but assigned the channel to the heading or connection status. The page had no literal field labels. A second fixture now includes labels, while the original stays in the test as an ambiguity check. Earlier requests for a transcription produced invented roles, a raw list without explicit uncertainty, or an echoed placeholder. Direct read, transcribe and OCR requests now use the transcription prompt with a short instruction to mark missing labels. Layout and mixed layout questions retain UI inspection. The report records the mode. This heuristic can miss paraphrases or mixed requests. Ask directly for a layout check or use `inspect_image` with an explicit mode on the saved PNG.

The 2B worker was inconsistent at temperature 0.05. A second attempt at a panel question exceeded the output limit. The renderer still reported the correct label and the worker reported an incomplete answer. In a later negative count trial the worker described four holes but then agreed with a claim of three. Generated CAD questions now use greedy decoding (temperature 0), a single-count instruction for feature checks and independent label transcription for panel identity. General image checks keep temperature 0.05. This only affects the separate local image worker.

One response correctly said four but ended with `Verdict: Answer: Yes`. The parser now accepts that exact optional prefix while treating multiple or qualified answers as uncertain. Asking directly for yes or no on a panel still allowed a contradictory answer even with greedy decoding. The final version passes the requested panel crop to the model without supplying the proposed or expected label. The worker transcribes a projection name, code compares it with the user's claim and the tool separately checks it against the renderer's label. If the worker cannot identify a single name the result stays uncertain. This path is specific to unqualified panel identity questions. A request about holes or other features still sees the entire preview.

**Final integrated result.** The CPU worker read Juniper 408 and Connected at both 390 and 1280 pixels on the labeled page and transcribed the original page without assigning Relay to the channel. It appended UNLABELED even on pages that contained labels, so that marker alone cannot identify a specific missing field. It accepted four mounting holes and rejected three on the generated plate. It independently transcribed TOP at lower left and ISOMETRIC at lower right, agreeing with the renderer on both. Panel inference took 2.36 and 2.16 seconds respectively, excluding CAD and tool overhead. This is one successful end-to-end run after corrections. Larger sets of real-world examples remain untested.

## Reproduce and interpret

Run the following scripts with the Unsloth Studio Python interpreter using `-I -B` from the repository root. The cache probe and harness comparison require the owner's local Unsloth Studio session with the model already loaded. Keep raw JSONL transcripts local.

| Command after the interpreter flags | Purpose |
|---|---|
| `tests/harness_cache_probe.py` | Repeat the seeded and unseeded request in both modes |
| `tests/harness_live.py` | Original fixed-seed default |
| `tests/harness_live.py --stream` | Fixed seed with a per-case thread ID |
| `tests/harness_live.py --stream --unseeded` | Same streaming protocol with seed omitted |
| `tests/harness_live.py --stream --cases map_clear typo_retry` | Explicit instruction controls |
| `tests/harness_windows_visual.py` | Interactive Chromium and real STEP/STL generation, inspection and preview |
| `tests/harness_windows_visual.py --vision <weights.gguf> <projector.gguf>` | Also test the live CPU worker through the real MCP calls |

Thirteen regression and integration scripts passed during this revision. The first sandbox attempt blocked Chromium and a temporary file-permission test. The same checks passed in the ordinary Windows environment. The Python scripts are `tests/harness_vision.py`, `tests/harness_context.py`, `tests/harness_v2.py`, `tests/harness_visual_checks.py`, `tests/harness_turn_savings.py`, `tests/registration.py`, `tests/harness_windows_audit.py`, `tests/harness_browser_stack.py`, `tests/browser_images.py`, `tests/harness_regression.py --browser`, `work/deferral/inventory.py`, `tests/harness_windows_visual.py` and `tests/harness_registration.py`. Tests of the modified vision paths were repeated separately. All 23 tools remain registered.

**Release status.** Keep the development branch separate from stable. Test more real photographs, unusual diagrams, field labels and new desktop conversations. Repeat timing pairs in reverse order on an idle PC. Check installation, upgrade and rollback separately. No existing assistant or model configuration was upgraded, no weights are bundled and no new executable was built. To reproduce the previous behavior, use the matching helper, worker, renderer and instructions from a separate export of `29538b4`.
