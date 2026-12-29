# Model and tool settings

**New PC** — Start with [Windows setup](SETUP.md). Let the app choose GPU placement. [NVIDIA options](NVIDIA.md) lists the downloads and which cards have been tested. A running model takes priority over the app's selection.

**Reference workstation** — These settings were used for the [December 28 model trials](OWNER-UPGRADE.md#comparison-on-the-local-model) on a 12 GB RTX 4070 Ti. Check available memory before using manual placement on a different PC.

| Setting | Reference choice |
| --- | --- |
| Model | Muse-Glimmer-1.5-30B-Uncensored-IQ3_XXS |
| Context | 49,152 tokens, one slot |
| Placement | Manual, 53 GPU layers, 0 CPU MoE layers, tensor parallelism off |
| Decoding | Q8_0 KV cache, Auto speculation, built-in vision off |
| Favorite | Medium thinking, temperature 0.15, one Workshop connector, eight starters |
| Studio tools | Web search, URL fetch, code and MCP enabled. Native full-report research off. |
| Workshop search | SafeSearch off for new installations. Existing installations retain their choice. |

## Choose the tool list

Source defaults to 27 advertised tools. The reference installation uses [compact mode](OWNER-UPGRADE.md#compact-tools) with 22. Both can call the same handlers. Use classic if a client relies on finding an older name in discovery. Compact mode is separate from Studio’s automatic tool search.

**Check Workshop.cmd** estimates the list size against Studio’s 10% context threshold. The compact list was about 3,124 tokens. The trials used 49,152 tokens of context. A 32,768-token model session remains untested with this list.

## When to change a setting

- **Images** — [On-demand Qwen](VISION.md) can read them on the CPU while the chat model’s own vision stays off.
- **Long projects** — Try [targeted search](RAG.md) and [paged reads](LARGE-PROJECTS.md) before increasing context. Studio can clip individual tool replies even with space left in the context window. [64K measurements](../outputs/Glimmer-64K.md) show the cost of very long prompts.
- **Slow replies** — Close other GPU workloads and check the loaded model. [Speed test.cmd](RC4.md#use-it) compares settings and asks before keeping a change.
- **After changes** — Start a new chat and [measure the sample lid](SETUP.md#3-try-it-once). Look for the completed tool call and 5.2 mm.
