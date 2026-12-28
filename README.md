# Glimmer Workshop for Windows

Glimmer Workshop adds a local assistant to **Unsloth Studio**. Ask it to check a part’s dimensions, read a screenshot, compare prices or make and test a copy of your project.

## Start here

**[Download RC5.2 for Windows x64 · Glimmer.exe](https://github.com/RyuNinja00/Glimmer-Assistant/releases/download/workshop-v2.0.0-rc.5.2/Glimmer.exe)**

[Installation guide](docs/SETUP.md) · [Release notes and checksums](https://github.com/RyuNinja00/Glimmer-Assistant/releases/tag/workshop-v2.0.0-rc.5.2) · [Already using Glimmer?](docs/SETUP.md#already-using-glimmer)

**RC5.2 is a preview** with 27 tools and optional Qwen image reading. Prefer the stable version? [Download 1.6.3 instead](https://github.com/RyuNinja00/Glimmer-Assistant/releases/download/workshop-v1.6.3/Glimmer.exe). It has 21 tools and skips Qwen. Choose one version per Windows account.

### First installation

1. **[Install Unsloth Studio](https://unsloth.ai/download/windows)** in its default folder. Open it, choose **Chat only** for a smaller install and click **Get Started** if prompted. Leave it open at the chat screen.
2. **Open Glimmer.exe**. For a first try choose **IQ3_XXS**. Leave **Include on-demand Qwen vision** checked if you want image reading. Click **Set up Glimmer** and follow the prompts.
3. **Try the included sample.** When **Workshop is ready** appears, click **Copy first question**. In Unsloth Studio open **More → Assistants → Glimmer Workshop → Start new chat**. Paste the question and send it. Look for the **inspect_cad** tool and a result of **5.2 mm**.

Next time, open the **Glimmer Workshop** desktop shortcut and choose **Start Glimmer**. [Try an image](docs/VISION.md#try-it) · [Everyday examples](outputs/Glimmer-Studio/Start%20here.md) · [Setup help](docs/SETUP.md#if-setup-stops)

You only need **Glimmer.exe**. Setup needs internet access. Allow about 30 GB of free space for Unsloth Studio, Glimmer and one chat model, plus 2.2 GB for Qwen. The Windows apps are **self-signed**. If Windows warns you and you’re unsure, stop and [check the download](docs/SETUP.md#check-the-download). Keep Windows protections enabled.

## Which model?

| Your PC | Chat model | Download |
| --- | --- | ---: |
| First try or a 12 GB card such as the RTX 4070 Ti | IQ3_XXS | 11.1 GB |
| Desktop RTX 5070 Ti, 16 GB | IQ4_XS, higher quality option awaiting a test on that card | 15.2 GB |
| A compatible local model is already running in Unsloth Studio | Use my loaded model | None |

An already loaded model takes priority. Unload it in Unsloth Studio first if you want to switch. [NVIDIA profiles and test results](docs/NVIDIA.md)

**Qwen is separate.** RC5.2 can download and verify Qwen3-VL-2B and its image projector (1.93 GB). It uses your CPU when an image needs it and exits after five idle minutes by default. You can [skip it now and add it later](docs/VISION.md#if-vision-setup-pauses).

## What gets installed

- **On your PC** — a local helper, browser and CAD tools, and a Glimmer Workshop favorite in Unsloth Studio. Setup asks before installing missing Node.js or Python. The desktop shortcut is optional.
- **Your files** — use **Add files** for trusted copies and **View results** for outputs. Review changes before applying them. Keep your installation folder private.
- **Network access** — web, shopping, GitHub and browser tools can contact external sites. RC5.2 requests SafeSearch off for Workshop searches by default. [Reddit sign-in](docs/HARNESS-V2.md#optional-reddit-access) is optional. Review tool requests in chat. [Privacy and permissions](docs/OPERATIONS.md#data-and-permissions)

[What changed in RC5.2](docs/RC5.md) · [Installer validation](docs/RC5-VALIDATION.md) · [Larger projects](docs/LARGE-PROJECTS.md) · [Stop or remove Glimmer](docs/SETUP.md#stop-or-remove-glimmer)

<details>
<summary>Research, source, tests and developer documentation</summary>

## Project reference

[Source setup](docs/SETUP.md#install-rc5-from-source) · [Source updates](docs/SETUP.md#update-a-source-installation) · [Earlier V2 releases](docs/HARNESS-V2.md) · [Owner goals and development history](docs/HARNESS-DEVELOPMENT.md) · [Windows audit](docs/WINDOWS-AUDIT.md) · [Search defaults](docs/CAPABILITIES.md#search-defaults-in-rc2)

[Installed vision results](docs/VISION.md#installed-windows-results) · [Small-task checks](docs/RC5-SMALL-TASKS.md) · [Earlier pilot against 1.6.3](docs/RC5-PILOT.md) · [Upgrade and restore](docs/RC5-DEPLOYMENT.md) · [Project verification](docs/RC5-VERIFICATION.md) · [Model comparisons](docs/RC5-WINDOWS.md)

| Goal | Starting point |
| --- | --- |
| Set up, update or recover Workshop | [Installation and updates](docs/SETUP.md) · [model settings](docs/RECOMMENDED.md) · [daily controls, updates and rollback](docs/OPERATIONS.md) |
| Continue development | [Handoff](HANDOFF.md), [its history](docs/HANDOFF-HISTORY.md) and [manual setup and tests](docs/MANUAL.md) |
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

RC5 recovered two previously tested fixes and withheld both when the source or tests changed. This [scripted comparison](docs/RC5.md#measured-results) used the same graders on both versions. Live model performance is still open.

The test machine used an RTX 4070 Ti with 12,282 MiB of VRAM. The resident Glimmer 1.5 30B IQ3_XXS profile was restored to 49,152 tokens. The 65,536-token coding profile retained 53 GPU layers and Q8_0 KV cache. Short-prompt median generation was 41.06 tokens/s at both window sizes with speculation off. At roughly 63K input, 64K produced 38.25 tokens/s with 39.38 seconds to the first streamed token. Long prompts still cost time to process.

On December 23, RC3 and RC4 tied on 24 harder tasks (88 and 87 of 96 passed). An update on December 24 cut filtered CSV totals from 79 to 7 seconds. [Details and limits](docs/RC4.md#rc4-against-rc3--december-23-2026)

In the six matched autonomous coding runs per model, Glimmer passed five and Qwen passed three within budget. Qwen was faster at the ordered retrieval probe. Both results apply to the tested builds and small task set. They measure different things.

## Developer verification

For the [Windows build and checks](docs/MANUAL.md#windows-app-build), see the manual guide. On Windows, run these commands from the repository root using the Python interpreter included with Unsloth Studio. The checks use fixture copies and local evidence. They do not load a model or register a connector.

```powershell
$studioPython = Join-Path $env:USERPROFILE '.unsloth\studio\unsloth_studio\Scripts\python.exe'
& $studioPython -I -B tests/verify_release.py
& $studioPython -I -B tests/registration.py
& $studioPython -I -B tests/check.py
```

After installing the browser and CAD tools as described in [manual setup](docs/MANUAL.md#3-install-browser-and-cad-dependencies), run `tests/run_all.py` for every offline suite. The online research tools are optional. Public queries leave the PC. The MCP browser can navigate public pages, load scripts, expand replies and use GET search forms. Site rules and interactive prompts still affect access. See the [capability ledger](docs/CAPABILITIES.md) for live results, settings and recovery. Read [the owner rules](AGENTS.md) before contributing.

## Repository boundaries

Use the checksum check on an unmodified checkout. It covers the published files and compares the portable settings to the recorded profile. Changing the local search preference will change its checksum. Use **Check Workshop.cmd** for a running installation.

Keep the relative layout of `outputs` and `work`. The Workshop resolves its helper scripts, test browser, CAD interpreter and reference hashes through those paths. The public release contains a de-identified project history and selected reproducible evidence. Private project memory, local chat history, personal projects, account credentials, machine-specific connector records, full runtime backups, downloaded dependencies and model weights stay outside Git.

Historical reports describe earlier tool counts and on-device paths. Use this README and the handoff for the current state. No model training, driver changes or overclocking are required.

</details>
