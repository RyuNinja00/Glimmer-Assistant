# Glimmer Assistant

Glimmer Workshop is a local project assistant for Unsloth Studio on Windows. A single MCP connector gives the model 21 tools for working with copies of projects, checking engineering calculations, building and inspecting CAD, testing web interfaces, researching public sources and resuming verified work.

## Start here on Windows

1. [Install Unsloth Desktop](https://unsloth.ai/docs/get-started/install/windows-installation), the Windows app for **Unsloth Studio**. Load a local model that supports tools and make sure it answers a chat.
2. [Download Glimmer Workshop for Windows (ZIP)](https://github.com/RyuNinja00/Glimmer-Assistant/archive/refs/heads/main.zip). Right-click the ZIP, choose **Extract All** and open the extracted **Glimmer-Assistant-main** folder. Keep it in a permanent, private location.
3. Double-click **Install Glimmer.cmd**. Follow the prompts and wait for **Workshop is ready**. Setup can install missing Node.js and Python 3.12 with your permission. It prepares browser and CAD tools and registers the favorite.

In Unsloth Studio, open **More > Assistants > Glimmer Workshop** and start a new chat. Ask **"Use inspect_cad to measure the original tray lid height in Z."** Look for a tool call and **5.2 mm**.

**Already installed?** Double-click **Start Glimmer.cmd** in your original folder. Older copies have it in **outputs/Glimmer-Studio**. Keep using the same folder and favorite.

See the [recommended settings and test results](docs/RECOMMENDED.md) for the 12 GB RTX 4070 Ti. For multi-file changes, see [working with larger projects and the installed test results](docs/LARGE-PROJECTS.md).

[Step-by-step guide and troubleshooting](docs/SETUP.md) | [Daily use](outputs/Glimmer-Studio/Start%20here.md) | [Updates and recovery](docs/OPERATIONS.md)

## What to use

| Goal | Starting point |
| --- | --- |
| Set up or recover Workshop | [Windows installation and model settings](docs/SETUP.md) · [daily controls, updates and rollback](docs/OPERATIONS.md) |
| Continue development | [Handoff](HANDOFF.md) and [manual setup and tests](docs/MANUAL.md) |
| Check how project edits work | [Source reads, file verification and limitations](docs/EDIT-CHECKS.md) |
| Compare ways to load tools | [CAD and edit checks in Unsloth Studio](docs/TOOL-WORKFLOWS.md), [workflow evidence](evidence/tool-workflows.json), [timing comparison](docs/TOOL-VALIDATION.md) and [earlier direct tests](docs/TOOL-LOADING.md) |
| Check the release | [Observed versions and profile](evidence/workshop-environment.json) · [checksums](SHA256SUMS) · [simulated registration](tests/registration.py) |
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

On Windows, run these commands from the repository root using the Python interpreter included with Unsloth Studio. The checks use fixture copies and local evidence. They do not load a model or register a connector.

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
