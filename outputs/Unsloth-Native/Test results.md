> Historical record from the test workstation. References to local archives, results, private backups and installed paths describe that run. See the repository README for the current release.

# Glimmer CAD pilot in Unsloth Studio

**Recommendation** Use Unsloth Studio as the everyday interface and keep Glimmer Desk for work that needs execution or independent checks. The pilot supports four specific sample STLs and one saved assembly report. Native chat with a registered connector is the remaining acceptance test.

## What was tested

The resident model was Muse-Glimmer-1.5-30B-Uncensored-IQ3_XXS at 49,152 tokens, Q8_0 cache, 53 GPU layers, one slot, vision disabled and speculative decoding on auto. These fields matched before and after both batches. No reload or 64K benchmark was needed for this integration check.

- The installed Unsloth Studio JSON parser accepted the connector and reconstructed the Windows command correctly. The MCP client launched that command over standard input/output, listed the two tools, measured the bracket, read the tray checks and rejected an out-of-scope path.
- The running Unsloth Studio server's MCP connection test returned HTTP 200 and success against an ephemeral localhost endpoint serving the same two functions. The temporary server was stopped. Unsloth Studio's assistant parser accepted the card with all four starters and the intended settings, with no warnings.
- The installed Unsloth Studio MCP client listed and invoked the functions. A temporary Python harness sent Unsloth Studio-formatted tool definitions to the live /v1/chat/completions endpoint and returned Glimmer’s requested tool results for the final answer. The model chose the tools automatically. The harness handled dispatch. No connector or assistant was saved, and the desktop UI, approval dialogs and automatic dispatch from a saved chat remain untested.
- Prompts were independent. Temperature was zero, reasoning effort medium and the output limit 1,200 tokens per call. The timings below include model calls and tool execution, excluding initial discovery. These measure pilot response time, not peak throughput or a comparison against Desk.

## First comparison

Six paired questions ran with and without a short system prompt, alternating the order. Both conditions routed 6/6 correctly and got the available measurements right. Both suggested an ineffective workaround for an unknown file. File hashes prevent a renamed or replaced sample from passing validation. There is no evidence from these pairs that extra text improved basic tool selection.

## Revised assistant

The new instructions explain the file restriction and the Desk fallback. The second batch also used a temporary 16-character server ID matching Unsloth Studio’s registration format. It repeated the six questions and added two. The naming change and small sample limit conclusions about causality.

| Request | Observed answer | Seconds |
| --- | --- | ---: |
| Bracket inspection | Watertight, 1,928 triangles, 60 × 32 × 30 mm | 12.65 |
| Tray design | 0.35 mm per side, 17 open slots | 12.81 |
| Plate inspection | 3,196 triangles, 4 mm thick | 12.51 |
| Combine two tools | Lid Z 5.2 mm measured, assembly Z 25 mm from saved report | 17.71 |
| Missing motor mount | Referred to Desk without inventing a count | 6.54 |
| General definition | Explained watertightness without tools | 4.08 |
| Proposed file rename | Rejected the workaround and directed the user to Inspect CAD | 5.97 |
| Tray body inspection | Watertight, 1,308 triangles | 14.19 |

All eight responses matched the expected calls and answer checks. The median was 12.58 seconds. See Trials.json for the prompts, replies, tool selections, token counts and timings from all 20 runs. This is a narrow functional test. It does not establish performance on arbitrary uploads, project indexing, file editing, long sessions or CAD generation.

## Workspace verification

An initial Python import picked up the old local hpack.py packaging script, which regenerated the DryBox benchmark CSV and evidence ZIP. Later probes used isolated Python search paths. The ZIP passed its integrity check for all 140 entries. The CSV matched the archived copy, all 12 output hashes matched the original trial files, and the pass totals and rounded medians for all four groups matched the previous report. A byte-for-byte comparison with a pre-run archive was unavailable. No DryBox project file was edited.
