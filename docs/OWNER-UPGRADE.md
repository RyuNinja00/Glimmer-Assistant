# Glimmer Workshop owner upgrade

December 28, 2026 · Source baseline `8f9d879` · Runtime `7af78a1`

This update builds on the [project reliability changes](PROJECT-RELIABILITY.md). The owner approved six items covering public documentation, a smaller tool list, a private evaluation set, personal memory, GitHub review and installation with rollback. Source, evidence and instructions ship together. The [run record](../evidence/owner-upgrade.json) contains aggregate and synthetic results only.

## Personal memory

Try “Remember across all my projects that my printer is an Example MK2.” Later ask “Which printer do I use?” To review or remove a preference, ask “List my personal preference keys” or “Forget my personal printer preference.” A project note stays in its own project, even when the project is named About me.

The tool is `project_memory`. By default it requires a project name. For shared facts, omit the project and set `scope` to `personal`. The actions are `remember`, `list`, `recall` and `forget`. The same key replaces a previous value. Ask for a specific key or a short query. The model is instructed to write or forget only on explicit request. The tool trusts the caller on that judgment. This is a model instruction, without a separate confirmation dialog. There is no automatic migration, collection from chats, or copying of project preferences into personal memory.

Personal facts live in the installation's local `outputs/Glimmer-Studio/Memory/about-me.json`. Treat it as private plain text. For commercial or sensitive details consider who else can access the Windows account. Keep credentials out. The existing sensitive-value checks still apply. Forget removes the active key. Backups can contain older copies. Four disposable local model trials passed. They tested an explicit save, cross-project recall with a conflicting project note, deletion of one named preference, and a calculation with an explicit instruction to leave memory unchanged. Model judgment can still vary on other prompts.

## Compact tools

The tested compact profile advertises 22 tools. All 27 handlers still accept direct MCP calls. Existing clients that discover tools by name may need the classic list if they cannot issue an unlisted call.

| Earlier name | Compact call |
| --- | --- |
| `stage_code` | `revise_project` with `folder="new"` and one or more `{file,content}` edits |
| `patch_copy` | `revise_project` with the full file path in `folder` and one `{old,new}` edit. Optional line bounds still apply. |
| `find_handoffs` | `resume_project` with the project name and `handoffs_only=true` |
| `tray_report` | `inspect_cad` with `file="tray_report"` for the design values |
| `github_snapshot` | `import_github` with `snapshot=true` for public metadata without an import |

For a source installation, the mode is selected at helper startup. Disable Workshop while idle. Create or edit `work/studio-install/compact-tools.json` with `{"compact":true}` to use the smaller list or `{"compact":false}` to return to classic. Re-enable Workshop to refresh discovery. A fresh checkout without that private setting uses classic. The model, reasoning profile and context settings have not been changed.

### Comparison on the local model

The same eight synthetic tasks covered five prior regressions, a tray design lookup, a new two-file project and retrieval of a decision among unrelated project notes. They used a local IQ3_XXS model, 49,152 tokens, 53 GPU layers, automatic speculation, medium reasoning and temperature 0.15. The runs used temporary Studio profiles. They made no remote writes.

| Profile | Correct | Tool calls | Tool errors | Total seconds |
| --- | --- | --- | --- | --- |
| Original 27 tools at `8f9d879` | 8/8 | 24 | 0 | 153.2 |
| First compact instructions | 8/8 | 33 | 0 | 191.1 |
| Revised compact instructions | 8/8 | 21 | 0 | 144.4 |

The revised instructions direct a known project to its map and combine edits with tests when possible. The initial compact run came first, then classic, then the revised prompt. This is one small comparison with concurrent work and variable model choices. It supports keeping the revised profile. It cannot establish a general speedup. The estimated compact list uses about 3,124 tokens, within the 3,270 target. This estimate uses the local tool budget calculation. Actual 32,768-token inference was not tested.

## Public documentation

The reader can follow public reference paths discussing authentication, sessions and the DELETE method. It counts links skipped by the URL checks during provider searches. Existing private-address, credential, cart, checkout, account action and normal page redirect checks remain. The distinction relies on path and host patterns. Some legitimate pages may still be excluded.

The [Robots Exclusion Protocol](https://www.rfc-editor.org/rfc/rfc9309.html#section-2.3.1) distinguishes an unavailable policy from an unreachable server. The reader treats 4xx responses to the robots request as unavailable, stops on server failures, follows validated policy redirects and applies the most specific matching rule, favoring Allow in a tie. The website's own page may still deny access. An unusual sequence of more than five policy redirects led to a documentation host's explicit “Page not found” HTML. A narrow check recognizes that missing policy. Ordinary HTML substitutions and access denials remain errors.

A live temporary MCP session retrieved [Django](https://docs.djangoproject.com/en/5.2/topics/auth/default/), [Firebase](https://firebase.google.com/docs/auth), [SQLAlchemy](https://docs.sqlalchemy.org/en/20/orm/session.html) and [MDN](https://developer.mozilla.org/en-US/docs/Web/HTTP/Reference/Methods/DELETE). All four saved texts opened with `read_file`. This did not exercise provider ranking.

## GitHub review on Windows

Open [GitHub.cmd](../outputs/Glimmer-Studio/GitHub.cmd) in the Workshop folder. This is an interactive owner utility. The model has no remote write tool. Use Git for Windows and the GitHub CLI, signed in on your PC. Do not paste tokens into Glimmer. Private repository access uses your existing GitHub CLI account.

1. Use `clone` for a new local checkout, or `update` for a clean branch that can fast-forward. Select a trusted checkout with a single GitHub origin. An Inbox ZIP import has no Git history.
2. Use `branch` to create and switch to a new `glimmer/` branch. Use Link project.cmd to work on the local checkout in Workshop. Preview and approve any project apply separately.
3. Review the diff. Stage only the intended files in Git. Use `commit` to review the staged summary, confirm the local commit and verify the result.
4. Use `push` for one branch and one displayed commit. Every attempt requires a new Windows confirmation. Decline to cancel. No force push, direct main push or automatic tag publication is offered.
5. Use `pr` to request a **draft** pull request. Confirm the title, description, head and base. The remote branch must already match. The [GitHub CLI head option](https://cli.github.com/manual/gh_pr_create) avoids an implicit push or fork.

Use only a trusted checkout and a trusted Git configuration. The helper does not control independent Git clients, local hooks or commands outside this workflow. A successful push or PR is an external action and has its own GitHub history. Installation rollback cannot undo it. Testing used actual local branches and commits, with mock pushes and pull requests to verify refusal, repeated approval, exact refs and separate draft creation. No remote write or live approval click was performed.

## Validation and recovery

All 38 Windows suites passed on the final runtime, including the unchanged learning-speed test and the original classic tool-size ceiling. The first run found a malformed escaped newline in the robots fixture and a classic tool description budget overrun. The fixture and the text of three compatibility descriptions were corrected. The original denial check and token ceiling remain. Compact registration also succeeded twice in a temporary Studio profile. The project benchmark and owner backups stay outside the public source.

Use the [source updater and restore procedure](SETUP.md#update-a-source-installation). Keep both source backups and the private encrypted snapshots until the installation has been accepted. Restore the latest update first. Check the saved favorite's instructions separately. Source restore does not automatically rewind a manually edited favorite. Keep the old prompt backups under `work/studio-install`. An older runtime without the compact flag will ignore it. This is a tested source build, without a new signed installer.
