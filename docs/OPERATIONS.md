# Workshop operations and recovery

[Install or update](SETUP.md) · [Try a task](../outputs/Glimmer-Studio/Start%20here.md) · [Troubleshooting](#troubleshooting)

## Daily controls

After signing in to Windows, start Workshop once. Leave the original installation in place.

- **Windows app** — Open the Glimmer Workshop shortcut or `%LOCALAPPDATA%\GlimmerWorkshop\Glimmer.exe`. Click **Start Glimmer**. The app keeps an already loaded model.
- **Source installation** — Open **Start Glimmer.cmd** at the installation root. Load a tool-capable model in Studio. The script checks the helper and opens Studio. It leaves model selection to you.

In Studio choose **More → Assistants → Glimmer Workshop**. Start a new chat after changing the model, prompt or connector. For source installations the following controls are in [outputs/Glimmer-Studio](../outputs/Glimmer-Studio). Older downloads have fewer controls.

| To do this | Open |
| --- | --- |
| Check the registered assistant, helper, tools, dependencies and sample files | **Check Workshop.cmd**. Check inference separately with the [lid test](SETUP.md#3-try-it-once). |
| Inspect activity or restart an unavailable helper | **Workshop activity.cmd**. Check the last result before retrying an interrupted action. |
| Copy individual files or connect a real project | **Add files.cmd** or **Link project.cmd**. Review the [apply workflow](../outputs/Glimmer-Studio/Start%20here.md#change-a-project) before writing back. |
| Change search filtering or native Studio tools | **Workshop settings.cmd** with Studio open. Press Enter to keep a choice. |
| Disconnect or reconnect tools | **Disable Workshop.cmd** stops the verified helper. **Enable Workshop.cmd** refreshes discovery. Wait for active work to finish first. |
| Review learned fixes or change automatic learning | **Learning.cmd**. [Explicit preferences](LEARNING.md) are separate. |
| Control program execution | **Run settings.json**. The source defaults to execution enabled with a 280-second maximum. See [dependency options](PROJECT-RELIABILITY.md#optional-dependency-settings). |
| Configure optional tools | **Vision settings.cmd** for [images](VISION.md), **RAG settings.cmd** for [project search](RAG.md), **Speed test.cmd** for [model tuning](RC4.md#use-it) or **Pi project advice.cmd** for [local advice](LEARNING.md#optional-pi-path). |
| Review a Git branch, commit, push or draft PR | [GitHub.cmd](OWNER-UPGRADE.md#github-review-on-windows). This is an interactive utility separate from chat. |

## Data and permissions

Use trusted projects and a trusted model. Commands run with your Windows permissions. Tests, package installation and build scripts can affect files and services outside the temporary copy. Other Studio chats with MCP enabled may have access to the connector.

| Location | What to keep private |
| --- | --- |
| `outputs/Glimmer-Studio/Inbox` and `Results` | Working files, handoffs, reports, hidden receipts and manifests. Keep each result folder together so Workshop can verify it. |
| `Memory`, `Learning`, `Tasks` and `Index` beside Inbox | Preferences, repair history, plans and searchable text. Shared preferences live in `Memory/about-me.json` as plain text. Forgetting a value leaves earlier backups and chats intact. |
| `work/studio-install` | Registration, protected keys, local profile settings, helper log and [optional Reddit credentials](HARNESS-V2.md#optional-reddit-access). Keep Windows account data and all recovery packs private. |

The helper listens on loopback port 18871. Keep it local. Public queries, URLs, shopping terms, image requests and GitHub operations can leave the PC. Omit private project data. Workshop requests SafeSearch off by default. A per-call `safe_search` setting overrides [Research settings.json](../outputs/Glimmer-Studio/Research%20settings.json). Studio’s own search uses separate settings.

## Safe upgrades and rollback

Back up the installation and Studio favorite privately. Finish open tasks. Use the same Windows account and choose the procedure matching your launcher.

| What changed | How to recover |
| --- | --- |
| Windows app | Follow the [signed app upgrade](SETUP.md#upgrade-the-windows-app) or [restore the previous app](SETUP.md#restoring-the-signed-test-app) using the matching download and backup. |
| Source installation | Follow [Update Glimmer.cmd and restore](SETUP.md#update-a-source-installation). Keep the complete backup ZIP. Restore one update at a time. Avoid replacing individual helper modules or using pre-RC3 recovery scripts. |
| Linked project | Review the last apply or refresh and use its own undo. Stop on conflicts and compare both files before trying again. |
| Favorite or tool list | Studio keeps a copy of [Instructions.txt](../outputs/Glimmer-Studio/Instructions.txt) and local settings. Compare the saved prompt with the live favorite. Preserve the connector ID and customizations. Check [compact mode](OWNER-UPGRADE.md#compact-tools) separately. |

After recovery, recheck the assistant, connector state, expected inventory and [a new chat](SETUP.md#3-try-it-once). Source restore cannot undo a GitHub action or recover private data from Git. [Stop or remove Workshop](SETUP.md#stop-or-remove-glimmer)

## Interrupted setup

Reopen **Glimmer.exe** or run **Install Glimmer.cmd** again in the same source folder. Setup checks existing records before continuing. If you deliberately disabled Workshop, leave it disabled until you want it active.

If Studio shows an entry without its matching local record, preserve the original folder, protected key and Studio data. Compare stored IDs in `work/studio-install` against Studio. Recover matching backups together. Registering a second checkout can conflict with the first.

## Troubleshooting

| Symptom | First check |
| --- | --- |
| Studio unavailable on port 8888 | Open Studio under the original Windows account. Wait for chat. Check [paths and prerequisites](MANUAL.md#1-prepare-the-workstation). |
| Port 18871 busy or identity mismatch | Check for another installation or user session. Compare the connector URL and saved ID. Leave unknown processes and `bridge.bin` untouched. |
| Tools missing or disabled | Check the favorite’s MCP selection and individual disabled tools. If you want the connector active, run **Enable Workshop.cmd**, then **Check Workshop.cmd**. Expect 21 tools on stable, 27 on RC5.2 or classic source, 22 on compact source. |
| Helper stopped mid-task | On current source check **Workshop activity.cmd** and `work/studio-install/helper.log`. Restarting the helper does not resume an interrupted command. |
| Browser or CAD missing | Run the [dependency checks](MANUAL.md#3-install-browser-and-cad-dependencies) under the same account. Check Chromium, the CAD interpreter and sample hashes. |
| A public page yields no evidence | Check for a site rule, HTTP response, interactive challenge or local timeout. Use another source or a redacted copy when appropriate. |
| Preference missing | Check [personal versus project scope](LEARNING.md). List keys and recall the exact key. |
| Wrong copy resumed | Use the exact project name and compare the Results path, hashes and test receipts. A previous passing copy may be older than the latest revision. |
| Settings unchanged | Check the live favorite in a fresh chat. Git edits alone leave saved Studio settings unchanged. |

## Separate research tools

[Lab](../outputs/Glimmer-Lab/README.md), [Desk](../outputs/Glimmer%20Desk%20-%20Start%20Here.md) and [Fusion import](../outputs/Glimmer-Lab/FusionImport) are separate workflows. The hyphenated `outputs/Start-Glimmer.cmd` and `outputs/Start-Glimmer-64K.cmd` launch older OpenCode experiments and can change the resident model. Use the [benchmark methodology](METHODOLOGY.md) for those experiments.
