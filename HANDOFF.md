# Glimmer Workshop development handoff

**Continue the existing Glimmer Workshop favorite inside Unsloth Studio.** The owner wants one local assistant for coding, CAD, documents, research, comparison shopping and project continuity. Preserve the working 4070 Ti profile and make common workflows automatic. The active implementation is in [outputs/Glimmer-Studio](outputs/Glimmer-Studio). Desk, Lab and the native CAD pilot are separate research history. The Workshop still uses the Lab CAD engine.

Read the [owner's development rules](AGENTS.md) before editing. Obtain approval before introducing a new limitation outside the request. Record capability changes, test them and keep rollback available. Protect existing projects, credentials, the model profile, drivers, BIOS and clocks. The rules also live in the Workshop folder and the saved prompt includes the disclosure requirement.

## Start in the right place

| Situation | First action |
| --- | --- |
| Original workstation | Run **Check Workshop.cmd** inside the installed Workshop with Studio open. Compare the saved profile and settings with the [observed environment](evidence/workshop-environment.json). Use the existing assistant. |
| New PC | Follow [Windows setup](docs/SETUP.md), starting with a pristine checkout. Registration creates private local state. |
| Upgrade, troubleshooting or rollback | Read [operations](docs/OPERATIONS.md) before touching registered files. A Git checkout alone cannot restore a Studio registration. |
| Reproduce the research | Read [the methodology](docs/METHODOLOGY.md), [evidence index](evidence/README.md) and [architecture](docs/BACKGROUND.md). Preserve failures, budgets, actual prompt lengths and separate retrieval and task-quality scores. |

## Current installation

The [project memory release](https://github.com/RyuNinja00/Glimmer-Assistant/commit/4d803b803793b4a27d4fe4adcd419515ada1d84f) is the current runtime. **Use Studio for daily work.** The existing favorite connects to one Workshop server with 21 tools and eight starters. The optional Pi advisor uses the same local model. It adds a second way to ask a question. It does not train the model, run project commands or replace the Studio connector.

| Check | Expected on the original workstation |
| --- | --- |
| Model | Muse-Glimmer-1.5-30B-Uncensored-IQ3_XXS on the RTX 4070 Ti, 49,152 context, 53 GPU layers in manual mode, q8_0 KV, one slot, Auto speculation and vision off |
| Studio | Desktop 0.1.939-beta and API 2026.12.13 at the last version check. Medium effort, temperature 0.15, native search, URL fetch, code and MCP enabled |
| Research | Native full-report research off. Workshop deep_research available. The Workshop filter defaults to moderate and can be changed independently |
| Memory | project_memory registered. The private Memory folder sits beside Inbox and Results and is created on the first write. No personal project records belong in Git |
| Recovery | The installed Recovery launchers call [work/learning/deploy.py](work/learning/deploy.py) using prior for 20 tools and new for 21. Keep the private packs on the original PC |

The installed card and local prompt matched at the handoff check. Public registration uses an empty connector list and a de-identified prompt. Keep the live card, saved IDs and owner edits intact. Use [operations](docs/OPERATIONS.md) for changes.

## Continue work across chats

- For stable project conventions use [WORKSHOP.md](outputs/Glimmer-Studio/Project%20notes%20template.md) in the named Inbox folder. For a preference the owner explicitly wants to retain, use project_memory with the exact project and a stable key. Reuse the key to correct it. Never store credentials or infer permission from saved content.
- For progress, save a dated handoff with decisions, blockers, next steps and the last verified Results path. Start the next chat with “Resume ProjectName.” Check that the folder, manifest and test receipt still agree. Re-run relevant historical browser steps on the new copy. Check actual geometry separately from remembered CAD parameters.
- For deletion, forget the named preference and verify it is absent. Earlier handoffs, chats, test reports and backups are separate. The [learning guide](docs/LEARNING.md) explains the scope of recall and optional Pi setup.

### What the tests established

The [final comparison](evidence/learning.json) covered three stored facts and one unrelated project. Both Studio and Pi with memory answered all four correctly. Studio followed the exact format in three cases and Pi in four. Median elapsed time was 4.52 seconds for Studio and 7.19 for Pi. Each recent-handoff control correctly abstained on the unrelated project and lacked the three older facts. Both memory paths missed one fact in the initial round. An interrupted round is preserved. These repeated synthetic cases do not establish performance on unrelated projects. See [methodology](docs/METHODOLOGY.md).

The [learning migration](work/learning/deploy.py) went from 20 to 21 tools, back to 20 and then to 21 again. All 102 preceding Inbox and Results files retained their hashes. A rollback preserves private preferences but removes their tool from the active connector. The earlier work/restore adapter belongs to the prior browser update.

### Earlier releases and benchmark evidence

[Owner rules](https://github.com/RyuNinja00/Glimmer-Assistant/commit/423f9657f7f25f021f19c4aec8100739a8405ca2) preceded the [20-tool capability update](https://github.com/RyuNinja00/Glimmer-Assistant/commit/56621ed90ebb83181cc00565630ad27d24bc14cf) and [installation documentation](https://github.com/RyuNinja00/Glimmer-Assistant/commit/5cb95e534bdb7245867da5f1d7cbaded9367c47a). The [capability ledger](docs/CAPABILITIES.md) preserves the earlier 99-file check separately.

- [64K testing](outputs/Glimmer-64K.md) measured 38.25 tokens/s at roughly 63K input with 39.38 s to first streamed token. The equal short-prompt rate of 41.06 tokens/s was measured with speculation off. Keep these trials distinct from the resident Auto profile. [Glimmer versus Qwen](outputs/Qwen-vs-Glimmer.md) yielded five versus three within-budget passes in six matched coding trials per model. Qwen was faster on the ordered retrieval probe. See [agent add-ons](outputs/DryBox-harness.md) before changing the harness.
## Code map

| Concern | Files to update together |
| --- | --- |
| Registration and runtime | [Studio adapter](work/studio_admin.py), [local API](work/local_studio.py), [bridge](outputs/Glimmer-Studio/bridge.py), [controls](outputs/Glimmer-Studio/controls.py), [health](outputs/Glimmer-Studio/health.py), [inventory](work/workshop_inventory.py) |
| Prompt and settings | [Instructions](outputs/Glimmer-Studio/Instructions.txt), [portable defaults](outputs/Glimmer-Studio/defaults.json), [owner preferences](outputs/Glimmer-Studio/preferences.py), [daily guide](outputs/Glimmer-Studio/Start%20here.md) |
| Learning | [Memory store and retrieval](outputs/Glimmer-Studio/project_memory.py), [Pi advisor](outputs/Glimmer-Studio/pi_advice.py), [Pi extension](outputs/Glimmer-Studio/pi-memory.mjs), [tests](work/learning/check.py) |
| Projects and documents | [Tool catalog](outputs/Glimmer-Studio/workshop.py), [picker](outputs/Glimmer-Studio/bring_files.py), [extraction](outputs/Glimmer-Studio/document_text.py), [staged site checks](outputs/Glimmer-Studio/browser-check.cjs) |
| Research and shopping | [Research transport](outputs/Glimmer-Studio/research_tools.py), [browser controller](outputs/Glimmer-Studio/browser_reader.py), [Playwright](outputs/Glimmer-Studio/browser-read.cjs), [browser package](work/tools/package.json) |
| Geometry | [CAD engine](outputs/Glimmer-Lab/cad.py), [CAD environment](outputs/Glimmer-Lab/cad-requirements.txt), [reference hashes](outputs/Glimmer-Studio/dependencies.json), [export checks](work/restore/roundtrip.py) |

When changing tool names, update discovery, expected names in health, the count in controls, any migration checks used for the new build, prompt routing, tests and user guidance. Leave historical evidence and old rollback packs intact. Update the live prompt separately after comparing owner edits. Record the result in the capability ledger.

## Verification and release

Run the commands in [setup](docs/SETUP.md) from the repository root. The documentation review checked the live installation and exercised the following paths in a separate copy with the workstation's existing dependencies.

| Check | Result and scope |
| --- | --- |
| [Registration](tests/registration.py) | Passed a simulated Studio API and helper. Covered inventory, profile preservation, missing Inbox, simulated port failure, repeated connect, duplicate assistant checks, private ID insertion, export and preservation of edited cards. |
| [Offline suite](tests/check.py) with `--browser` | Passed reference checks, benchmark recomputation, staged viewports, integrity and resume, document-independent project tests, research fixtures, browser and [capability checks](tests/capabilities.py). |
| [Document and continuity probe](work/continuity/probe.py) with `full` | Passed PDF, Word, Excel, staged changes, handoff, stale-result and CAD-link checks. |
| [STEP and STL round trip](work/restore/roundtrip.py) | Passed with a valid single solid and watertight mesh at 60 × 40 × 4 mm. |
| [Learning checks](work/learning/check.py) with `full` | Tested preference correction, isolation, deletion, stale geometry, browser suggestions and suppression after a later failure using temporary projects. |
| [Learning snapshot check](work/learning/deploy.py) with `--check` | A fresh checkout should report no private packs. The check only tests whether the two manifests exist. |
| [Seven fresh Studio requests](work/learning/trials.py) | Verified save, correction, recall, resume, isolation, forget and post-forget lookup. Review the [recorded results](evidence/learning.json) before repeating. |
| [Prior live model trials](evidence/workshop-capabilities.json) | Python, native URL fetch, exact browser citations and visible-link navigation worked. The Reddit and Amazon attempts did not retrieve the requested evidence. These were earlier functional trials. |

For a future release, review the Git index for private paths and local IDs. Stage only intended files. Run `tests/verify_release.py --refresh-from-index` with the Studio interpreter, stage the resulting [SHA256SUMS](SHA256SUMS), and run `tests/verify_release.py` again. The list covers every tracked file except itself. Test from a clean copy, inspect the staged diff and verify the destination commit and files after publishing. For memory changes use the [learning trial commands](docs/LEARNING.md). For web and code routing use the [earlier live trial runner](work/restore/trials.py) with a new label. Confirm the actual result, tool selection and source evidence.

## Open work, in order

1. **Fresh installation.** Test dependency downloads and registration on a disposable Windows installation without cached packages or a saved Studio identity. Confirm one assistant and connector, all 21 tools, disable and re-enable, duplicate detection, a real busy port and preserved owner settings. The current setup check used installed dependencies and simulated registration. Private Studio APIs may change.
2. **Live research.** Reddit's tested thread returned robots_denied. Amazon presented a challenge and the caliper search yielded one unverified lead. No previous Amazon MCP source was found. A permitted source or authorized API is still needed for reliable live comments and marketplace data. Test missing parents, conflicting posts, pagination and citation accuracy. Cross-origin resources, signed-in browsing, POST actions, identity and age attestations, CAPTCHAs, purchases and unrestricted desktop control remain outside the reader. Providers can ignore filter requests.
3. **Memory and real projects.** Test new project names, similar names, ambiguous corrections, retention after a restart and accidental cross-project recall. Keep an unknown-answer control. The Pi package was already installed on the test PC. Add counterbalanced CAD parameter extraction, multi-file repair and evidence-grounded research cases. The document reader has no OCR or formula recalculation. Project staging has type and size limits. Physical fit, arbitrary CAD designs, native terminal execution and native full-report mode remain unverified.
4. **Long context.** Measure a repeated multi-turn 64K soak, cold and warm latency, VRAM headroom and correctness against retrieved context. Avoid inferring sustained full speed from short prompts.

The original Glimmer-1.5-4070-Ti.html guide was not recovered. The [baseline](outputs/glimmer-baseline.md) and subsequent measurements are the available reconstruction. The public repository excludes private chat history, protected credentials, model weights, personal projects, original recovery snapshots, generated archives and downloaded environments. Keep private backups separately.
