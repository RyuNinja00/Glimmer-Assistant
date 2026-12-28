# Recommended Glimmer Workshop setup

**Installing on another PC?** Start with [Windows setup](SETUP.md) and [the NVIDIA options](NVIDIA.md). The values below describe the original tuned workstation. For a new PC, let the Windows app choose GPU placement. The vision setting in this table belongs to the chat model. [On-demand Qwen](VISION.md) can still read images on the CPU.

**Use the existing Glimmer Workshop favorite in Unsloth Studio.** On the reference 12 GB RTX 4070 Ti, load `Muse-Glimmer-1.5-30B-Uncensored-IQ3_XXS` with the settings below. [New installation](SETUP.md) · [Model controls](MANUAL.md#2-configure-the-model-in-unsloth-studio) · [Measured environment](../evidence/workshop-environment.json)

| Setting | Choice for this workstation |
| --- | --- |
| Model | 49,152 tokens, manual placement, 53 GPU layers, zero CPU MoE layers |
| Memory and decoding | q8_0 KV cache, one slot, Auto speculation, vision off |
| Favorite | Medium thinking, temperature 0.15, eight starters, one Workshop connection |
| Tools | All tools with their full descriptions (27 since RC3), automatic tool loading at the existing 10% threshold |
| Research | Web search, URL fetch, code and MCP enabled. Native full reports off. New installations since RC2 request SafeSearch off in Workshop. The original workstation setting was moderate. |

**Check it once.** Start Glimmer, open a fresh chat and ask “Use inspect_cad to measure the original tray lid height in Z.” Check for a completed tool call and **5.2 mm**. A tool listing alone cannot verify the model. Start Glimmer checks the helper and opens the app. It leaves model selection to you. Setup preserves an existing model and other PCs may need different GPU placement.

## What drove these choices

- **Speed.** On December 23, 2026 the [speed test](RC4.md#speed-test-on-the-4070-ti--december-23-2026) found nothing faster than this profile. It wrote 50.1 tokens/s, against 39.4 with speculation off.
- **Model and context.** Glimmer achieved full marks within budget in [five of six matched coding runs](../outputs/Qwen-vs-Glimmer.md) versus three for Qwen in the older 64K OpenCode harness. Keep the window used in the registered Workshop trials. [64K is an option](../outputs/Glimmer-64K.md) for long input. At 63,032 tokens with speculation off, generation reached 38.25 tokens/s but the first token took about 39 seconds. Tag recall alone cannot establish multi-file editing quality.
- **Tool descriptions.** The [on-demand loading idea](TOOL-LOADING.md) is already supported by Unsloth Studio. The 21-tool request counted 3,638 MCP tokens, below the roughly 4,915-token threshold. The 27 tools now take about 3,524. In the [two-connector comparison](TOOL-WORKFLOWS.md), shortening descriptions saved 790 tokens but passed only three of five checks. Selective shortening passed five, taking 105 seconds versus 91 for the original. Keep the original descriptions and permissions.
- **Edits.** [Global prompt experiments](EDIT-CHECKS.md) missed a CAD measurement. Keep the existing instructions. Project maps now remind the assistant to read each target through the relevant lines before staging a copy. All three tested edits did that. Both matched controls also passed, so the effect remains uncertain. The reminder cannot force a read or prevent extra commentary.
- **Continuity.** Keep project preferences explicit and scoped to one project. Both the favorite and optional Pi answered four of four [final memory checks](LEARNING.md) correctly after earlier misses. Save a handoff with the verified Results path, tests, open issues and next step. Recheck files when resuming.

For a larger task, put a trusted copy in `Inbox/ProjectName`. Ask for a map with a distinctive search term, source reads, one staged revision and a readback of every change. Check the output and run the relevant tests before adopting it. Preserve the original. See [the installed scale tests](LARGE-PROJECTS.md) for file limits and how to handle partial listings. Keep the tested 49,152-token profile for these workflows. The observed cutoff occurred in individual tool responses.
