# Glimmer Workshop for Windows

Glimmer Workshop adds a local assistant to **Unsloth Studio**. It can measure a CAD part, read a screenshot, research a question or edit and test a working copy of your code.

## Start here

Use **one installation per Windows account**. Already have Glimmer? [Choose the update that matches your launcher](docs/SETUP.md#already-using-glimmer).

| Choose | Download | What you get |
| --- | --- | --- |
| Windows preview | [RC5.2 · Glimmer.exe](https://github.com/RyuNinja00/Glimmer-Assistant/releases/download/workshop-v2.0.0-rc.5.2/Glimmer.exe) | Guided setup, 27 tools and optional Qwen image reading |
| Windows stable | [1.6.3 · Glimmer.exe](https://github.com/RyuNinja00/Glimmer-Assistant/releases/download/workshop-v1.6.3/Glimmer.exe) | 21 tools, without Qwen setup |
| Latest source | [main.zip](https://github.com/RyuNinja00/Glimmer-Assistant/archive/refs/heads/main.zip) | [Source setup](docs/SETUP.md#install-from-source), 27 tools by default or 22 in compact mode |

**Published source** includes [CAD corrections](docs/CAPABILITIES.md#cad-corrections-after-rc52--december-27-2026), [safer edits, linked folders, test detection and faster search](docs/PROJECT-RELIABILITY.md), plus [personal memory, compact tools, improved documentation reading and GitHub review](docs/OWNER-UPGRADE.md). The published Windows installers predate these changes.

This development checkout also adds [scripted CAD, project search and recovery tools](docs/WORKSHOP-FOLLOWUP.md). Check the [handoff](HANDOFF.md) for what has been published.

### Try the Windows app

1. [Install Unsloth Studio](https://unsloth.ai/download/windows) in its default location. Choose **Chat only** if offered and wait for the chat screen.
2. Open the downloaded **Glimmer.exe**. Choose **IQ3_XXS** for a first try and click **Set up Glimmer**. A model already running in Studio takes priority.
3. When **Workshop is ready** appears, open **More → Assistants → Glimmer Workshop → Start new chat** in Studio. Send this question.

> Use inspect_cad to measure the original tray lid height in Z. Give the answer in millimeters.

Look for a completed **inspect_cad** call and **5.2 mm**. The sample is included. After a restart, use the **Glimmer Workshop** shortcut and choose **Start Glimmer**.

Setup needs Windows x64, internet access and about 30 GB free, plus 2.2 GB for optional vision. Both apps are self-signed. [Check the download](docs/SETUP.md#check-the-download) if Windows warns you.

## What gets installed

Workshop registers a local helper and a favorite in Studio. Setup adds browser and CAD dependencies. Use **Add files** for copies and **View results** for saved work. Run code only from trusted projects. A working copy protects the original from direct edits, but commands run under your Windows account.

Web searches, shopping, browser requests and GitHub operations can send data outside your PC. Keep private files, memory and credentials out of public queries and Git. [Data and permissions](docs/OPERATIONS.md#data-and-permissions)

## Where to go next

- [Install, update or restore](docs/SETUP.md) · [Troubleshoot](docs/OPERATIONS.md#troubleshooting) · [Choose a model](docs/RECOMMENDED.md)
- [Try everyday tasks](outputs/Glimmer-Studio/Start%20here.md#examples) · [Read images](docs/VISION.md#try-it) · [Work with memory](docs/LEARNING.md)
- [Documentation index](docs/README.md) · [Developer handoff](HANDOFF.md) · [Test evidence](evidence/README.md) · [Contributor rules](AGENTS.md)
