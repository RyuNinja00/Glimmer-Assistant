> Historical record from the test workstation. References to local archives, results, private backups and installed paths describe that run. See the repository README for the current release.

# Workshop 2 verification

**The assistant diagnosed the practice site's two faults, fixed a copy, and reran the browser tests.** The request gave symptoms and expected behavior. It did not identify the bad lines, CSS property or multiplier. This run took 44.56 seconds. It made nine tool calls including two browser checks.

Open the repaired practice site · Review its changes · Before · After

| Viewport | Original output | Original overflow | Repaired output | Repaired overflow |
| --- | ---: | ---: | ---: | ---: |
| 360 px | 24 | 308 px | 48 | 0 px |
| 390 px | 24 | 278 px | 48 | 0 px |
| 1280 px | 24 | 0 px | 48 | 0 px |

The expected value was 12 grams × 24 hours per day ÷ 6 hours = 48 grams per day. A second run with explicit edit instructions also passed in 30.50 seconds. For each copy, independent tests verified zero grams, fractional grams, zero hours and negative hours at all three widths. All 24 additional checks passed. The original app still has both deliberate faults. The unchanged index.html matched the source byte for byte, and the staged files matched their recorded hashes.

## CAD comparison

Both versions ran the same two prompts twice with a fresh message history. We tested version 1, version 2, version 2 again in reverse question order, then version 1 in reverse order. We restored version 2 and verified 16 registered functions, seven starters and unchanged model settings.

| Question | Version 1 times | Version 2 times | Version 1 calls | Version 2 calls |
| --- | --- | --- | --- | --- |
| Bracket fit | 18.04 s, 10.55 s | 16.80 s, 12.92 s | 2, 2 | 1, 1 |
| Lid and assembly | 15.59 s, 12.94 s | 10.77 s, 8.42 s | 3, 2 | 1, 1 |

The fit test found Z had 0.25 mm per side against a 0.35 mm requirement. The lid measured 5.2 mm and the saved assembly was 25 mm with a 0.35 mm lateral clearance per side. The fewer calls came from returning the requested fit or saved comparison with the measurement. Only the lid comparison was consistently quicker. With two runs per question these results cannot establish general speed improvements.

## Test scope

The client used the saved assistant's instructions, connector selection and generation settings through Unsloth Studio's streaming chat API. Unsloth Studio dispatched the tools. The client answered individual approval requests for the test fixtures. The desktop click path was verified previously with Workshop 1. The Workshop 2 runs used the API and allowed up to nine calls per request. An existing desktop chat might need to be reopened or a long task continued.

The locally loaded Glimmer IQ3_XXS ran at 49,152 context, 53 GPU layers, Q8_0 KV, one slot, vision off and speculative decoding auto. No 64K or throughput benchmark was run. Online services were outside this comparison.

Other version 2 checks covered project navigation, an unchanged-copy layout audit, CSV statistics, the saved handoff, cylinder volume, an unavailable STL and a general question. Component checks included rejection of path traversal, unsupported steps, changed files, ambiguous edits and malformed dimensions. The browser reported script errors and blocked an external script test. These are functional checks on small fixtures. The browser supports trusted staged static sites with limited interactions. It cannot certify an arbitrary website, backend, package or visual design.

[See requests, completed tools, replies, timings and browser reports](Workshop%202%20evidence.json)
