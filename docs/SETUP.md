# Install Glimmer Workshop on Windows

| Your situation | What to do |
| --- | --- |
| **New here** | Use the [Windows app](https://github.com/RyuNinja00/Glimmer-Assistant/releases/download/workshop-v1.6.3/Glimmer.exe), version 1.6.3, and follow steps 1 to 3. You can ignore GitHub’s Code button and source ZIPs. |
| **New, and you want the newest features** | [Install RC5 from source](#install-rc5-from-source). It is preliminary. |
| **You start Glimmer with Start Glimmer.cmd** | You have a source installation. [Update it](#update-a-source-installation). |
| **You start Glimmer with Glimmer.exe** | Keep using the stable app. The signed RC5 test build is local only. The source updater does not accept app installations. |

Use one installation per Windows account. A second copy cannot take over the first one.

## 1. Open Unsloth Studio

1. Open [Unsloth Studio for Windows](https://unsloth.ai/download/windows) and click **Download for Windows**. Ignore the PowerShell section. If Unsloth Studio is already installed, open it and continue at step 3.
2. Open **Unsloth-Desktop-Windows.exe** from Downloads and follow its prompts. Launch **Unsloth Studio** when it finishes.
3. If chat is already open, skip to the next section. Otherwise, keep the default install location. For a smaller installation, check **Chat only**. Leave it unchecked if you want training tools. Both choices work with Glimmer. Click **Get Started** to begin the second installation step.
4. If **Welcome to Unsloth** appears, click **Skip setup** at the bottom. This skips personalization. Glimmer can download the model for you. Leave Unsloth Studio open on the chat screen.

[Unsloth’s illustrated Windows guide](https://unsloth.ai/docs/get-started/install/windows-installation)

## 2. Run the installer

This is the 1.6.3 app. For RC5, go to [Install RC5 from source](#install-rc5-from-source).

1. Open **[Glimmer.exe](https://github.com/RyuNinja00/Glimmer-Assistant/releases/download/workshop-v1.6.3/Glimmer.exe)** from Downloads. Windows may show an unknown publisher because this app is self-signed. The optional .cer file is for verification only. Leave it uninstalled. If you’re unsure, cancel and check the [release and source](https://github.com/RyuNinja00/Glimmer-Assistant/releases/tag/workshop-v1.6.3) with the person who shared it. Keep Windows protections on.
2. Check the dropdown. Start with **IQ3_XXS** for the smaller download and tested sample answer. On a **desktop RTX 5070 Ti**, the app suggests **IQ4_XS**. Its chat performance on that card still needs testing. Both use automatic GPU placement. If you want to use your own model, load it in Unsloth Studio first. Glimmer keeps any model already running.
3. Click **Set up Glimmer**. It can ask to install missing Node.js and Python 3.12 through Windows Package Manager. Windows may ask permission. Browser and CAD downloads and checks run automatically. For a new model, review the file name and download size before accepting.
4. Wait for **Workshop is ready**. The first run can take several minutes plus download time. It checks the helper and all 21 tool names. Keep the window open.

The model alone needs 15.2 GB or 11.1 GB on disk. Aim for 30 GB free on your Windows drive for Unsloth Studio, Glimmer, one model, temporary files and downloads. Your PC may need more. [GPU choices, files and limits](NVIDIA.md)

## 3. Try it once

Click **Copy first question** in Glimmer. Open **More → Assistants → Glimmer Workshop → Start new chat** in Unsloth Studio. Paste and send the question, or use this one.

> Use inspect_cad to measure the original tray lid height in Z. Give the answer in millimeters.

Review any approval request. You should see **inspect_cad** run and report **5.2 mm**. The sample is included. A number without a tool call leaves the connection unverified.

## Everyday use

Open the **Glimmer Workshop** desktop shortcut and click **Start Glimmer**. Do this again after each Windows restart, because Glimmer’s tools do not start with Windows. If you skipped the shortcut, use the same download again or enter `%LOCALAPPDATA%\GlimmerWorkshop` in File Explorer’s address bar and open **Glimmer.exe**. This folder holds your installation. Keep it in place.

- Click **Add files** to copy a document into Inbox. Ask “Summarize the document I just added and cite the relevant pages.”
- **View results** opens saved work. **Open my files** opens the folder containing Inbox and Results. Put a trusted project copy in a named Inbox subfolder. [More examples](../outputs/Glimmer-Studio/Start%20here.md)
- If setup stops, open **the same app** and retry. A partial download normally resumes. No need to uninstall or create another favorite.

## Check the download

Right-click **Glimmer.exe → Properties → Digital Signatures**. Choose **Glimmer Workshop (Self-Signed) → Details → View Certificate → Details**. Compare the thumbprint with the one you received independently from the sender. A matching thumbprint identifies the certificate. Windows still reports an untrusted root because the publisher issued this certificate. No change to Windows trust settings is needed to inspect it. If unsure, stop and ask the sender.

[Release checksums and certificate](https://github.com/RyuNinja00/Glimmer-Assistant/releases/tag/workshop-v1.6.3) · [Microsoft’s explanation of SmartScreen](https://learn.microsoft.com/en-us/windows/apps/package-and-deploy/smartscreen-reputation)

## Restoring the signed test app

This section applies only to a signed test upgrade from Glimmer 1.6.3. Keep the matching RC5 download and the backup in the installation folder. The public RC5 trial uses the [source updater](#update-a-source-installation).

1. Finish your tasks and close Workshop. If the helper is still running, restart Windows. Open Unsloth Studio and wait for chat before opening the RC5 download again.
2. Choose **Restore 1.6.3**. The files can be restored offline. If your existing connector is enabled, the app also starts the restored helper and checks that Unsloth Studio lists the original 21 tools.
3. If the files were restored but the tools could not be verified, open Unsloth Studio, reopen the same RC5 download and choose **Refresh 21 tools**. This repeats discovery without reinstalling. Disabled tools stay disabled. Then use the installed shortcut and start a new chat.

## Install RC5 from source

Only for a PC without Glimmer. If you already have it, see the table at the top. A full first installation this way has not been tested on a clean PC.

1. Set up Unsloth Studio as in [section 1](#1-open-unsloth-studio).
2. Load a local GGUF model with tool support in Unsloth Studio. Source setup expects your chat model to be loaded. It can download the optional image model separately. [Model choices](NVIDIA.md) · [settings for a 12 GB card](RECOMMENDED.md). Use 49,152 tokens of context if it fits. Below about 36,000, Unsloth Studio makes the model search for each tool, which is slower and less reliable.
3. [Download the RC5 source ZIP](https://github.com/RyuNinja00/Glimmer-Assistant/archive/refs/heads/codex/rc5-validation.zip) and extract all of it into a private folder you will keep. Glimmer runs from that folder, so do not move it later.
4. Double-click **Install Glimmer.cmd**. It asks before installing missing Node.js or Python 3.12, then downloads the browser and CAD tools. This can take several minutes.
5. When it says **Workshop is ready**, do [the 5.2 mm check](#3-try-it-once).

After each Windows restart, double-click **Start Glimmer.cmd** in that folder.

### Optional image reading with Qwen

**RC5 test app.** Leave **Include on-demand Qwen vision** checked when you choose **Set up Glimmer** or **Update Glimmer**. Clear it to skip the download. The stable 1.6.3 app does not include this option.

**RC5 source.** Answer **Y** when **Install Glimmer.cmd** or **Update Glimmer.cmd** offers Qwen. Press Enter to skip.

Glimmer downloads about 1.93 GB from Qwen on Hugging Face, verifies both files and makes them available automatically. The default worker runs on CPU, loads when needed and exits after five idle minutes. Your chat model stays selected in Unsloth Studio. [Try it or resume a paused download](VISION.md#set-up-qwen-on-windows).

## Update a source installation

1. [Download the RC5 source ZIP](https://github.com/RyuNinja00/Glimmer-Assistant/archive/refs/heads/codex/rc5-validation.zip) and extract it into a **new** folder. Always use the updater from the new download.
2. Open Unsloth Studio and let active chats finish.
3. In the new folder, double-click **Update Glimmer.cmd** and choose your current Glimmer folder. It is the one that contains **Start Glimmer.cmd** and **work**.
4. Type `y` to start. If you edited a file that the update also changes, it asks whether to replace yours. Press Enter to keep yours. Then it offers to update the favorite’s instructions. Check the proposed text if you have customized the favorite. The previous text and the proposal are saved in **work/studio-install** when a change is offered.
5. Run **Start Glimmer.cmd** in your usual folder and start a new chat. **Check Workshop.cmd** in **outputs/Glimmer-Studio** should report 27 tools.

For the optional learning comparison, see [Try RC5](RC5.md). Open **Try RC5.cmd** from the updated installation. The quick check uses synthetic projects.

**What it keeps.** Your settings, projects, results, memory, learning and models are left alone. Every replaced file goes into one `Backup-source-...zip` in your Glimmer folder. Files you edited stay when the release did not change them. An old folder without a `SHA256SUMS` list cannot show which files were edited, so there they are replaced and backed up.

**To go back,** keep the new download, open PowerShell in it and run the line below. Choose your Glimmer folder again. It undoes the most recent update. If you accepted new instructions, paste the older `prompt-....txt` from **work/studio-install** back into the favorite.

~~~powershell
& '.\Update Glimmer.cmd' --restore
~~~

It stops without changing anything if you edited an updated file since then.

## If setup stops

| What happened | What to do |
| --- | --- |
| Windows blocks the app | Leave protection enabled. Cancel and ask the sender to review the [release](https://github.com/RyuNinja00/Glimmer-Assistant/releases/tag/workshop-v1.6.3). |
| The assistant answers but its tools are offline | Run **Start Glimmer** again. This is normal after a Windows restart. |
| Update Glimmer.cmd stops | Read its message. Open Unsloth Studio, wait for chat and retry from the new download. Choose the folder that contains **Start Glimmer.cmd** and **work**. |
| Unsloth Studio shows Get Started | Choose **Chat only** if you only want the assistant, click **Get Started** and wait for setup to finish. Leave the install folder unchanged. |
| Unsloth Studio is missing or still starting | Open Unsloth Studio under the same Windows account. Wait for chat and try again. The default install location and local port 8888 are required. |
| Node.js or Python is missing | If automatic setup failed, install only the missing [Node.js LTS with npm](https://nodejs.org/en/download) or [Python 3.12 for Windows x64 with pip](https://www.python.org/downloads/release/python-31210/) in the default location. Reopen Glimmer. |
| Download stopped or model check failed | Check free space and internet access. Retry first. For a checksum error, use **Open folder → Models** and rename only the file named in the error before retrying. |
| Model won’t load or chat is very slow | Close GPU-heavy apps. If a model is loaded, unload it in Unsloth Studio. Choose IQ3_XXS and retry. A second model uses additional disk space. |
| No favorite or no tool call | Close the welcome screen and reopen **More → Assistants**. Choose Glimmer Workshop, start a new chat and retry the sample. A model must support tools. |
| Existing installation, disabled helper, busy port, incompatible files or CAD errors | Keep your current folder. See [recovery](OPERATIONS.md#troubleshooting). Avoid deleting records or starting a second copy. |

## Stop or remove Glimmer

Closing the launcher leaves the local helper available. To stop using Workshop, disable its connector in Unsloth Studio and sign out of Windows to stop the helper. Glimmer adds no automatic sign-in task.

Before removing anything, save copies of **Inbox**, **Results**, **Memory**, **Tasks** and **Learning** if present. To remove Workshop completely, remove only the Glimmer Workshop favorite and its matching connector in Unsloth Studio. After signing out and back in, remove its desktop shortcut and the private installation folder (**GlimmerWorkshop** for the app, or your own folder for a source installation) only if you no longer need its contents, including the model files. Unsloth Studio, chats, shared browser downloads, Python and Node.js are separate. Other apps may depend on them.

[Privacy](OPERATIONS.md#data-and-permissions) · [Advanced source installation](MANUAL.md) · [Recovery](OPERATIONS.md)
