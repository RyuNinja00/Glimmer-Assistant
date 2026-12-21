# Install Glimmer Workshop on Windows

You’ll add **Glimmer Workshop** to your favorites in **Unsloth Studio**. You need a Windows x64 PC, an internet connection for downloads and a local model that supports tools.

**Already see Glimmer Workshop in Unsloth Studio?** Use **Start Glimmer.cmd** in your original folder. Older copies have it under **outputs → Glimmer-Studio**. For a move, update or repair, use [recovery](OPERATIONS.md#safe-upgrades-and-rollback). Keep one installation per Unsloth Studio instance.

## 1. Get a local chat working

If you can already chat with your local model in Unsloth Studio, leave it open and go to step 2.

1. [Download Unsloth Desktop for Windows](https://unsloth.ai/download/windows). This is the app you’ll use to open **Unsloth Studio**. Run the installer, open the app and wait for setup to finish. [Windows walkthrough with screenshots](https://unsloth.ai/docs/get-started/install/windows-installation).
2. Open **Select model** or **Model hub**. Choose a local GGUF model that fits your PC. For the Glimmer build used in this project, search for `Muse-Glimmer-1.5-30B-Uncensored-GGUF` and choose **IQ3_XXS**. [Example file listing](https://huggingface.co/AtomicChat/Muse-Glimmer-1.5-30B-Uncensored-GGUF/tree/main). The filename matches the reference. The exact weights have not been verified against the test machine.
3. Download and load the model. Send “Hello” in Unsloth Studio. Once you get a reply, leave the app open and continue to step 2.

The tested PC had a 12 GB RTX 4070 Ti. Other models and PCs may need different settings. The [tested profile](MANUAL.md#2-configure-the-model-in-unsloth-studio) is optional. See [why these settings were chosen](RECOMMENDED.md). Setup keeps your current model and settings.

## 2. Run the installer

1. [Download Glimmer Workshop (ZIP)](https://github.com/RyuNinja00/Glimmer-Assistant/archive/refs/heads/main.zip) or choose **Code → Download ZIP** on the [GitHub page](https://github.com/RyuNinja00/Glimmer-Assistant). Skip this step if you already have the ZIP.
2. Right-click the ZIP and choose **Extract All**. Choose a short, private folder you can keep, such as a **Glimmer** folder in your Windows home folder. Open the extracted folder that contains **README.md**. Keep the files together.
3. Double-click **Install Glimmer.cmd**. Windows may hide the `.cmd` ending. If asked about missing Node.js or Python 3.12, type **Y** and press **Enter** to let Windows Package Manager install them. Review any Windows prompts.
4. Keep the window open while it downloads browser and CAD tools. A quiet stretch during CAD installation is normal. If prompted to load a model, return to Unsloth Studio, get a reply, then press **Enter** in the installer.

Setup checks the files, tests Chromium and a sample CAD build, creates **Inbox** and **Results**, then connects one local helper and adds one favorite. It checks all 21 tool names. **Wait for “Workshop is ready.”** You can then close the setup window. Keep the extracted folder in place. It now holds your installation and private data.

## 3. Try it once

Open **More → Assistants → Glimmer Workshop** in Unsloth Studio and start a **new chat**. Send this request.

> Use inspect_cad to measure the original tray lid height in Z. Give the answer in millimeters.

Review the tool request if Unsloth Studio asks. Look for an **inspect_cad** call and **5.2 mm** in its result. The sample comes with Workshop. You don’t need to import files or create a project.

**Next time**, double-click **Start Glimmer.cmd** next to the installer and select the saved favorite. For your own files, open **outputs → Glimmer-Studio** and use **Add files.cmd**. See [daily use and examples](../outputs/Glimmer-Studio/Start%20here.md).

## If setup stops

| What you see | What to do |
| --- | --- |
| Unsloth Studio missing, still starting or port 8888 unavailable | Open Unsloth Desktop under the same Windows account. Wait for a local chat reply and retry. For a missing component, compare the [tested environment](MANUAL.md#1-prepare-the-workstation). |
| Node.js or Python missing and automatic install unavailable | Install [Node.js LTS](https://nodejs.org/en/download) with npm in `C:\Program Files\nodejs` and [Python 3.12 for Windows x64](https://www.python.org/downloads/release/python-31210/) with pip. Install only what’s missing. Use the default locations, then run the installer again. |
| Release check failed | Check that you extracted the whole ZIP. For a new install, extract a fresh copy before editing files. Keep any registered folder and private records intact. |
| A download or browser test failed | Check internet access and free disk space. Run **Install Glimmer.cmd** again from the same folder. A matching saved connector can be reused if the favorite was never created. |
| Invalid CAD environment | On an unfinished new install, close setup, rename **work → cad-env** to **cad-env-backup** and retry. For existing installations see [dependency repair](MANUAL.md#3-install-browser-and-cad-dependencies). |
| Workshop already exists, records differ or port 18871 is busy | Stop and use the original installation. Keep the local records and any running helper. Follow [troubleshooting](OPERATIONS.md#troubleshooting). |
| No tool call or no favorite | Reopen the Assistants list and start a fresh chat with the local model. Run **Check Workshop.cmd** under **outputs → Glimmer-Studio**. Check the selected assistant and its tools in Unsloth Studio. |

**Privacy.** Keep the installed folder private. Public research tools can send queries outside your PC. See [data and permissions](OPERATIONS.md#data-and-permissions). For developer commands, additional checks and manual registration see [manual setup](MANUAL.md).
