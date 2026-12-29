# Install Glimmer Workshop on Windows

Use one installation per Windows account. **Already installed?** [Find your update path](#already-using-glimmer). If setup failed, [start here](#if-setup-stops).

- **Windows app** — [Download RC5.2 preview](https://github.com/RyuNinja00/Glimmer-Assistant/releases/download/workshop-v2.0.0-rc.5.2/Glimmer.exe) for 27 tools and optional Qwen image reading, or [download stable 1.6.3](https://github.com/RyuNinja00/Glimmer-Assistant/releases/download/workshop-v1.6.3/Glimmer.exe) for 21 tools. Follow steps 1–3 below.
- **Latest source** — [Install from source](#install-from-source) for the newer project fixes, personal memory and compact tools. This uses command files and a model you load in Studio.

Allow about 30 GB on the Windows drive for Studio, Workshop and one chat model, plus 2.2 GB for Qwen. Setup needs Windows x64 and internet access.

## 1. Open Unsloth Studio

If Unsloth Studio is already open at the chat screen, go to [step 2](#2-run-the-installer).

1. [Download Unsloth Studio for Windows](https://unsloth.ai/download/windows), open its installer and keep the default folder. Launch Unsloth Studio.
2. Choose **Chat only** for the smaller installation if offered. Click **Get Started** if prompted and wait for setup to finish. If **Welcome to Unsloth** appears, choose **Skip setup**. Leave Unsloth Studio open at the chat screen. Glimmer can download the chat model for you.

[Illustrated Unsloth Studio instructions](https://unsloth.ai/docs/get-started/install/windows-installation)

## 2. Run the installer

1. Open the **Glimmer.exe** you just downloaded. The app is self-signed. If Windows warns you and you’re unsure, cancel and [check the download](#check-the-download). Keep Windows protections enabled.
2. Choose **IQ3_XXS** for the smaller chat model (11.1 GB). A desktop RTX 5070 Ti may suggest **IQ4_XS** (15.2 GB). That card still needs a live test. If a model is already running, Glimmer keeps it. Unload it in Unsloth Studio first if you want a different one. [Model choices](NVIDIA.md)
3. **RC5.2 preview** — leave **Include on-demand Qwen vision** selected for image reading. Clear it to skip the extra 1.93 GB. You can add it later.
4. Click **Set up Glimmer**. Review the prompts for any missing software and the chat model. The app installs its helper, browser and CAD tools automatically. Keep the window open until **Workshop is ready** appears.

You need only the executable. If someone sent the optional **Windows-x64.zip** bundle, choose **Extract All** and open the app inside it. GitHub’s **Source code** downloads are separate and unnecessary for these steps.

## 3. Try it once

Click **Copy first question**. In Unsloth Studio choose **More → Assistants → Glimmer Workshop → Start new chat**. Paste the question and send it, or type this one.

> Use inspect_cad to measure the original tray lid height in Z. Give the answer in millimeters.

Review any tool request in the chat. The example part is included. Look for **inspect_cad** and a result of **5.2 mm**. An answer without a tool call does not confirm that Glimmer reached the file.

## Everyday use

After a Windows restart, open the **Glimmer Workshop** desktop shortcut and choose **Start Glimmer**. If you skipped the shortcut, enter `%LOCALAPPDATA%\GlimmerWorkshop` in File Explorer’s address bar and open **Glimmer.exe** there. This is your installation folder. Keep it in place.

- **Add files** copies a document or image into the Workshop Inbox. Use the name the app gives you. A file attached to a chat is separate.
- **View results** shows saved work. **Open my files** opens the folder containing Inbox and Results. Put trusted project copies in named Inbox subfolders. [Examples](../outputs/Glimmer-Studio/Start%20here.md)
- **Setup stopped?** Reopen the same app and try again. Keep your current files. [Troubleshooting](#if-setup-stops)

## Optional image reading with Qwen

RC5.2 downloads Qwen3-VL-2B and its matching image projector from Hugging Face, verifies both files and finds them automatically. Qwen loads on the CPU when needed and exits after five idle minutes by default. Your chat model stays selected.

- **Try it.** Click **Add files** and choose a screenshot. Ask “Use inspect_image to read the labels in Inbox/panel.png.” Replace the filename with yours.
- **Skipped or interrupted?** Chat still works. Open the installed app, select **Set up or check Qwen vision** and choose **Start Glimmer**. Setup reuses verified files and resumes partial transfers when possible.
- **Existing settings.** If you turned vision off or selected another model, setup keeps that choice. [Settings, checks and removal](VISION.md)

## Already using Glimmer?

Use **one installation per Windows account**. Check **Glimmer.exe → Properties → Details** if you’re unsure which version you have.

| How you start Glimmer | Next step |
| --- | --- |
| Original signed 1.6.3 or RC5 Windows app | [Upgrade to RC5.2](#upgrade-the-windows-app) if you want the preview. You can also stay on 1.6.3 for stable. |
| RC5.2 Windows app, file version 2.0.0.7 | Open the installed shortcut and choose **Start Glimmer**. To add vision, [use the checkbox](#optional-image-reading-with-qwen). |
| Other pilot build or modified program files | Keep that installation. Check the [supported builds](RC5-VALIDATION.md#update-and-recovery-for-this-build) before making changes. |
| **Start Glimmer.cmd** in your own folder | [Update the source installation](#update-a-source-installation). Keep using the same folder. |

<a id="upgrade-the-163-app"></a>

## Upgrade the Windows app

1. Back up your work and keep each installer in a separate folder. Finish tasks, restart Windows and open Unsloth Studio. Wait for chat. Leave the Glimmer shortcut closed.
2. [Download RC5.2](https://github.com/RyuNinja00/Glimmer-Assistant/releases/download/workshop-v2.0.0-rc.5.2/Glimmer.exe) and open the **new download**. From 1.6.3, Qwen starts checked. Clear it to skip the download. From RC5, the box starts clear. Leave it clear to keep your current setup or check it to add Qwen.
3. Choose **Update Glimmer** and confirm. After **Update verified**, use your installed shortcut and choose **Start Glimmer**. Start a new chat and [try the sample](#3-try-it-once).
4. Keep this download for recovery. Leave **Backup-before-2.0.0-rc.5.2.zip** in the installation folder. Keep any earlier backups too.

Saved settings carry over. New Qwen settings allow two minutes for startup. If an older 45-second limit causes timeouts, [follow the vision guide](VISION.md#repeated-startup-timeouts-after-an-upgrade-to-rc52). If an update is interrupted, reopen the same download and retry. If you see a file conflict, keep both files and ask for help.

## Restoring the signed test app

A fresh installation has no previous app to restore. After an upgrade, restore one version at a time. Projects, downloaded models and saved settings stay in place.

1. Finish work, restart Windows and open Unsloth Studio. Wait for chat.
2. Reopen the **RC5.2 download** used for the upgrade and choose **Restore previous**. It uses the RC5.2 backup above to return to RC5 or 1.6.3.
3. If tool verification was incomplete, reopen that download and choose **Refresh tools**. Expect 27 tools for RC5 or 21 for 1.6.3. Open the installed shortcut and start a new chat.

**Going back from the original RC5 to 1.6.3?** If you upgraded twice, restore RC5 first. Restart Windows and open Unsloth Studio again. Use the [original RC5 download](https://github.com/RyuNinja00/Glimmer-Assistant/releases/tag/workshop-v2.0.0-rc.5) with its **Backup-1.6.3.zip**. Choose **Restore 1.6.3**, then **Refresh 21 tools** if needed.

## Check the download

Use the release page for **your version**. Each installer is named Glimmer.exe. [RC5.2 and its checksums](https://github.com/RyuNinja00/Glimmer-Assistant/releases/tag/workshop-v2.0.0-rc.5.2) · [Stable 1.6.3 and its checksum](https://github.com/RyuNinja00/Glimmer-Assistant/releases/tag/workshop-v1.6.3)

In PowerShell, open the folder containing your download and run the following command. Compare the hash with the one for your version. A mismatch means you should stop and check the file.

~~~powershell
Get-FileHash -Algorithm SHA256 -LiteralPath '.\Glimmer.exe'
~~~

| Windows executable | SHA-256 |
| --- | --- |
| RC5.2 | `a910f4f07529d37816df9acd4fa44e1efc626f3995f842bd84588c7bdc68c61b` |
| 1.6.3 | `36fd152fc579b07fc7ad366c6c73dce1c0b641a1e3ba934181b6f332d2025652` |

Right-click **Glimmer.exe → Properties → Digital Signatures**. Select **Glimmer Workshop (Self-Signed) → Details → View Certificate → Details**. Compare the thumbprint with one obtained independently from the sender. Windows can show an untrusted root for this self-signed certificate. Keep protections enabled and leave the certificate uninstalled. If unsure, stop and ask the sender. [About SmartScreen](https://learn.microsoft.com/en-us/windows/apps/package-and-deploy/smartscreen-reputation)

## If setup stops

| What happened | What to do |
| --- | --- |
| Windows blocks the app | Leave protection enabled. Cancel and ask the sender to review the [matching download](#check-the-download). |
| Qwen paused or you skipped it | [Retry from the installed RC5.2 app](#optional-image-reading-with-qwen). For a failed file check, [follow the vision guide](VISION.md#if-vision-setup-pauses). |
| Upgrade says the helper is busy | Finish active tasks and restart Windows. Open Unsloth Studio, then the new RC5.2 download before using the installed shortcut. |
| The assistant answers but its tools are offline | Run **Start Glimmer** again. This is normal after a Windows restart. |
| Update Glimmer.cmd stops | Read its message. Open Unsloth Studio, wait for chat and retry from the new download. Choose the folder that contains **Start Glimmer.cmd** and **work**. |
| Unsloth Studio shows Get Started | Choose **Chat only** if you only want the assistant, click **Get Started** and wait for setup to finish. Leave the install folder unchanged. |
| Unsloth Studio is missing or still starting | Open Unsloth Studio under the same Windows account. Wait for chat and try again. The default install location and local port 8888 are required. |
| Node.js or Python is missing | If automatic setup failed, install only the missing [Node.js LTS with npm](https://nodejs.org/en/download) or [Python 3.12 for Windows x64 with pip](https://www.python.org/downloads/release/python-31210/) in the default location. Reopen Glimmer. |
| Chat model download stopped or check failed | Check free space and internet access. Retry first. For a checksum error, use **Open folder → Models** and rename only the file named in the error before retrying. |
| Model won’t load or chat is very slow | Close GPU-heavy apps. If a model is loaded, unload it in Unsloth Studio. Choose IQ3_XXS and retry. A second model uses additional disk space. |
| No favorite or no tool call | Close the welcome screen and reopen **More → Assistants**. Choose Glimmer Workshop, start a new chat and retry the sample. A model must support tools. |
| Existing installation, disabled helper, busy port, incompatible files or CAD errors | Keep your current folder. See [recovery](OPERATIONS.md#troubleshooting). Avoid deleting records or starting a second copy. |

<a id="install-rc5-from-source"></a>

## Install from source

Use this path on a PC without Glimmer. The [current source](../HANDOFF.md) has been tested as an upgrade. A full first installation of this revision on a clean PC is still unverified. Keep an existing Windows app on its [own update path](#upgrade-the-windows-app).

1. Set up Unsloth Studio as in [section 1](#1-open-unsloth-studio).
2. Load a local GGUF model with tool support in Unsloth Studio. Source setup expects your chat model to be loaded. It can download the optional image model separately. [Model choices](NVIDIA.md) · [settings for a 12 GB card](RECOMMENDED.md). Use 49,152 tokens of context if it fits. At smaller context sizes, Studio may switch to on-demand tool search.
3. [Download the main source ZIP](https://github.com/RyuNinja00/Glimmer-Assistant/archive/refs/heads/main.zip) and extract all of it into a private folder you will keep. Glimmer runs from that folder, so do not move it later.
4. Double-click **Install Glimmer.cmd**. It asks before installing missing Node.js or Python 3.12, then downloads the browser and CAD tools. This can take several minutes.
5. After **Workshop is ready**, type **Y** at the Qwen prompt to download the optional image model, or press Enter to skip. Start a new chat and type the [sample question](#3-try-it-once).

After each Windows restart, double-click **Start Glimmer.cmd** in that folder. To retry Qwen later, rerun **Install Glimmer.cmd** in the same folder.

## Update a source installation

**For Start Glimmer.cmd users only.** Back up your installation and favorite privately. The source updater cannot update an app installation. A Git pull alone leaves the running helper and saved favorite unchanged.

1. [Download the main source ZIP](https://github.com/RyuNinja00/Glimmer-Assistant/archive/refs/heads/main.zip) and extract it into a **new** folder. Always use the updater from the new download.
2. Open Unsloth Studio and let active chats finish.
3. In the new folder, double-click **Update Glimmer.cmd** and choose your current Glimmer folder. It is the one that contains **Start Glimmer.cmd** and **work**.
4. Type `y` to start. If you edited a file that the update also changes, it asks whether to replace yours. Press Enter to keep yours. Then it offers to update the favorite’s instructions. Check the proposed text if you have customized the favorite. The previous text and the proposal are saved in **work/studio-install** when a change is offered.
5. When offered Qwen, type **Y** for image reading or press Enter to skip. Run **Start Glimmer.cmd** in your usual folder. If the connector was disabled, it stays disabled. Once enabled, run **Check Workshop.cmd** in **outputs/Glimmer-Studio**. Expect 27 tools by default or 22 in [compact mode](OWNER-UPGRADE.md#compact-tools). Start a fresh chat and [try the sample](#3-try-it-once).

If the favorite changed during the update, compare the saved proposal with the live instructions. Keep your customizations. [Developer checks](MANUAL.md#3-install-browser-and-cad-dependencies) use a separate checkout.

**What it keeps.** Your settings, projects, results, memory, learning and models are left alone. Every replaced file goes into one `Backup-source-...zip` in your Glimmer folder. Files you edited stay when the release did not change them. If an older installation has no `SHA256SUMS` list, the updater backs up and replaces files because it cannot identify local edits.

**To go back,** keep the new download, open PowerShell in it and run the line below. Choose your Glimmer folder again. It undoes the most recent update. If you accepted new instructions, paste the older `prompt-....txt` from **work/studio-install** back into the favorite.

~~~powershell
& '.\Update Glimmer.cmd' --restore
~~~

Restore stops if an updated file has changed since the update. Preserve those edits before resolving the conflict. Recheck the connector, favorite and sample after restoring.

## Stop or remove Glimmer

Closing the launcher leaves the local helper available. To stop using Workshop, disable its connector in Unsloth Studio and sign out of Windows to stop the helper. Glimmer adds no automatic sign-in task.

Before removing anything, make a private backup of your installation, including **Inbox**, **Results**, **Memory**, **Tasks**, **Learning**, local settings and link records if present. To remove Workshop completely, remove only the Glimmer Workshop favorite and its matching connector in Unsloth Studio. After signing out and back in, remove its desktop shortcut and the private installation folder (**GlimmerWorkshop** for the app, or your own folder for a source installation) only if you no longer need its contents, including the model files. Unsloth Studio, chats, shared browser downloads, Python and Node.js are separate. Other apps may depend on them.

[Privacy](OPERATIONS.md#data-and-permissions) · [Advanced source installation](MANUAL.md) · [Recovery](OPERATIONS.md)
