# Test evidence

[Current handoff](../HANDOFF.md) · [Run the Windows suites](../docs/MANUAL.md#3-install-browser-and-cad-dependencies) · [Benchmark methods](../docs/METHODOLOGY.md)

## Source since RC5.2

| Record | What it establishes |
| --- | --- |
| [Workshop follow-up](workshop-followup.json) · [method](../docs/WORKSHOP-FOLLOWUP.md#model-evaluation) | Windows validation, temporary Studio registration, the first three rounds of private development trials and a separate settings pilot. |
| [Owner upgrade](owner-upgrade.json) · [method](../docs/OWNER-UPGRADE.md) | Windows suites at `7af78a1`, three eight-task model runs, four personal-memory checks, compact discovery, public documentation retrieval and simulated GitHub writes. The release flag describes the time of testing. |
| [Project reliability](project-reliability.json) · [method and misses](../docs/PROJECT-RELIABILITY.md#validation) | Five-task comparisons, repetitions, separate linked-folder previews, warm search timings and earlier Windows results. |
| [Search launcher test](../tests/harness_rag.py) · [change record](../docs/CAPABILITIES.md#source-publication-and-search-settings--december-28-2026) | All 38 Windows suites passed on the export of `a33c84e`. Isolated Python startup failed before the import-order correction. |

The 45 passing reference fixes validate the tasks. The model attempted the 30 development cases three times each. The remaining 15 are held out by revision. Cases, raw runs, personal projects, chat databases, credentials and recovery packs stay outside this repository.

## Windows downloads and vision

| Build | Evidence |
| --- | --- |
| RC5.2 preview | [Windows validation](rc52-validation.json) · [Fresh installs, upgrade and restore](../docs/RC5-VALIDATION.md) · [Signed downloads and hashes](https://github.com/RyuNinja00/Glimmer-Assistant/releases/tag/workshop-v2.0.0-rc.5.2) |
| Earlier RC5 builds | [Comparison](rc51-validation.json) · [Original installer](../docs/RC5-INSTALLER.md) |
| 1.6.3 stable | [Clean Windows checks](../docs/WINDOWS-TEST.md) · [Release](https://github.com/RyuNinja00/Glimmer-Assistant/releases/tag/workshop-v1.6.3) |
| Qwen on CPU | [Model revision, hashes, timing and exit](qwen-vision.json) · [Installed results](../docs/VISION.md#installed-windows-results) |

## Earlier Workshop measurements

Use each report’s model, settings and sample size when interpreting the data. In call lists, a trailing `!` indicates a failed tool call. Missing counters are unknown. Initial prompt and cached token counts are included in their corresponding totals.

| Question | Data and interpretation |
| --- | --- |
| How did the Windows runs compare? | [Audit](windows-audit.json) · [Visual checks](windows-visual-validation.json) · [Prompt reuse](windows-prompt-reuse.json) · [RC3 and RC4 comparison](../docs/RC4.md#rc4-against-rc3--december-23-2026) |
| How did the assistant use tools? | [V2 trials](harness-v2.json) · [Project context](project-context.json) · [Large projects](scale.json) · [Capability tests](workshop-capabilities.json) |
| What changed with tool loading? | [Ranking probes](tool-loading.json) · [Follow-up](tool-followup.json) · [Registered workflows](tool-workflows.json) · [Scoring rules](../docs/TOOL-WORKFLOWS.md) |
| Did the model read the target before editing? | [Prompt trials](edit-checks.json) · [Project map](map-checks.json) · [Controls and regressions](../docs/EDIT-CHECKS.md) |
| What happened in chat? | [Continuity](continuity-runs.json) · [Research](research-runs.json) · [Browser](browser-runs.json) · [Image follow-up](browser-follow-up.json) |
| Which environment was measured? | [December 21 snapshot](workshop-environment.json) covers the earlier 21-tool build. [Recommended settings](../docs/RECOMMENDED.md) describe the later workstation. |

## Reading the project memory results

The [project memory archive](learning.json) covers synthetic project recall and seven separate requests. In `rounds.initial` both memory paths missed a pack count. `rounds.partial` stopped at a fixture assertion and is excluded from final medians. In `rounds.final` compare `fact_match` for accuracy, `passed` for formatting and `seconds` for elapsed time. `fresh_chats` records the actual tool selections. [Study and limitations](../docs/LEARNING.md#earlier-project-memory-experiment)

## Earlier model and agent experiments

- [Baseline](../outputs/glimmer-baseline.md) · [Agent trials](../outputs/agent-trials.csv) · [Context](../outputs/context-trials.csv) · [Speculation](../outputs/auto-speed.csv)
- [64K agents](../outputs/comparison-agents.csv) · [Qwen context](../outputs/qwen-context.csv) · [Paired project runs](../outputs/Qwen-vs-Glimmer.csv) · [DryBox harness](../outputs/DryBox-harness.csv)
- [Checkpoints](checkpoints.json) · [Final verifiers](final-verifiers.json) · [GPU samples](gpu) · [Generated examples](examples). Treat generated code as untrusted. Some interrupted runs have no final verifier record.

## Publication checks

Use [the verifier](../tests/verify_release.py) on an unmodified checkout to compare tracked files against [SHA256SUMS](../SHA256SUMS), the paired rules and portable defaults. For a configured installation use **Check Workshop.cmd** and the [sample chat](../docs/SETUP.md#3-try-it-once). Local settings can legitimately differ from the public defaults.
