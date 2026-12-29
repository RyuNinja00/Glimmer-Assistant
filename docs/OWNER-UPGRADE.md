# Personal memory, compact tools and GitHub review

December 28, 2026 · Source baseline `8f9d879` · Runtime `7af78a1`

These features ship in [current source](SETUP.md#install-from-source) after [the project fixes](PROJECT-RELIABILITY.md). The Windows RC5.2 and 1.6.3 downloads predate them. [Compact mappings](#compact-tools) · [Public documentation](#public-documentation) · [GitHub steps](#github-review-on-windows) · [Run record](../evidence/owner-upgrade.json)

## Personal memory

For facts that should follow you between projects, use `project_memory` with `scope="personal"` and no project. The default scope still requires a project. A project named About me stays separate. See [examples, corrections and deletion](LEARNING.md#personal-preferences). The model is instructed to wait for an explicit request. The tool itself trusts the caller.

Four disposable local model trials passed. They tested an explicit save, cross-project recall with a conflicting project note, deletion of one named preference, and a calculation with an explicit instruction to leave memory unchanged. Model judgment can still vary on other prompts.

## Compact tools

The tested compact profile advertises 22 tools. All 27 handlers still accept direct MCP calls. Existing clients that discover tools by name may need the classic list if they cannot issue an unlisted call.

| Earlier name | Compact call |
| --- | --- |
| `stage_code` | `revise_project` with `folder="new"` and one or more `{file,content}` edits |
| `patch_copy` | `revise_project` with the full file path in `folder` and one `{old,new}` edit. Optional line bounds still apply. |
| `find_handoffs` | `resume_project` with the project name and `handoffs_only=true` |
| `tray_report` | `inspect_cad` with `file="tray_report"` for the design values |
| `github_snapshot` | `import_github` with `snapshot=true` for public metadata without an import |

For a source installation, the mode is selected at helper startup. With Studio open and work finished, run **Disable Workshop.cmd** in `outputs/Glimmer-Studio`. From the installation root, create or edit `work/studio-install/compact-tools.json` with `{"compact":true}` to use the smaller list or `{"compact":false}` to return to classic. Run **Enable Workshop.cmd**, then **Check Workshop.cmd** and start a new chat. A fresh checkout without that private setting uses classic. The model, reasoning profile and context settings have not been changed.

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

Open [GitHub.cmd](../outputs/Glimmer-Studio/GitHub.cmd) in the Workshop folder. This is an interactive owner utility. The model has no remote write tool. Install Git for Windows and GitHub CLI. Check `gh auth status` in your own terminal and use `gh auth login` there if needed. Do not paste tokens into Glimmer. Private repositories require access through your signed-in account. Git operations also need working Git credentials.

1. Use `clone` for a new local checkout, or `update` for a clean branch that can fast-forward. Select a trusted checkout with a single GitHub origin. An Inbox ZIP import has no Git history.
2. Use `branch` to create and switch to a new `glimmer/` branch. Use Link project.cmd to work on the local checkout in Workshop. Preview and approve any project apply separately.
3. Review the diff. Stage only the intended files in Git. Use `commit` to review the staged summary, confirm the local commit and verify the result.
4. Use `push` for one branch and one displayed commit. Every attempt requires a new Windows confirmation. Decline to cancel. No force push, direct main push or automatic tag publication is offered.
5. Use `pr` to request a **draft** pull request. Confirm the title, description, head and base. The remote branch must already match. The [GitHub CLI head option](https://cli.github.com/manual/gh_pr_create) avoids an implicit push or fork.

Use only a trusted checkout and a trusted Git configuration. The helper does not control independent Git clients, local hooks or commands outside this workflow. A successful push or PR is an external action and has its own GitHub history. Installation rollback cannot undo it. Testing used actual local branches and commits, with mock pushes and pull requests to verify refusal, repeated approval, exact refs and separate draft creation. No remote write or live approval click was performed.

## Validation and recovery

All 38 Windows suites passed on `7af78a1`, including the unchanged learning-speed test and the original classic tool-size ceiling. The first run found a malformed escaped newline in the robots fixture and a classic tool description budget overrun. The fixture and the text of three compatibility descriptions were corrected. The original denial check and token ceiling remain. Compact registration also succeeded twice in a temporary Studio profile. The project benchmark and owner backups stay outside the public source.

The private historical benchmark contains 45 cases drawn from 18 fixes. All 45 reproduced the original failures and passed with their reference patches. One replay initially lacked a required CommonJS file. The corrected replay includes both file types. The split reserves 15 cases by revision and leaves 30 for development. See the [later development baseline](WORKSHOP-FOLLOWUP.md#model-evaluation) for the first measured score.

Keep the backup ZIP and previous favorite instructions. [Restore one source update at a time](SETUP.md#update-a-source-installation). Verify the live favorite separately. Earlier versions ignore the compact setting. This is a tested source build, without a new signed installer.
