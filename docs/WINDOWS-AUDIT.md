# Windows validation of the 23-tool harness

> Historical results for the build described below. See [Windows setup](SETUP.md) for downloads, [RC5](RC5.md) for the current preview and the [handoff](../HANDOFF.md) for development status.

December 22, 2026 · Development source on `codex/harness-v2`. Keep stable 1.6.3 and the existing RC2 download separate. The customized installation still uses the previous 21-tool runtime.

## What changed after review

The comparison starts at [c3d6a82](https://github.com/RyuNinja00/Glimmer-Assistant/commit/c3d6a82), the documentation checkpoint for [61ba146](https://github.com/RyuNinja00/Glimmer-Assistant/commit/61ba146). A separate Git archive of that checkpoint passed its 295-file manifest. The other contributor added `inspect_image`, `search_project`, optional local workers, image traversal and research diagnostics in [67e9f7e](https://github.com/RyuNinja00/Glimmer-Assistant/commit/67e9f7e). [14400a4](https://github.com/RyuNinja00/Glimmer-Assistant/commit/14400a4) addressed path normalization, stale extracted text, indexing budgets, pooling, startup races, image preprocessing, HTTP errors, source selection, cursor handling, URL parsing and Windows fixtures. I found the corresponding changes for the 15 handoff items. The submitted tests used simulated model responses and did not independently prove each item on Windows.

The owner asked for an independent review, corrections before comparison and a working assistant with user-controlled defaults. Follow-up changes preserve the main model profile, search preferences, tools and project originals.

- **Browser.** Plain reads previously downloaded same-site images even for text. They now enumerate metadata by default. If a site needs image load events to reveal its content, retry with `load_page_images=true` with or without attachments. The site can use more bandwidth. Distinguish lazy images sharing a placeholder, detect PNG color-key transparency, try alternate sources after duplicates and preserve the traversal cursor on errors. Fetch the batch before inference. A worker failure leaves the attachments available. An attachment, a completed inspection and an affirmative match are three different claims.
- **Project search.** Prevent a mismatched folder from drawing in a different project's memory. A deliberately different alias can trigger this check. Omit the project argument or search the two scopes separately. Check SQLite sidecars, serialize collection with indexing, screen memory, filter source kinds before ranking, center snippets on late matches and account for path, symbol and worker file identity in vector reuse. An index can contain readable private excerpts. Excluding memory or documents from a query retains their cached data. Use `action="clear"` to remove the project's cache.
- **Vision.** Hide CUDA devices in CPU workers, respect the configured local detail setting, preserve case in OCR and UI queries, and distinguish an actual match from an uncertain or negative observation. An initial case-sensitive cache change broke a normal sentence reuse test. The corrected key normalizes common initial question words for verification and description while preserving case elsewhere. Local endpoint routes stay out of model-facing status and inspection metadata. The first real trial exposed repeated timeout cost and incomplete worker text. Do not restart on a request timeout or count truncated output as verification. Extract only a completed user-facing answer. Muse-Glimmer requests low reasoning effort in the image process only.
- **Integration.** Check exact inventories, including both new tools, at registration, in-memory MCP, description variants and live trial startup. The former runner selected 21 tools whenever its tree argument was set, even on the new branch. The previous 21-tool export is still checked separately. Windows fixture workers now launch directly so terminating them also ends their HTTP server.

## Matched performance

The owner updated Unsloth Studio between trials. Both sides below ran **after** the update on desktop version 0.1.940-beta with Python 3.13.18. An earlier baseline run was excluded. Muse-Glimmer-1.5-30B-Uncensored-IQ3_XXS ran on the RTX 4070 Ti with 49,152 context, 53 GPU layers, Q8_0 KV, one slot, automatic speculation and the main vision projector disabled. The same local GGUF was loaded by filename since the previous model reference did not load. The identifier differed. The compared runtime settings matched. The installed bridge, Workshop, browser files, project memory, preferences and research settings matched the previous archive. The owner’s instruction text and one research notice differed. This comparison uses public source on both sides and leaves the customized originals intact.

Each tree used its own published instructions and actual MCP schemas and handlers through `tests/harness_live.py`. Each task received a fresh temporary project, seed 42, temperature 0.15, medium reasoning and a 2,048-token limit per model response. The test permits only fixture operations. It checks originals and staged copies on disk. Answers were also reviewed for content. The previous tree ran first, one run per version, without a cold-start reset between them. Cache warmth, background checks and sampling can affect time. These timings do not establish a general speed improvement. See [per-task counters](../evidence/windows-audit.json).

| Task | Previous seconds | Candidate seconds | Calls before / after | Outcome on both |
|---|---:|---:|---:|---|
| Tray lid | 25.30 | 18.40 | 1 / 1 | 5.2 mm |
| Filename typo | 15.51 | 17.11 | 2 / 2 | IRIS-901 via listing then read |
| Offline offers | 19.46 | 19.99 | 1 / 1 | Birch $30, $3 per unit, Cedar shipping unknown |
| Explain the project | 34.75 | 40.75 | 4 / 4 | HTML, JS, 4 × 7 = 28 |
| Two-file edit | 31.06 | 30.77 | 4 / 4 | Correct copy and reported path |
| 120 text files and 32 images | 50.61 | 48.99 | 7 / 7 | Correct edits, unchanged controls and images |
| Resume Quartz | 14.29 | 12.20 | 1 / 1 | Gap, missing caliper and hinge action |
| Ambiguous replacement | 26.56 | 36.71 | 3 / 4 | Both recovered and changed only the footer |
| Extra 80-file retrieval | 24.57 | 24.04 | 2 / 2 | Juniper 408, 17 seconds, section-63.md line 97 |

| Metric | Previous | Candidate |
|---|---:|---:|
| Original eight tasks | 217.54 s | 224.92 s |
| All nine tasks | 242.11 s | 248.96 s |
| Model responses | 29 | 31 |
| Tool calls | 25 | 26 |
| Tool errors recovered | 1 | 1 |
| Prompt tokens summed across requests | 197,240 | 240,159 |
| Completion tokens | 4,482 | 4,399 |
| Tool text characters | 29,116 | 26,656 |

Both produced nine correct outcomes and preserved every original without intervention. Neither followed the literal first-operation request in the typo or ambiguous patch trials. Both listed before reading the misspelling and read before attempting the patch. The patch trial still triggered the intended ambiguity error. The candidate read the copy again to verify it. Some large-task reasoning counts were unavailable, so there is no complete reasoning total. The extra retrieval task used `search_project` then `read_file` in place of `project_map` then `read_file`. Tool text fell from 6,472 to 3,783 characters. The larger catalog and instructions added about 1,010 input tokens on an initial request. Across nine tasks the candidate took 2.8% longer and processed 21.8% more prompt tokens. Measure shorter tool descriptions and instructions against the same tests before considering another release.

## Real workers and desktop integration

The optional tests used temporary settings only. The two model paths remain unconfigured in the distributed defaults. No model weights are included.

- **Embedding benchmark.** `tests/harness_workers_live.py --embedding <path>` used a real two-page PDF, 120 noise files, linked source, memory and a handoff. The checksum-verified [ggml-org BGE small F16](https://huggingface.co/ggml-org/models/tree/main/bert-bge-small) was confined to the test directory. Lexical, default subword and real neural retrieval found the expected file in the top five on 5/7, 6/7 and 7/7 questions respectively. Every hit ranked first. BGE recovered the thermal-warp synonym. First neural search took 3.815 seconds with the text index already built. The six warm searches took 140–178 ms. Mean JSON lengths were 1,057, 1,148 and 2,177 characters respectively. This small corpus gives no assurance about other models or larger indexes.
- **Vision.** Before the update the separate 30B CPU process spent 302 seconds including an automatic retry on the first color question and 120 seconds on the second. Neither produced a reliable final verdict. The owner paused the OCR test for the update. After the fixes and update, the same 440 × 280 red rectangle and KITE 27 fixture ran on the existing Muse-Glimmer 30B IQ3_XXS and BF16 projector. The test used six decode and seven batch threads, 120 seconds for startup and 180 seconds per request. The first match took 117.70 s including 19.88 s of loading, the green near miss took 88.46 s, OCR contained the expected text after 102.40 s and the cached match took 66.83 ms. All three uncached requests exceeded the shipping 60-second inference timeout. Do not use this large pair as the default. The test did not cover ambiguous inputs or every possible visible attribute.
- **Unsloth Studio.** The installed connector refreshed with 21 tools. A temporary favorite and separate, authenticated loopback connector served only the development source with synthetic Inbox and Results. Initial tool listing gave HTTP 409 before discovery. Explicit refresh fixed that. Through the registered API, search plus read located the channel and wait time on line 2 of the smaller desktop fixture in 18.15 seconds. A public catalog request called the correct browser handler and returned three named cover links in 25.76 seconds.
- **Real browser.** A separate real Chromium and MCP test of [Books to Scrape](https://books.toscrape.com/) returned three native covers, a titles-only continuation with zero images and two further covers for Sharp Objects and Sapiens. All five decoded to distinct, nonempty images. The three calls took 8.72, 6.45 and 7.00 seconds. This confirms tool delivery. Skydive read the desktop window. Windows declined foreground activation on repeated attempts, so chat rendering, any confirmation dialog and conversational follow-up in the actual UI remain unverified. The temporary entries were removed and the original favorite, connector configuration and model settings matched the snapshot.

## Validation and recovery

| Check | Result |
|---|---|
| Vision, RAG and browser-stack offline suites | 8, 5 and 5 tests passed |
| Windows audit | Actual PDF, DOCX and XLSX extraction, late snippet, scope, staleness, clearing, path-specific vectors and color-key images passed |
| Chromium and MCP | Browser images, context, 16 regressions with browser, capabilities and harness V2 passed |
| Windows and registration | Windows setup fixtures, simulated registration, temporary Unsloth Studio profile and all three 23-tool inventories passed |
| Additional checks rerun after the update | Browser smoke, learning, continuity, CAD round trip, large-project browser checks and deferral checks passed |
| Source checks | Node syntax, local worker status, whitespace and release manifest checks |

Two follow-up fixes after the timed model trials covered loopback metadata and the standalone vision benchmark reporting a cache timing after a failure. Both are outside the nine timed tasks. An initial run of the selective inventory script used an unsupported positional argument. Running it with no arguments passed all 23 handlers.

Use the Unsloth Studio Python interpreter with `-I -B`. Run `tests/harness_live.py --tree <export> --cases lid typo shop map edit large resume recover retrieve` for each tree. Run the worker script with `--vision <model> <projector>` only with sufficient free RAM. These benchmarks do not install workers into the assistant.

No installer was built, signed or promoted during this review. No public authenticated Reddit session, second GPU, 16 GB PC, compact vision model, clean install, installer rollback or owner-specific private site was verified. Keep the customized installation until the remaining checks pass. For a source rollback, use a separate export of the earlier checkpoint or restore the saved helper and favorite together, leaving Inbox, Results, preferences, model files and local credentials intact. Refresh the connector and confirm the expected inventory. Never publish local snapshots or index files.
