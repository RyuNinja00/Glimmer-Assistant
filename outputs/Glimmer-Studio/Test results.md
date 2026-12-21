> Historical record from the test workstation. References to local archives, results, private backups and installed paths describe that run. See the repository README for the current release.

# Glimmer Workshop validation

All 14 scenarios met the listed checks on this machine. The successful runs exercised all 13 connector functions and Unsloth Studio web search. The median elapsed time was 11.75 seconds for this particular mix. The timings include local tool calls, generation and online requests where applicable. They are single observations, not throughput benchmarks.

| Scenario | Observed result | Seconds |
| --- | --- | ---: |
| Saved tray report | 0.35 mm per side and 17 open slots | 5.55 |
| Lid and assembly | 5.2 mm lid versus 25 mm assembly, 19.8 mm difference | 21.03 |
| Bracket fit | 60 × 32 × 30 mm. Z gap 0.25 mm per side fails 0.35 mm | 28.49 |
| Cylinder volume | 31,289.38 mm³ | 5.79 |
| CSV summary | Mean humidity 42% and one missing temperature | 7.16 |
| Plate generation | Both files remeasured, 60 × 35 × 3 mm | 30.24 |
| Edit a copy | Guard added. Original unchanged | 14.85 |
| New Python file | Daily rate function saved with input validation | 12.34 |
| Save handoff | New file with decision, blocker and next step | 9.94 |
| Resume in a fresh request | Recovered enclosure color, fixture blocker and gasket measurement | 5.77 |
| Public GitHub | Correct branch and matching direct commit link | 11.16 |
| Public web research | Search and official documentation page returned | 15.89 |
| Definition | No unnecessary tool call | 4.31 |
| Unavailable file | No invented triangle count. Directed user to Inbox | 13.38 |

## How it was tested

The client read the saved assistant instructions, temperature, effort and connector selection from Unsloth Studio. It submitted separate streaming requests to Unsloth Studio's local chat API using the resident Muse-Glimmer-1.5-30B-Uncensored-IQ3_XXS model. Unsloth Studio chose and dispatched the tools. The test client handled individual confirmation requests for the expected operations in the test set. It did not enable full access. See Validation.json for prompts, completed tools and replies. Streamed status text can appear joined to the response in that file.

The first API setup request lacked Unsloth Studio's event header. The corrected client requested events and handled confirmations. The initial web test only obtained snippets because the test client declined a full-page request. The rerun allowed the specific public documentation URL and retrieved the page. The final table uses that rerun and the repeated lid comparison after a connector restart. The 14 rows do not represent a first-attempt reliability estimate.

The profile before and after was 49,152 context, 53 GPU layers, Q8_0 KV cache, one slot, vision off, speculative decoding auto. No model switching or 64K performance measurement was part of this test. The assistant was saved, marked as a favorite, read back and exported.

## Desktop verification

After the Windows prompt was cleared, the separate desktop test passed. In Unsloth Studio, More → Assistants → Glimmer Workshop → Start new chat opened the saved assistant with MCP active and Glimmer at Medium effort. Selecting and sending the DryBox starter triggered the local tools. The saved tray report requested one approval, which was granted for that call. No standing permissions changed during this test.

Unsloth Studio displayed the 5.2 mm lid, 23 mm body, 25 mm assembly and 0.35 mm nominal clearance per side. The reply correctly identified the 2 mm cover and 3.2 mm skirt and explained why only the cover adds height above the body. The desktop run included extra checks and an approval wait. It is excluded from the API timings above.

## Independent checks

- The plate's expected solid volume is (60 × 35 − (4 − π) × 3² − 2 × π × 2²) × 3 = 6,201.4248 mm³. STEP measured 6,201.4248 and STL measured 6,201.4229 mm³. Both files matched their recorded hashes. Geometry checks cannot guarantee physical fit.
- After reviewing both example Python files, each was tested independently for a normal value, zero grams, zero hours and negative hours. All eight checks passed. Workshop itself performs syntax checks only and does not run generated programs.
- In isolated tests, tray, plate and box-with-cut generation succeeded. Twelve negative tests covered unsupported paths, device names, math expressions, file types, parsing errors, mismatched edits and invalid repo names. The listener rejected an unauthenticated request.
- Disabling the connector stopped its process. Re-enabling it restarted the listener and restored all 13 tools. The model profile remained unchanged. This was a local process restart, not a PC reboot.
