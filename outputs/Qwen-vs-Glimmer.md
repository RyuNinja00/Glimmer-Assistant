> Historical record from the test workstation. References to local archives, results, private backups and installed paths describe that run. See the repository README for the current release.

# Qwen4 versus Glimmer 1.5 on the user's 4070 Ti

**Keep Glimmer for autonomous work.** Use OpenCode Medium, Auto speculative decoding, 65,536 context, Q8_0 KV, vision off, one slot, 8,128 maximum output. Keep the plain harness for BoxTurtle and the failure diagnostics hook for DryBox. Qwen is a promising option for short, read-only extraction from long text when system memory permits.

## Matched coding trials

The six paired conditions use the same two prompts, source fixtures, checker scripts, output allowance, Medium effort and OpenCode permissions. Each row includes two trials per model. Times in seconds include agent startup, edits and verification, excluding model load and the independent verifier. X denotes a runner failure. Times for interrupted runs are approximate from the final GPU sample.

| Task at 64K | Glimmer scores and seconds | Qwen scores and seconds |
|---|---|---|
| BoxTurtle new build | 10 (199), 10 (207) | 10 (318), 10 (305) |
| DryBox repair | 9 (347), 10 (302) | X (404), X (496) |
| DryBox with diagnostics | 10 (279), 10 (218) | X (299), 10 (347) |
| Verified 10/10 within limit | 5/6 | 3/6 |

Glimmer's recommended task-specific pair passed 4/4 versus Qwen's 3/4. Mean BoxTurtle time was 203 versus 311 seconds. Three Qwen Medium repairs exhausted the output limit on repeated reasoning and left the original file untouched, verified by SHA-256. The original DryBox scores 3/10. One independent recheck during a model load scored 2/10 due to a 3.5-second browser navigation timeout. A fresh recheck after rollback scored 3/10. The CSV retains the first result. Neither score qualifies.

## Qwen tuning

With reasoning explicitly off, all four plain or diagnostic DryBox attempts eventually reached 10/10. Only one met the three-repair rule. Plain scored 9 and 9 at the limit. Diagnostics scored 7 and 10. Both plain BoxTurtle runs stalled before producing an app. Adding review instructions produced no qualifying passes in four more trials. The two BoxTurtle runs again produced no app. The DryBox runs scored 7 and 3 within budget and 9 and 3 when stopped. Six reasoning-off workers were stopped manually after repeated unproductive actions. Their elapsed times are censored. No access limits were relaxed.

A repair is counted when the next observed checker run sees a different file digest. The first build or unmodified DryBox baseline is round zero. Identical consecutive rechecks count once. The harness sampled checks roughly once per second. Very rapid writes can be missed. A qualifying run must finish normally with at most three repairs and a matching independently verified 10/10 file. Missing apps are scored zero by convention. Automated checks do not fully evaluate visual polish or engineering explanations.

## Retrieval at 65,536 context

Three seeded runs per row with speculation off, temperature zero and the same ordered tag task. Each model recovered all three tags on every run. First-token times include streamed reasoning. Median times and generation rates use each tokenizer's units.

| Input | Glimmer tokens | Qwen tokens | First token G / Q (s) | Generation G / Q (tokens/s) | Total G / Q (s) |
|---|---:|---:|---:|---:|---:|
| 20 rows | 539 | 516 | 0.53 / 0.74 | 41.06 / 82.92 | 6.12 / 1.34 |
| About 42K tokens | 42,355 | 42,446 | 25.34 / 13.88 | 38.86 / 69.04 | 30.21 / 14.67 |
| Same 2,501 rows | 42,355 | 57,906 | 25.34 / 18.97 | 38.86 / 65.84 | 30.21 / 19.77 |
| Near capacity | 63,032 | 62,827 | 39.38 / 20.60 | 38.25 / 64.71 | 44.03 / 21.35 |

Qwen used 37% more tokens for the same numeric log. The 48K Qwen test rejected it. Reserve room for tool output and replies. The equal-token rows use different input lengths, 1,845 versus 2,501 rows and 2,710 versus 3,700 near capacity. Glimmer's 42K row is reused. Qwen's replies were shorter, including reasoning. The speed figures from these short answers are specific to retrieval.

## Operating constraints and evidence

Tested on the installed Qwen4-35B-A3B-abliterated UD-IQ4_XS and Muse Glimmer 1.5 30B IQ3_XXS builds. Qwen used Unsloth Studio automatic placement with a GPU expert cache and substantial host memory. Glimmer used 53 GPU layers. Free physical memory dipped to 0.03 GiB and remaining system commit to 0.27 GiB during Qwen testing. These are system-wide measurements. The local model copies total 32.04 GB in work/qwen-model. The original first shard in LocalAI/Models was empty. The intact copy came from a separate local model directory. No download was needed. Both original locations are unchanged.

The three test batches restored and verified the saved Glimmer 49,152 Auto runtime. No benchmark is still running. The two Glimmer repeats per cell were taken earlier on this machine and were not interleaved with Qwen. This comparison applies to these builds and tasks. Different quantizations, chat templates, tool integrations and reasoning settings could change the result.

The CSV contains 12 prior Glimmer and 16 new Qwen project trials. Names containing q64 are Qwen. Direct means reasoning off, plus means review guidance and diag means failure diagnostics. The evidence archive includes the check snapshots, trial outputs, telemetry, filtered traces, and local research scripts. Model weights, private runtime snapshots and credentials are excluded.
