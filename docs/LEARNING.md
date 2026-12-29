# Memory, learning and optional Pi advice

Choose the record that fits what you want Glimmer to remember.

| What to keep | Where it goes | How to change it |
| --- | --- | --- |
| A correction for one project | `project_memory` with a project name | Save under the same key to replace it. List or forget keys by project. |
| A preference shared across projects | [Personal memory](#personal-preferences) on current source | Specify personal scope when saving, recalling or deleting. |
| Stable project conventions | [Project notes template](../outputs/Glimmer-Studio/Project%20notes%20template.md) copied to `Inbox/YourProject/WORKSHOP.md` | Edit that file. |
| Decisions, blockers and next steps | `save_handoff` in Results | Save a new handoff. Resume the named project in a fresh chat. |
| Lessons from test runs and repairs | [Automatic learning](RC4.md#gets-better-with-use) | Open **Learning.cmd** to review entries, delete them or switch it off. |

## Personal preferences

Use Workshop as the preferred place for equipment facts shared across projects. Recall them explicitly. Studio memory stays separate and can hold conflicting information. Try “Remember across all projects that my printer is an Example MK2. Use the key printer.” In a new chat ask “What printer did I save in personal memory?” To remove it, ask “Forget my personal printer key.” Verify the list afterward.

Use `scope="personal"` and omit `project`. A project preference of the same name is independent. Shared facts are stored locally in `outputs/Glimmer-Studio/Memory/about-me.json` as **plain text**. Keep secrets out. There is no automatic migration or background chat import. The assistant is instructed to write or forget only on explicit request. The tool has no separate confirmation dialog. [Tests and limitations](OWNER-UPGRADE.md#personal-memory)

## Try a project preference

Choose an unused practice project. Replace TrayDemo in every step if that name already holds real preferences.

1. “Remember for TrayDemo that the lid gap is 0.62 mm per side. Use key lid_gap.”
2. “Correction for TrayDemo. Remember 0.58 mm per side instead under lid_gap.”
3. In a fresh chat, “Resume TrayDemo. What lid gap did I save?”
4. “List my saved keys for TrayDemo.” Then “Forget lid_gap for TrayDemo.”

A verified correction replaces the value for that key. Name the project consistently. Keys and project names are case-insensitive. Use separate names for unrelated projects. Keys support up to 60 simple characters. A preference is one non-sensitive line of up to 420 characters. Prefer short facts with explicit units. Save work history separately with save_handoff. The current request takes precedence.

### What is automatic

- **Learned repairs.** A tested fix may still be suggested after a README-only change. The command plan, failure, target and other tracked text must match. Recheck requirements and rerun the tests. [Matching rules](PROJECT-RELIABILITY.md#search-learning-and-source-material)
- **Project preferences.** resume_project and project_map include relevant notes. Recall with a query ranks saved keys and values by overlapping terms and recency. An exact key lookup avoids ranking. Six notes are surfaced at a time. Listing shows twelve keys per page. No vector database is required.
- **Regression examples.** When a project has matching verified builds, recall can suggest up to two earlier numeric browser checks including actions, input values, expected output and report path. It considers up to five recent tracked code copies and the latest four eligible reports per copy. A later failing check in that search suppresses a matching older pass. It skips sensitive-looking fields and arbitrary text. These filters apply to suggestions only. Free-text browser tests continue to work. Ask to pause or resume test suggestions for a named project. Rerun a relevant check on the current copy before claiming success.
- **CAD settings.** The latest matching CAD build can supply numeric settings, hole or operation counts and the report path. Recall checks the recorded manifest and geometry hashes. A modified build loses this hint. The parameters describe a historical design. Measure the current part and validate fit separately.

### Where information lives

Each project has a plain-text JSON file under **outputs/Glimmer-Studio/Memory** named by a hash of the normalized project name. Keep this directory private. Restore damaged records from your backup. Forgetting a key removes its live entry. Earlier chats, handoffs, receipts, indexes and backups can still contain the value. CAD and test suggestions come from existing reports. A new measurement or test is needed for a new revision.

## Optional Pi path

On the tested PC, **Pi project advice.cmd** is in the Workshop folder. It asks for an exact project name and question. It supplies selected project facts to the same locally loaded Glimmer through Unsloth Studio. It does not get a full transcript or an arbitrary workspace. It runs once in a temporary directory with a temporary provider definition, no persistent Pi session, no built-in tools, no MCP, and offline catalog behavior. The local endpoint still runs inference. The credential is passed to the trusted Pi child through its environment. The memory hook checks the provider, local base URL and model before supplying context. Do not enable unreviewed extensions in a process with credentials.

For a separate Windows installation complete [Workshop setup](SETUP.md) first. The tested optional package was @earendil-works/pi-coding-agent 1.10.0. In the repository root, use the following command if you want the Pi advisor.

~~~powershell
npm.cmd install --prefix work/pi-harness --ignore-scripts --save-exact @earendil-works/pi-coding-agent@1.10.0
& '.\outputs\Glimmer-Studio\Pi project advice.cmd'
~~~

See the [Pi extension documentation](https://github.com/earendil-works/pi/blob/main/packages/coding-agent/docs/extensions.md). The installed 1.10.0 hook uses before_agent_start. The [launcher](../outputs/Glimmer-Studio/pi_advice.py) and [extension](../outputs/Glimmer-Studio/pi-memory.mjs) were tested using the already installed package. No new package download was required on the reference machine. Pi remains optional. No global config, provider or update was installed.

## Earlier project memory experiment

The [results](../evidence/learning.json) include two complete rounds and one interrupted round. Each complete round used four synthetic cases, two access paths and two evidence conditions. Three questions required a fact saved before three newer handoffs. One deliberately asked an unrelated project for an unknown value. The saved gap was corrected before recall. Each condition got the same question. Order reversed on alternating cases. The control supplied the two latest handoffs as in earlier resume behavior. The treatment added the scoped memory. The test intentionally withheld the older fact from the two recent handoffs. It measures whether the added record helps recover it. It does not establish superiority over searching all old files, general intelligence, or reliable reuse on every real project.

| Final condition | Right fact or correct abstention | Exact format | Median seconds |
| --- | --- | --- | --- |
| Unsloth Studio with recent handoffs | 1/4 | 1/4 | 3.50 |
| Unsloth Studio plus memory | 4/4 | 3/4 | 4.52 |
| Pi with recent handoffs | 1/4 | 1/4 | 4.21 |
| Pi plus memory | 4/4 | 4/4 | 7.19 |

Unsloth Studio added “mm” once when the requested format was a bare number. The initial round missed pack count on both memory paths, scoring 3/4 on factual content each. A compact record removed timestamps and clarified key/value meaning. A subsequent run stopped at a fixture assertion that scanned filenames for the expected number. The final run checked the actual handoff bodies and normalized filenames. The same four cases were reused. Changes, timing variation and small sample size prevent attributing the improvement to a specific fix. These timings include helper startup for Pi. It used thinking off while the direct Unsloth Studio API used medium. The controlled test supplied context explicitly, independent of the production routing prompt.

**Recommendation.** Keep Unsloth Studio as the everyday path. Both memory variants recovered all three facts in the final round. Pi added startup time and a second way to ask the same model. There is no demonstrated improvement to the underlying model from Pi itself.

Seven separate fresh Unsloth Studio API requests with the installed system prompt and registered tool inventory passed save, correction, recall, resume, project isolation, forget and post-forget lookup. The original workstation needed the memory argument because of its older admin script. The published test command includes that argument. Its temporary practice record was removed from active memory. The real Pi launcher returned UNKNOWN on an empty practice project. No personal project data was used for these comparisons.

## Reproduce the earlier experiment

Run from the repository root with the Unsloth Studio interpreter defined in [manual setup](MANUAL.md). The first command uses synthetic temporary project files, real Chromium and CAD. The second checks for private recovery packs. The last two are optional live evaluations with model time and local writes. Use a new run suffix for each comparison. The Pi comparison requires the optional Pi installation.

~~~powershell
& $studioPython -I -B work/learning/check.py full
& $studioPython -I -B work/learning/deploy.py --check
& $studioPython -I -B work/learning/compare.py -review01
& $studioPython -I -B work/learning/trials.py memory
~~~

The [comparison](../work/learning/compare.py) saves its local results under work/learning/comparison followed by the supplied suffix and .json. The [fresh-chat runner](../work/learning/trials.py) uses a randomized practice project and moves its test record into work/learning/trials when finished. Keep those raw logs private. Confirm every printed verification is true and inspect the answers before scoring a new run.

The original 20-to-21-tool migration preserved 102 Inbox and Results files and was reversed and repeated. Its private recovery packs apply only to those builds. For current installations use [the matching restore procedure](OPERATIONS.md#safe-upgrades-and-rollback). A fresh-machine Pi install and long-term durability remain untested.

## Synthetic examples

Collection is **off by default**. The [local recorder](../outputs/Glimmer-Studio/training_examples.py) runs one generated CSV packing or part clearance problem through Workshop tools in a temporary workspace. It compares the result with independent arithmetic. It uses scripted calls and never reads chat history, owner projects or benchmark tasks. It cannot train a model or upload records.

From PowerShell at the source root, run the following command to review one demonstration.

~~~powershell
& "$HOME\.unsloth\studio\unsloth_studio\Scripts\python.exe" -I -B outputs/Glimmer-Studio/training_examples.py --collect
~~~

Check the question, tool arguments, verified result fields and final answer. Press Enter to discard or type **SAVE** for one local JSONL file in `outputs/Glimmer-Studio/Training examples`. Delete that file to remove it. Each invocation needs a fresh opt-in. The folder is ignored by Git. Keep demonstrations separate from evaluation.
