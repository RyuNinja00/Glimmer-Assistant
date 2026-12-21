> Historical record from the test workstation. References to local archives, results, private backups and installed paths describe that run. See the repository README for the current release.

# Glimmer 1.5 baseline, 19 December 2026

## Working configuration preserved

The Unsloth Studio settings database was copied to `work/unsloth-studio-before-baseline.db` before changes. It contains chat history and may contain sensitive data, so the copy remains in the task workspace rather than the deliverables folder. The installed Unsloth Studio executable reports `0.1.937-beta`.

The saved settings record Glimmer IQ3_XXS as the last loaded model, manual GPU memory mode, high reasoning, temperature 1.0, top P 0.95, top K 64, and maximum output 8,128 tokens. Prior logs confirm 49,152 context and Q8_0 KV cache. The earlier conversation records 53 GPU layers, one parallel slot, flash attention enabled, and vision disabled. GPU memory budget is recorded as 0.97. The live checks below confirm the loaded profile.

## Hardware snapshot

NVIDIA GeForce RTX 4070 Ti, 12,282 MiB VRAM, driver 621.47. At inspection, 781 MiB VRAM was used, GPU utilization was 27%, GPU temperature was 33.41°C, and power draw was 10.38 W. Unsloth was closed at inspection. The model file is `Muse-Glimmer-1.5-30B-Uncensored-IQ3_XXS.gguf`.

## Historical performance reference

Earlier controlled tests in the retrieved conversations reported 35.1–35.3 tokens/s at 49,152 context with IQ3_XXS. At 65,536 context they reported 19.6 tokens/s. An autonomous DryBox repair under the working profile passed 10 of 10 independent checks in 6 minutes 50 seconds. These historical figures used different workloads.

## Research guide status

The prior conversation includes the guide's narrative and a link to `Glimmer-1.5-4070-Ti.html` in a cloud scratch location. The HTML file itself was absent from the local locations searched. The live work below addresses reasoning effort and Auto versus Off. Explicit N-gram selection, longer context, persistent prompt caching, and vision offload remain untested.

## Live benchmark after Unsloth startup update

Unsloth updated its backend on launch. The settings database copy predates that update and provides a settings rollback point. The live profile had 49,152 context, 53 of 53 layers offloaded, Q8_0 for both K and V, batch 2,048, micro-batch 512, one slot, flash attention, and vision Off. The local OpenCode launcher requested Glimmer IQ3_XXS, High reasoning, and an 8,128-token response limit.

| BoxTurtle condition | First checker | Independent final checker | Time to first 10/10 | Sampled peak VRAM |
|---|---:|---:|---:|---:|
| OpenCode High, Auto | 10/10 | 10/10 | ~7m 03s | 11,866 MiB |
| OpenCode High, Off | 9/10 | 10/10 | ~6m 15s | 11,732 MiB |
| OpenCode Medium, Auto | 10/10 | 10/10 | ~4m 50s | — |
| Pi 1.10.0 Medium, Auto | 9/10 | 10/10 | ~4m | — |

Times run from prompt submission to the first passing checker write, excluding the agent's final summary. The Off run repaired horizontal overflow from 797 px at a 390 px viewport. Each run started in a clean copy with the original prompt and unchanged checker. The independent checks confirmed the exact output file and its hash. Both explanations described the scale error bounds and plausible causes of mass change other than leakage. Both High runs reached the 8,128-token limit in at least one response. The Auto run reused a loaded process and the Off run reloaded it. One stochastic trial per mode with different initial cache conditions cannot establish a task-time advantage.

The separate counting smoke test reached 52.8 tokens/s on Auto and 35.2 on Off. Auto used N-gram drafting and accepted 270 of 320 drafted tokens. The 8,128-token BoxTurtle response under Auto measured 35.53 tokens/s and accepted 156 of 512 drafted tokens. The capped Off response measured 37.51 tokens/s. These are individual requests with different generated content and should not be treated as a controlled throughput comparison.

The Medium launches both identified local Glimmer and generated a provider configuration with Medium reasoning, 49,152 context, and 8,128 max output. Both outputs passed independent verification. Pi ran with its read, write, edit and shell tools, with extension and MCP discovery disabled. Its first result overflowed to 610 px at a 390 px viewport and passed after one repair. Pi used noninteractive print mode and OpenCode used its interactive Build session. Exact request envelopes, initial cache state and sampling were not matched. The observed times are approximate, and each result reflects a single trial.


## DryBox repair comparison

Both Medium trials started from SHA-256 `6cde32ea68a2d8b36386053d6f379b849b4322b7b9d55065066b5ab3268b2a67` and used the supplied text-only repair prompt. The unchanged verifier scored the original 3/10.

| Harness | Observed progression | Independent score | Outcome |
|---|---|---|---|
| OpenCode Medium, Auto | 3 ? 8 ? 10 | 10/10 | Passed all 13 diagnostics and the 390 px layout check |
| Pi Medium, Auto | 3 ? 9 | 9/10 at pause | Page measured 578 px at a 390 px viewport when the user paused the run |

OpenCode took 3m 29s from its first recorded event to the passing checker snapshot, excluding startup and the final summary. Its final file SHA-256 was `11642fc5a72f10b60e3d7e19f8a77581b54791b9a5975ee0b84a391fa0f53189`. The verifier matched the original byte for byte. Across 204 samples beginning partway through the run, GPU memory peaked at 11,798 MiB, temperature at 70.92 ?C and power at 279.91 W.

OpenCode ran in JSON mode with a permission file limiting edits to index.html and shell commands to node verify.cjs. It recovered from a denied compound shell command. Pi ran with native tools in print mode. Its interrupted trial is a checkpoint. Pi's BoxTurtle summary claimed a first-pass 10/10 despite an observed 9/10 before the final pass. Use the independent result and file fingerprint for acceptance. Scores cover the supplied checks. Visual polish and broader engineering accuracy need separate review.

## Working setup

Use OpenCode Medium with Auto for routine development. Keep High available for difficult repairs. The evidence covers two web application tasks with one trial per condition. Repeated trials, other domains and longer contexts remain open. Retain project instructions, local test tools and independent verification as the default tool set. Pi 1.10.0 is available under work/pi-harness for scripted comparisons. No additional MCP service was needed for these offline tests.

With Glimmer loaded in Unsloth Desktop, drag a working-copy folder onto Start-Glimmer.cmd. It uses the existing OpenCode installation under the local tools folder and standard approval settings. To choose High from a command prompt, run `Start-Glimmer.cmd "C:\path to working copy" high`. The Medium launch was verified in the isolated DryBox directory. The launcher requests the model, context, response limit, effort and Auto decoding. It relies on the saved Unsloth Studio settings for GPU placement, cache type and vision.

For a benchmark, start `python record_run.py "path to app directory" "new results directory"` before submitting the task. Stop it with Ctrl+C after the agent finishes. It polls GPU 0 and saves new checker snapshots for these two fixture layouts. Fast consecutive writes can occur between samples. Run the original verifier independently after generation. The evidence archive contains the local outputs, checkers, scores, available telemetry and a filtered OpenCode tool trace. The pre-update settings database stays in the private work directory.

[OpenCode permissions](https://opencode.ai/docs/permissions/) ? [Pi automation modes](https://github.com/earendil-works/pi)
