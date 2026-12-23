# Glimmer Workshop 2.0.0-rc.3

December 22, 2026 · Source release on `main`. Stable signed download: 1.6.3.

RC2 could read, edit and package a project. It could not run the project's code, could not tell the model why a tool failed, and left every change in a separate folder. RC3 closes those gaps.

**No content limits, refusals or filters were added.** Both offered model downloads are the same Uncensored builds. Workshop search still requests SafeSearch off. The permission settings, starters, temperature and reasoning effort are unchanged. `tests/harness_rc3.py` checks this.

## What is new

| Ability | Tool | How it behaves |
| --- | --- | --- |
| Run code | `run_project` | Copies the project to a temporary folder, runs up to 12 commands there and returns exit codes and output. Files it creates are saved under `Results/Run-...`. |
| Use a change | `apply_project` | Previews, applies or undoes a tested copy. It backs up first and stops if the original changed in the meantime. |
| Finish long jobs | `track_task` | Saves a goal, steps, evidence and blockers on disk. Later tool results repeat the next step. `resume_project` returns the plan in a new chat. |
| Work on a GitHub project | `import_github` | Downloads a named public repository into Inbox. Nothing in it is run. |
| Edit whole projects | `revise_project` | Can also create, fully rewrite and delete files. |

The catalog grows from 23 to 27 tools. All earlier tools and parameters remain.

### Connect a real project folder

Double-click **Link project.cmd** in `outputs/Glimmer-Studio` and pick the folder. Glimmer gets a copy in Inbox. When you ask it to apply a change, the real folder is updated too, with line endings kept and a backup saved. Ask it to undo to go back. If you edit the real folder yourself, ask it to refresh. Only you can link a folder. The model has no tool for that.

## Bugs fixed

| Problem in RC2 and the development branch | Now |
| --- | --- |
| Most failures reached the model as only "Error executing tool" | The reason is included: syntax errors with file and line, unknown files with close names, missing parameters. Home folder names, local routes and credentials are removed. |
| One file with `password: string`, brackets in its name, a link, deep nesting or a non-UTF-8 encoding made the whole project unreadable | That file is named in the omission list and the rest works. Ordinary names with brackets, parentheses, symbols and other alphabets are supported. |
| Klipper `.cfg`, shell, PowerShell, Go, SQL, XML, SVG and many other text types were refused | Supported, plus names without an extension such as Makefile. |
| A credential in a file blocked the file, including false alarms on source code | The file is shown with the value replaced by `[redacted]`. The real value stays in the file and out of the index, diffs shown in chat and run output. |
| Every saving tool stopped at 500 Results folders | The limit is 5,000 and the message says what to do. |
| Whole numbers were rounded | Whole numbers stay exact. `factorial`, `gcd`, `lcm` and `comb` were added. |
| A plate refused holes near a straight edge because the corner radius was subtracted along every side | The check uses the distance to the real outline and still requires 1 mm of material. Square corners work. |
| An unrelated file with an existing syntax error blocked edits elsewhere | Unchanged files are not rechecked. A file that was already broken gives a warning. |
| Small models copy line numbers or lose indentation in edits | The edit still applies when exactly one place fits, and says so. |

Project limits rose from 120 to 400 text files, 32 to 120 images, 4 to 12 folder levels and 1.2 to 4 million characters.

New installations ask for 32,768 tokens of context instead of 16,384, and fall back to 16,384 if the model does not load. The model's published design keeps most layers on a short window, so the extra memory should be small. This has not been measured on a 12 GB card. Existing profiles are not changed.

## Things to know before using it

- **`run_project` runs real programs as your Windows user.** The temporary copy protects project files. Your environment variables and home folder location are withheld, a time limit stops everything the command started, and packages install into `work/run-env` rather than Unsloth Studio. It is not a security sandbox: a program can still reach the internet and files your account can reach. Unsloth Studio's tool approval applies. To turn it off, set `"enabled": "off"` in `outputs/Glimmer-Studio/Run settings.json`.
- **`apply_project` writes to your files.** The assistant is told to do this only when you ask. It is marked as a destructive tool so Unsloth Studio can ask you first.
- **Imported and linked code can contain instructions aimed at the assistant.** The prompt tells it to treat file contents as data. A small model can still be fooled, so read an approval request before accepting it.
- **Prompt size.** The instructions grew from 9,193 to about 10,000 characters and the tool list by about 3,000. That is roughly 1,000 tokens per chat, reused by prompt caching.

## Update an existing installation

**Source or customized installation.** Download this repository to a new folder, open Unsloth Studio, then double-click **Update Glimmer.cmd** and choose your current Glimmer folder. It checks the download, saves every replaced file in one `Backup-source-...zip`, leaves your settings, projects, memory and models alone, reconnects the tools and offers to update the saved favorite. Lines you added to the favorite's instructions are kept at the end. Files you had edited are listed. To go back, run `"Update Glimmer.cmd" --restore`.

**Windows app installation.** This needs a signed RC3 `Glimmer.exe`, which only the owner's signing key can produce. Build it with `work/windows/build.py` and follow [the release steps](HARNESS-V2.md#reproducing-the-checks).

## Tests

| Check | Result |
| --- | --- |
| `tests/harness_rc3.py` | 25 tests through a real MCP session: errors, awkward projects, credentials, the run and fix loop, process cleanup, apply, conflicts, undo, rollback, linked folders, import, saved plans, CAD outline and unchanged uncensored defaults |
| `tests/harness_hard.py --self-test` | 24 tasks. Every checker accepts a worked solution and rejects no work |
| `tests/source_update.py` | Update, edited files, interruption, restore and prompt merge |
| Every earlier offline suite | Passed, with real Chromium and the real CAD engine |
| Windows | @WINDOWS@ |

Tests that expected the old behavior were changed, not removed. Credential tests now prove the value never appears, where they used to expect a refusal. The old plate test rejected a hole with 7.75 mm of material around it and now uses one that is really too close.

### Not tested

- The Muse-Glimmer model has not used RC3 yet. The new tools are verified, the model's skill with them is not.
- Unsloth Studio's desktop chat, its approval prompts for the new tools and how long it waits for a slow tool. If long runs are cut off, use a shorter `timeout_seconds`.
- The favorite update against a live Unsloth Studio, 32K context on a 12 GB card, and a signed installer.

## Measure the model

Earlier benchmarks had eight easy tasks that nearly always passed, so they could not show progress. `tests/harness_hard.py` has 24 harder ones with hidden checks: failing tests, two-file bugs, Klipper edits, algorithms, slow code, migrations, resuming, undoing, admitting missing data and ignoring planted instructions.

~~~powershell
$studioPython = Join-Path $env:USERPROFILE '.unsloth\studio\unsloth_studio\Scripts\python.exe'
& $studioPython -I -B tests/harness_hard.py --repeat 3 --out medium.jsonl
& $studioPython -I -B tests/harness_hard.py --repeat 3 --effort high --out high.jsonl
& $studioPython -I -B tests/harness_hard.py --compare medium.jsonl high.jsonl
~~~

It uses temporary projects only and refuses online tools. Read the 95% range before trusting a difference. Unsloth recommends high effort for coding and agents, while the current profile uses medium. Let this decide.
