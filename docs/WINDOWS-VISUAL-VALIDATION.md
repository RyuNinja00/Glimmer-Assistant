# Windows validation of Harness V2 visual tools

> Historical results for the build described below. See [Windows setup](SETUP.md) for downloads, [RC5](RC5.md) for the current preview and the [handoff](../HANDOFF.md) for development status.

December 22, 2026 · [Source measured](https://github.com/RyuNinja00/Glimmer-Assistant/commit/fa2bf5dcdfe9138dc392fe1c6c2f41aa0a635098) · [Per-task measurements](../evidence/windows-visual-validation.json) · [Earlier comparison](WINDOWS-AUDIT.md)

**Hold stable promotion.** The new source spent about 8% fewer prompt tokens and made four fewer tool calls. The model took the same number of turns and the runs took longer. The compact CPU worker is fast enough to try, with accuracy limits. Keep visual verification optional.

## Muse-Glimmer 1.5 on the RTX 4070 Ti

The first two live runs used the unmodified GitHub source at `fa2bf5d`. The local Unsloth Studio API used Muse-Glimmer-1.5-30B-Uncensored-IQ3_XXS, 49,152 context, 53 GPU layers, Q8_0 KV, one slot and text-model vision disabled. The runner used seed 42, temperature 0.15, medium reasoning, up to 2,048 generated tokens per response, real in-memory MCP tools and temporary synthetic projects. The reference is the eight common cases from the prior [f471f03 run](../evidence/windows-audit.json) on this machine and profile. The additional retrieval case is excluded throughout.

| Run | Prompt tokens | Completion tokens | Tool characters | Calls | Tool errors | Model turns | Elapsed |
|---|---:|---:|---:|---:|---:|---:|---:|
| Earlier f471f03 | 217,750 | 4,006 | 22,873 | 24 | 1 | 28 | 224.92 s |
| fa2bf5d default | 200,418 | 3,968 | 26,905 | 20 | 2 | 28 | 248.31 s |
| fa2bf5d stream | 200,346 | 3,946 | 26,905 | 20 | 2 | 28 | 237.40 s |

- Each initial request saved 782 prompt tokens. First requests totaled 48,934 versus 55,190. Across all turns the savings were 17,332 (7.96%) and 17,404 (7.99%). Calls fell 16.7% even as tool output grew.
- Reported cached tokens were zero on **all 56 responses**, including streaming with a per-task thread ID and usage reporting. These counters do not establish whether the backend privately reused any KV state. Some reasoning counts were unavailable.
- Streaming took 4.4% less time than default. Both took longer than the earlier reference, by 5.5% and 10.4% respectively. Each ran once, default first. The reference was recorded earlier. Other validation and download work shared the machine. Repeat in alternating order on an idle machine before drawing throughput conclusions.

| Task | Earlier turns | Default / stream turns | Outcome in both fa2bf5d runs |
|---|---:|---:|---|
| Lid | 2 | 3 / 3 | Recovered from a runner rejection and measured 5.2 mm |
| Filename | 3 | 3 / 3 | Found IRIS-901, listed files before trying the typo |
| Shopping | 2 | 2 / 2 | Birch $30 for ten, $3 each delivered before tax, Cedar incomplete |
| Project map | 4 | 3 / 3 | Linked HTML to JavaScript, multiplier 7, result 28 |
| Edit | 4 | 4 / 4 | Changed heading and multiplier in one revision |
| Large revision | 6 | 7 / 7 | Correct Freight and rate 19 edits, extra range read for line 182 |
| Resume | 2 | 2 / 2 | 0.73 mm per side, missing caliper, measure hinge |
| Recovery | 5 | 4 / 4 | Read before patch, recovered from ambiguity, blue header and green footer |

All eight outcomes were correct in each mode. Two tasks deviated from the requested first action. All originals survived. All three modified copies passed content and path checks, including the project with 120 source files and 32 images.

**Separate follow-ups after corrections.** The runner rejected the bundled read-only `tray_report` before it reached MCP. It now permits that call with empty arguments only in the lid case. The rerun used the report and CAD inspection successfully in three turns, 34.37 s, zero errors. The revised guidance cost 43 extra tokens on the initial lid request. A streaming map run with `--keep-reasoning` used three turns, 30.05 s and zero reported cached tokens. It gave the correct files and 28 but called 4 the multiplier instead of the intended 7. Use the explicit input in `map_clear` to investigate. Neither follow-up replaces the full runs above.

## Compact vision on CPU

The test used [Qwen3-VL-2B-Instruct GGUF](https://huggingface.co/Qwen/Qwen3-VL-2B-Instruct-GGUF/tree/main) with the Q4_K_M weights and F16 projector, about 1.93 GB together, in an isolated local directory. Both SHA-256 digests matched the model repository. The worker used six decode and seven batch threads with 120 s startup and 180 s request ceilings, matching the [30B trial](WINDOWS-AUDIT.md). Each used the 440 × 280 red rectangle marked KITE 27.

| Worker | Cold match | Warm green near miss | OCR | Repeated image result |
|---|---:|---:|---:|---:|
| Earlier 30B | 117.70 s | 88.46 s | 102.40 s | 66.83 ms |
| 2B on fa2bf5d | 5.64 s | 2.75 s, false match | 3.05 s | 64.84 ms |
| 2B after correction | 6.16 s | 3.56 s, correct rejection | 4.38 s | 64.72 ms |

The final column measures the worker's result cache, independent of the text model's KV cache. The corrected cold time includes 2.25 s of loading. Uncached requests were about 19–25 times faster than the earlier 30B trial on these fixtures.

The original prompt asked for the verdict first. The 2B model repeatedly said match while describing the wrong color. It also accepted a wrong hole count and a hidden label. The worker now asks for the evidence first and a single final yes, no or uncertain answer. Malformed or multiple answer lines yield uncertainty. Legacy leading verdicts remain supported. No model selection, timeout or user preference changed.

Additional checks with the normal 60 s request ceiling passed six positive and negative color claims. The obscured label yielded uncertainty. Both real Chromium screenshots yielded Juniper 408 and Connected (7.09 s mobile, 8.34 s desktop). The worker accepted four holes and rejected three on the real plate preview (12.35 and 11.83 s). It incorrectly called the lower-left top view isometric in one explanation. Rely on CAD measurements for geometry. Broader photo, dense-label and ambiguous-image accuracy remains unmeasured.

## Desktop and real tool paths

- **Native display.** A temporary 23-tool assistant in the actual Unsloth Studio desktop app used [Books to Scrape](https://books.toscrape.com/). The initial run showed three pictures, attached two unwanted pictures on a titles-only request, then skipped the named covers by reusing an offset after changing focus. Four wrong calls completed before cancellation of a fifth. Guidance now omits focus for natural order, specifies zero pictures for titles and restarts at zero on a new ranking. The API still supports explicit offsets.
- **Same requests, fresh assistant.** One browser call per turn produced three visible covers (A Light in the Attic, Tipping the Velvet, Soumission), titles only (Sharp Objects and Sapiens), then both requested covers in reverse order. The three calls took about 28.9, 14.9 and 20.8 seconds. The desktop showed native tool images. Five distinct nonblank image payloads were confirmed. Thumbnails can blur when enlarged. No vision model inspected these covers. This was one successful repeat.
- **Chromium.** Real MCP calls staged an interactive page, clicked the button and observed Connected at 360, 390 and 1280 px with no overflow. The two PNGs were 390 × 850 and 1280 × 850. The linked report contained no embedded screenshot data and the HTML hash stayed unchanged.
- **CAD.** The real cad-env builder rejected the old mock's hole too close to the edge. A valid four-hole plate at x = ±28 and y = ±11 mm produced an 800 × 800 four-view PNG. Inspection confirmed one valid STEP solid and a watertight 3,196-triangle STL, both 80 × 44 × 4 mm. The part hashes survived inspection. The new test retains both the invalid input and recovery.
- **Scope.** Screenshot and CAD generation ran through the real local MCP server. The compact model read the resulting images separately. Combined automatic vision calls also have simulated-worker tests. Two temporary desktop assistants were removed and the custom 21-tool installation, original favorite, connector settings and model configuration matched the pre-test state. Test conversations may remain in Recents. No private chat, covers or model weights are in the export.

## Reproduction and remaining work

Use the Unsloth Studio Python interpreter with `-I -B` from the repository root. Use the pinned revision above for the original comparison. Run `tests/harness_live.py` and then `tests/harness_live.py --stream` with the model loaded. Run `tests/harness_workers_live.py --vision <model.gguf> <projector.gguf>` for the CPU fixture. Keep raw transcripts local. Run `tests/harness_windows_visual.py` with Chromium and cad-env available to reproduce the real page, negative CAD and successful CAD checks without a model.

After correction all twelve checks below passed. Three of five simulated visual checks initially failed because Windows could not launch a POSIX shell wrapper. The tests now launch Python directly and use parameters from the actual plate manifest. Registration checks the current explicit-request wording for native search.

| Coverage | Passing checks |
|---|---|
| Worker and visual tools | `tests/harness_vision.py`, `tests/harness_visual_checks.py`, `tests/harness_windows_visual.py` |
| Browser | `tests/harness_browser_stack.py`, `tests/browser_images.py`, `tests/harness_regression.py --browser` |
| Context and audit | `tests/harness_turn_savings.py`, `tests/harness_context.py`, `tests/harness_windows_audit.py` |
| Integration | `tests/registration.py`, `tests/harness_registration.py`, `work/deferral/inventory.py` (23 tools) |

For a source rollback, export `fa2bf5d` separately and use its matching instructions, helper and worker together. No installed rollback is required for this trial. Before promotion, repeat the full comparison on the corrected source, investigate cache reporting, vary page order and image ambiguity, and test clean installation, upgrade and rollback on a separate Windows profile. Stable 1.6.3 and the RC2 installer remain unchanged.
