# Install Glimmer Workshop on Windows

**New here?** Use the [Windows app](https://github.com/RyuNinja00/Glimmer-Assistant/releases/download/workshop-v1.6.3/Glimmer.exe). It includes setup and the daily launcher. You can ignore GitHub’s Code button, source ZIPs and developer commands.

## 1. Open Unsloth Studio

1. Open [Unsloth Studio for Windows](https://unsloth.ai/download/windows) and click **Download for Windows**. Ignore the PowerShell section. If Unsloth Studio is already installed, open it and continue at step 3.
2. Open **Unsloth-Desktop-Windows.exe** from Downloads and follow its prompts. Launch **Unsloth Studio** when it finishes.
3. If chat is already open, skip to the next section. Otherwise, keep the default install location. For a smaller installation, check **Chat only**. Leave it unchecked if you want training tools. Both choices work with Glimmer. Click **Get Started** to begin the second installation step.
4. If **Welcome to Unsloth** appears, click **Skip setup** at the bottom. This skips personalization. Glimmer can download the model for you. Leave Unsloth Studio open on the chat screen.

[Unsloth’s illustrated Windows guide](https://unsloth.ai/docs/get-started/install/windows-installation)

## 2. Run the installer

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

Open the **Glimmer Workshop** desktop shortcut and click **Start Glimmer**. If you skipped the shortcut, use the same download again or enter `%LOCALAPPDATA%\GlimmerWorkshop` in File Explorer’s address bar and open **Glimmer.exe**. This folder holds your installation. Keep it in place.

- Click **Add files** to copy a document into Inbox. Ask “Summarize the document I just added and cite the relevant pages.”
- **View results** opens saved work. **Open my files** opens the folder containing Inbox and Results. Put a trusted project copy in a named Inbox subfolder. [More examples](../outputs/Glimmer-Studio/Start%20here.md)
- If setup stops, open **the same app** and retry. A partial download normally resumes. No need to uninstall or create another favorite.

## Check the download

Right-click **Glimmer.exe → Properties → Digital Signatures**. Choose **Glimmer Workshop (Self-Signed) → Details → View Certificate → Details**. Compare the thumbprint with the one you received independently from the sender. A matching thumbprint identifies the certificate. Windows still reports an untrusted root because the publisher issued this certificate. No change to Windows trust settings is needed to inspect it. If unsure, stop and ask the sender.

[Release checksums and certificate](https://github.com/RyuNinja00/Glimmer-Assistant/releases/tag/workshop-v1.6.3) · [Microsoft’s explanation of SmartScreen](https://learn.microsoft.com/en-us/windows/apps/package-and-deploy/smartscreen-reputation)

## Trying the release candidate

[RC3](RC3.md) is available as source on `main`. Its [update steps](RC3.md#update-an-existing-installation) cover an existing source installation. The download links above still point to 1.6.3. If you received the verified **2.0.0-rc.2** executable for testing, use that file in step 2. Check its title before proceeding. For an existing installation, read the [update and restore instructions](HARNESS-V2.md#update-and-restore) first.

## If setup stops

| What happened | What to do |
| --- | --- |
| Windows blocks the app | Leave protection enabled. Cancel and ask the sender to review the [release](https://github.com/RyuNinja00/Glimmer-Assistant/releases/tag/workshop-v1.6.3). |
| Unsloth Studio shows Get Started | Choose **Chat only** if you only want the assistant, click **Get Started** and wait for setup to finish. Leave the install folder unchanged. |
| Unsloth Studio is missing or still starting | Open Unsloth Studio under the same Windows account. Wait for chat and try again. The default install location and local port 8888 are required. |
| Node.js or Python is missing | If automatic setup failed, install only the missing [Node.js LTS with npm](https://nodejs.org/en/download) or [Python 3.12 for Windows x64 with pip](https://www.python.org/downloads/release/python-31210/) in the default location. Reopen Glimmer. |
| Download stopped or model check failed | Check free space and internet access. Retry first. For a checksum error, use **Open folder → Models** and rename only the file named in the error before retrying. |
| Model won’t load or chat is very slow | Close GPU-heavy apps. If a model is loaded, unload it in Unsloth Studio. Choose IQ3_XXS and retry. A second model uses additional disk space. |
| No favorite or no tool call | Close the welcome screen and reopen **More → Assistants**. Choose Glimmer Workshop, start a new chat and retry the sample. A model must support tools. |
| Existing installation, disabled helper, busy port, incompatible files or CAD errors | Keep your current folder. See [recovery](OPERATIONS.md#troubleshooting). Avoid deleting records or starting a second copy. |

## Stop or remove Glimmer

Closing the launcher leaves the local helper available. To stop using Workshop, disable its connector in Unsloth Studio and sign out of Windows to stop the helper. Glimmer adds no automatic sign-in task.

Before removing anything, save copies of **Inbox**, **Results** and **Memory** if present. To remove Workshop completely, remove only the Glimmer Workshop favorite and its matching connector in Unsloth Studio. After signing out and back in, remove its desktop shortcut and the private **GlimmerWorkshop** folder only if you no longer need its contents, including the model files. Unsloth Studio, chats, shared browser downloads, Python and Node.js are separate. Other apps may depend on them.

[Privacy](OPERATIONS.md#data-and-permissions) · [Advanced source installation](MANUAL.md) · [Recovery](OPERATIONS.md)
