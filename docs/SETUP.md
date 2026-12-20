# Setup and recovery

These instructions describe the Windows research build. The original installation was exercised end to end. The public checkout was tested separately with the existing Windows Python and browser dependencies. Registering a brand-new Studio installation from the published adapter is still an integration test to run on a disposable system.

## 1. Prepare an isolated checkout

Keep the repository in a private, writable local directory. Keep `work` beside `outputs`. Some files are checked by byte-level SHA-256, so preserve line endings. Git attributes disable text normalization. Never use a checkout under a different person's account as your Workshop. Back up local settings and current model parameters privately before changing an installation.

The tested environment used Unsloth Studio Desktop on Windows, a Python 3.13.18 Studio interpreter, Node in `C:\Program Files\nodejs`, Playwright 1.66.1 and a separate Python 3.12 CAD environment. The Studio API helper uses private functions in `unsloth_cli.commands.start`. Confirm those interfaces before using a different release. The original pre-update Studio executable reported 0.1.937-beta. The backend later updated, so this is not a complete dependency lock.

From the repository root in PowerShell, set the interpreter and check imports.

```powershell
$studioPython = Join-Path $env:USERPROFILE '.unsloth\studio\unsloth_studio\Scripts\python.exe'
& $studioPython -I -B -c "from mcp.server.mcpserver import MCPServer; import win32crypt,requests,psutil,lxml,pymupdf,ddgs,urllib3,certifi,uvicorn; from unsloth_cli.commands import start"
& $studioPython -I -B tests/check.py
```

Observed libraries included mcp 2.4.0, lxml 6.2.1, PyMuPDF 1.27.2.3, ddgs 9.14.4, urllib3 2.8.1, requests 2.34.2, pywin32 312, psutil 7.2.2, certifi 2026.11.20 and uvicorn 0.52.1. The document fixture generator needs python-docx 1.2.0. Treat these as observations. Avoid upgrading a working Studio environment in place to match them.

## 2. Install optional test and CAD dependencies

The full health check expects both. These commands download dependencies. Review packages in a clean environment first. The included CAD requirements describe the tested environment and may include transitive dependencies.

```powershell
npm.cmd install --prefix work/tools --ignore-scripts
& .\work\tools\node_modules\.bin\playwright.cmd install chromium
& $studioPython -I -B tests/check.py --browser
& $studioPython -I -B work/continuity/probe.py

py -3.12 -m venv work/cad-env
& .\work\cad-env\Scripts\python.exe -m pip install --only-binary=:all: -r outputs/Glimmer-Lab/cad-requirements.txt
& .\work\cad-env\Scripts\python.exe -I -B outputs/Glimmer-Lab/cad.py inspect outputs/Bracket/part.stl
& $studioPython -I -B work/continuity/probe.py full
```

The browser package uses the version recorded in [package.json](../work/tools/package.json). The browser tests isolate fixture content and do not require a web account. A fresh CAD export can differ in bytes across builds. Inspect units, bounds, validity and tolerances before updating reference hashes.

## 3. Register only on a fresh Studio instance

Skip this section if the assistant is already registered. The helper binds to loopback port 18871 and expects Studio on 8888. Leave existing registrations alone. Avoid running two copies. Start Studio, load the selected local model, and keep other agent tasks idle. Do not run with Python optimization flags because the research adapters use assertions.

```powershell
New-Item -ItemType Directory -Force outputs/Glimmer-Studio/Inbox,outputs/Glimmer-Studio/Results | Out-Null
& $studioPython -I -B work/studio_admin.py inventory
```

Check the reported model and existing connectors in Studio. Stop here if Glimmer Workshop already exists, the loopback port belongs to another process, or the Studio API is incompatible. Run each of the following separately and stop on the first failure.

```powershell
& $studioPython -I -B work/studio_admin.py connect
& $studioPython -I -B work/studio_admin.py setup
& $studioPython -I -B outputs/Glimmer-Studio/health.py
& $studioPython -I -B work/workshop_inventory.py
```

The first command creates a Windows user-protected local key and registers the helper. The second creates a favorite from the current instructions and defaults, with the new server ID inserted locally. The empty server list in defaults.json is intentional. No API credentials belong in that file. The private state and baseline are created in `work/studio-install`. Keep that folder and the locally exported assistant card outside version control. The inventory baseline records selected runtime fields and connector IDs. It cannot restore a Studio database.

Expect one Workshop connector, 20 distinct tools, one Workshop assistant and eight starters. Open a fresh chat. Try “Inspect the original bracket and show the measured dimensions.” For a code exercise copy the [RateDemo fixture](../fixtures/RateDemo) into Inbox and follow the [daily guide](../outputs/Glimmer-Studio/Start%20here.md). Test document generation uses temporary files and leaves the real Inbox alone.

## 4. Ongoing operation and recovery

- The Windows launchers in [Glimmer-Studio](../outputs/Glimmer-Studio) start, check, disable or enable the registered helper. Review tool requests in Studio. A connector can be offered to other chats. Use a trusted local model and avoid sensitive material in Inbox.
- To stop the helper use **Disable Workshop.cmd** while Studio is open and idle. To recover a known installation use **Enable Workshop.cmd**, followed by **Check Workshop.cmd**. If the helper identity, source hashes or saved connector records differ, inspect the mismatch before making changes.
- Preserve Inbox, Results, the private registration directory and a private Studio backup before replacing files. Restore code and matching local state as a set on the same Windows account. Recheck assistant instructions, tool list and model profile. Do not publish the backup or copy a protected key to a different account.
- On the original PC the Recovery launchers depend on private snapshots. The public adapters check for matching local backups. Use the --check option on work/restore/deploy.py to check for the snapshot manifests. A fresh checkout uses the registration instructions above. Git can recover public code, but cannot reconstruct those private snapshots or project files.
- The OpenCode launchers outside the Workshop require the separate CLI, a known working local model, `GLIMMER_MODEL` pointing to the GGUF and optionally `GLIMMER_AGENT_BIN` pointing to the directory containing opencode.cmd. They can reload the shared model. Review [methodology](METHODOLOGY.md) first.
