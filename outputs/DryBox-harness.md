> Historical record from the test workstation. References to local archives, results, private backups and installed paths describe that run. See the repository README for the current release.

# Glimmer 64K on DryBox Lab

Use failure diagnostics, the short project notes and a fresh source map when repair quality matters. Verify the result independently. Diagnostics alone were typically quicker. The map alone did not improve this task.

| Additional material | Original suite passed | All 16 passed within budget | Median agent time |
|---|---:|---:|---:|
| None | 3/4 | 1/4 | 3m35s |
| Source map | 1/2 | 0/2 | 5m33s |
| Project notes | 2/2 | 1/2 | 3m51s |
| Both | 4/4 | 3/4 | 4m39s |

The initial eight runs tested each condition twice in reverse order. After inspecting those results, I repeated the control and combined setup twice each. In that second batch each passed 16/16 once. The overall difference is encouraging but uncertain. A slow failed control took 542 seconds, so the average favored the combined setup even though the median favored the control. Every run still read the full app. The combined setup averaged 30,245 reported input tokens versus 29,677 for controls. There was no demonstrated context saving.

## Use on this computer

1. Drag a trusted DryBox Lab folder or index.html onto Prepare-DryBox.cmd. It creates a new isolated working folder, prints its path and keeps the original untouched. It copies only the app and supplies the benchmark verifier, instructions, source map, notes and restricted OpenCode permissions. It does not carry over other files or project rules. Check the notes against newer versions.
2. With Unsloth Studio running and no other active generation, drag the printed folder onto Start-DryBox-64K.cmd. Send your repair request. The launcher changes the shared Unsloth Studio context. Start-Glimmer.cmd requests the previous 48K profile.
3. After editing, drag the working folder onto Check-DryBox.cmd. It checks a new copy offline and prints the path to a JSON report. Exit 0 means both suites passed, 1 means a failed check and 2 means a setup or execution problem. Inspect the changes before adopting them. Nothing merges automatically.

Leave these files in outputs with the adjacent work folder. They depend on this machine's Python, Node, Playwright, local OpenCode and Unsloth installation. The helper scripts were smoke-tested with isolated copies. The benchmark used noninteractive OpenCode. An interactive session may behave differently. The preparation helper also accepts --profile base, map, memo or mapmemo from Python.

## What was tested

Glimmer IQ3_XXS, 65,536 context, Q8_0 KV, 53 GPU layers, one slot, no vision, Auto decoding, OpenCode Medium and 8,128 maximum output tokens. Every run started from the same original file and prompt. Agent time excludes the independent rerun. One control and one map-only attempt exceeded the three-repair instruction and ended at 9/10. The limit was scored from consecutive distinct file hashes rather than enforced by the process. Both missed 390px layout. All original checker and output hashes were verified.

The six additional checks ran separately after generation. They test editing after sorting, deleting the second of two identical timestamps, rejecting negative outside RH, importing five columns with zero RH, importing three reordered columns and 360px page width. They are new regression checks, not retroactive changes to the original score. The reordered import check expects automatic header mapping without user intervention. The six checks are useful on the tested fixture and do not cover every valid workflow or guarantee visual quality.

The source map lists same-file JS functions and CSS landmarks. Project memory here is a fixed, reviewed note reused across runs. No persistent service, automatic learning or multi-repository index was installed. The evidence archive includes copies of the trial outputs, scoring scripts, original fixture, filtered tool traces, extra checks and telemetry. GPU energy estimates integrate whole-GPU sampled power. The private rollback record and installed dependencies are excluded. Both batches restored the saved 49,152 Auto configuration and verified all recorded runtime fields.
