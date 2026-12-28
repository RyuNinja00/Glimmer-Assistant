# Workshop operations and recovery

Start with [Windows setup](SETUP.md) on a fresh PC. The commands here assume PowerShell at the repository root, under the Windows account that created the registration. A second checkout can exercise fixtures without connecting to Unsloth Studio. Keep one installed Workshop per Unsloth Studio instance.

~~~powershell
$studioPython = Join-Path $env:USERPROFILE '.unsloth\studio\unsloth_studio\Scripts\python.exe'
$workshop = Join-Path (Get-Location).Path 'outputs\Glimmer-Studio'
~~~

## Daily controls

**Windows app** — use your Glimmer Workshop shortcut or open `Glimmer.exe` in `%LOCALAPPDATA%\GlimmerWorkshop`. Click **Start Glimmer**. You can use **Add files** and **View results** after the check. The app preserves a loaded model. If none is loaded it can load the selected download. [First-run help](SETUP.md)

**Source installations** — Open [the Workshop folder](../outputs/Glimmer-Studio). Use **Start Glimmer.cmd** after each Windows sign-in, because the helper does not start by itself. Select the existing favorite and the local model in Unsloth Studio. Start a fresh conversation after a prompt, model or assistant setting changes.

| File | What it does |
| --- | --- |
| Start Glimmer.cmd | Starts or verifies the background helper, opens Unsloth Studio and checks the installation. It does not load or tune the model. |
| Check Workshop.cmd | Checks the registered helper, tool names, card linkage, settings and dependencies. Read any prompt-difference notice. It does not run inference. |
| Workshop settings.cmd | Shows the current filter and Unsloth Studio switches. Enter keeps the current choice. Unsloth Studio must be open for interactive changes. |
| Add files.cmd | Copies up to 25 selected files into Inbox. For a whole project, put a trusted copy in a named Inbox subfolder. |
| Pi project advice.cmd | Optional. Ask a single question about one named project using the same local model. See [Pi setup](LEARNING.md) for the separate dependency. |
| Disable Workshop.cmd | Disconnects this connector and stops its verified helper. Use while Unsloth Studio is idle. |
| Enable Workshop.cmd | Starts the helper, enables the saved connector and refreshes the tools (21 in 1.6.3, 27 since RC3). |
| Link project.cmd | Since RC3. Connects a real project folder. Glimmer works on a copy and updates the folder only when you ask it to apply a change. |
| Run settings.json | Since RC3. Turns `run_project` on or off and sets its longest allowed run. |
| Learning.cmd | Since RC4. Shows what Glimmer learned from tool results and the failure rate by week. Delete entries or switch learning off here. |
| Speed test.cmd | Since RC4. Measures load settings on your graphics card and asks before keeping a faster one. See [how to use it](RC4.md#use-it). |
| Vision settings.cmd | Advanced [vision settings](VISION.md#existing-configurations). For automatic setup use the Qwen checkbox in the RC5 app. |
| RAG settings.cmd | Optional. Sets up better [project search](RAG.md) by meaning. |

The [source verification update](EDIT-CHECKS.md) adds editing guidance to `project_map` in `workshop.py`. It takes effect when the helper starts with that version. An existing favorite needs no prompt update. This change does not restart a running helper. Keep a backup of the previous helper source and any local changes before deployment. To undo this specific update, restore the prior `workshop.py` and restart the helper when idle. Leave the registration and projects intact.

On the original workstation only, and only for the 21-tool build of December 21, the private pre-update snapshot is under `work/recovery-snapshots/pre-map-20261221` in the installed folder. To undo only the larger-project changes, use the adjacent `pre-scale-20261221` snapshot instead. With Unsloth Studio idle, use **Disable Workshop.cmd**. Restore the snapshot's `Glimmer-Studio/workshop.py` to the installed Workshop and its `learning/new/workshop.py` and `learning/new.json` to the same relative locations under `work/learning`. Verify both helper copies against the previous SHA-256 in the restored manifest. Use **Enable Workshop.cmd**, then **Check Workshop.cmd** and the [lid test](SETUP.md#3-try-it-once). The added root launcher can be set aside independently. The older 20-tool rollback changes capabilities and is unnecessary for this update. To return to the initial idle state, unload the model and close the helper after testing. Keep private backups out of Git.

[Instructions.txt](../outputs/Glimmer-Studio/Instructions.txt) supplies the assistant prompt at registration. Unsloth Studio stores its own copy. Editing the file or pulling Git changes alone does not update an existing card. [defaults.json](../outputs/Glimmer-Studio/defaults.json) is a portable template. The saved card remains authoritative after the owner changes preferences. The current installed export is a snapshot and can become stale. [Research settings.json](../outputs/Glimmer-Studio/Research%20settings.json) supplies the Workshop search preference. A per-call `safe_search` overrides it. Native Unsloth Studio search is independent.

~~~powershell
& $studioPython -I -B "$workshop\preferences.py"
& $studioPython -I -B "$workshop\health.py"
& $studioPython -I -B work/workshop_inventory.py
~~~

These commands display status on a registered instance. To change settings use the launcher or invoke `preferences.py` with only the desired options. Accepted flags are `--filter on|moderate|off` and `--webSearch`, `--webFetch`, `--codeTools` and `--deepResearch` with on or off. Native full-report research can change how ordinary factual questions are routed. Workshop deep_research is independently available. The release checksums describe pristine public defaults. A changed search preference is an expected local difference.

## Data and permissions

[Project memory](LEARNING.md) is stored in the private Memory directory beside Inbox. Back it up with the Workshop. A rollback leaves saved preferences in place. The optional Pi project advice launcher uses a temporary session and the local Unsloth Studio endpoint.

- Copies go in `outputs/Glimmer-Studio/Inbox`. Results, revisions, checks and handoffs go into separate folders under `outputs/Glimmer-Studio/Results`. Keep hidden receipts and manifests with each result. Resume uses these records to distinguish a newer revision from a previously tested copy.
- Keep stable project conventions in `Inbox/ProjectName/WORKSHOP.md` using the [template](../outputs/Glimmer-Studio/Project%20notes%20template.md). Ask Glimmer to save decisions, blockers and next steps under the project name. Use “Resume ProjectName” in the next chat.
- File copies are limited to 2 MB for ordinary text, 16 MB for supported documents and 25 MB for supported CAD. In RC3 project bundles allow 400 text files up to 4,000,000 combined characters, 120 image assets totaling up to 24 MB and 12 folder levels. Earlier versions allowed 120, 1,200,000, 32, 8 MB and four. Read the omission list. See [daily examples](../outputs/Glimmer-Studio/Start%20here.md). See [large project guidance](LARGE-PROJECTS.md) if the chat cuts off the listing.
- The candidate stores optional Reddit app credentials under the current Windows account in <code>work/studio-install/reddit.bin</code>. Use the [optional settings dialog](HARNESS-V2.md#optional-reddit-access) to remove them. Keep local backups private.
- Local inference can still invoke online tools. Public research queries, web requests, repository lookups and shopping terms can leave the PC. Keep private project contents out of searches. A connector may be visible to other MCP-enabled chats. Review Unsloth Studio approvals and use trusted local models. The testing allowlists live in test harnesses.
- The loopback helper uses a Windows-protected key. Keep `work/studio-install`, Unsloth Studio data, the exported card, local projects, raw trials and recovery packs private. Do not expose the helper port or share its credentials.

## Safe upgrades and rollback

**Windows app.** Use the [signed 1.6.3 upgrade](SETUP.md#upgrade-the-163-app) to move to RC5. Keep the RC5 download for [rollback](SETUP.md#restoring-the-signed-test-app). Earlier test builds and modified program files are unsupported. If you see an existing installation warning, keep that folder and use its original launcher.

**Source installation.** Follow the [source update steps](SETUP.md#update-a-source-installation). The updater creates a backup and can undo its own changes.

Keep a private backup of your installed folder and Unsloth Studio records before making changes. See [stop or remove Glimmer](SETUP.md#stop-or-remove-glimmer) for removal.

The steps below are for maintainers and for changes made without the updater.

1. Record the current revision and profile. Save a private export of the actual Unsloth Studio favorite and back up the Workshop folder, Inbox, Results, `work/studio-install` and any `work/restore` packs. For a full-machine recovery also preserve the matching Unsloth Studio state while the app is closed. Keep these backups outside Git. The profile baseline alone cannot recreate an Unsloth Studio database.
2. Validate the candidate in another directory with [the offline tests](MANUAL.md). Compare instructions, owner changes, browser settings and [the capability record](CAPABILITIES.md). Never register the candidate against the existing instance during review.
3. For documentation-only changes, leave the active helper and card alone. For a runtime upgrade, use a matching migration or review a targeted file update. Disable the connector before manually replacing helper code. Preserve public templates separately from the live card. Merge prompt updates into the existing Unsloth Studio favorite, keeping its connector ID and owner settings. A code update alone will not refresh the prompt. Enable the connector and run health, inventory and a new-chat acceptance check.
4. On the original installation, **Recovery/Restore previous build.cmd** and **Recovery/Return to unified Workshop.cmd** switched between the 20-tool and 21-tool builds from before RC3. After an update to RC3 or later they stop with “Unexpected Workshop build” and change nothing. Use the updater’s restore instead. On the 21-tool build, run them with Unsloth Studio idle and Workshop enabled. The adapter validates the saved build, prompt, starters and connector before switching. If a mismatch appears, keep the changed files and compare with your backup. Recheck profile, preferences and tool count after switching.
5. A fresh clone lacks the private packs. `work/learning/deploy.py --check` only reports manifest presence. It does not validate the contents or install a release. The current [learning adapter](../work/learning/deploy.py) checks the 20-to-21-tool upgrade. The earlier work/restore and work/browser adapters target different builds. Legacy CAD and research test scripts under work/restore still work independently of the migration. Restore the matching code and state together on the original account, or register afresh on a separate new installation. Git cannot regenerate an original account's protected key or recover private projects.

## Interrupted setup

If you stopped before registration, reopen **Glimmer.exe** or, for source installs, run **Install Glimmer.cmd** again from the same folder. If only the connector was saved, setup checks the stored identity and refreshes its tools before creating the favorite. If both entries exist, setup checks the saved installation and preserves edits. For a disabled connector, use **Enable Workshop.cmd** only if you want it active again.

If Unsloth Studio shows an entry without its matching local record, keep the original folder, protected key and Unsloth Studio data. Compare the saved IDs in `work/studio-install` with Unsloth Studio before making changes. Recover matching backups together. A second installation cannot take over an existing registration. To disconnect a completed setup, use **Disable Workshop.cmd** in **outputs/Glimmer-Studio**. This retains the favorite and project files.

## Troubleshooting

| Symptom | Check |
| --- | --- |
| Missing Python or desktop executable | Confirm the installed user and paths in [manual setup](MANUAL.md). If Unsloth Studio is installed elsewhere, open it manually. Verify both Unsloth Studio Python executables and the CLI imports. |
| Port 8888 unavailable | Confirm the desktop backend is ready under the expected account. A different port requires consistent changes in the local Unsloth Studio adapter and controls. |
| Port 18871 busy or identity mismatch | Check for a second checkout or user session. Inspect the registered URL and saved connector ID. Avoid killing unknown processes or replacing bridge.bin. |
| Missing or disabled tools | Check the saved assistant's MCP selection and disabled tools. Use Enable Workshop.cmd on the correct installation, then Check Workshop.cmd. |
| Missing Chromium or CAD | Run the [manual dependency checks](MANUAL.md#3-install-browser-and-cad-dependencies) under the same user. Check Node path, headless shell, CAD interpreter and the sample hashes. Restore changed originals from the matching revision. |
| A page returns no evidence | Inspect the status and navigation trace. A search hit is a lead. A denied request, an interactive challenge and a local time limit require different remedies. Use a supplied redacted copy or an authorized integration when appropriate. |
| Saved preference is missing or outdated | Check the project name, list keys and recall the exact key. Correct it under that same key. If project_memory is missing, run **Check Workshop.cmd**. The oldest 20-tool version did not have it. |
| Pi is unavailable | Verify the optional package version, Node path and active Glimmer model. Unsloth Studio memory works without Pi. |
| Wrong resume result | Use the exact project name and inspect the matching Results folder, source hashes and receipts. A stale successful test cannot verify a later revision. |
| Settings appear unchanged | Check the active favorite, the exact local script path and a fresh chat. Compare the live Unsloth Studio switches to the Workshop search preference separately. |

## Separate research tools

The assistant requires neither OpenCode nor the older Desk UI. [Glimmer Lab](../outputs/Glimmer-Lab/README.md) and [Desk](../outputs/Glimmer%20Desk%20-%20Start%20Here.md) remain available as earlier workflows. The [Fusion import helper](../outputs/Glimmer-Lab/FusionImport) is separate from CAD generation.

The hyphenated `outputs/Start-Glimmer.cmd` and `outputs/Start-Glimmer-64K.cmd` are OpenCode launchers. They require the Unsloth Studio CLI under `%USERPROFILE%\.unsloth\studio\bin`, an independent OpenCode installation and a trusted working-copy directory. Set `GLIMMER_MODEL` to the actual GGUF path and `GLIMMER_AGENT_BIN` to the directory containing opencode.cmd. The browser package does not install OpenCode. Both launchers request Auto speculation and 8,128 output tokens. `Start-DryBox-64K.cmd` additionally loads diagnostics for a trusted DryBox copy with verify.cjs. These workflows can change the resident model. Record the current profile and follow the [benchmark methodology](METHODOLOGY.md). Keep fixture permissions scoped to their fixtures.

For optional live trials see [the capability ledger](CAPABILITIES.md). Use a new run label for each group. Verify the resulting events and source evidence. Process exit alone cannot establish a successful answer.
