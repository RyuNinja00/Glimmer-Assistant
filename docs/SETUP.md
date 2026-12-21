# Install Glimmer Workshop on Windows

**New here?** Use the [Windows app](https://github.com/RyuNinja00/Glimmer-Assistant/releases/download/workshop-v1.6.1/Glimmer.exe). It includes setup and the daily launcher. You can ignore GitHub’s Code button, source ZIPs and developer commands.

**Already using Glimmer Workshop?** Start it from the original folder or shortcut. Keep one installation per Unsloth Studio account. Copying a new build over a working folder can break the connection. See [updates and recovery](OPERATIONS.md#safe-upgrades-and-rollback).

## 1. Open Unsloth Studio

1. Open [Unsloth Desktop for Windows](https://unsloth.ai/download/windows) and click **Download for Windows**. Ignore the PowerShell section. If Unsloth Desktop is already installed, open it and continue at step 3.
2. Open **Unsloth-Desktop-Windows.exe** from Downloads and follow its prompts. Launch **Unsloth Desktop** when it finishes.
3. In the new Unsloth window, leave the install location as shown and click **Get Started**. This is a second installation step. Waiting at this screen will not start it. If chat is already open, skip to the next section.
4. Wait for the Unsloth Studio chat screen and leave it open. You can skip choosing a model there if you want Glimmer to download one.

[Unsloth’s illustrated Windows guide](https://unsloth.ai/docs/get-started/install/windows-installation)

## 2. Run the installer

1. Open **[Glimmer.exe](https://github.com/RyuNinja00/Glimmer-Assistant/releases/download/workshop-v1.6.1/Glimmer.exe)** from Downloads. Windows may show an unknown publisher because this app is self-signed. The optional .cer file is for verification only. Leave it uninstalled. If you’re unsure, cancel and check the [release and source](https://github.com/RyuNinja00/Glimmer-Assistant/releases/tag/workshop-v1.6.1) with the person who shared it. Keep Windows protections on.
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

## Check the download

Right-click **Glimmer.exe → Properties → Digital Signatures**. Choose **Glimmer Workshop (Self-Signed) → Details → View Certificate → Details**. Compare the thumbprint with the one you received independently from the sender. A matching thumbprint identifies the certificate. Windows still reports an untrusted root because the publisher issued this certificate. No change to Windows trust settings is needed to inspect it. If unsure, stop and ask the sender.

[Release checksums and certificate](https://github.com/RyuNinja00/Glimmer-Assistant/releases/tag/workshop-v1.6.1) · [Microsoft’s explanation of SmartScreen](https://learn.microsoft.com/en-us/windows/apps/package-and-deploy/smartscreen-reputation)

Already using the original unsigned 1.6 build? Keep using the shortcut you already have. The self-signed download has a different file hash. It leaves an existing installation alone.

## If setup stops

**A previous Glimmer 1.6 setup stopped at the browser tools step?** If this was a first install and you have no Glimmer Workshop favorite or connector yet, click **Open folder** in the old app and close the app. Go up one level in File Explorer and rename **GlimmerWorkshop** to **GlimmerWorkshop-backup**. Keep that backup. Download **1.6.1** from the link above and open it. For a working or partially registered favorite, keep your original folder and see [recovery](OPERATIONS.md).

| What happened | What to do |
| --- | --- |
| Windows blocks the app | Leave protection enabled. Cancel and ask the sender to review the [release](https://github.com/RyuNinja00/Glimmer-Assistant/releases/tag/workshop-v1.6.1). |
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
