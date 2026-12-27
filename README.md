# Glimmer Workshop for Windows

A local assistant for **Unsloth Studio**. Ask it to review a project, make a copy with changes, check a part’s dimensions, summarize a document or pick up a project from your last chat.

**[Try RC5](docs/RC5.md)** on this branch. Glimmer can recall a tested project fix, recognize repeated argument corrections and compare fresh and retained learning on the same hard tasks. A separate challenge changes the rules between rounds.

**[On-demand Qwen vision](docs/VISION.md#set-up-qwen-on-windows)** lets RC5 read screenshots and inspect images on your CPU while Muse-Glimmer handles chat. The RC5 test installer preselects the optional 1.93 GB download. Source setup offers it too. Glimmer verifies both files and uses them automatically. The worker exits after five idle minutes by default.

See [the installed vision results](docs/VISION.md#installed-windows-results), [small-task and Windows installer checks](docs/RC5-SMALL-TASKS.md) and [how the earlier RC5 pilot compared with 1.6.3](docs/RC5-PILOT.md).

## Two versions

| | 1.6.3, stable | 2.0.0-rc.5, preliminary |
| --- | --- | --- |
| **Get it** | [Signed Windows app](#start-here) | [Install from source](docs/SETUP.md#install-rc5-from-source) or [update a source installation](docs/SETUP.md#update-a-source-installation) |
| **Tools** | 21 | 27 |
| **Adds** | | [Run a project's tests and fix what fails, apply a change to your real folder with undo, keep a plan across chats, work on public GitHub projects](docs/RC3.md). [Learning from use, exact CSV totals and a speed test](docs/RC4.md) |

Both run locally with the same uncensored models. The signed RC5 test build is local only. Keep the stable app if you installed from Glimmer.exe. See the [desktop upgrade and signed installer results](docs/RC5-DEPLOYMENT.md), [project verification tests](docs/RC5-VERIFICATION.md) and [earlier Windows and model comparisons](docs/RC5-WINDOWS.md).

Earlier records: [RC1 and RC2](docs/HARNESS-V2.md) · [owner goals and history](docs/HARNESS-DEVELOPMENT.md) · [Windows audit](docs/WINDOWS-AUDIT.md) · [search defaults](docs/CAPABILITIES.md#search-defaults-in-rc2)

## Start here

These steps install the stable 1.6.3 app.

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

- **On your PC** — a local helper, browser and CAD tools, and one favorite with 21 tools (27 in RC5). Glimmer asks before downloading a model or installing missing Node.js or Python. The desktop shortcut is optional.
- **Your files** — use **Add files** for trusted copies and **View results** for outputs. Review changes before using them. Keep the installation folder private.
- **Optional, source build** — Reddit app access starts off. Only people with approved app credentials need [Reddit settings](docs/HARNESS-V2.md#optional-reddit-access).
- **Network access** — web searches, shopping, GitHub and browser tools can send requests outside your PC. Review tool requests before approving them. [Privacy and permissions](docs/OPERATIONS.md#data-and-permissions)

[First-time help](docs/SETUP.md) · [Everyday examples](outputs/Glimmer-Studio/Start%20here.md) · [Larger projects](docs/LARGE-PROJECTS.md) · [How to stop or remove it](docs/SETUP.md#stop-or-remove-glimmer)

<details>
<summary>Research, source, tests and developer documentation</summary>

## Project reference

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
