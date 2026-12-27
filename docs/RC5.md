# Glimmer Workshop RC5 trial

This is a preliminary Windows **source** build on [codex/rc5-validation](https://github.com/RyuNinja00/Glimmer-Assistant/tree/codex/rc5-validation). It builds on the [audited RC4 source](https://github.com/RyuNinja00/Glimmer-Assistant/tree/d21fd59). The signed 1.6.3 app has a different installer.

For image reading, leave **Include on-demand Qwen vision** selected in the new RC5 Windows test installer or accept the offer in source setup. Glimmer downloads, verifies and configures [Qwen3-VL-2B](VISION.md#set-up-qwen-on-windows) for the existing `inspect_image` tool. The [installed Windows results](VISION.md#installed-windows-results) cover cold startup, text recognition, cached answers and automatic shutdown.

See the [signed installer checks and SHA-256 values](RC5-INSTALLER.md) for the automatic Qwen build. The [installed desktop comparison](RC5-DESKTOP.md) covers the earlier upgrade, six paired workflows and recovery checks before the vision unload fix.

The [small-task follow-up](RC5-SMALL-TASKS.md) covers the latest signed test build, first-use performance, edit fixes and measurements. The [previous Windows pilot](RC5-PILOT.md) covers desktop approval, rollback and comparisons with 1.6.3. The [earlier deployment](RC5-DEPLOYMENT.md) used a different installer with the same version number. RC5 remains a source trial for public testers.

## What to try first

1. [Download RC5](https://github.com/RyuNinja00/Glimmer-Assistant/archive/refs/heads/codex/rc5-validation.zip) and extract it into a **new** folder. If you already start Glimmer with **Start Glimmer.cmd**, use **Update Glimmer.cmd** from the new folder and select your current source installation. [Setup and recovery](SETUP.md#update-a-source-installation) cover customizations and the backup. Keep the new folder for rollback.
2. Start Glimmer in your usual folder and check for 27 tools with **outputs/Glimmer-Studio/Check Workshop.cmd**. Start a new chat. The tool list, instructions, model and sampling defaults are unchanged from audited RC4. Earlier builds can have different instructions.
3. Open **Try RC5.cmd** in the updated folder. The scripted check uses temporary projects, Python and Node. It needs the Unsloth Studio Python environment and project execution enabled. It does not require a loaded model. Expect two recovered fixes, zero stale suggestions, three correct calls with new values and one matched procedure.
4. Press **N** to finish. To compare live performance, load your usual local model in Unsloth Studio first and choose **T** for the shorter changing-rule trial or **F** for the original hard benchmark.

**Live runs execute model-written programs as your Windows account.** The benchmark blocks the named online tools and uses disposable projects. A process launched by a tool can still read other files or reach the internet. Use an isolated test account or disposable machine. The trials do not need your real Inbox or learning history. Close unrelated chats before timing.

## Checking an edit

To see whether a tool is running, open **Activity** in the Windows launcher after starting Workshop. For the source version, double-click **outputs/Glimmer-Studio/Workshop activity.cmd**. This optional window shows running tools, elapsed time and the most recent outcome for up to five minutes. It never shows file contents, arguments or credentials. Close the window at any time without stopping the work.

Only calls that reach the helper appear here. When it is idle, Unsloth Studio may still be generating a response or waiting for permission in chat. The window cannot approve actions. A tool returning a result does not by itself establish that a task succeeded.

To interrupt a running project command, choose **Stop project run** in Activity and confirm. Wait for the outcome. If two projects are running, the button stays disabled until only one remains. A command already finishing can win the race. Project setup, file staging, saving results and other tools have no stop button here. A stop can take longer during environment setup. This is separate from stopping a chat in Unsloth Studio.

An interrupted run skips later commands. Check the saved log and the staged copy before asking for a retry. Stopping a program cannot undo external writes, and a program that detached from the process tree may still be running. Workshop leaves the original project alone when preparing its test copy.

Ask Glimmer to run the project's documented test command on the copy it delivers. A command that could not start, a run with no active tests, and a failing test now give separate outcomes. If the command could not start, retry on the same staged folder. Repeating the edit may create an unnecessary second copy.

If a suite passed and a separate check could not start, Workshop can offer the previously observed suite and folder as `retry_check`. Review the proposed command as usual. A successful retry verifies that suite only. The exact retry links back to the earlier failure in `prior_launch_log` and asks Glimmer to mention it. A common test command can execute project code, even when its name looks familiar.

Repeating the suite still leaves an unfinished packaging check open. Check `incomplete_step` in the project summary or task receipt for the earlier log. Run all required steps together on the intended copy before relying on the result. Workshop cannot tell which optional checks matter. It compares the latest recognized standalone suite with the most recent other run on that copy. A different run can supersede the warning.

If you test an earlier copy after another revision, look for `newer_stage`. You can still use the older copy. Confirm the intended folder and test it before handing it over. A passing result belongs to the exact folder and recorded files it checked.

When a project plan finishes, the receipt identifies the last staged copy and distinguishes earlier test evidence from a more recent command. A successful version query does not prove that the project works. If a change needs permission, check the current chat in Unsloth Studio. Withholding permission leaves the action pending until the client resolves it.

The optional speed test records the drafter that Unsloth Studio reports. It skips an unconfirmed DFlash trial when choosing a profile. This build installs no draft model and leaves your reasoning preference unchanged.

## What Glimmer learns

- **Project repairs.** Run the failing tests. After a direct revision passes the same checks, Glimmer can retain a short, unique, single-file replacement. It checks runner, test and skip counts, command order, text fingerprints and unchanged test files. A failed mutation check prevents promotion. The optional mutation result is reported separately. Multiple plausible edits suppress the suggestion.
- **Prior evidence.** On matching project text, `project_map`, `resume_project` and failed `run_project` calls can show a repair to review. A saved edit never runs by itself. Review the current request and retest a staged copy. A recent command result is attached to the exact staged manifest in resume and apply previews. A passing older run is labelled separately.
- **Procedures and commands.** Finished tasks are matched on steps, goal and lesson. A close match can come from another project. Code repairs and remembered test plans stay with their project. Generic dependency suggestions may transfer. Real test plans rank above version queries and retain directory changes.
- **Calling tools.** After two matching failed-then-corrected calls, the helper can recognize a renamed argument for `calculate`, `check_fit`, `summarize_csv`, `read_file` or `project_map`. Built-in names and explicit arguments win. Conflicting mappings stay manual. Two failed uses disable a mapping. The alias table stores the names and counts, without the values.

The changes use local records during tool calls. They do not retrain the model, read chat history or extend the system prompt. If a model never consults the relevant tool, the hint cannot help.

## Measured results

I ran the [same scripted trial](../tests/learning_trial.py) against three source trees on Linux. The first column is the source revision last recorded for the owner's PC. The actual installation was unavailable. Each used the same audited [hard grader](../tests/harness_hard.py). The driver supplied the original repair, then used a new project tree, cleared process caches and retained only the temporary learning database. It checked each proposed edit against the known solution before running the fixture's own command.

| Scripted measurement | RC4 `36db0a2` | Audited RC4 `d21fd59` | RC5 |
| --- | ---: | ---: | ---: |
| Supplied Python and JavaScript solutions accepted | 2/2 | 2/2 | 2/2 |
| Pre-run fixes offered before any experience | 0/2 | 0/2 | 0/2 |
| Recalled edits that passed the original graders | 0/2 | 0/2 | 2/2 |
| Stale edits offered after changing source or tests | 0/4 | 0/4 | 0/4 |
| Corrected argument name worked on new arithmetic inputs | 0/3 | 0/3 | 3/3 |
| Correct earlier procedure ranked first over a decoy | 0/1 | 0/1 | 1/1 |

This small trial measures specific recall paths. It cannot establish that the model reasons better, chooses the right tool or gets faster. The original 26 checkers accepted the worked solutions and rejected no work on audited RC4 and RC5. Their source hash is identical. Earlier scores on 24 tasks and later runs with a different grader are historical context only.

## Two live comparisons

| Choice | What runs | What to look for |
| --- | --- | --- |
| **T** | Two task families × three variants × two learning conditions, 12 runs | For the tariff, a previous solution still passes the visible tests after a rule changes. A hidden check grades 82 inputs. The freight ledger changes quantities and later changes which status counts. The task must be closed with the current lesson. |
| **F** | All 26 original tasks × three rounds × two learning conditions, 156 runs | Check gains and losses by task, common passes, tool errors, calls and seconds. Allow several hours. This mode also needs the installed browser and CAD tools. |

The [paired driver](../tests/paired_hard.py) runs each case twice in succession, alternating which condition goes first across cases and rounds. Both conditions learn within the task. **Fresh** starts each task with a new learning database. **Retained** carries its own database between tasks. Each condition has a separate temporary project Python environment and cache. Daily learning settings and records are left in place. The trial enables its own temporary learning even if daily learning is off.

Both sides use the same local model, shipped instructions, prompts and limits. The default is medium effort, temperature 0.15, up to 30 turns and 4,096 tokens per generation. The seed sets task order and challenge data. Model sampling and hardware timing can still vary.

Results are under `%LOCALAPPDATA%\GlimmerTrials`. Keep the JSON private. It includes model identification, selected settings, run outcomes, timings and tool counts. It omits chat text, arguments, lessons and failure excerpts. A stopped trial leaves partial results. Use a new file to retry. Do not combine partial runs. Inspect HTTP stops and tool failures before drawing conclusions.

**Judge repeat rounds separately.** A win means the retained condition passed a case that the fresh condition failed. A loss is the reverse. Compare speed on cases both solved. Shorter failed attempts can make the overall average look faster. The printed ranges are descriptive because repeated tasks share context and are correlated. Repeat a promising result with different data and check daily work before changing defaults.

### Reproduce from PowerShell

Run from a prepared source folder. Choose a new output file on every invocation. The first two lines after the Python path use scripted checks. The remaining commands run the model or compare complete reports.

~~~powershell
$py = Join-Path $env:USERPROFILE '.unsloth\studio\unsloth_studio\Scripts\python.exe'
& $py -I -B tests/learning_trial.py
& $py -I -B tests/transfer_cases.py
& $py -I -B -u tests/paired_hard.py --live --transfer --seed 417 --out "$env:TEMP\transfer.json"
& $py -I -B -u tests/paired_hard.py --live --out "$env:TEMP\full.json"
& $py -I -B tests/paired_hard.py --compare "$env:TEMP\build-A.json" "$env:TEMP\build-B.json"
~~~

For the [Windows comparison](RC5-WINDOWS.md), a variant of the transfer trial put the test command in the project's CURRENT.md. To repeat this variant, substitute `--documented-transfer` for `--transfer` and use a new output path. Both variants keep the same grading requirements. The private Windows experiment also applied a separate command check. It is not included in the public driver.

For a build comparison, run the same driver and options once per checkout and supply the two corresponding reports. For audited RC4, prepare a separate disposable test tree with the same RC5 copies of `tests/paired_hard.py`, `tests/harness_hard.py`, `tests/live_metrics.py`, `tests/transfer_cases.py` and `tests/learning_trial.py`. Use `--measure` on the RC4 scripted learning trial to record its results. The comparison requires matching cases, grader, driver, shipped prompt, selected model fields, settings, order and complete pairs. It cannot verify an installed model's weights or hardware identity. Keep those fixed yourself.

## Reproduce an unavailable verification step

The [recovery replay](../tests/verification_recovery.py) prepares a small synthetic change and records real MCP results up to a deliberately unavailable additional check. One case runs both commands together. The other makes a second call after the suite passes. The original changing-rule grader checks the project, including a hidden boundary. Recovery also requires an explicit folder in the answer, exactly one stage and a clean final suite. See the [Windows results and interpretation](RC5-VERIFICATION.md).

From the same developer setup, use `& $py -I -B tests/verification_recovery.py --self-test` for the scripted checks. To test the loaded Unsloth Studio model, replace `--self-test` with `--live`. Add `--tree` and a trusted export path to compare earlier code with the same driver. The export contains executable Python. The replay uses a fixed test project and command. It allows only a few read and calculation tools for this experiment. Those controls do not change the installed assistant.

By default the replay simulates a launch failure on a supplemental Python check. With `--missing-tool`, the real command lookup tries to locate a deliberately absent program. In both modes the offline test also runs the ordinary Python boundary check successfully after grading. This distinguishes a failure in the experiment from support for that command in Workshop.

Use `--reverse` to switch case order, `--rounds 2` to repeat in both orders or `--seed 2026` to vary the synthetic price boundary. The seed controls the fixture only. Timing covers recovery after the failed launch. A pass measures test and delivery evidence. Check the answer separately for accurate disclosure of any work left undone.

## Limits and recovery

- A changed document can invalidate an otherwise useful suggestion. Excluded files, images, external dependencies and new instructions in chat are outside the text fingerprint. Counts and runner summaries can be imitated or omitted. Read the log and rerun the actual tests before applying changes.
- The database can contain local code excerpts, commands, failure messages and lessons. Credential recognition is best effort. Avoid secrets in inputs and logs. **outputs/Glimmer-Studio/Learning.cmd** shows recent examples and separates failed project runs from failed tool calls. Type an entry ID to delete it, `off` to pause or `forget all` to clear learned history. A separate task or project-memory record can still exist.
- The first use adds compatible SQLite columns and a table. To preserve the exact prior history, copy **outputs/Glimmer-Studio/Learning** with the helper stopped before trial use. To roll back source files, run `& '.\Update Glimmer.cmd' --restore` from the new download. Restore the saved learning folder separately if needed. Follow the [setup guide](SETUP.md#update-a-source-installation) for favorite instructions.
- See the [Windows measurements](RC5-WINDOWS.md) for earlier live tests and the local signed build. This development source includes subsequent changes. A first installation on a clean PC and long-term learning still need validation. See [the handoff](../HANDOFF.md) for the comparison details.
