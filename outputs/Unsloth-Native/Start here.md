> Historical record from the test workstation. References to local archives, results, private backups and installed paths describe that run. See the repository README for the current release.

# Glimmer inside Unsloth Studio

Use Unsloth Studio for conversations and project instructions. Keep Glimmer Desk for new files, staged code changes, browser checks and CAD builds. This is a read-only pilot for four existing STL examples. Nothing has been registered in your Unsloth Studio account.

## What works on this PC

| Need | Unsloth Studio capability found | What to use today |
| --- | --- | --- |
| Reusable guidance | Assistants can carry instructions, starters, generation preferences and MCP selection. Projects also have instructions and an MCP server list. | Use the supplied assistant or the project text. Using both duplicates the guidance. |
| Project knowledge | The running API exposes project file search, knowledge documents, linked folders and memory context. | Try a separate test project first. No Desk history, folders or notes were imported. Retrieval quality remains untested. |
| Repeatable workflows | Installed Unsloth Studio supports skills and explicit @ mentions. Its bundled documentation says an enabled mention can load instructions before generation, subject to approval. | Use assistant instructions for defaults. Reserve named skills for occasional procedures. |
| CAD evidence | The pilot runs the existing Lab inspector on bracket, plate, tray body or lid. It also reads the saved tray assembly checks. | Ask in everyday language. Only use the original examples. |
| Code, web and GitHub | This build includes code and web tools and a GitHub connector. | Keep Desk for tested staged edits and verification. No external account was connected and tool parity was not tested. |

## Optional setup on this computer

The two JSON files serve different purposes. Keep this directory, the sibling Glimmer-Lab and sample folders, and the existing CAD environment in place. The command paths are specific to this PC.

1. In local Unsloth Studio chat, open **MCP → Manage MCP servers**. Choose JSON import and supply **import.json** or paste its contents. Review the one local command. It launches Unsloth Studio’s Python with `-B -I` and `glimmer_cad.py`. Local commands run outside Unsloth Studio’s sandbox. Do this only in your local owner session. If local commands are disabled, leave the policy alone and keep using Desk.
2. Check the connector. Expect just **inspect_mesh** and **read_tray_checks**. Review its availability in **Settings → Connectors**. An enabled connector can be available across chats. Restrict your selections to the pilot, avoid unrelated chats with MCP enabled and disable it when finished.
3. In the **Assistants** import control, choose **Glimmer CAD.json**. In that assistant's tool settings, turn on MCP, choose the specific-server option and select only **glimmer-cad**. Save. Unsloth Studio assigns the connector ID on import, so the card ships with MCP off and an empty selection. Code and web tools are off in the card. Leave approvals on. If the import control is unavailable, paste **Project instructions.txt** into a new test project's instructions and select the connector there.
4. Start a new Glimmer chat. Check the composer’s MCP selection and any project restrictions. Ask “Compare my DryBox lid STL thickness in Z with the assembled tray height in the saved report.” Look for both tool calls and **5.2 mm** versus **25 mm**. If a tool is unavailable, check the selections before trusting a number. This last step is the outstanding native UI acceptance test.
5. Ask about a different STL. The assistant should direct you to **Glimmer Desk → Inspect CAD**. Renaming a file cannot add it. The connector checks saved hashes before reading the supported files. Do not replace the originals.

## Rollback and boundaries

To undo an optional setup, turn off MCP in the test chat, remove the test assistant and delete just the glimmer-cad connector. If you used a test project, clear its selection and instructions. No model reload or driver changes are needed. The connector exposes no edit, shell, arbitrary path, network or model management tool. The hash list detects changed inputs and inspector code. It does not protect against someone who can modify the connector itself.

## Evidence

See **Test results.md** for the design, measured results and limitations. The public [Unsloth overview](https://unsloth.ai/docs) describes tool calling and web search. The details above come from the installed Unsloth Studio package, its bundled MCP.md and SKILL_MENTIONS.md, the running API schema, the assistant and project definitions, and local tests. Public feature lists alone cannot establish what is enabled in this session.
