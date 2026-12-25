# Glimmer Assistant · Harness V2 development record

> The [owner goals](#what-the-owner-wants) still apply. The version table, test results and next steps describe December 22, 2026, before RC3. See the [handoff](../HANDOFF.md) for the present state.

Updated December 22, 2026 on [codex/harness-v2](https://github.com/RyuNinja00/Glimmer-Assistant/tree/codex/harness-v2). See the [Windows audit and comparison](WINDOWS-AUDIT.md).

**Keep 1.6.3 stable.** The development PC has the customized 21-tool installation. The 23-tool source was evaluated using separate projects and a temporary assistant. The [desktop retest](#what-the-owner-retest-exposed) is the reason for the image changes. The historical results below describe earlier builds.

## What the owner wants

Build a locally hosted personal assistant that comes as close to **Astra's capabilities** as practical on consumer NVIDIA hardware. Astra is the owner's reference for how an agent should work. There is no measured parity claim. The test is whether a person can state a goal in ordinary language and trust Glimmer to carry the work through, explain what happened and pick it up again later.

**Uncensored operation is a primary product requirement.** Preserve the chosen model's personality, breadth and user freedom. The owner wants the least filtered supported defaults throughout installation, Unsloth Studio, Glimmer and every tool. Ordinary public searches should request SafeSearch off out of the box. Users can choose stricter settings. Keep the choices visible and reversible. Preserve explicit preferences and working customizations on upgrade.

- **Take initiative.** Choose relevant tools, inspect the results, plan the next action and finish multi-step tasks. Recover from wrong names, ambiguous edits, empty indexes and partial responses. Ask for help when a real choice, permission or missing input prevents progress. Avoid making users learn tool names or supervise repeated calls.
- **Prove the result.** Read back changes, run the relevant test and check the original. Cite the document page, spreadsheet cell, source link, CAD measurement or changed file. Distinguish what was searched, fetched, attached, displayed and visually verified.
- **Work across projects.** Map a codebase, trace a UI through its dependencies, edit several files, test the behavior and preserve unrelated files. Navigate long documents without filling the context. Resume the correct revision with exact dimensions, preferences, evidence, blockers and next actions.
- **Support real daily work.** Cover software and mobile web projects, mathematical checks, engineering and CAD, documents, research, discussions, product discovery, delivered-price comparisons, pictures and eventually visual understanding. Prefer deterministic calculation, inspection and verification wherever the computer can supply the answer.
- **Stay local and customizable.** Keep inference, project history and personal settings under owner control. Public queries and page requests leave the machine. Never include private project data in them. Preserve original files, network destination checks, credentials, account permissions and rollback. No background training or silent ingestion of chats.
- **Make it usable by friends.** Aim for one trusted download, a double-click, clear graphical prompts, hardware selection, progress, automatic dependencies and a verified first answer. Keep the normal path free of terminal commands and config editing. Explain downloads and Windows trust honestly. Keep developer recovery procedures separate.

### How to handle a missing result

Follow [AGENTS.md](../AGENTS.md). Never turn a development assistant's own limitations into Glimmer filters, hidden refusals or disabled tools. Before proposing a capability reduction, explain the affected users and inputs, evidence, false positives, alternatives and reversal. Get explicit owner approval for changes outside the authorized scope. A quality fix must preserve legitimate uses such as inspecting a tiny icon on request.

| Layer | Current behavior and responsibility |
| --- | --- |
| Model and setup | Both offered Muse-Glimmer downloads are Uncensored variants. Setup respects a loaded model. A model may still decline, misunderstand or choose a poor tool. Check the actual prompt and tool call. |
| Workshop | Since RC2, fresh installations and missing settings request off for research and shopping. Saved settings survive upgrades. Users can change the preference or request a one-off override. Inspect `safe_search_requested` and per-provider results. |
| Native Unsloth Studio | In the tested version the native search schema had no SafeSearch switch. Native image search requested moderate and text search inherited provider behavior. Native search remains available. A Workshop setting does not control it. |
| Provider and website | An empty index, irrelevant hits, robots policy, an unavailable policy file, a challenge, an account requirement and an HTTP denial have different meanings. Record the actual response. Providers can ignore a requested mode. |
| Client and harness | A pending panel decision, Chromium failure, unsupported format, hidden Markdown image or a local request budget needs its own explanation. Never describe these as site censorship. A successful tool call can still return no useful result. |

This is why the owner goal cannot yet be described as “100% unfiltered” across every layer. Keep narrowing the gap, report which layer made each decision and retain a working alternative when one is available.

## Which version is where

| Milestone | What it means |
| --- | --- |
| [workshop-v1.6.3](https://github.com/RyuNinja00/Glimmer-Assistant/releases/tag/workshop-v1.6.3) · `f3f0a58` | Public signed stable download and rollback reference. `main` at `d0f4eab` added documentation, workflow and checksum changes. Use the tag for runtime comparisons. |
| [RC1 · cf71e39](https://github.com/RyuNinja00/Glimmer-Assistant/commit/cf71e399922ccbaa402638e89865ea6fbfc1733a) | First integrated V2 candidate, Windows 2.0.0.1. Later project paging and search changes are separate. |
| [95c6c76](https://github.com/RyuNinja00/Glimmer-Assistant/commit/95c6c764cda3f6541af049096fb00fd54e7fdd3c) | Smaller project maps, revisions and resume responses. Later deployed to the customized source installation and exercised in desktop chats. |
| [RC2 · 3870c8d](https://github.com/RyuNinja00/Glimmer-Assistant/commit/3870c8d239a7e32d737595eee12c97d5f50d085d) | Signed local Windows 2.0.0.2 candidate with project context work and search defaults. Its executable predates the picture changes. |
| [61ba146](https://github.com/RyuNinja00/Glimmer-Assistant/commit/61ba1462ffded3ee5a143c1e902319b0ee4d8f21) | Latest runtime in the development branch. Workshop image attachments, paging, browser guidance and search fallback. The customized installation received targeted updates. No signed build of these changes yet. |

The public template and the personal favorite differ intentionally. The installed copy retains personal instructions, local research wording, settings and registration. A source checkout, the installed helper, the saved favorite, cached tool schemas and an executable payload are separate things to verify. Never ship a private copy as the template.

## How the harness evolved

### From model tuning to one assistant

The early work compared context sizes, reasoning, speculative decoding and alternative models. DryBox tests exposed the value of independent verification, source outlines and short notes. Lab and Desk explored project copies, retrieval, CAD and handoffs. The native CAD pilot demonstrated actual tool discovery in Unsloth Studio. The product converged on **Glimmer Workshop**, one saved assistant and one connector. Lab still supplies CAD functionality. See the [architecture history](BACKGROUND.md).

The early capability audit led to permanent owner rules, recovery procedures, live MCP browsing and tests for behavior that had been lost. [Project memory](LEARNING.md) added scoped preferences, verification fingerprints, CAD and browser regression recall and optional local Pi advice. A newer draft must not inherit a passing result for an older copy. Windows releases added graphical setup, model choice, browser dependency fixes and retries for delayed tool discovery. The [stable Windows record](WINDOWS-TEST.md) identifies exactly where first-run testing stopped.

### Gemini proposal and Codex integration

Gemini supplied a 17-file proposal with better editing hints, project discovery, math, workbook and CSV summaries, CAD and browser diagnostics, research and shopping, optional Reddit access, preference writes, tests and documentation. Review reproduced failures outside its supplied tests. Codex integrated the useful pieces, corrected regressions and exercised the real tool interfaces. **Do not reapply the original patch.** The [RC1 record](HARNESS-V2.md) preserves the test scope and unsuccessful attempts.

| Observed issue | Change that went into V2 |
| --- | --- |
| Literal pipes split searches and an extra term could disappear | Preserve literal queries. Explicit `any_of` accepts one to six bounded terms and reports invalid input. |
| Continuation lost a long line beside a match | Reconstruct the context window and continue from the saved line and column. Later tests added escaped text and stale cursor recovery. |
| Close-name hints exposed excluded names and harmless documentation blocked mapping | Share file eligibility checks, keep exclusions generic and continue with other files. `app.env.md` remains usable. A benign `token.json` can still require a redacted copy under a different name. |
| Late action items disappeared and normalized memory keys collided | Extract actions and blockers before shortening previews. Prefer exact matches, report ambiguous aliases and require exact identity for changes. Flush, sync and replace saved state with cleanup on failure. |
| Long reports buried actual changes and warnings | Lead with changed and unchanged counts, paths, omissions and bounded diagnostics. Preserve the full manifest and diff. Check relative HTML, CSS, JavaScript and Python references, DOM IDs and paths escaping the project. Static warnings remain advisory. |
| Broad exponent limits rejected useful math | Return the finite result of `1.001**1500` and a controlled overflow for `2**5000`. Improved CAD geometry and browser layout messages give the model a concrete next check. |
| An unknown shipping cost could look like the best deal | Group by currency, separate known delivered totals from incomplete offers and show pack and unit bases. Retain source rows on disk. |
| Browser and API failures could be confused | Bound wildcard matching, distinguish an article about age checks from a visible challenge and keep public outcomes intact. Optional Reddit uses a separate worker, Windows DPAPI, fixed destinations, bounded requests and parent IDs. Synthetic tests covered failures. Live authorized Reddit and short-link resolution remain unverified. |

### Making large projects practical

The chat client could clip a complete tool response at 16,000 characters. A valid edit could push the diff beyond 24,000. The [project context work](PROJECT-CONTEXT.md) moved matching files and local relationships forward, added resumable map pages and made large MCP revision results compact. Full Python results, explicit full mode and complete saved evidence remain available.

On the installed desktop, the assistant read a 2,700-character escaped line across pages, traced a project, changed two files and read both back. Independent checks covered all 152 files, including 32 images, and confirmed 150 unchanged. Desktop map navigation reached page two. The installed handler covered all five pages. Separate desktop checks exercised continuity, typo recovery, Chromium, math and the 5.2 mm tray lid.

### Search defaults and web pictures

Quick lookups could take the native search path even when the owner wanted filtering off. RC2 changed Workshop's default and routing, added explicit provider parameters and kept overrides. Later work removed duplicate phrases differing only in case, retried when an entire batch failed relevance or product checks, and added DuckDuckGo as a last fallback for off and on. The price of fallback can be extra latency and additional public provider requests.

An earlier private follow-up lasted about 354 seconds over 13 calls. Roughly 224 seconds coincided with browser decisions. That run also exposed blocked remote Markdown, a native webview problem and inference errors involving adjacent assistant messages. The browser helper now delivers native MCP image blocks with a separate text receipt, supports a continuation offset and favors ordinary reads before interactive navigation. The underlying Unsloth Studio browser and inference code was unchanged.

In a controlled public catalog test the first implementation fetched four unrequested pictures and opened the interactive panel for a titles-only question. Adding page-order labels and paging reduced that follow-up from four calls in 51.63 seconds to one in 35.05 seconds. Asking for the two covers then took one call and returned the correct pair. See the [desktop test and recovery notes](CAPABILITIES.md#browser-images-and-search-recovery).

## What the measurements support

Two independent eight-task comparisons used the local API with real MCP schemas and handlers on temporary projects. Each figure is one observation per task. The two RC1 samples differ. Do not combine the rows into a speed claim for the latest desktop build.

| Matched comparison | Total seconds | Calls | Cumulative prompt tokens | Raw tool characters |
| --- | ---: | ---: | ---: | ---: |
| [Stable → RC1](../evidence/harness-v2.json) | 227.11 → 189.79 | 25 → 22 | 209,496 → 197,150 | 79,923 → 74,580 |
| [RC1 → project context revision](../evidence/project-context.json) | 226.11 → 175.80 | 24 → 23 | 204,369 → 167,221 | 77,568 → 22,644 |

The first comparison saved all three calls on continuity. The other seven tasks together used 3,557 more prompt tokens. In the second comparison the large revision fell from 70.18 to 38.11 seconds and its peak prompt from 19,041 to 9,722 tokens. Together, the large edit and handoff accounted for 48.45 of the 50.31 seconds saved. Shopping, CAD and filename recovery took longer in that trial. Both versions sometimes listed files before trying the requested name. An ambiguous multiplication question needed a clearer follow-up. Keep these failures in future comparisons.

## What the owner retest exposed

The [sanitized run record](../evidence/browser-follow-up.json) covers three consecutive responses on the installed post-RC2 harness. It contains measurements only. Saved tool results and backend events show what was delivered to the client. They do not establish that every image was visible or depicted the requested subject.

| Request | Time including tools | Tool calls | Saved image blocks | Finding |
| --- | ---: | ---: | ---: | --- |
| Three pictures | 55.176 s | 3 | 3 | Two of four search phrases returned zero matching links. The first image host returned 403 for its robots file. The next page supplied two substantial files and a blank pixel. |
| More specific request | 40.380 s | 3 | 4 | Chromium failed after receiving the first document. The next source supplied three larger files and the same blank pixel. The requested detail was unconfirmed. |
| Continue looking | 41.671 s | 5 | 18 | The reader fetched batches at offsets 4, 8, 12, 16 and 20. The final batch returned two attachments and four unsupported SVG candidates. |

The three responses took **137.227 seconds**. About 43.685 seconds fell between backend tool calls and results, already included in that total. The rest includes model work and orchestration. There were two research calls, nine Workshop reads and no native navigation. Both searches requested SafeSearch off. The earlier approval wait and HTTP 400 problem did not recur in the observed interval. The tasks differ from the earlier run, so subtracting their times would misstate the performance change.

**Why success was overstated**

1. Of 25 saved attachments, 24 had unique bytes. The same fully transparent 68-byte, 1×1 PNG appeared twice. Each time it shared a label with a larger file. That leaves 23 other attachments. Their relevance remains unverified. The reader validates decoding, type and maximum size but accepts a fully transparent pixel. Its duplicate set lasts one call.
2. The last source had **26 candidates** across the second and third responses. Of these, 22 became attachments, including one blank, and four failed as SVG. Reaching the end of the list did not mean Glimmer visually examined 26 pictures. The model acknowledged uncertain labels but overstated coverage. An earlier successful image receipt also said `no_readable_content` because the status described text.
3. Vision was off. Metadata can help rank a candidate but cannot confirm a visual detail. The model kept downloading pictures while looking for a label. Some final labels had no overlapping request terms. The existing ordinary label list is bounded and can omit items.
4. Two research pages returned HTTP 307. A separate browser call reported only “Chromium action failed” after a URL change. The record cannot establish a common cause. A robots file returning 403 also differs from the image itself returning 403. Preserve those distinctions.

## Next engineering work

The following order is a proposed implementation plan. None of these fixes is claimed in `61ba146`.

| Priority | Work and starting point | Evidence needed to close it |
| --- | --- | --- |
| 1 | In [browser-read.cjs](../outputs/Glimmer-Studio/browser-read.cjs) associate lazy sources with their displayed element. In [browser_reader.py](../outputs/Glimmer-Studio/browser_reader.py) detect invisible placeholders after decoding, prefer the real source and continue filling the requested batch. | Test a real file plus its transparent placeholder, repeated bytes at different URLs, a valid small icon, an explicit request to inspect a pixel and an all-placeholder page. Three requested photos must yield three usable files or an accurate shortfall. Avoid blanket size or content exclusions. |
| 2 | Separate candidate, attempted, failed, duplicate, attached and visually verified counts. Report unsupported formats explicitly. Keep text and image statuses independent. Update the [assistant guidance](../outputs/Glimmer-Studio/Instructions.txt) to use those counts. | Reproduce the 26-candidate case with synthetic data. Check the last cursor, the reason for each omission and the model's final wording. Do not count a text label as a visual match. |
| 3 | Make metadata paging and ranking useful before image transfer. Keep duplicate state scoped to the current request or conversation. Handle changed order and focus. Allow a deliberate repeat. | A titles-only request sends no preview attachments. An uncertain attribute triggers a metadata pass or a more relevant search. Verify continuation across batches, a changed page, a new chat and an intentional request for the same picture. Track bytes and calls. |
| 4 | Improve browser failure reporting and research recovery in [research_tools.py](../outputs/Glimmer-Studio/research_tools.py) and the Chromium helper. Identify the failed operation and distinguish a redirect, policy lookup, timeout, permission wait and local failure. | Exercise synthetic redirect chains, missing destinations, a failed action after navigation, ordinary success, two empty queries followed by a useful one and full exhaustion. Record timing without logging credentials, sensitive URLs or raw page contents. |
| 5 | Evaluate optional local vision independently. Compare descriptions against known examples and measure latency, memory pressure and impact on the text model. | Keep the current text profile intact. Demonstrate a correct match, a near miss and an uncertain example before claiming inspection. Verify available hardware first. A second GPU has been discussed only. |
| 6 | Extend local retrieval where measurements justify it. Start with existing maps, symbols, document passages, verified outputs and scoped project memory. Compare lexical retrieval with hybrid retrieval or RAG on larger projects. | Measure useful passages retrieved, missed dependencies, stale results after edits, cross-project isolation, cumulative tokens and task accuracy. Preserve exact search, direct file reads and a reversible index. No new indexing service is assumed. |

Start with [browser_images.py](../tests/browser_images.py) and [harness_regression.py](../tests/harness_regression.py). Add failing fixtures first. Exercise the real MCP path, then repeat the catalog sequence and a fresh user-directed desktop comparison. Inspect the answer, returned files and tool cards. Check for unnecessary transfers, permission waits and retries. Keep synthetic tests, live website checks, local model API runs and desktop conversations separately labeled.

## Installation and release decisions

- **Protect the baseline.** The tuned [RTX 4070 Ti profile](RECOMMENDED.md) uses 12 GB VRAM, Muse-Glimmer 1.5 30B Uncensored IQ3_XXS, 49,152 context, 53 GPU layers, Q8_0 KV, one slot and vision disabled. The fresh installer requests 16,384 tokens with automatic placement. The desktop RTX 5070 Ti 16 GB option uses IQ4_XS. Test it on physical hardware. Do not change either profile on speculation.
- **Know what was tested.** The RC2 local executable SHA-256 was `0c63e11e997a192cc700905d7b82de46c27d3ae6387a42119f83898cfdf1a681`. Its 293 embedded files matched that commit. Setup, dependencies, Chromium, sample CAD and temporary registration passed on a development machine with caches. The signed 1.6.3 extraction upgraded and restored byte for byte, including a simulated failure. Self-signing and a verified timestamp did not establish public Windows trust. No root certificate was installed.
- **Back up before deployment.** Preserve the current helper, settings, personal instructions, favorite export, connector state, learning recovery copies, model profile and original project hashes. The browser update verified 21 tools and 104 original hashes. Its two private archives were checked in reverse order in memory. A live downgrade was not performed. Restore paging changes before the earlier preview change when reversing that specific deployment. Reconcile later edits first, refresh the connector and test a fresh chat. See [operations](OPERATIONS.md).
- **Protect distribution.** The RC2 updater targets the signed 1.6.3 installation only. Never apply it over a customized source installation or RC1. For the next candidate, build from verified public files in a separate directory, check payload, signature, timestamp and checksum, then test first launch, interrupted setup, upgrade, reboot and rollback on a clean Windows account. Verify actual desktop tool use and saved choices. The existing quick start still requires installing Unsloth Studio first.
- **Promote deliberately.** Repeat matched model trials in varied order. Verify all 21 tool names, permissions, original hashes, saved data and unrelated settings. Track optional authenticated Reddit separately until authorized credentials are available. Keep Windows first-run automation manual. Publish only reviewed files, regenerate `SHA256SUMS` from the staged index, verify the remote commit and keep stable and previous installers available. Never include local backup files, raw chats, personal URLs, credentials, signing material or model weights.
