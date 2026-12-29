# Manual Windows setup and developer checks

**Most users can follow [the guided installation](SETUP.md) and skip this page.** This page covers a source checkout. Check the [handoff](../HANDOFF.md) for differences between branches and published builds. Use these commands to inspect individual steps, reproduce tests or install manually. Pick one registration path. If you already completed setup with Glimmer.exe or Install Glimmer.cmd, skip section 4. For testing a separate copy, use sections 1 and 3 only. The [handoff](../HANDOFF.md) records the current release and remaining work.

| Starting point | Action |
| --- | --- |
| Working Workshop on the original PC | Run **Start Glimmer.cmd** at the root, then **Check Workshop.cmd** in **outputs/Glimmer-Studio**. Open the existing favorite and start a fresh chat. Skip registration. |
| Manual install on a new PC or disposable Unsloth Studio installation | Follow sections 1–5 in order. Registration writes to the local Unsloth Studio instance. |
| An existing installation needs an update or recovery | Use the [update steps for your installation](SETUP.md#already-using-glimmer) or the [operations guide](OPERATIONS.md). Private rollback packs stay with the installation. |
| Review without installing | Read [the architecture](BACKGROUND.md), [capability changes](CAPABILITIES.md) and [test evidence](../evidence/README.md). Run the offline checks on a compatible Windows host. |

## Windows app build

For an unsigned test build use a verified Windows x64 checkout, the .NET Framework 4.x C# compiler, Studio Python and the prerequisites below. The [builder](../work/windows/build.py) packages the manifest and listed files in the [launcher](../work/windows/Glimmer.cs). **The current builder still carries the RC5.2 version.** Assign and validate a new version before distributing a build of `main`.

The [published RC5.2 preview](https://github.com/RyuNinja00/Glimmer-Assistant/releases/tag/workshop-v2.0.0-rc.5.2) was signed after compilation from [a297d18](https://github.com/RyuNinja00/Glimmer-Assistant/tree/a297d187182cea0fb7cc6312bd542a8ca78145f2). Use that revision for payload comparisons and the [release hashes](RC5-VALIDATION.md#identify-rc52) for the download. Even documentation changes affect the embedded manifest.

~~~powershell
$studioPython = Join-Path $env:USERPROFILE '.unsloth\studio\unsloth_studio\Scripts\python.exe'
& $studioPython -I -B tests/registration.py
& $studioPython -I -B tests/windows_setup.py
& $studioPython -I -B work/windows/build.py --smoke
& $studioPython -I -B work/windows/build.py
~~~

The smoke test compiles a separate harness, renders the window offscreen, checks hardware suggestions, exercises extraction and retry and runs dependency setup from the embedded copy. It downloads packages as needed and skips model loading and registration. The final command builds the launchable `Glimmer.exe` under `work/launchcheck/build-2.0.0-rc.5.2` from the same files. Sign and verify the launcher before publishing it. If you distribute a ZIP, include the same verified executable. The [chat downloader](../work/windows_model.py) and [Qwen setup](../work/qwen_setup.py) pin model revisions, sizes and hashes. The weights are separate downloads.

For the guided source installation without these commands, see [Install from source](SETUP.md#install-from-source). Keep source and app installations separate.

## 1. Prepare the workstation

Use a private, writable directory under the same Windows account that runs Unsloth Studio. Have Git, the Unsloth Studio desktop app with its backend initialized, Node.js and npm, and a separate Python 3.12 installation with venv and pip. The Windows Python launcher is used below. If it is unavailable, substitute the full path to Python 3.12 for `py -3.12`. Use a short ordinary directory path without junctions. Leave the repository layout intact. Run the commands in PowerShell, one at a time, and check for errors before continuing. The release uses byte-level checks, including for the CAD engine. Preserve Git line endings.

~~~powershell
git clone https://github.com/RyuNinja00/Glimmer-Assistant.git
Set-Location -LiteralPath .\Glimmer-Assistant
git rev-parse HEAD
$studioPython = Join-Path $env:USERPROFILE '.unsloth\studio\unsloth_studio\Scripts\python.exe'
$workshop = Join-Path (Get-Location).Path 'outputs\Glimmer-Studio'
Test-Path -LiteralPath $studioPython
& $studioPython -I -B tests/verify_release.py
~~~

Open Unsloth Studio once and let its own installer initialize the backend before testing the Python path. **Start Glimmer.cmd** looks for `%LOCALAPPDATA%\Unsloth Studio (Desktop)\unsloth-studio.exe` under the standard user profile. Unsloth Studio Python and pythonw.exe belong together in the Scripts directory above. The assistant uses Windows user credential protection, Tk for manual file selection and a background Python helper. No startup task or firewall exception is required.

The [December 21 environment snapshot](../evidence/workshop-environment.json) records one working setup. The tested desktop executable was **0.1.939-beta**, the running API reported **2026.12.13**, Unsloth Studio Python was **3.13.18**, and the CAD interpreter was **3.12.10**. Earlier reports describe older versions. Unsloth Studio supplies its own Python packages and private API helpers. Versions may differ on your machine. Avoid replacing packages in a working Unsloth Studio environment to force a match.

~~~powershell
& $studioPython -I -B -c "from mcp.server.mcpserver import MCPServer; import tkinter,win32crypt,requests,psutil,lxml,pymupdf,ddgs,urllib3,certifi,uvicorn,starlette,docx; from unsloth_cli.commands import start as s; assert callable(s._agent_api_key) and callable(s._model_status)"
& 'C:\Program Files\nodejs\node.exe' --version
npm.cmd --version
py -3.12 --version
& $studioPython -I -B tests/registration.py
& $studioPython -I -B tests/check.py
~~~

The registration test simulates Unsloth Studio and the helper with temporary files. It checks the public command sequence without requesting a key, making a network connection or creating a real assistant. The base suite verifies CAD reference hashes, historical comparison calculations, project staging, continuity and public research fixtures. Run without `-O` because the adapters and tests use assertions.

## 2. Configure the model in Unsloth Studio

Obtain a compatible GGUF file, then select and load its local entry in Unsloth Studio. The reference file was `Muse-Glimmer-1.5-30B-Uncensored-IQ3_XXS.gguf`. Weights are separate downloads. The [Windows downloader](../work/windows_model.py) pins the models it offers. The reference GPU was an RTX 4070 Ti with 12,282 MiB of VRAM.

Use the [reference profile](RECOMMENDED.md) for the model and favorite settings. Manual registration leaves model selection and context size to Studio. The [older OpenCode experiments](../outputs/Glimmer-64K.md) used different output limits. Record the active settings before benchmarking and restore them afterward.

## 3. Install browser and CAD dependencies

For an automated dependency check on a pristine copy, run `& '.\Install Glimmer.cmd' --dependencies-only` in PowerShell. This skips Unsloth Studio API access and registration. It installs dependencies and checks the browser, memory and CAD using temporary data. The commands below are the manual alternative with additional developer tests.

Both are expected by the full health check. Node lives at the exact path checked above. The project pins Playwright in [package.json](../work/tools/package.json). Run the Chromium installation under the Windows account that will run Workshop. The health check looks for the headless shell in `%USERPROFILE%\AppData\Local\ms-playwright`. The CAD environment belongs in `work/cad-env` and stays separate from Unsloth Studio Python. The pip input includes transitive versions from the tested system.

~~~powershell
Push-Location work/tools
try { npm.cmd install --ignore-scripts } finally { Pop-Location }
& .\work\tools\node_modules\.bin\playwright.cmd install chromium
& $studioPython -I -B tests/check.py --browser
py -3.12 -m venv work/cad-env
$cadPython = Join-Path (Get-Location).Path 'work\cad-env\Scripts\python.exe'
& $cadPython -m pip install --only-binary=:all: -r outputs/Glimmer-Lab/cad-requirements.txt
& $cadPython -I -B outputs/Glimmer-Lab/cad.py inspect outputs/Bracket/part.stl
& $studioPython -I -B work/continuity/probe.py full
& $studioPython -I -B work/restore/roundtrip.py
& $studioPython -I -B work/learning/check.py full
& $studioPython -I -B work/learning/deploy.py --check
~~~

Run the offline suites from the repository root. For a subset, add part of a suite name such as `rc4`. Close other workloads before timing-sensitive tests. The live model and Studio registration checks are separate.

~~~powershell
& $studioPython -I -B tests/run_all.py
~~~

[Portable checks](../.github/workflows/portable.yml) run the release verifier and four standard-library tests on pushes and pull requests when the workflow is present. Run them locally with `python -I -B tests/portable_checks.py` and `python -I -B tests/verify_release.py`. The Windows workflows still require a manual start. They cover browser, CAD, installer and integration paths that the fast job omits.

For a publication, stage only reviewed files. Run `& $studioPython -I -B tests/verify_release.py --refresh-from-index`, review and stage `SHA256SUMS`, then rerun the verifier without the flag. Verify the exported archive and compare the remote commit and tree after an authorized push. [Test evidence](../evidence/README.md)

Expect successful Chromium viewport and dynamic reply tests, a document and CAD continuity pass, a measured lid height of 5.2 mm and a newly generated 60 × 40 × 4 mm plate in STEP and STL. Exports can vary in bytes across CAD versions. Validate the geometry before accepting any changed reference hashes.

The learning check runs against temporary records. It should report successful recall, isolation, browser checks and CAD invalidation. The last command reports whether private migration manifests exist. **Private packs present False** is expected for a public clone. Do not use a migration script to register a new assistant.

## 4. Register once on a fresh instance

Start Unsloth Studio, load the model, and check that no Glimmer Workshop favorite or connector exists. Unsloth Studio must respond on `http://127.0.0.1:8888`. The helper uses `http://127.0.0.1:18871/mcp`. A listener on 18871 before initial registration can indicate an existing helper. Identify it before continuing. Do not terminate an unrelated process.

~~~powershell
Get-NetTCPConnection -State Listen | Where-Object { $_.LocalPort -in 8888,18871 } | Select-Object LocalAddress,LocalPort,OwningProcess
New-Item -ItemType Directory -Force -Path outputs/Glimmer-Studio/Inbox,outputs/Glimmer-Studio/Results | Out-Null
& $studioPython -I -B work/studio_admin.py inventory
~~~

Compare the profile to section 2 before proceeding. Inventory saves the first baseline in `work/studio-install/baseline.json`. Later inventory runs leave it alone. If this is the wrong profile, preserve any existing records and diagnose before continuing. Never run a second checkout against a registered instance.

~~~powershell
& $studioPython -I -B work/studio_admin.py connect
& $studioPython -I -B work/studio_admin.py setup
& $studioPython -I -B outputs/Glimmer-Studio/health.py
& $studioPython -I -B work/workshop_inventory.py
& $studioPython -I -B outputs/Glimmer-Studio/preferences.py
~~~

1. `connect` creates a Windows-protected local credential, starts the helper, checks anonymous access is rejected, tests Unsloth Studio discovery, registers one connector and refreshes the tools. The connector ID is stored in `work/studio-install/server.json`.
2. `setup` reads [defaults.json](../outputs/Glimmer-Studio/defaults.json) and [Instructions.txt](../outputs/Glimmer-Studio/Instructions.txt), binds the local server ID, creates one favorite and saves `character.json` alongside `server.json`. It also writes a private `Workshop assistant.json` export in the Workshop directory. The empty connector list in the public template is intentional.
3. Health checks the connector identity, enabled tool names, helper identity, assistant selection, local dependencies and seven reference hashes. Inventory should show one Workshop favorite, one enabled Workshop connector, 27 distinct tools in classic mode (22 in [compact mode](OWNER-UPGRADE.md#compact-tools)) and the same resident profile. Other unrelated assistants may exist. The card has eight starters. Preferences displays the live switches.

If the connector was created but the card was not, inspect both the Unsloth Studio UI and the local records before retrying. A saved connector with no card can proceed to `setup` after its identity is verified. If the UI and stored IDs disagree, follow [recovery](OPERATIONS.md). Do not delete the credential or run setup repeatedly.

## 5. Verify real use

[Project memory](LEARNING.md) is built into Workshop. Pi is an optional local advisor with separate installation instructions. No Pi dependency is required for registration.

Open **More → Assistants → Glimmer Workshop** and start a new chat. Test these prompts one at a time. Review the tool calls and inspect returned evidence.

| Prompt | Acceptance check |
| --- | --- |
| “Remember for TrayDemo that the lid gap is 0.62 mm per side. Use key lid_gap.” | Use an unused practice project. Check the verified save, then ask for the value in a fresh chat. Forget the practice key and confirm it is absent. This creates local data. |
| “Measure the original tray lid in Z and compare it to the saved assembly height and side clearance.” | inspect_cad and the saved design report support 5.2 mm, 25 mm and 0.35 mm per side. |
| “Map Inbox/RateDemo and stage a copy without edits. Test the page and give me the verified path.” | First copy the [fixture](../fixtures/RateDemo) into the Inbox as a folder. Inspect the new Results folder and the 360, 390 and 1280 pixel viewport results. |
| “Resume RateDemo and tell me which copy passed.” | In a fresh chat the returned folder and test evidence match the prior result. |
| “Use the browser to open https://books.toscrape.com/ and follow Tipping the Velvet.” | Optional public request. Check the returned product URL and navigation events. A failed request should report its cause. |

The [operations guide](OPERATIONS.md) covers the file picker, settings, recovery, optional live trials, model switches and separate research launchers. No additional public MCP service is needed for these Workshop tools.
