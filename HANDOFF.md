# Glimmer Workshop development handoff

## Start here · RC4 · December 23, 2026

`main` holds a preliminary **2.0.0-rc.4** as source, merged at the owner's request before it was measured on the owner's PC. To go back to RC3, check out `6e32fa9`. Read [the RC4 plan and record](docs/RC4.md). New files are [learning.py](outputs/Glimmer-Studio/learning.py), [call_repair.py](outputs/Glimmer-Studio/call_repair.py), [speed_tune.py](outputs/Glimmer-Studio/speed_tune.py) and [learning_admin.py](outputs/Glimmer-Studio/learning_admin.py), tested by [harness_rc4.py](tests/harness_rc4.py).

Two rules for this work: learned text goes only into tool results, never the prompt or tool list, and learning must fail silently so it can never break a tool. The speed test has been run on the owner's 4070 Ti and is recorded in the RC4 record. Continue with "Next for RC4".

**Proving tests and exact CSV answers, December 24, 2026.** `run_project` has `break_code`, and `summarize_csv` has `where`, `value` and `group_by`, read by [csv_query.py](outputs/Glimmer-Studio/csv_query.py). They are tested by [harness_proof.py](tests/harness_proof.py). See [the measurements](docs/RC4.md#weakest-tasks--december-24-2026). The tool list is now within 10 tokens of its test limit and the prompt within 11 characters, so shorten something before adding anything.

## RC3 · December 22, 2026

RC4 is built on **2.0.0-rc.3**. Read [AGENTS.md](AGENTS.md), then [the RC3 record](docs/RC3.md). It lists every change, limit and untested path. The signed stable download is still 1.6.3. The owner's installed copy has not been updated.

RC3 gives Glimmer a work loop: map, edit, **run**, read the failure, fix, **apply with undo**, and a saved plan. It also makes tool errors readable. Uncensored defaults, permissions, sampling and the tuned model profile are unchanged. Keep them that way.

**Next, in order**

1. On the owner's PC run `tests/run_all.py`, then **Update Glimmer.cmd**. Try `run_project` and `apply_project` in a desktop chat.
2. Run `tests/harness_hard.py --repeat 3` for a first competence score. Then compare `--effort high`. Change a default only if the pass rate improves beyond its 95% range.
3. Work on the weakest tasks first. Look at which tool result misled the model before adding prompt text. The prompt is at its 10,000-character budget, so replace wording rather than append.
4. Build, sign and test an installer.

| Area | Files |
| --- | --- |
| Running code | [project_run.py](outputs/Glimmer-Studio/project_run.py), [Run settings.json](outputs/Glimmer-Studio/Run%20settings.json) |
| Apply, undo, linked folders, GitHub import | [project_apply.py](outputs/Glimmer-Studio/project_apply.py), [link_project.py](outputs/Glimmer-Studio/link_project.py) |
| Saved plans | [project_tasks.py](outputs/Glimmer-Studio/project_tasks.py) |
| Error text, file rules, redaction, edits | [workshop.py](outputs/Glimmer-Studio/workshop.py): `explain`, `filename`, `redact`, `_near_match` |
| Updating a source install | [source_update.py](work/source_update.py), [Update Glimmer.cmd](Update%20Glimmer.cmd) |
| Tests | [harness_rc3.py](tests/harness_rc3.py), [harness_hard.py](tests/harness_hard.py), [run_all.py](tests/run_all.py), [manual Windows workflow](.github/workflows/source-checks.yml) |

**Keep the tool list under 10% of the context window.** Past that Unsloth Studio hides every tool behind a search step. `tests/harness_rc3.py` enforces the budget. The list takes about 3,524 tokens, so it is shown directly from about 35,000 tokens of context. A new tool must be added to the lists in `health.py`, `controls.py`, `work/install.py`, `work/deferral/catalog.py`, `work/deferral/check.py`, the launcher text in `work/windows/Glimmer.cs` and the count assertions in `tests`.

## Before RC3 · December 22, 2026

The latest [Windows timing and vision study](docs/WINDOWS-PROMPT-REUSE.md) follows the [first visual validation](docs/WINDOWS-VISUAL-VALIDATION.md). Read [AGENTS.md](AGENTS.md) and the [capability record](docs/CAPABILITIES.md) before editing. The installed 21-tool profile and the 23-tool development source are still separate. Keep the owner's customized favorite, model, permissions and search preferences intact.

The baseline for this pass was `29538b4`. In eight matched streaming tasks the revised source needed 26 model turns, down from 28. The seeded runs went from 237.21 to 205.04 seconds. Repeating the revised tasks without the fixed seed took 111.81 seconds with 94.4% reported prompt reuse. Omitting the seed changes sampling. Never enable this by silently changing an installed profile. Explicitly benchmark with `--unseeded` where appropriate. The hard-coded arithmetic example remains ambiguous and task ordering still varies. Retain failed cases in the evidence.

Next, measure real desktop cache behavior with disposable profiles and repeat in reverse order. Investigate unnecessary project lookups and test varied image labels. Preserve the visual worker's actual verdict alongside deterministic panel evidence. Before deploying, back up the installed helper, settings and favorite and rehearse upgrade and rollback on a separate profile. Stable 1.6.3 and RC2 remain unchanged. Keep the Windows workflow manual.

## Earlier handoff · December 21, 2026

Read [AGENTS.md](AGENTS.md) and the [Harness V2 development record](docs/HARNESS-DEVELOPMENT.md) before editing. The owner wants Glimmer to get as close as practical to Astra's capabilities on local hardware. Prioritize uncensored defaults, user control, independent multi-step work, accurate verification and easy graphical setup. Preserve the working model, all 21 Workshop tools, private state and the owner's custom favorite. Do not reapply the original proposal.

The latest runtime is `61ba146` on `codex/harness-v2`. The development PC has the browser and search updates. The signed RC2 executable is older. Keep stable 1.6.3 available. This handoff documents the latest retest without changing the runtime.

**Next task.** Reproduce the [desktop findings](docs/HARNESS-DEVELOPMENT.md#what-the-owner-retest-exposed) with synthetic fixtures in `tests/browser_images.py`. Correct transparent placeholders and misleading attachment counts first. Then verify label-based selection, duplicate handling across calls, browser diagnostics and search recovery. Test both the MCP result and what the desktop tells the user. The [ordered work list](docs/HARNESS-DEVELOPMENT.md#next-engineering-work) describes acceptance checks and optional vision and retrieval work.

## Browser follow-up after RC2

Development continues on `codex/harness-v2`. See [the capability record](docs/CAPABILITIES.md#browser-images-and-search-recovery) for the changes, test results and recovery. The signed RC2 build stays separate. The modified Workshop helper, favorite and connector were checked on an existing Windows installation. Keep private backups, local customizations and chat data out of the export.

Start a fresh chat from the updated favorite. Ask for three book covers from https://books.toscrape.com/ and a source link, then ask for two more titles only, then their covers. Check the tool cards, actual titles, attachment counts and panel activity. Run `tests/browser_images.py` with the Unsloth Studio interpreter and Workshop Chromium dependencies for the controlled cases. A saved favorite can retain older instructions during a normal upgrade. Check its browser guidance separately from the registered schema.

The owner completed a separate three-response retest. [Aggregate evidence](evidence/browser-follow-up.json) records the observed failures. Repeat after the next fixes. Different clients and a clean Windows installation still need testing. Native panel hangs and tool-history errors need separate Unsloth Studio investigation if they recur.

## RC2 search and installer changes

Continue on `codex/harness-v2`. See [search defaults and tests](docs/CAPABILITIES.md#search-defaults-in-rc2). The owner requested the least filtered available defaults. RC2 is Windows 2.0.0.2 and uses a separate build directory. The stable download stays at 1.6.3. Keep the original signed releases for rollback. Use the matching download to reverse an upgrade. The updater has no RC1-to-RC2 migration.

The customized source installation received the project context changes and a separate, backed-up search update. Two desktop chats verified paging, cross-chat continuity, project editing, Chromium and CAD before the search change. RC2 search checks use the API and MCP. Repeat desktop routing on a clean installation before promotion. Avoid publishing personal prompts, exports, logs and rollback archives.

## Historical snapshot after RC1 · December 21, 2026

The [project context change](docs/PROJECT-CONTEXT.md) builds on RC1 commit `cf71e39`. The intermediate development build still carried the RC1 launcher version.

The customized source installation was backed up and upgraded to RC1 after the original candidate record below. Its real desktop chat passed CAD, math, project search, clipped-line continuation, memory, shopping, revision and browser checks with owner approvals. The project changes were first tested with temporary data and subsequently verified in the installed assistant, including map continuation. Preserve the installed favorite, registration and active model. Use a fresh backup before the next deployment.

Run `tests/harness_context.py` in addition to the existing suites. Keep `work/deferral/scale.py` and the full-manifest assertions intact. They cover the complete local interfaces. The new suite covers MCP paging, link previews, escaped text, change summaries and recovery. Timing alone cannot establish correctness. Check tool calls, readbacks and all staged hashes.

## Harness V2 candidate · December 21, 2026

Continue on **codex/harness-v2** from development base <code>d0f4eab</code>. The signed public 1.6.3 baseline is <code>workshop-v1.6.3</code> at <code>f3f0a58</code>. Do not replay the original proposal. The [candidate record](docs/HARNESS-V2.md) covers integration, opt-in access, test results and rollback. See [measured trial data](evidence/harness-v2.json) for individual runs. The static instructions, portable configuration, hardware profiles and manual-only Windows workflow remain unchanged from the development base.

At the time of the RC1 comparison the installed card had 21 enabled tools, earlier schemas and a personal prompt. The temporary registration test used a separate backend and loopback port. The model trials used local API requests with externally dispatched, isolated MCP calls. Later desktop tests and targeted upgrades are recorded above.

Before stable promotion, verify a clean first run and an actual update and restore in disposable Windows accounts, including restart, tool refresh and a new chat. Repeat the matched tasks in the desktop app, check the 16 GB GPU profile on hardware and verify Reddit only with authorized app access. Keep 1.6.3 available. Never include the private working directory, logs, credentials, attachments, signing material or rollback copies in a public export.

## Earlier development context

**Continue the existing Glimmer Workshop favorite inside Unsloth Studio.** The owner wants one local assistant for coding, CAD, documents, research, comparison shopping and project continuity. Preserve the working 4070 Ti profile and make common workflows automatic. The active implementation is in [outputs/Glimmer-Studio](outputs/Glimmer-Studio). Desk, Lab and the native CAD pilot are separate research history. The Workshop still uses the Lab CAD engine.

Read the [owner's development rules](AGENTS.md) before editing. Obtain approval before introducing a new limitation outside the request. Record capability changes, test them and keep rollback available. Protect existing projects, credentials, the model profile, drivers, BIOS and clocks. The rules also live in the Workshop folder and the saved prompt includes the disclosure requirement.

## Start in the right place

| Situation | First action |
| --- | --- |
| Original workstation | Run **Check Workshop.cmd** inside the installed Workshop with Unsloth Studio open. Compare the saved profile and settings with the [observed environment](evidence/workshop-environment.json). Use the existing assistant. |
| New PC | [Windows app](docs/SETUP.md) and [GPU options](docs/NVIDIA.md). Use the original launcher for an existing registration. |
| Upgrade, troubleshooting or rollback | Read [operations](docs/OPERATIONS.md) before touching registered files. A Git checkout alone cannot restore an Unsloth Studio registration. |
| Reproduce the research | Read [the methodology](docs/METHODOLOGY.md), [evidence index](evidence/README.md) and [architecture](docs/BACKGROUND.md). Preserve failures, budgets, actual prompt lengths and separate retrieval and task-quality scores. |

## Guided Windows installation

**Current release** · [1.6.3 source](https://github.com/RyuNinja00/Glimmer-Assistant/tree/workshop-v1.6.3) at `f3f0a58`. The [two fresh Windows installations](https://github.com/RyuNinja00/Glimmer-Assistant/actions/runs/50893592999) verified shortcuts, favorite selection, a 21-tool inventory and a direct 5.2 mm tool result. See the [test report](docs/WINDOWS-TEST.md) for the full record, earlier failures, sign-off limits and rollback links. The desktop check stopped at Start new chat. The earlier IQ3_XXS API conversation passed, while IQ4_XS timed out once and lost the local stream on retry. Verify the latter on physical hardware. The online guide recommends IQ3_XXS for a first try. The 5070 Ti suggestion in the app is unchanged.

The Windows workflow is manual only. Automatic runs on pushes to the test branch produced failure emails. The push trigger has been removed. Main pins the tested drivers from that branch. The signed app embeds the tag’s files. Subsequent guide, evidence, workflow and checksum edits on main do not change the executable.

The 1.6.1 release runs npm from the directory containing the browser package manifest. The [clean Windows test](docs/WINDOWS-TEST.md) reproduced the earlier failure with both Unsloth Studio installation choices. The 1.6.1 installer and public certificate are [test assets](https://github.com/RyuNinja00/Glimmer-Assistant/releases/tag/workshop-v1.6.1) from `ac61b08`. Later documentation and evidence are separate. Keep the tested live registration in its original folder.

The public 1.6.1 executable completed setup, installed the selected model and reopened from the desktop shortcut on separate Windows Server 2025 runners with Chat only and full Unsloth Studio. A separate test exercised the missing Node.js and Python prompt. Read the [results and limitations](docs/WINDOWS-TEST.md) before reporting chat or GPU support. CI scripts on the linked test branch target disposable GitHub machines and stay outside the Windows release.

Use the [1.6.3 installer](https://github.com/RyuNinja00/Glimmer-Assistant/releases/download/workshop-v1.6.3/Glimmer.exe) for new installs. It adds a welcome-screen hint and retries unsuccessful discovery before registration. See the [test record](docs/WINDOWS-TEST.md) for the confirmation failure and remaining limits. The Windows app embeds the verified public files and calls the existing setup code without a console. It offers IQ4_XS on desktop RTX 5070 Ti and IQ3_XXS on desktop RTX 4070 Ti. A loaded model takes priority. New downloads request automatic placement and 16,384 tokens. Keep the original tuned installation unchanged. The [release record](docs/CAPABILITIES.md#windows-app-and-nvidia-profiles) separates simulated, packaged and live checks. Confirm real dispatch with the [5.2 mm lid check](docs/SETUP.md#3-try-it-once).

Use the desktop shortcut for the Windows app. Keep **Start Glimmer.cmd** for source installations. Keep existing installations in their original folders. Use [interrupted setup](docs/OPERATIONS.md#interrupted-setup) if a registration was only partly saved. The public assistant instructions now use the full name Unsloth Studio. The tool catalog, original model profile and portable defaults are unchanged.

### Self-signed release

The [original signed Windows download](https://github.com/RyuNinja00/Glimmer-Assistant/releases/tag/workshop-v1.6.0-self-signed) signs the original 1.6 binary from commit `32546b8`. Its embedded documentation describes the unsigned original. The current guides describe the signed download. Keep using the original executable on an existing installation because the launcher checks the whole file hash. The non-exportable key belongs to the Windows user who signed this build. Only the public certificate is attached to the release. See [verification and rollback](docs/CAPABILITIES.md#self-signed-windows-release).

## Source verification and exact replies

The owner requested follow-up work on pre-edit reads, exact replies and longer projects. See [the project map update](docs/EDIT-CHECKS.md), [map trials](evidence/map-checks.json) and [rejected global changes](evidence/edit-checks.json). The first update added `before_edit` to `project_map` in [workshop.py](outputs/Glimmer-Studio/workshop.py). Current assistant instructions, tool schemas and settings match the published baseline. The helper uses the new field when started with the updated code. The original helper was restarted and verified in place using the same registration. A matching daily launcher was added at the install root. See [operations](docs/OPERATIONS.md) for rollback.

All three actual edits with the hint checked the sources before revision, including a 187-line file. Both paired controls also passed. The hint adds text even on read-only maps and cannot enforce reads. The nested edit lacked a separate model readback. A missing file triggered repeated listings. Keep the failures in the record. The global prompt experiment passed edits but skipped an unrelated lid measurement. The separate commentary reminder failed the same measurement and left preambles in place. Both experiments were withdrawn. No text is filtered.

The [larger project tests](docs/LARGE-PROJECTS.md) uncovered clipping in the first release at `e206e97`. The final helper puts guidance and counts before previews, literal hits before misses and changed paths before hashes. The [five installed turns](evidence/scale.json) verified two project designs at three sizes. Keep [the recommended profile](docs/RECOMMENDED.md). The private snapshot before the second update is `pre-scale-20261221`. The original profile, tool inventory, 102 original Inbox and Results files and saved settings were verified after archiving the synthetic outputs outside Results.

Next test repeated missing-file lookups, long queries with many hits, dependent changes across components and whether the model notices a deliberate mismatch during readback. The [limitations and reproduction notes](docs/LARGE-PROJECTS.md#repeat-the-checks) apply. Earlier map trials used temporary profiles. Larger trials used the installed registration and API with synthetic data and independent browser or Python checks. Long events can still clip, all streams had preambles and the packing task lacked model readback. No production repository, third-party connector, native tool combination, desktop rendering, other GPU, reboot or live downgrade was tested in this phase.

## Tool loading experiment

**Keep the 21 original tool descriptions and Unsloth Studio's automatic 10% threshold.** Start with the [workflow tests and next steps](docs/TOOL-WORKFLOWS.md) and [per-turn evidence](evidence/tool-workflows.json). Earlier work includes the [registered comparison](docs/TOOL-VALIDATION.md), [timings](evidence/tool-followup.json), [first experiment](docs/TOOL-LOADING.md) and [initial results](evidence/tool-loading.json). The [prototype](work/deferral) is for testing only. The owner requested further development of tool deferral. No installation or publication of the prototype took place. The pre-update baseline was `b3946f6`. No migration is needed.

The first short descriptions saved 790 tokens and passed seven direct longer-chat checks. In a registered replay they skipped lid measurement, and with a second connector they missed a two-file edit and a compound CAD request. The selective version saved 257 tokens, preserved the original descriptions of nine complex tools and passed five output checks with two connectors. Its total time exceeded the original. No rollout is justified. The reminder did not eliminate visible preambles. Keep the source and stream observations separate from rendered desktop behavior.

Coverage is split between temporary Unsloth Studio API registrations, a direct longer-chat harness and all-tool in-memory MCP tests. The second live server served synthetic stock records. Built-in tools were counted only. The first workflow harness blocked some useful follow-up reads, checks and calculations. See the report for the edit retry and distinguish handler dispatch, verified files and answer markers. The replay reconstructs prior answers. Desktop interactions, persistent sessions after restart, model selection and argument construction for every tool, live third-party retrieval, images, forced tools, other hardware, automatic speculation and other models remain untested. Token reporting differs across API and direct runs. Small samples with a fixed seed per task, different connector identifiers and some concurrent checks limit timings. The first experiment excluded a CPU pilot. The follow-up corrected a startup health path, saw one unconfirmed temporary-folder cleanup in a preliminary pilot and needed Chromium outside the sandbox. Never copy test credentials, profile folders or raw chat logs into the release.

## Current installation

The [project memory release](https://github.com/RyuNinja00/Glimmer-Assistant/commit/4d803b803793b4a27d4fe4adcd419515ada1d84f) now includes the [project map update](docs/CAPABILITIES.md#installed-profile-verification). See [recommended settings and supporting evidence](docs/RECOMMENDED.md). **Use Unsloth Studio for daily work.** The existing favorite connects to one Workshop server with 21 tools and eight starters. The optional Pi advisor uses the same local model. It adds a second way to ask a question. It does not train the model, run project commands or replace the Unsloth Studio connector.

| Check | Expected on the original workstation |
| --- | --- |
| Model | Muse-Glimmer-1.5-30B-Uncensored-IQ3_XXS on the RTX 4070 Ti, 49,152 context, 53 GPU layers in manual mode, q8_0 KV, one slot, Auto speculation and vision off |
| Unsloth Studio | Unsloth Studio 0.1.939-beta and API 2026.12.13 at the last version check. Medium effort, temperature 0.15, native search, URL fetch, code and MCP enabled |
| Research | Native full-report research off. Workshop deep_research available. New RC2 installations request SafeSearch off for Workshop research and shopping. Native search is independent |
| Memory | project_memory registered. The private Memory folder sits beside Inbox and Results and is created on the first write. No personal project records belong in Git |
| Recovery | The installed Recovery launchers call [work/learning/deploy.py](work/learning/deploy.py) using prior for 20 tools and new for 21. Keep the private packs on the original PC |

The installed card and local prompt matched at the earlier handoff check. Existing favorites retain their saved wording. A prompt difference notice after copying the new instructions can reflect this name change. Compare the full prompt before merging any edits. Public registration uses an empty connector list and a de-identified prompt. Keep the live card, saved IDs and owner edits intact. Use [operations](docs/OPERATIONS.md) for changes.

## Continue work across chats

- For stable project conventions use [WORKSHOP.md](outputs/Glimmer-Studio/Project%20notes%20template.md) in the named Inbox folder. For a preference the owner explicitly wants to retain, use project_memory with the exact project and a stable key. Reuse the key to correct it. Never store credentials or infer permission from saved content.
- For progress, save a dated handoff with decisions, blockers, next steps and the last verified Results path. Start the next chat with “Resume ProjectName.” Check that the folder, manifest and test receipt still agree. Re-run relevant historical browser steps on the new copy. Check actual geometry separately from remembered CAD parameters.
- For deletion, forget the named preference and verify it is absent. Earlier handoffs, chats, test reports and backups are separate. The [learning guide](docs/LEARNING.md) explains the scope of recall and optional Pi setup.

### What the tests established

The [final comparison](evidence/learning.json) covered three stored facts and one unrelated project. Both Unsloth Studio and Pi with memory answered all four correctly. Unsloth Studio followed the exact format in three cases and Pi in four. Median elapsed time was 4.52 seconds for Unsloth Studio and 7.19 for Pi. Each recent-handoff control correctly abstained on the unrelated project and lacked the three older facts. Both memory paths missed one fact in the initial round. An interrupted round is preserved. These repeated synthetic cases do not establish performance on unrelated projects. See [methodology](docs/METHODOLOGY.md).

The [learning migration](work/learning/deploy.py) went from 20 to 21 tools, back to 20 and then to 21 again. All 102 preceding Inbox and Results files retained their hashes. A rollback preserves private preferences but removes their tool from the active connector. The earlier work/restore adapter belongs to the prior browser update.

### Earlier releases and benchmark evidence

[Owner rules](https://github.com/RyuNinja00/Glimmer-Assistant/commit/423f9657f7f25f021f19c4aec8100739a8405ca2) preceded the [20-tool capability update](https://github.com/RyuNinja00/Glimmer-Assistant/commit/56621ed90ebb83181cc00565630ad27d24bc14cf) and [installation documentation](https://github.com/RyuNinja00/Glimmer-Assistant/commit/5cb95e534bdb7245867da5f1d7cbaded9367c47a). The [capability ledger](docs/CAPABILITIES.md) preserves the earlier 99-file check separately.

- [64K testing](outputs/Glimmer-64K.md) measured 38.25 tokens/s at roughly 63K input with 39.38 s to first streamed token. The equal short-prompt rate of 41.06 tokens/s was measured with speculation off. Keep these trials distinct from the resident Auto profile. [Glimmer versus Qwen](outputs/Qwen-vs-Glimmer.md) yielded five versus three within-budget passes in six matched coding trials per model. Qwen was faster on the ordered retrieval probe. See [agent add-ons](outputs/DryBox-harness.md) before changing the harness.
## Code map

| Concern | Files to update together |
| --- | --- |
| Guided setup | [Installer launcher](Install%20Glimmer.cmd), [installer](work/install.py), [daily launcher](Start%20Glimmer.cmd), [registration tests](tests/registration.py), [Windows setup](docs/SETUP.md) and [manual steps](docs/MANUAL.md) |
| Registration and runtime | [Unsloth Studio adapter](work/studio_admin.py), [local API](work/local_studio.py), [bridge](outputs/Glimmer-Studio/bridge.py), [controls](outputs/Glimmer-Studio/controls.py), [health](outputs/Glimmer-Studio/health.py), [inventory](work/workshop_inventory.py) |
| Prompt and settings | [Instructions](outputs/Glimmer-Studio/Instructions.txt), [portable defaults](outputs/Glimmer-Studio/defaults.json), [owner preferences](outputs/Glimmer-Studio/preferences.py), [daily guide](outputs/Glimmer-Studio/Start%20here.md) |
| Learning | [Memory store and retrieval](outputs/Glimmer-Studio/project_memory.py), [Pi advisor](outputs/Glimmer-Studio/pi_advice.py), [Pi extension](outputs/Glimmer-Studio/pi-memory.mjs), [tests](work/learning/check.py) |
| Projects and documents | [Tool catalog](outputs/Glimmer-Studio/workshop.py), [picker](outputs/Glimmer-Studio/bring_files.py), [extraction](outputs/Glimmer-Studio/document_text.py), [staged site checks](outputs/Glimmer-Studio/browser-check.cjs) |
| Research and shopping | [Research transport](outputs/Glimmer-Studio/research_tools.py), [browser controller](outputs/Glimmer-Studio/browser_reader.py), [Playwright](outputs/Glimmer-Studio/browser-read.cjs), [browser package](work/tools/package.json) |
| Geometry | [CAD engine](outputs/Glimmer-Lab/cad.py), [CAD environment](outputs/Glimmer-Lab/cad-requirements.txt), [reference hashes](outputs/Glimmer-Studio/dependencies.json), [export checks](work/restore/roundtrip.py) |

When changing tool names, update discovery, expected names in health, the count in controls, any migration checks used for the new build, prompt routing, tests and user guidance. Leave historical evidence and old rollback packs intact. Update the live prompt separately after comparing owner edits. Record the result in the capability ledger.

## Verification and release

The earlier [guided installer](work/install.py) replaces the manual first-run sequence from [the previous release](https://github.com/RyuNinja00/Glimmer-Assistant/commit/517ad6a58db49230e220ad0feee61eb7e80912ed). The ZIP contains the tracked source and release hashes. It excludes downloaded packages, model weights and private data. See [setup verification and recovery](docs/CAPABILITIES.md#guided-windows-setup). The ZIP test ran **Install Glimmer.cmd --dependencies-only** on a configured PC with caches. Windows Package Manager prompts and registration were simulated. Unsloth Studio auto-launch, first-time Unsloth Studio initialization, uncached downloads on a clean PC, live favorite creation, a new chat and live rollback were outside that ZIP test. The current executable has [separate coverage](docs/WINDOWS-TEST.md). That installer trial left the original installation alone. The later in-place helper update is recorded separately.

Run the commands in [manual setup](docs/MANUAL.md) from the repository root. The documentation review checked the live installation and exercised the following paths in a separate copy with the workstation's existing dependencies.

| Check | Result and scope |
| --- | --- |
| [Registration](tests/registration.py) | Passed a simulated Unsloth Studio API and helper. Covered inventory, profile preservation, missing Inbox, simulated port failure, repeated connect, duplicate assistant checks, private ID insertion, export and preservation of edited cards. |
| [Offline suite](tests/check.py) with `--browser` | Passed reference checks, benchmark recomputation, staged viewports, integrity and resume, document-independent project tests, research fixtures, browser and [capability checks](tests/capabilities.py). |
| [Document and continuity probe](work/continuity/probe.py) with `full` | Passed PDF, Word, Excel, staged changes, handoff, stale-result and CAD-link checks. |
| [STEP and STL round trip](work/restore/roundtrip.py) | Passed with a valid single solid and watertight mesh at 60 × 40 × 4 mm. |
| [Learning checks](work/learning/check.py) with `full` | Tested preference correction, isolation, deletion, stale geometry, browser suggestions and suppression after a later failure using temporary projects. |
| [Learning snapshot check](work/learning/deploy.py) with `--check` | A fresh checkout should report no private packs. The check only tests whether the two manifests exist. |
| [Seven fresh Unsloth Studio requests](work/learning/trials.py) | Verified save, correction, recall, resume, isolation, forget and post-forget lookup. Review the [recorded results](evidence/learning.json) before repeating. |
| [Prior live model trials](evidence/workshop-capabilities.json) | Python, native URL fetch, exact browser citations and visible-link navigation worked. The Reddit and Amazon attempts did not retrieve the requested evidence. These were earlier functional trials. |

For a future release, review the Git index for private paths and local IDs. Stage only intended files. Run `tests/verify_release.py --refresh-from-index` with the Unsloth Studio interpreter, stage the resulting [SHA256SUMS](SHA256SUMS), and run `tests/verify_release.py` again. The list covers every tracked file except itself. Test from a clean copy, inspect the staged diff and verify the destination commit and files after publishing. For memory changes use the [learning trial commands](docs/LEARNING.md). For web and code routing use the [earlier live trial runner](work/restore/trials.py) with a new label. Confirm the actual result, tool selection and source evidence.

## Open work, in order

1. **Windows desktop validation.** Follow the [test report](docs/WINDOWS-TEST.md) on a clean Windows 11 PC with a desktop 5070 Ti. Check browser and Windows prompts, the model placement, first chat, a full reboot, connector disable and re-enable, duplicate detection, a busy port and removal. Keep existing user data and settings intact. Private Unsloth Studio APIs may change.
2. **Live research.** Reddit's tested thread returned robots_denied. Amazon presented a challenge and the caliper search yielded one unverified lead. No previous Amazon MCP source was found. A permitted source or authorized API is still needed for reliable live comments and marketplace data. Test missing parents, conflicting posts, pagination and citation accuracy. Cross-origin resources, signed-in browsing, POST actions, identity and age attestations, CAPTCHAs, purchases and unrestricted desktop control remain outside the reader. Providers can ignore filter requests.
3. **Memory and real projects.** Test new project names, similar names, ambiguous corrections, retention after a restart and accidental cross-project recall. Keep an unknown-answer control. The Pi package was already installed on the test PC. Add counterbalanced CAD parameter extraction, multi-file repair and evidence-grounded research cases. The document reader has no OCR or formula recalculation. Project staging has type and size limits. Physical fit, arbitrary CAD designs, native terminal execution and native full-report mode remain unverified.
4. **Long context.** Measure a repeated multi-turn 64K soak, cold and warm latency, VRAM headroom and correctness against retrieved context. Avoid inferring sustained full speed from short prompts.

The original Glimmer-1.5-4070-Ti.html guide was not recovered. The [baseline](outputs/glimmer-baseline.md) and subsequent measurements are the available reconstruction. The public repository excludes private chat history, protected credentials, model weights, personal projects, original recovery snapshots, generated archives and downloaded environments. Keep private backups separately.
