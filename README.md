# Glimmer Workshop for Windows

A local assistant for **Unsloth Studio**. Ask it to review a project, make a copy with changes, check a part’s dimensions, summarize a document or pick up a project from your last chat.

**2.0.0-rc.2 is a test build.** The download below is stable 1.6.3. [Candidate installation, changes and measured results](docs/HARNESS-V2.md)

RC2 adds [shorter project responses and map paging](docs/PROJECT-CONTEXT.md). New installations request SafeSearch off for Workshop web searches and shopping. [Search settings and limits](docs/CAPABILITIES.md#search-defaults-in-rc2)

The development branch also supports [web images in Workshop tool results](docs/CAPABILITIES.md#browser-images-and-search-recovery). This change came after the RC2 installer. The [Harness V2 development record](docs/HARNESS-DEVELOPMENT.md) covers the goal of Astra-like capabilities with uncensored local defaults, measured improvements, known image issues and next steps.

The [23-tool development branch audit](docs/WINDOWS-AUDIT.md) covers project search, optional local vision, desktop testing and performance versus the previous harness. The stable download and RC2 predate those changes.

## Start here

**[Download Glimmer for Windows](https://github.com/RyuNinja00/Glimmer-Assistant/releases/download/workshop-v1.6.3/Glimmer.exe)** · [Release notes and checksum](https://github.com/RyuNinja00/Glimmer-Assistant/releases/tag/workshop-v1.6.3) · [Help](docs/SETUP.md#if-setup-stops)

For Windows x64. You’ll need internet for setup. Aim for 30 GB of free space on the Windows drive for Glimmer, Unsloth Studio and one model. The download is **self-signed**. Windows may still show an unknown publisher. You only need the executable. Leave the certificate file uninstalled. If Windows warns you or you’re unsure about the file, stop and review the [source](work/windows) or ask the person who shared it. Leave security protections enabled.

1. **[Install Unsloth Studio](https://unsloth.ai/download/windows)**. Click **Download for Windows**, open the installer and launch the app. Choose **Chat only** for a smaller install, keep the default folder and click **Get Started**. If **Welcome to Unsloth** appears, click **Skip setup**. Leave Unsloth Studio open. Glimmer can download the model for you.
2. **Open Glimmer.exe** and select **IQ3_XXS** for a first try. Desktop RTX 5070 Ti users can also try **IQ4_XS**. Click **Set up Glimmer** and review the prompts. No terminal, ZIP extraction or manual GPU settings are required.
3. When **Workshop is ready** appears, click **Copy first question**. In Unsloth Studio open **More → Assistants → Glimmer Workshop → Start new chat**. Paste the question and send it. Look for the measurement tool and **5.2 mm**.

**Next time** use the Glimmer Workshop desktop shortcut and click **Start Glimmer**.

## Which model?

| Your setup | Choose | Download |
| --- | --- | ---: |
| Desktop RTX 5070 Ti, 16 GB | IQ4_XS, four-bit trial profile | 15.2 GB |
| First try or a 12 GB card | IQ3_XXS, lighter option | 11.1 GB |
| Already have a working local model with tool support | Use my loaded model | None |

An already loaded model takes priority. Unload it first if you want Glimmer to load a different one. The 5070 Ti option is new and still needs testing on that card. [Model details and test status](docs/NVIDIA.md)

## What gets installed

- **On your PC** — a local helper, browser and CAD tools, and one favorite with 21 tools. Glimmer asks before downloading a model or installing missing Node.js or Python. The desktop shortcut is optional.
- **Your files** — use **Add files** for trusted copies and **View results** for outputs. Review changes before using them. Keep the installation folder private.
- **Optional in the candidate** — Reddit app access starts off. Only people with approved app credentials need [Reddit settings](docs/HARNESS-V2.md#optional-reddit-access).
- **Network access** — web searches, shopping, GitHub and browser tools can send requests outside your PC. Review tool requests before approving them. [Privacy and permissions](docs/OPERATIONS.md#data-and-permissions)

[First-time help](docs/SETUP.md) · [Everyday examples](outputs/Glimmer-Studio/Start%20here.md) · [Larger projects](docs/LARGE-PROJECTS.md) · [How to stop or remove it](docs/SETUP.md#stop-or-remove-glimmer)

<details>
<summary>Research, source, tests and developer documentation</summary>

## Project reference

| Goal | Starting point |
| --- | --- |
| Set up or recover Workshop | [Windows installation and model settings](docs/SETUP.md) · [daily controls, updates and rollback](docs/OPERATIONS.md) |
| Continue development | [Handoff](HANDOFF.md) and [manual setup and tests](docs/MANUAL.md) |
| Check how project edits work | [Source reads, file verification and limitations](docs/EDIT-CHECKS.md) |
| Compare ways to load tools | [CAD and edit checks in Unsloth Studio](docs/TOOL-WORKFLOWS.md), [workflow evidence](evidence/tool-workflows.json), [timing comparison](docs/TOOL-VALIDATION.md) and [earlier direct tests](docs/TOOL-LOADING.md) |
| Check the release | [Fresh Windows test](docs/WINDOWS-TEST.md) · [Observed versions and profile](evidence/workshop-environment.json) · [checksums](SHA256SUMS) · [simulated registration](tests/registration.py) |
| Teach a project preference | [Project memory and optional Pi advice](docs/LEARNING.md) · [recall experiment](evidence/learning.json) |
| Work on the active assistant | [Workshop](outputs/Glimmer-Studio) · [instructions](outputs/Glimmer-Studio/Instructions.txt) · [defaults](outputs/Glimmer-Studio/defaults.json) |
| Understand the decisions | [Background and architecture](docs/BACKGROUND.md) · [methodology](docs/METHODOLOGY.md) |
| Check the performance claims | [Glimmer 64K](outputs/Glimmer-64K.md) · [Qwen comparison](outputs/Qwen-vs-Glimmer.md) · [agent add-ons](outputs/DryBox-harness.md) |
| Reproduce tests | [Offline suite](tests/check.py) · [research scripts](work) · [evidence index](evidence/README.md) |
| Work on physical parts | [CAD engine](outputs/Glimmer-Lab/cad.py) · [tray](outputs/DryBox-Tray) · [plate](outputs/Plate) · [bracket](outputs/Bracket) |
| Explore earlier designs | [Lab and Desk](outputs/Glimmer-Lab) · [native CAD pilot](outputs/Unsloth-Native) |

## Current findings

The test machine used an RTX 4070 Ti with 12,282 MiB of VRAM. The resident Glimmer 1.5 30B IQ3_XXS profile was restored to 49,152 tokens. The 65,536-token coding profile retained 53 GPU layers and Q8_0 KV cache. Short-prompt median generation was 41.06 tokens/s at both window sizes with speculation off. At roughly 63K input, 64K produced 38.25 tokens/s with 39.38 seconds to the first streamed token. Long prompts still cost time to process.

In the six matched autonomous coding runs per model, Glimmer passed five and Qwen passed three within budget. Qwen was faster at the ordered retrieval probe. Both results apply to the tested builds and small task set. They measure different things.

## Developer verification

For the [Windows build and checks](docs/MANUAL.md#windows-app-build), see the manual guide. On Windows, run these commands from the repository root using the Python interpreter included with Unsloth Studio. The checks use fixture copies and local evidence. They do not load a model or register a connector.

```powershell
$studioPython = Join-Path $env:USERPROFILE '.unsloth\studio\unsloth_studio\Scripts\python.exe'
& $studioPython -I -B tests/verify_release.py
& $studioPython -I -B tests/registration.py
& $studioPython -I -B tests/check.py
```

Add `--browser` after installing the test browser as described in [manual setup](docs/MANUAL.md). The online research tools are optional. Public queries leave the PC. The MCP browser can navigate public pages, load scripts, expand replies and use GET search forms. Site rules and interactive prompts still affect access. See the [capability ledger](docs/CAPABILITIES.md) for live results, settings and recovery. Read [the owner rules](AGENTS.md) before contributing.

## Repository boundaries

After installing the browser and CAD dependencies, run `work/learning/check.py full` with Unsloth Studio Python for the isolated memory tests. Use the checksum check on an unmodified checkout. It covers the published files and compares the portable settings to the recorded profile. Changing the local search preference will change its checksum. Use **Check Workshop.cmd** for a running installation.

Keep the relative layout of `outputs` and `work`. The Workshop resolves its helper scripts, test browser, CAD interpreter and reference hashes through those paths. The public release contains a de-identified project history and selected reproducible evidence. Private project memory, local chat history, personal projects, account credentials, machine-specific connector records, full runtime backups, downloaded dependencies and model weights stay outside Git.

Historical reports describe earlier tool counts and on-device paths. Use this README and the handoff for the current state. No model training, driver changes or overclocking are required.

</details>
