# Install Glimmer Workshop on Windows

**New here?** Use the [Windows app](https://github.com/RyuNinja00/Glimmer-Assistant/releases/download/workshop-v1.6.0/Glimmer.exe). It includes setup and the daily launcher. You can ignore GitHub’s Code button, source ZIPs and developer commands.

**Already using Glimmer Workshop?** Start it from the original folder or shortcut. Keep one installation per Unsloth Studio account. Copying a new build over a working folder can break the connection. See [updates and recovery](OPERATIONS.md#safe-upgrades-and-rollback).

## 1. Open Unsloth Studio

Install [Unsloth Desktop for Windows](https://unsloth.ai/download/windows). Open it, finish its first-time setup and wait for the chat screen. Leave it open. If you already have it, skip the download. [Unsloth’s illustrated Windows guide](https://unsloth.ai/docs/get-started/install/windows-installation)

## 2. Run the installer

1. Open **[Glimmer.exe](https://github.com/RyuNinja00/Glimmer-Assistant/releases/download/workshop-v1.6.0/Glimmer.exe)** from Downloads. This unsigned community release may trigger a warning. If you’re unsure, cancel and check the [release and source](https://github.com/RyuNinja00/Glimmer-Assistant/releases/tag/workshop-v1.6.0) with the person who shared it. Keep Windows protections on.
2. Check the dropdown. For the **desktop RTX 5070 Ti** choose **IQ4_XS**. For a **12 GB card** start with **IQ3_XXS**. Both use automatic GPU placement. If you want to use your own model, load it in Unsloth Studio first. Glimmer keeps any model already running.
3. Click **Set up Glimmer**. It can ask to install missing Node.js and Python 3.12 through Windows Package Manager. Windows may ask permission. Browser and CAD downloads and checks run automatically. For a new model, review the file name and download size before accepting.
4. Wait for **Workshop is ready**. The first run can take several minutes plus download time. It checks the helper and all 21 tool names. Keep the window open.

The model alone needs 15.2 GB or 11.1 GB on disk. Plan for about 25 GB free for the app, temporary files, dependencies and one model, plus space for Unsloth Desktop. Your PC may need more. [GPU choices, files and limits](NVIDIA.md)

## 3. Try it once

Click **Copy first question** in Glimmer. Open **More → Assistants → Glimmer Workshop** in Unsloth Studio. Start a **new chat** and paste the question, or send this one.

> Use inspect_cad to measure the original tray lid height in Z. Give the answer in millimeters.

Review any approval request. You should see **inspect_cad** run and report **5.2 mm**. The sample is included. A number without a tool call leaves the connection unverified.

## Everyday use

Open the **Glimmer Workshop** desktop shortcut and click **Start Glimmer**. If you skipped the shortcut, use the same download again or enter `%LOCALAPPDATA%\GlimmerWorkshop` in File Explorer’s address bar and open **Glimmer.exe**. This folder holds your installation. Keep it in place.

- Click **Add files** to copy a document into Inbox. Ask “Summarize the document I just added and cite the relevant pages.”
- **View results** opens saved work. **Open my files** opens the folder containing Inbox and Results. Put a trusted project copy in a named Inbox subfolder. [More examples](../outputs/Glimmer-Studio/Start%20here.md)
- If setup stops, open **the same app** and retry. A partial download normally resumes. No need to uninstall or create another favorite.

## If setup stops

| What happened | What to do |
| --- | --- |
| Windows blocks the app | Leave protection enabled. Cancel and ask the sender to review the [release](https://github.com/RyuNinja00/Glimmer-Assistant/releases/tag/workshop-v1.6.0). |
| Unsloth Studio is missing or still starting | Open Unsloth Desktop under the same Windows account. Wait for chat and try again. The default install location and local port 8888 are required. |
| Node.js or Python is missing | If automatic setup failed, install only the missing [Node.js LTS with npm](https://nodejs.org/en/download) or [Python 3.12 for Windows x64 with pip](https://www.python.org/downloads/release/python-31210/) in the default location. Reopen Glimmer. |
| Download stopped or model check failed | Check free space and internet access. Retry first. For a checksum error, use **Open folder → Models** and rename only the file named in the error before retrying. |
| Model won’t load or chat is very slow | Close GPU-heavy apps. If a model is loaded, unload it in Unsloth Studio. Choose IQ3_XXS and retry. A second model uses additional disk space. |
| No favorite or no tool call | Reopen the assistant list. Choose Glimmer Workshop, start a new chat and retry the sample. A model must support tools. |
| Existing installation, disabled helper, busy port, incompatible files or CAD errors | Keep your current folder. See [recovery](OPERATIONS.md#troubleshooting). Avoid deleting records or starting a second copy. |

## Stop or remove Glimmer

Closing the launcher leaves the local helper available. To stop using Workshop, disable its connector in Unsloth Studio and sign out of Windows to stop the helper. Glimmer adds no automatic sign-in task.

Before removing anything, save copies of **Inbox**, **Results** and **Memory** if present. To remove Workshop completely, remove only the Glimmer Workshop favorite and its matching connector in Unsloth Studio. After signing out and back in, remove its desktop shortcut and the private **GlimmerWorkshop** folder only if you no longer need its contents, including the model files. Unsloth Desktop, chats, shared browser downloads, Python and Node.js are separate. Other apps may depend on them.

[Privacy](OPERATIONS.md#data-and-permissions) · [Advanced source installation](MANUAL.md) · [Recovery](OPERATIONS.md)
