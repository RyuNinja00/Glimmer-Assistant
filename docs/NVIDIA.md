# Choosing a model for an NVIDIA GPU

The [Windows app](SETUP.md) offers these chat models. RC5 also offers [Qwen for image reading](VISION.md) on the CPU. That separate download adds 1.93 GB. The [source installation](SETUP.md#install-rc5-from-source) uses a model you load yourself.

**Desktop RTX 5070 Ti** — the app suggests **IQ4_XS** in [Glimmer for Windows](SETUP.md#2-run-the-installer). If Unsloth Studio already has a model running, unload it first to try this one. For a first try, IQ3_XXS has the smaller download and completed the sample question on the Windows CPU test machine. No manual layer count is needed.

| Option | Model download | Starting settings | Evidence |
| --- | ---: | --- | --- |
| RTX 5070 Ti desktop | [IQ4_XS](https://huggingface.co/AtomicChat/Muse-Glimmer-1.5-30B-Uncensored-GGUF/blob/main/Muse-Glimmer-1.5-30B-Uncensored-IQ4_XS.gguf), 15.2 GB | The 1.6.3 app requests 16,384 tokens. The RC5 app requests 49,152 and falls back to 32,768 and 16,384. Both use automatic GPU placement | The [Windows installation test](WINDOWS-TEST.md) downloaded and loaded this model on CPU. The first CPU chat timed out and the repeat lost its local connection. GPU placement, speed and fit still need a 5070 Ti trial. |
| Lighter download | [IQ3_XXS](https://huggingface.co/AtomicChat/Muse-Glimmer-1.5-30B-Uncensored-GGUF/blob/main/Muse-Glimmer-1.5-30B-Uncensored-IQ3_XXS.gguf), 11.1 GB | Same automatic placement and context request | [Windows installation and CPU load](WINDOWS-TEST.md) checked. The [existing 4070 Ti installation](RECOMMENDED.md) uses a separately tuned 49,152-token profile. The publisher's files may differ from those earlier weights. |
| Use my loaded model | None | Existing settings unchanged | Choose a local GGUF model that supports tools. Check the sample result. |

Both downloads use Muse-Glimmer 1.5 30B Uncensored. Review [the publisher's model card and licensing](https://huggingface.co/AtomicChat/Muse-Glimmer-1.5-30B-Uncensored-GGUF) before downloading. The app pins [this revision](https://huggingface.co/AtomicChat/Muse-Glimmer-1.5-30B-Uncensored-GGUF/tree/f20fac75066605b274f66f86defa22bc4533fe5f) and checks the file size and SHA-256 before loading. Model weights are separate from the GitHub download.

## Why IQ4_XS?

[NVIDIA lists 16 GB of dedicated memory for the desktop RTX 5070 Ti](https://www.nvidia.com/en-us/geforce/graphics-cards/50-series/rtx-5070-family/). A display, Windows and other apps can leave less available. **IQ4_XS is a four-bit quantization.** Its file is about 14.17 GiB. [Q4_K_M](https://huggingface.co/AtomicChat/Muse-Glimmer-1.5-30B-Uncensored-GGUF/tree/main) is about 15.77 GiB. The smaller file leaves more headroom for the chat cache and working memory. Disk size alone cannot establish GPU fit.

Both app profiles request a q8_0 cache, one chat slot, automatic speculative decoding and vision off. Unsloth Studio can reduce the context or use system memory. If it fails to load or runs very slowly, close other GPU-heavy apps or try IQ3_XXS. Leave the tested 4070 Ti manual configuration on that workstation. Laptop GPUs and the regular RTX 5070 have different memory budgets. The app suggests a download only for an exact desktop 5070 Ti or 4070 Ti name. You can change the selection.

## A useful first test

1. Complete the [5.2 mm check](SETUP.md#3-try-it-once). Verify the tool ran.
2. Click **Add files**, choose a short, nonprivate text file and ask for a specific fact from it. Check the reply against the file.
3. Close the app and reopen it from the shortcut. Start Glimmer and confirm the same favorite is available. A full Windows restart is a useful additional check.

When reporting results, include the GPU name, model option, whether startup succeeded, whether the measurement matched and any exact error with personal details removed. If available, include the context length and dedicated GPU memory in Task Manager → Performance → GPU. Never send the installed folder, private chat, tokens or connector records.
