# Project memory and optional Pi advice

**This page covers preferences you ask Glimmer to remember.** RC4 also learns by itself from tool results, such as which test command works. That is separate. See [what it learns](RC4.md#gets-better-with-use) and open **Learning.cmd** to review or switch it off.

Use **Glimmer Workshop** in Unsloth Studio for everyday work. The project_memory tool is available through its existing connector. It remembers project preferences when asked and retrieves relevant history as work continues. Model weights and the 49,152-token inference profile are unchanged. Project memory involves no training service, unattended prompt rewrite or background chat import.

[Runtime release](https://github.com/RyuNinja00/Glimmer-Assistant/commit/4d803b803793b4a27d4fe4adcd419515ada1d84f) · [Development handoff](../HANDOFF.md) · [Evaluation method](METHODOLOGY.md) · [Recovery](OPERATIONS.md)

## Try it

Choose an unused practice project. Replace TrayDemo in every step if that name already holds real preferences.

1. “Remember for TrayDemo that the lid gap is 0.62 mm per side. Use key lid_gap.”
2. “Correction for TrayDemo. Remember 0.58 mm per side instead under lid_gap.”
3. In a fresh chat, “Resume TrayDemo. What lid gap did I save?”
4. “List my saved keys for TrayDemo.” Then “Forget lid_gap for TrayDemo.”

A verified correction replaces the value for that key. Name the project consistently. Keys and project names are case-insensitive. Use separate names for unrelated projects. Keys support up to 60 simple characters. A preference is one non-sensitive line of up to 420 characters. Prefer short facts with explicit units. Save work history separately with save_handoff. The current request takes precedence.

### Choose the right place for context

| What to carry forward | Where it goes | How to change it |
| --- | --- | --- |
| A preference or correction | project_memory for one named project | Reuse the same key, list it or forget it. Ask for the exact key after a correction. |
| Stable conventions for an Inbox project | [Project notes](../outputs/Glimmer-Studio/Project%20notes%20template.md) copied to WORKSHOP.md | Edit your working copy of the notes. |
| Decisions, blockers and next steps | A dated save_handoff entry in Results | Save a newer handoff. Keep the earlier record as history. |
| Geometry and browser evidence | Results files and verification reports | Run checks on the new copy. Historical evidence remains specific to the earlier files. |

### What is automatic

- **Project preferences.** resume_project and project_map include relevant notes. Recall with a query ranks saved keys and values by overlapping terms and recency. An exact key lookup avoids ranking. Six notes are surfaced at a time. Listing shows twelve keys per page. No vector database is required.
- **Regression examples.** When a project has matching verified builds, recall can suggest up to two earlier numeric browser checks including actions, input values, expected output and report path. It considers up to five recent tracked code copies and the latest four eligible reports per copy. A later failing check in that search suppresses a matching older pass. It skips sensitive-looking fields and arbitrary text. These filters apply to suggestions only. Free-text browser tests continue to work. Ask to pause or resume test suggestions for a named project. Rerun a relevant check on the current copy before claiming success.
- **CAD settings.** The latest matching CAD build can supply numeric settings, hole or operation counts and the report path. Recall checks the recorded manifest and geometry hashes. A modified build loses this hint. The parameters describe a historical design. Measure the current part and validate fit separately.

No automatic background run writes preferences. Only request changes you want to keep. The model is instructed to require an explicit request for edits. Unsloth Studio's approval behavior still applies. A prompt rule cannot guarantee that a model will always choose the correct tool. Review its response and the actual stored key on important corrections.

### Where information lives

The installation stores a JSON file per project under **outputs/Glimmer-Studio/Memory**. The filename is a hash of the normalized project name. The contents are plain text. Protect that directory like Inbox and Results. Keep it out of source control. The local store uses atomic replacement with a process lock. Use a single helper. A damaged record should be restored from private backup. Forgetting an entry removes that key from the live store. It leaves earlier chats, handoffs, receipts, other backups and facts inferred from those records intact. Automatic CAD and test suggestions are derived from existing reports. No personal memory is included in the release.

## Optional Pi path

On the tested PC, **Pi project advice.cmd** is in the Workshop folder. It asks for an exact project name and question. It supplies selected project facts to the same locally loaded Glimmer through Unsloth Studio. It does not get a full transcript or an arbitrary workspace. It runs once in a temporary directory with a temporary provider definition, no persistent Pi session, no built-in tools, no MCP, and offline catalog behavior. The local endpoint still runs inference. The credential is passed to the trusted Pi child through its environment. The memory hook checks the provider, local base URL and model before supplying context. Do not enable unreviewed extensions in a process with credentials.

For a separate Windows installation complete [Workshop setup](SETUP.md) first. The tested optional package was @earendil-works/pi-coding-agent 1.10.0. In the repository root, use the following command if you want the Pi advisor.

~~~powershell
npm.cmd install --prefix work/pi-harness --ignore-scripts --save-exact @earendil-works/pi-coding-agent@1.10.0
& '.\outputs\Glimmer-Studio\Pi project advice.cmd'
~~~

See the [Pi extension documentation](https://github.com/earendil-works/pi/blob/main/packages/coding-agent/docs/extensions.md). The installed 1.10.0 hook uses before_agent_start. The [launcher](../outputs/Glimmer-Studio/pi_advice.py) and [extension](../outputs/Glimmer-Studio/pi-memory.mjs) were tested using the already installed package. No new package download was required on the reference machine. Pi remains optional. No global config, provider or update was installed.

## Experiment and decision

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

## Reproduce and recover

Run from the repository root with the Unsloth Studio interpreter defined in [manual setup](MANUAL.md). The first command uses synthetic temporary project files, real Chromium and CAD. The second checks for private recovery packs. The last two are optional live evaluations with model time and local writes. Use a new run suffix for each comparison. The Pi comparison requires the optional Pi installation.

~~~powershell
& $studioPython -I -B work/learning/check.py full
& $studioPython -I -B work/learning/deploy.py --check
& $studioPython -I -B work/learning/compare.py -review01
& $studioPython -I -B work/learning/trials.py memory
~~~

The [comparison](../work/learning/compare.py) saves its local results under work/learning/comparison followed by the supplied suffix and .json. The [fresh-chat runner](../work/learning/trials.py) uses a randomized practice project and moves its test record into work/learning/trials when finished. Keep those raw logs private. Confirm every printed verification is true and inspect the answers before scoring a new run.

During the upgrade the installed helper switched from 20 to 21 tools, back to 20, then to 21. All 102 prior Inbox and Results files matched their saved hashes. The registered assistant, connector identity, eight starters and resident profile stayed in place. The [Recovery launchers](OPERATIONS.md#safe-upgrades-and-rollback) on the original PC switched those builds and do not work after an update to RC3 or later. Restoring the prior version removes the learning integration from the active helper and leaves the private Memory directory in place. A clone lacks those local packs. No fresh-machine Pi installation, long-term durability study, autonomous training, cross-project transfer or broad agent comparison was performed.
