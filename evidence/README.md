# Evidence map

[Owner upgrade results](owner-upgrade.json) include three tool profiles, explicit personal memory, public documentation and offline tests. [Read the methods and limits](../docs/OWNER-UPGRADE.md).

The [December 28 local measurements](project-reliability.json) include targeted model trials, their misses, warm search comparisons and Windows checks. See [method and limits](../docs/PROJECT-RELIABILITY.md#validation).

For the public Windows preview, see the [RC5.2 desktop and download checks](../docs/RC5-VALIDATION.md#desktop-upgrade-and-published-download) and [release checksums](https://github.com/RyuNinja00/Glimmer-Assistant/releases/tag/workshop-v2.0.0-rc.5.2). The [clean Windows results](../docs/WINDOWS-TEST.md) cover 1.6.3. See the [RC5.2 validation report](../docs/RC5-VALIDATION.md) for fresh hosted Windows installs and signed file switching. [RC5.2 results](rc52-validation.json) cover the exact Windows build. [Earlier comparisons](rc51-validation.json) cover the original [RC5 app](../docs/RC5-INSTALLER.md), an intermediate recovery build and RC5.1. These measurements exclude prompts, replies, credentials and personal paths.

[On-demand Qwen vision](qwen-vision.json) records the exact upstream model revision, two file digests, individual request timings and the observed process exit on the installed RC5 connector. See [setup and test conditions](../docs/VISION.md#installed-windows-results). The published evidence omits personal paths, machine identifiers and chat content.

[Prompt reuse and turns](windows-prompt-reuse.json) records six eight-task Windows trials, two explicit instruction controls and two series of duplicate requests. The [protocol and limitations](../docs/WINDOWS-PROMPT-REUSE.md) explain the intermediate revisions and timing differences. A null seed denotes omission, a trailing ! denotes a failed tool call, and initial cached tokens are included in the overall cached count.

[Windows visual measurements](windows-visual-validation.json) cover eight common tasks, default and streaming API usage, and Qwen3-VL 2B CPU trials before and after correction. `initial_prompt` counts the first request within each task, already included in `prompt`. A trailing ! marks a failed call. See the [validation report](../docs/WINDOWS-VISUAL-VALIDATION.md) for desktop rendering, Chromium, CAD and limitations.

[Windows comparison](windows-audit.json) records two consecutive nine-task runs on the same updated Unsloth Studio installation. See the [test protocol and limitations](../docs/WINDOWS-AUDIT.md). An exclamation mark denotes a tool error. Missing token counters are unknown. No chat text or user paths are included.

[Browser follow-up](browser-follow-up.json) records aggregate metrics for three desktop replies on the post-RC2 installation. The [analysis and reproduction plan](../docs/HARNESS-DEVELOPMENT.md#what-the-owner-retest-exposed) explain why an attachment count can overstate useful pictures. This is a retrospective observation, separate from the public catalog test and the API benchmarks. The data omits chat text, private links, identifiers and image bytes.

[Project context measurements](project-context.json) compare RC1 and the later source branch using synthetic local-model trials. See [method, caveats and results](../docs/PROJECT-CONTEXT.md). Only aggregate usage and tool events are retained here.

[Harness V2 trial metrics](harness-v2.json) include the eight matched tasks and separate follow-ups. Each call ending in ! returned an error. Character counts precede client clipping. Read the [protocol and limitations](../docs/HARNESS-V2.md#model-comparison) before interpreting totals. The file excludes prompts, answers, local paths and private logs.

The numbers in this repository are observations from one Windows workstation. Preserve the date, test conditions and model identifiers when reusing them. The [methodology](../docs/METHODOLOGY.md) defines a qualifying run.

See the [recommended profile](../docs/RECOMMENDED.md) and [installed verification](../docs/CAPABILITIES.md#installed-profile-verification) for the deployment decision.

| Evidence | What it contains |
| --- | --- |
| [RC4 measurements](../docs/RC4.md#rc4-against-rc3--december-23-2026) | RC3 against RC4, the speed test and the CSV and test-writing tasks. Summaries only. The raw runs are kept privately. |
| [Windows installation tests](../docs/WINDOWS-TEST.md) | GitHub downloads, both installation choices, prerequisite consent, first-run checks and limits. |
| [Large projects](scale.json) | Five installed conversations, clipping, model reads and independent checks. See [fixtures and limitations](../docs/LARGE-PROJECTS.md). |
| [Tool loading](tool-loading.json) | Isolated real-model trials, answer checks, initial tool lists, cache counters and 42 ranking probes. See [method and limitations](../docs/TOOL-LOADING.md). |
| [Tool loading follow-up](tool-followup.json) | Temporary Unsloth Studio registration, timing, confirmation and answer checks, longer direct conversations, revised descriptions and simulated connector counts. See [validation and limitations](../docs/TOOL-VALIDATION.md). |
| [Registered workflows](tool-workflows.json) | Reconstructed history, pre-tool text and approvals, dual-server tasks, CAD and copy checks, offline comparisons and edit retries. See [the decision and scoring rules](../docs/TOOL-WORKFLOWS.md). |
| [Global instruction trials](edit-checks.json) and [project map trials](map-checks.json) | Paired source reads, paginated files, unchanged-copy and missing-file controls, exact replies, denial and a CAD regression. The global prompt change was withdrawn. See [source verification](../docs/EDIT-CHECKS.md). |
| [Project memory trials](learning.json) | Matched local recall tests, negative controls, format failures and independent chat results. See [the learning report](../docs/LEARNING.md). |
| [Reference environment](workshop-environment.json), December 21 | Recorded for the 21-tool release. Observed Desktop, API, Python, Node and Playwright versions, selected model settings and Workshop defaults. See [installation](../docs/SETUP.md) and [handoff](../HANDOFF.md). |
| [Workshop capability trials](workshop-capabilities.json) | Live tool choices, elapsed seconds, successful research actions, denied Reddit retrieval and unverified Amazon results. See the [capability record](../docs/CAPABILITIES.md). |
| [Baseline](../outputs/glimmer-baseline.md) · [agent trials](../outputs/agent-trials.csv) | Early control, effort and runner comparisons. A single successful trial is weak evidence. |
| [Context](../outputs/context-trials.csv) · [Auto speed](../outputs/auto-speed.csv) · [64K agent comparison](../outputs/comparison-agents.csv) | Window sizes, measured prompt counts, timings and task-level outcomes. |
| [Qwen context](../outputs/qwen-context.csv) · [28 project runs](../outputs/Qwen-vs-Glimmer.csv) | Equal-text and approximately equal-token retrieval, paired trials, tuning trials and censored failures. |
| [Harness comparison](../outputs/DryBox-harness.csv) | Added source map and memory conditions, component results, sampled energy and regression failures. |
| [Checker snapshots](checkpoints.json) · [final verifiers](final-verifiers.json) | Consecutive scores, failing check names, app hashes, timings and independent verifier outcomes where recorded. Some failed runs have no final record. |
| [Telemetry](gpu) | 11,928 agent GPU samples combined by run, plus baseline captures and Qwen GPU, free RAM and remaining commit samples. Compressed files use ordinary gzip. |
| [Selected applications](examples) | Three agent-generated HTML artifacts with original hashes. Treat generated code as untrusted. Inspect in an isolated environment. |
| [Continuity](continuity-runs.json) · [research](research-runs.json) · [browser](browser-runs.json) | Selected prompt, routing and timing records. Network-dependent results can change. |
| [Unsloth Studio history](../outputs/Glimmer-Studio) | Validation, Workshop 2, merge verification, continuity and research reports. The counts describe different releases. |

## Reading the project memory results

The [runtime snapshot](workshop-environment.json) describes the [21-tool release](https://github.com/RyuNinja00/Glimmer-Assistant/commit/4d803b803793b4a27d4fe4adcd419515ada1d84f). The [learning archive](learning.json) contains 40 synthetic comparison observations and seven separate live requests. The [methodology](../docs/METHODOLOGY.md) explains the missing-value control, failure handling and different reasoning settings.

| Record | How to interpret it |
| --- | --- |
| rounds.initial | First complete comparison. Both memory paths missed the pack count. |
| rounds.partial | Eight observations before a filename assertion stopped the run. Excluded from the final medians. |
| rounds.final | Four observations per condition. Compare passed for formatting, fact_match for factual accuracy and seconds for elapsed time. |
| fresh_chats | Actual Unsloth Studio tool selections, timings and outcomes for saving, correcting, recalling, resuming, isolation, deletion and checking after deletion. |

The 99-file preservation check belongs to the previous browser release. The project memory upgrade verified 102 pre-existing Inbox and Results files and the 20 → 21 → 20 → 21 recovery sequence. The [handoff](../HANDOFF.md) documents the remaining integration tests.

## Publication checks

The publication copy was checked with the existing local Windows environment. The core suite validated CAD hashes, the selected paired score, 64K median, telemetry readability, arithmetic, isolated staging and project resolution. The Chromium suite ran at three widths, rejected stale evidence and exercised a saved discussion with nested replies and paging. The research tests included private-network rejection, robots checks, mocked age prompts, offline unit costs and PDF text. The document probe exercised generated PDF, DOCX and XLSX files, invalid copies and project continuity.

The current release is a curated snapshot. Original raw chat databases, full event logs, assistant credentials, private backups and signed-in web data are excluded. Raw web snapshots and copied pages are unnecessary to replay these tests. Historic documents can mention artifacts held only on the original test PC. Sample prompts, behavior, guardrails, test scripts, selected outputs and sanitized results carry the project context forward.
