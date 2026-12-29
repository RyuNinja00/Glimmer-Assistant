# Using Glimmer Workshop

After a Windows restart, open the **Glimmer Workshop** shortcut and click **Start Glimmer**. For a source install, open **Start Glimmer.cmd** in the installation root and load your chat model. In Unsloth Studio choose **More → Assistants → Glimmer Workshop → Start new chat**.

**First check** — Ask “Use inspect_cad to measure the original tray lid height in Z.” Look for a completed tool call and **5.2 mm**. If the tool is missing, see [troubleshooting](../../docs/OPERATIONS.md#troubleshooting).

This guide follows [current source](../../README.md#start-here). The RC5.2 preview includes project runs and optional image reading. Stable 1.6.3 has fewer tools. The latest linked-folder fixes, extended CAD calculations, personal memory and GitHub.cmd require source.

## Bring in files

- Use **Add files** in the app or **Add files.cmd** in this folder. Select up to 25 files and use the names Workshop shows. Duplicate names can change. Studio chat attachments are separate.
- For a project, put a trusted copy in a named folder such as `Inbox/MySite`. Keep unrelated work and secrets out. To connect an external folder, see [Change a project](#change-a-project).
- Open **View results** or look in **Results**. Keep each result folder intact, including hidden verification records. Ask for the exact Results path when there are several revisions.

## Examples

Replace the sample filenames with your own. Say what would count as a correct answer.

| Try asking | Look for |
| --- | --- |
| “Find the tolerance in Inbox/drawing.pdf. Quote the line and cite the page.” | Filename and page. For a Word file ask for the paragraph, for Excel the sheet and cell. |
| “In Inbox/orders.csv, total quantity times price for bolts by supplier. Flag any excluded rows.” | Totals, missing values and wrong-width rows. Review exclusions before using the totals. |
| “Use inspect_image to read the labels in Inbox/panel.png. Flag anything unclear.” | A visual check using [optional Qwen](../../docs/VISION.md#try-it). |
| “Measure the bracket. Will it fit inside 61 × 33 × 30.5 mm with 0.35 mm on each side?” | Dimensions, required space and the limiting axis. |
| “Can a centered 3 × 4 mm rectangle turn 90° inside a 4.8 × 5 mm pocket? Check the whole turn.” | X needs 5 mm during rotation. Both endpoints fit, but the part hits the wall in between. |
| “Make the original DryBox tray with 12 slots. Deliver checked STEP and STL.” | Files for both pieces, the STEP assembly and `checks.json`. |
| “Review recent commits in the public unslothai/unsloth repository.” | Public metadata and direct links. For private repositories use the [desktop GitHub workflow](../../docs/OWNER-UPGRADE.md#github-review-on-windows). |

For equipment you use across projects, ask Workshop to [save and recall a personal note](../../docs/LEARNING.md#personal-preferences). Project notes stay separate.

## Change a project

If a write or command reports **Nothing executed**, remove or correct the unsupported fields and retry. For a read with **ignored_arguments**, check the returned range or filter before relying on it.

**Practice first.** Copy [RateDemo](../../fixtures/RateDemo) into Inbox as a folder. It contains deliberate faults. Try this request.

> Diagnose Inbox/RateDemo. It gives 24 instead of 48 for 12 grams over 6 hours. Fix a copy. Test the result on mobile and desktop, show the diff and give me the Results path. Leave the original alone.

1. **Inspect.** Ask for a map, the relevant source lines and any omitted files. For [larger projects](../../docs/LARGE-PROJECTS.md) search for a distinctive function or label. Check whether the app actually uses the file.
2. **Edit and test.** Ask for the failing case first, then tests on the changed copy. A batch uses the original line positions. A change that depends on a previous edit belongs in a second revision. Check the new Code folder, `verification.json` and any test or browser reports.
3. **Preview.** To work with an external folder, use **Link project.cmd** before starting the project. Glimmer copies it into Inbox. Ask “Preview applying this exact Results copy. List changed files, deletions and conflicts. Stop before writing.”
4. **Decide.** If files changed elsewhere, compare the versions. Refresh the linked copy and rerun tests where needed. A single-file patch cannot check neighboring files. Once satisfied, explicitly ask to apply the reviewed copy. To reverse the last change, ask to undo the last apply or refresh for the named project. [Conflict and recovery rules](../../docs/PROJECT-RELIABILITY.md#working-on-files)

**Run only trusted code.** Staging checks files. Running the project starts programs under your Windows account. Review dependency installs and commands before approving them. A successful syntax check or an older test result cannot verify the new behavior. **Run settings.json** controls execution.

## Pick up where you left off

- “Save a handoff for RateDemo with the tested Results path, what passed, what remains and the next step.” In a new chat ask “Resume RateDemo.” Check whether the latest copy and last passing copy differ.
- For a convention that belongs with the code, copy [Project notes template.md](Project%20notes%20template.md) to `Inbox/YourProject/WORKSHOP.md`. Project notes supply context only.
- “Remember for TrayDemo that the lid gap is 0.62 mm per side. Use key lid_gap.” For a fact shared across projects, explicitly ask “Remember across all projects that my printer is an Example MK2.” List, correct or forget keys in the same scope.
- Open **Learning.cmd** to review or disable automatic lessons from tool results. Saved preferences are separate. [Memory and privacy](../../docs/LEARNING.md)

## Web research and shopping

> Compare PLA nozzle temperatures in the manufacturer’s documentation and independent tests. Cite each page and flag conflicts.

> Compare two-unit packs of the same part at these stores. Include shipping when shown. Flag uncertain stock or variants.

Public queries and URLs leave the PC. Omit personal information and private project details. Ask for opened sources and the dated **Results → Research-…** or **Shopping-… → Review.html**. `sources.json` records coverage. `offers.csv` lists candidate offers. A search title alone cannot verify a price, pack size, shipping or stock.

For a code example, ask Glimmer to reopen the saved page text and cite the relevant lines. For a discussion, ask for reply IDs and what each person responded to. A site rule, an HTTP error, a browser timeout and a sign-in challenge are different outcomes. Handle personal verification on the site yourself. Keep credentials out of chat.

For an offline comparison, add a redacted JSON file and ask “Compare Inbox/Offers.json offline using shop_compare.” Use numeric prices, a currency code, shipping for the whole package and a positive pack count. Omit unknown shipping.

```json
[{"title":"Example pair","url":"https://example.com/products/pair","price":24,"currency":"USD","shipping":4,"pack":2}]
```

## What the checks cover

| Input | Limits |
| --- | --- |
| Documents | Trusted, unlocked files up to 16 MB. Text extraction covers up to 250 PDF pages or 2 million characters. Scanned images need separate inspection. Excel values can be cached. Formulas and macros do not run. |
| Result storage | Starting at 4,000 items, review **Archive results.cmd**. It can move superseded code to **Result archives** and restore it later. Keep the originals and ZIP together. [Details](../../docs/WORKSHOP-FOLLOWUP.md#recovering-space-in-results) |
| Code | Up to 1,500 text files, 20 million characters, 120 images totaling 24 MB and 12 relative path components. Individual text files are limited to 2 MB. Review [omissions and encoding](../../docs/PROJECT-RELIABILITY.md#working-on-files). |
| Web apps | Chromium layout checks run at 360, 390 and 1280 px. Ask explicitly for interaction tests with inputs and expected outputs to exercise JavaScript. |
| CAD | [Scripted part examples](../../docs/WORKSHOP-FOLLOWUP.md#scripted-cad) include a spacer and sensor pocket. Inputs up to 25 MB. STL coordinates are treated as millimeters. Bounding boxes and rectangular rotation checks cannot establish strength, print quality or clearance around irregular features. |

[Setup and updates](../../docs/SETUP.md) · [Settings, permissions and recovery](../../docs/OPERATIONS.md) · [All guides](../../docs/README.md)
