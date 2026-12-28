# Manual Windows setup and developer checks

**Most users can follow [the guided installation](SETUP.md) and skip this page.** This page covers the RC5 source on `main`. Use these commands to inspect individual steps, reproduce tests or install manually. Pick one registration path. If you already completed setup with Glimmer.exe or Install Glimmer.cmd, skip section 4. For testing a separate copy, use sections 1 and 3 only. The [handoff](../HANDOFF.md) records the current release and remaining work.

| Starting point | Action |
| --- | --- |
| Working Workshop on the original PC | Run **Start Glimmer.cmd** inside **outputs/Glimmer-Studio**, then **Check Workshop.cmd**. Open the existing favorite and start a fresh chat. Skip registration. |
| Manual install on a new PC or disposable Unsloth Studio installation | Follow sections 1–5 in order. Registration writes to the local Unsloth Studio instance. |
| An existing installation needs an update or recovery | Use the [update steps for your installation](SETUP.md#already-using-glimmer) or the [operations guide](OPERATIONS.md). The original PC has private rollback packs. A clone has public code and templates. |
| Review without installing | Read [the architecture](BACKGROUND.md), [capability changes](CAPABILITIES.md) and [test evidence](../evidence/README.md). Run the offline checks on a compatible Windows host. |

## Windows app build

For the graphical installer use a clean public checkout on Windows x64 with the .NET Framework 4.x C# compiler, Unsloth Studio Python and the prerequisites below. The [launcher](../work/windows/Glimmer.cs) embeds only files from the release checksum list plus the manifest. [Build code](../work/windows/build.py) checks the checkout first. The builder writes an unsigned executable under `work/launchcheck/build-2.0.0-rc.5.2`. See [candidate verification](HARNESS-V2.md#reproducing-the-checks) before signing. The [RC5.2 prerelease](https://github.com/RyuNinja00/Glimmer-Assistant/releases/tag/workshop-v2.0.0-rc.5.2) was built from [a297d18](https://github.com/RyuNinja00/Glimmer-Assistant/tree/a297d187182cea0fb7cc6312bd542a8ca78145f2) and signed after compilation. Later documentation and test changes affect the embedded manifest. Use that exact commit for payload comparisons. See [the handoff](../HANDOFF.md) for supported upgrade and rollback paths. Verify the published app against the [matching release hashes](RC5-VALIDATION.md#identify-rc52). A local rebuild can have a different hash.

~~~powershell
$studioPython = Join-Path $env:USERPROFILE '.unsloth\studio\unsloth_studio\Scripts\python.exe'
& $studioPython -I -B tests/registration.py
& $studioPython -I -B tests/windows_setup.py
& $studioPython -I -B work/windows/build.py --smoke
& $studioPython -I -B work/windows/build.py
~~~

The smoke test compiles a separate harness, renders the window offscreen, checks hardware suggestions, exercises extraction and retry and runs dependency setup from the embedded copy. It downloads packages as needed and skips model loading and registration. The final command builds the launchable `Glimmer.exe` in that build folder from the same files. Sign and verify the launcher before publishing it. If you distribute a ZIP, include the same verified executable. The [chat downloader](../work/windows_model.py) and [Qwen setup](../work/qwen_setup.py) pin model revisions, sizes and hashes. The weights are separate downloads.

For the guided source installation without these commands, see [Install RC5 from source](SETUP.md#install-rc5-from-source). Keep source and app installations separate.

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

The [observed environment](../evidence/workshop-environment.json) records the verified versions. The tested desktop executable was **0.1.939-beta**, the running API reported **2026.12.13**, Unsloth Studio Python was **3.13.18**, and the CAD interpreter was **3.12.10**. Earlier reports describe older versions. Unsloth Studio supplies its own Python packages and private API helpers. The observed versions describe one working machine. They are not a complete installer lock. Avoid replacing packages in a working Unsloth Studio environment to force a match.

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

Obtain a compatible GGUF file, then select and load its local entry in Unsloth Studio. The reference file was `Muse-Glimmer-1.5-30B-Uncensored-IQ3_XXS.gguf`. The repository does not contain model weights, a download credential or a verified GGUF checksum. The reference GPU was an RTX 4070 Ti with 12,282 MiB of VRAM.

| Setting | Daily profile |
| --- | --- |
| Model | Muse-Glimmer-1.5-30B-Uncensored-IQ3_XXS |
| Context and parallel slots | 49,152 tokens, one slot |
| GPU memory and layers | Manual, 53 GPU layers |
| KV cache | q8_0 |
| Speculative decoding | Auto |
| Vision and tensor parallelism | Disabled |
| CPU MoE layers | 0 |
| Assistant generation | Medium thinking effort, temperature 0.15 |
| Assistant tools | Native web search, URL fetch, code tools and Workshop MCP on. Native full-report Deep Research off. |
| Workshop SafeSearch | Off by default since RC2. Owner can choose on, moderate or off. |

The first seven rows describe the loaded model. The remaining rows are assistant and Workshop settings. Unsloth Studio registration does not load a model or enforce its context size. The [earlier baseline](../outputs/glimmer-baseline.md) and OpenCode launchers include different generation settings. The 8,128-token limit belongs to those launchers. The [64K research](../outputs/Glimmer-64K.md) covers an optional 65,536-token coding profile and extra long-prompt cost. Keep the daily profile for ordinary work. If changing profiles for a benchmark, record the original settings, leave other sessions idle and restore the original profile afterward. No driver, clock or BIOS changes are needed for this setup.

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

To run every offline suite at once and see one result for each, use `& $studioPython -I -B tests/run_all.py`. Add part of a name, such as `rc4`, to run only matching suites.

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
3. Health checks the connector identity, enabled tool names, helper identity, assistant selection, local dependencies and seven reference hashes. Inventory should show one Workshop favorite, one enabled Workshop connector, 27 distinct tools and the same resident profile. Other unrelated assistants may exist. The card has eight starters. Preferences displays the live switches.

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
