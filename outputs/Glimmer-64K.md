> Historical record from the test workstation. References to local archives, results, private backups and installed paths describe that run. See the repository README for the current release.

# Glimmer 1.5 on the RTX 4070 Ti

## Which launcher to use

Start Unsloth Studio first. Drag a trusted working copy onto **Start-Glimmer-64K.cmd** for BoxTurtle or general coding. For the tested DryBox layout with verify.cjs and results/checks.json, use **Start-DryBox-64K.cmd**. Keep both files and diagnostics.cjs together. The hook prints compact failed checks for fresh reports. It applies only to child processes of that launch. The interactive launchers use normal OpenCode permissions. The benchmark used tighter fixture-specific permissions.

**Start-Glimmer.cmd** requests the original 48K profile. Changing context reloads the shared Unsloth Studio model and can interrupt other sessions. The 64K launcher chain was tested with an appended OpenCode version command. Unsloth Studio returned 65,536 context, 53 GPU layers, one slot, vision off, Q8_0 and Auto. The session ended at 49,152 with the original runtime fields verified. The launchers rely on this machine's installed Unsloth Studio settings for cache and GPU placement. The private pre-update database stays in the working folder.

## Context capacity and speed

Glimmer IQ3_XXS, 53/53 layers on GPU, Q8_0 KV, batch 2,048 and micro-batch 512. No lower precision or smaller micro-batch was needed. Allow room for output, tool definitions, history and tool results. A 65,536-token window with an 8,128-token output allowance leaves at most 57,408 tokens for all input.

| Window | Median input | Speculation off, tokens/s | First streamed token, s | Ordered retrieval |
|---|---:|---:|---:|---:|
| 48K | 539 | 41.06 | 0.53 | 3/3 |
| 64K | 539 | 41.06 | 0.53 | 3/3 |
| 48K | 42,355 | 38.87 | 25.35 | 3/3 |
| 64K | 42,355 | 38.86 | 25.34 | 3/3 |
| 64K | 63,032 | 38.25 | 39.38 | 3/3 |

Each row is the median of three seeded sensor logs, with a tag near each end and the middle. Identical prompts across window sizes. The 64K profile passed a 5% generation-rate tolerance on matched prompts. Near capacity it was 1.6% slower than the 48K long-input reference and 6.8% slower than a short prompt. Reading 63K takes roughly 14 seconds longer than reading 42K. Retrieval tests establish simple recall, not complex reasoning across a whole repository.

A separate 256-token Auto throughput probe produced medians of 62.05 vs 62.16 tokens/s on short prompts and 44.91 vs 45.15 at 42,376 tokens for 48K vs 64K. At 64,693 input it reached 47.54 tokens/s after 40.58 seconds to first token. Maximum tested input was 64,752. These probes exhausted their budget in reasoning. Their false tag flags in auto-speed.csv indicate no visible answer. Use context-trials.csv for retrieval. Rates include reasoning and use reported completion tokens minus one divided by elapsed time between first and last streamed text chunks. Chunk grouping and speculative decoding can affect estimates. The old 19.6 tokens/s result was on a different workload. This test did not isolate its cause.

## Full project runs

| Project | Window and add-on | Agent seconds, both runs | Independent final scores | Mean seconds |
|---|---|---|---|---:|
| BoxTurtle | 48K plain | 204, 214 | 10, 10 | 209 |
| BoxTurtle | 64K plain | 199, 207 | 10, 10 | 203 |
| BoxTurtle | 64K failure diagnostics | 255, 238 | 10, 10 | 246 |
| BoxTurtle | 64K review instructions | 271, 239 | 10, 10 | 255 |
| DryBox | 48K plain | 245, 266 | 10, 10 | 255 |
| DryBox | 64K plain | 347, 302 | 9, 10 | 324 |
| DryBox | 64K failure diagnostics | 279, 218 | 10, 10 | 248 |
| DryBox | 64K review instructions | 281, 294 | 10, 10 | 288 |

Diagnostics saved 23.5% versus plain 64K on DryBox, but only 2.7% versus plain 48K. The 9/10 run left a 578px page at a 390px viewport. Both diagnostics runs finished faster than either plain 64K run. On BoxTurtle, both plain 64K runs passed on their first check. Diagnostics only fired in one run and added no demonstrated benefit. Review instructions eliminated denied commands across four runs, with mixed effects on speed. Leave them optional. Two trials per cell are exploratory. Generation variance, run order, prompt cache reuse and desktop activity can affect results. No combined add-ons, third-party MCP servers or other projects were tested in this series.

## Audit notes

OpenCode v2.6.4, Medium, Auto, 8,128 output limit. Same prompts, clean isolated copies, index.html edits only and node verify.cjs as the allowed shell command. Each 64K condition was repeated in reverse order. Original checker hashes were checked and independent browser verification repeated after agent exit. All 16 final files matched sampled checker fingerprints. Times include agent startup and reporting, exclude independent reruns. A broken Windows preload trial was discarded before scoring and repeated after correcting the path. Browser checks cover supplied behavior, not visual polish or every engineering claim.

Peak sampled 64K project VRAM was 11,888 of 12,282 MiB. Leave headroom for desktop use. The archive includes scripts, fixtures, generated copies, checker results, filtered tool events and sampled telemetry. Auto GPU logging had a buffered tail, so the incomplete last sample was omitted. Scripts are machine-specific research records requiring installed Unsloth Studio, the existing local dependencies and original private runtime snapshot for replay. No credentials or private Unsloth Studio database are bundled. In agent-trials.csv, plus means review instructions and diag means failure diagnostics. Times to first 10 are sampled, and fast consecutive checks can be missed.
