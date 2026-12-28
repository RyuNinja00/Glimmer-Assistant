# Glimmer Workshop 2.0.0-rc.2

> Historical results for the build described below. See [Windows setup](SETUP.md) for downloads, [RC5](RC5.md) for the current preview and the [handoff](../HANDOFF.md) for development status.

RC2 includes [project context improvements](PROJECT-CONTEXT.md) and [new Workshop search defaults](CAPABILITIES.md#search-defaults-in-rc2). Fresh installations ask for SafeSearch off. Use **Workshop settings.cmd** to choose moderate or on. Existing installations retain the saved filter and favorite, including their earlier routing instructions. To apply a different setting to one search, ask for “deep_research with safe_search off” or specify on or moderate. Native Unsloth Studio search is independent.

**For Windows testing. Keep 1.6.3 as the stable download.** The original V2 measurements and release checks below cover RC1 at [cf71e39](https://github.com/RyuNinja00/Glimmer-Assistant/commit/cf71e399922ccbaa402638e89865ea6fbfc1733a). RC2 keeps the 21 tools, default permissions and model profiles. The launcher supports upgrading the signed 1.6.3 download only. Keep RC1 and source installations separate.

## Development after RC2

The source branch adds [native image attachments and search recovery](CAPABILITIES.md#browser-images-and-search-recovery). These changes were tested on an existing installation. Neither the signed RC2 executable nor stable 1.6.3 contains them. The public catalog trial passed. A [subsequent desktop retest](HARNESS-DEVELOPMENT.md#what-the-owner-retest-exposed) found transparent placeholders, unverified relevance and overstated coverage. See the [current release assessment](HARNESS-DEVELOPMENT.md#installation-and-release-decisions) before packaging a new candidate.

## First use

On a new Windows x64 test PC, follow [Windows setup](SETUP.md) with the verified candidate Glimmer.exe in place of the stable download. The title should include 2.0.0-rc.2. Use the default location for Unsloth Studio, wait for chat and then click **Set up Glimmer**. Review requests for the model, Python and Node.js. The launcher handles dependency setup and checks the connection. After **Workshop is ready**, use **Copy first question** and verify the actual measurement call in a new chat. The sample tray lid measures 5.2 mm.

Use **IQ3_XXS** for a 12 GB card, or try **IQ4_XS** for a desktop RTX 5070 Ti with 16 GB. Downloads are about 11.1 and 15.2 GB respectively. Plan for at least 30 GB of free space. The fresh installer requests 16,384 tokens with automatic placement. It preserves the model already loaded in Unsloth Studio. The [tuned 4070 Ti](RECOMMENDED.md) used for comparison has different settings. No second GPU is required or assumed.

A self-signed build can trigger an unknown-publisher warning. Verify the build with the sender. Leave Windows security on and leave the certificate uninstalled. An intact signature alone cannot establish public trust.

## Update and restore

For the **signed Windows 1.6.3 download** only, keep a private backup of the installation folder and your Unsloth Studio favorite. Finish work and restart Windows so the old helper is idle. Before starting Workshop, open the candidate from Downloads and click **Update Glimmer**. Confirm the change. Keep this exact download. Reopen the installed shortcut and start a new chat. The launcher refreshes older tool descriptions on a matching upgraded installation. Confirm all 21 tools and try the lid question.

The switch checks the original executable and manifest, compares each affected file and creates Backup-1.6.3.zip in the installation folder before replacement. It leaves your registration, model, projects, memory, saved favorite and search preference in place. The backup covers changed release files only. A busy port, modified target, redirected folder, incompatible launcher or damaged backup stops the switch. Close other apps and retry with the same download after an interruption. Preserve local edits and any existing backup.

To undo, restart Windows again and open the same candidate from Downloads. Choose **Restore 1.6.3** and confirm. Open the installed shortcut and check the connector in Unsloth Studio. If cached descriptions still mention any_of, refresh the Workshop connector before relying on it. Remove optional Reddit settings from the candidate first if you want them erased. Restoring program files leaves private state alone.

A source installation has no matching signed launcher. Use a separate checkout for testing. Follow [operations and recovery](OPERATIONS.md#safe-upgrades-and-rollback) for owner-managed source changes. Switching Git branches does not change an installed copy.

## Optional Reddit access

Public browsing works without configuration. If you have permission for your own confidential Reddit app, open **Reddit settings** after Workshop is ready. Enter the app ID, app secret and contact username, then choose **Save locally**. Do not enter a personal password or put credentials in chat. **Remove** clears the local entry. Windows DPAPI protects the file for the current account. Software running as that account can access it. The dialog does not verify approval.

Only an initial public robots denial on a supported HTTPS thread can trigger the separate app-only read. Use a full address such as https://www.reddit.com/r/example/comments/abc/post/ and open short share links yourself to obtain the full address. Supported hosts are reddit.com and its www, old and new variants. Link following, searches, offline copies, successful public reads, interactive challenges and other destinations never initiate this request.

The worker uses the official token endpoint on www.reddit.com and the comments endpoint on oauth.reddit.com. Only the validated post ID enters the API path. It refuses redirects, bounds the token and listing responses to 32,768 and 2,000,000 bytes and has at most 15 seconds inside the browser deadline. It preserves the original browser result. On success it returns the post and up to eight comments per page, with parent IDs even under removed comments. Use next_comment to request another slice. The worker retains at most 120 readable comments per request. It does not expand every omitted reply. A fresh fetch can reorder replies. The response can enter chat history. Follow [Reddit's current access and data handling guidance](https://support.reddithelp.com/hc/en-us/articles/16160319875092-Reddit-Data-API-Wiki), [app-only grant guidance](https://github.com/reddit-archive/reddit/wiki/OAuth2#application-only-oauth) and [API reference](https://www.reddit.com/dev/api/).

**Authenticated live retrieval remains unverified.** The tests used synthetic values, real Windows encryption and mocked network responses. No app credentials are included.

## Changes from 1.6.3

Gemini contributed the original file and edit hints, CAD dimensions in diagnostics, new math functions, CSV and workbook summaries, page overflow and ID diagnostics, browser and launcher fixes, alternative searches, advisory project checks, memory ranking, handoff actions, shopping summaries and a proposed Reddit reader. The integration corrected the following behavior.

- **Searching and reading.** A query such as left||right remains literal. Use any_of for one to six alternative literals of up to 90 characters each. Choose one mode. For read_file, keep the same filter, context_lines (0–10) and optional inclusive end_line when applying the returned next cursor. Overlapping windows merge and a clipped line resumes at the correct column.
- **Privacy and recovery.** The same file checks protect reading, listing and close-name hints. Excluded credential-like names give generic omissions in bundles. A harmless token.json can be excluded. Use a redacted copy named example.json. Documentation such as app.env.md remains usable. Linked files remain unavailable. Filename screening cannot recognize every secret. Selected, bounded errors reach the MCP client without exposing arbitrary exceptions.
- **Projects.** A staged copy identifies changes before the long hash list. It reports text, image, changed, unchanged and omitted counts, warnings and paths to verification.json and changes.diff. Full manifests remain available. Warnings cover local assets, CSS URLs, nested script imports, page-specific IDs and relative Python modules. They are advisory and limited to 12. Dynamic paths, generated IDs, comments, packages and aliases can produce misses or false positives. A syntax check cannot establish runtime behavior. Long maps and manifests still exceed the chat display limit.
- **Continuity.** Resume reads the whole latest handoff before shortening previews. At most six steps and six blockers of 300 characters each appear inline. The saved Markdown remains available. Search ranks exact keys and terms ahead of approximate matches. Aliases apply to recall of an unambiguous note key only. Project identity, updates and deletion require exact names ignoring case. Preference and memory writes flush, sync and replace temporary files.
- **Engineering.** Finite floating point powers such as 1.001**1500 work. Overflow such as 2**5000 returns a controlled failure. CSV summaries add counts, totals, sample standard deviation and categorical values. Workbook previews list visible sheets. CAD reports identify clearance and spacing failures. Chromium reports overflow elements and available IDs. A fixed per-user browser cache aligns setup and both browser tools.
- **Research.** Wildcard disallows use literal segment matching without a backtracking regular expression. This supplements the standard parser and does not establish complete robots precedence conformance. Offers group by currency and sort known delivered pack totals before incomplete quotes. Compare unit costs separately. Shipping, tax, pack size and variant uncertainty still matter. The summary shows up to ten offers. See offers.csv, sources.json and Review.html for the retained rows. No checkout or live stock guarantee.

## Model comparison

[Per-call evidence](../evidence/harness-v2.json) comes from the resident Muse-Glimmer-1.5-30B-Uncensored-IQ3_XXS on the 12 GB RTX 4070 Ti. Both runs used 49,152 tokens, 53 GPU layers, Q8_0 KV, one slot, vision off, temperature 0.15, medium reasoning, seed 42 and a 2,048-token generation allowance per call. Each used all 21 real schemas and an in-memory MCP session with temporary files. The loop sent direct requests to Unsloth Studio and dispatched only fixture operations. It clipped individual results to 16,000 characters. No human intervention was needed.

Each pair below lists **1.6.3 / candidate**. Tokens sum API usage over all turns, including repeated prompt history. Reasoning is part of completion. Characters measure raw tool responses before clipping. Zero cached tokens were reported. Nonstreaming trials do not measure time to first token. These single runs cannot establish a general speedup or cache improvement.

| Task | Seconds | Calls | Prompt | Completion | Reasoning | Tool characters | Observed result |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Lid | 15.69 / 15.94 | 1 / 1 | 11137 / 11382 | 220 / 218 | 132 / 125 | 494 / 494 | Both measured 5.2 mm |
| Filename | 14.52 / 14.53 | 2 / 2 | 16746 / 17104 | 182 / 179 | 45 / 42 | 350 / 350 | Both listed first and found IRIS-901, missing the requested call order |
| Shopping | 18.87 / 18.67 | 1 / 1 | 11375 / 11892 | 471 / 446 | 213 / 174 | 1212 / 2062 | Both chose Birch at $30 for ten and flagged Cedar shipping |
| Relationships | 29.77 / 25.12 | 3 / 3 | 17557 / 17918 | 765 / 779 | 355 / 389 | 1722 / 1722 | Both traced the files and 4 × 7. Stable called 4 the multiplier, candidate said 7 |
| Two-file edit | 25.20 / 19.51 | 4 / 4 | 24457 / 25184 | 494 / 495 | 75 / 79 | 3147 / 3897 | Both revised once and preserved the control |
| 120 files and 32 images | 68.11 / 60.62 | 7 / 7 | 77422 / 78112 | 885 / 902 | 136 / 155 | 59940 / 60577 | Both read both sources and checked both changed files. All 152 hashes verified |
| Continuity | 29.57 / 12.93 | 4 / 1 | 27958 / 12055 | 542 / 291 | 158 / 164 | 12329 / 4227 | Both recovered 0.73 mm, missing caliper and hinge measurement |
| Duplicate edit | 25.38 / 22.47 | 3 / 3 | 22844 / 23503 | 487 / 501 | 126 / 140 | 729 / 1251 | One expected failure each, both recovered and changed only the footer |
| Total | 227.11 / 189.79 | 25 / 22 | 209496 / 197150 | 4046 / 3811 | 1240 / 1268 | 79923 / 74580 | All originals retained |

The continuity task accounts for all three saved calls. On the other seven tasks the candidate consumed 3,557 more prompt tokens in aggregate. The static prompt did not change. Schemas and some tool responses grew. Both versions delivered usable outputs on all eight tasks, with the ordering and ambiguous wording caveats above. Each first run had one intentionally unsuccessful patch and no other failed tool calls. The smaller edit and duplicate repair used a source read before patching. The independent test runner verified output bytes. It did not count an automatic verification as a model readback.

The first comparison exposed an MCP issue. Generic errors hid the edit advice. After exposing only selected feedback through ToolError, the following trials ran separately.

| Follow-up | Seconds | Calls | Prompt | Completion | Reasoning | Tool characters | Outcome |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Specify input 4 | 31.60 / 16.12 | 4 / 3 | 23898 / 17915 | 704 / 525 | 305 / 208 | 1761 / 1722 | Both correctly gave 7 and 28. Only stable used calculate |
| Require failed read first | 22.12 / 13.42 | 3 / 2 | 22548 / 17100 | 354 / 255 | 72 / 54 | 380 / 285 | One expected failure each. Candidate followed the hint without listing |
| Final candidate duplicate edit | 26.35 | 3 | 23588 | 513 | 152 | 1405 | One expected failure, corrected footer and cited lines 1 and 2 |

## Verification

| Check | Result and scope |
| --- | --- |
| Original branch and export | Public tag workshop-v1.6.3 at f3f0a58. All 278 manifest entries and the signed baseline's 279 embedded files matched. Development base d0f4eab changed docs, workflow and hashes |
| tests/harness_v2.py | Passed with MCP stub. The proposed pipe-splitting assertion now uses explicit alternatives. A known delivered $30 pack precedes an unknown shipping quote. Both original cases remain covered |
| tests/harness_regression.py --browser | 13 passed with Python 3.13.18, including real DPAPI, failed writes, long context, ambiguous keys, Chrome dialogs, missing elements, nested paths, multi-currency packs and mocked API failures |
| tests/registration.py and tests/windows_setup.py | Passed simulated discovery, mismatches, duplicate handling, existing settings, confirmation, interrupted model download, retry, checksum and load fixtures |
| tests/check.py --browser and both Node syntax checks | Passed including browser, research, security, evidence and capability fixtures |
| work/learning/check.py full | Passed concurrent memory edits, isolation, failed rechecks and stale geometry |
| work/continuity/probe.py full | Passed document, import, continuity and CAD link checks |
| work/restore/roundtrip.py | Passed. STEP and STL measured 60 × 40 × 4 mm and the lid measured 5.2 mm |
| work/deferral/scale.py --browser | Passed the 1,190,000-character project, tamper checks, restoration, 360/390/1280 px interaction and the 84-file packing task |
| work/deferral/inventory.py | All 21 tools passed in all three description modes. Real MCP errors included the intended recovery details |
| tests/harness_registration.py | Real temporary Unsloth Studio backend, favorite, separate authenticated loopback listener and two matching 21-tool discoveries. Profile removed. No second model load |
| Public demo | Books to Scrape followed Tipping the Velvet, returned five passages and yielded one demo offer in a separate shopping fetch. No retailer or authenticated Reddit claim |
| Windows release | Tested the launcher form, card recognition, extraction, conflict refusal, retry and dependencies in an isolated build. Update tests exercised actual 1.6.3 files, owner changes, failed replacement recovery, repeat installation and byte-for-byte restore |
| Remaining | No clean Windows account with full interactive first launch, shortcut, desktop tool approvals, actual production update or rollback, full second-server workflows, 5070 Ti hardware, custom profiles, reboot, live OAuth or broad retailer survey |

Initial failures included a malformed handoff comprehension in the paused tree, sandbox restrictions on hardlinks and local API access, a fixture targeting a closure as a module function, an incorrect parent-depth fixture and an expected price string without the four displayed decimal places. Corrected those and reran the checks. A clean build exposed a missing parent directory for the new build output. The builder now creates parents and uses short temporary paths. The optional two-server workflows script starts a second GPU model and requires an idle GPU. The resident model and primary helper were preserved.

## Reproducing the checks

Use [manual setup](MANUAL.md) for developer dependencies. Run the listed Python files with the Unsloth Studio interpreter using -I -B. For live trials export the stable tag into a separate directory and run tests/harness_live.py with --tree pointing there, then without --tree for the candidate. The follow-ups use --cases map_clear typo_retry and --cases recover. Retain only sanitized metrics. The live runner is independent of the installed desktop card.

Use tests/verify_release.py --refresh-from-index only after staging reviewed files, then stage SHA256SUMS and rerun verification. Run work/windows/build.py --smoke and then work/windows/build.py. Sign a copy in a separate artifact folder. With PowerShell 7, run tests/verify_windows.ps1 with -Executable, -Source, -Destination (a new directory) and an independently verified -Thumbprint. It checks the signature, image digest, modified-byte control and embedded files. Verify the timestamp and Windows trust status separately. Pass the two extracted directories, stable first, to tests/harness_upgrade.py. Executable hashes belong with the exact signed binary, outside its embedded payload.

Keep the workflow manual. It still checks stable. Before promoting the candidate, perform the outstanding desktop, update and hardware checks and repeat model trials in varied order.
