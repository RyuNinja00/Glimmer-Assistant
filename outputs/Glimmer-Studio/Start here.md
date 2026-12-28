# Glimmer Workshop

On a new PC, follow [Windows setup](../../docs/SETUP.md). To update, see [the steps for your installation](../../docs/SETUP.md#already-using-glimmer). For settings and recovery use [operations](../../docs/OPERATIONS.md). The [development handoff](../../HANDOFF.md) identifies the current build and limitations.

Open the saved assistant or choose **More → Assistants → Glimmer Workshop** in Unsloth Studio. Start a new chat after an update. RC5 registers 27 tools. Stable 1.6.3 has 21. Your saved conversation starters can differ after an upgrade. No version selection or JSON import is needed.

## Daily use

1. Open the **Glimmer Workshop** shortcut and click **Start Glimmer**. Source installs use **Start Glimmer.cmd**. Do this after each Windows restart, because the tools do not start with Windows. Open the saved favorite in Unsloth Studio. Review tool requests before granting permission.
2. For individual files, click **Add files** in the app (or **Add files.cmd** for a source install), select up to 25 files and use the names shown. Duplicate files receive new names. For whole projects put trusted copies in **Inbox**. Use a named subfolder such as Inbox/MySite for related files. Chat attachments are separate. Keep unrelated projects, passwords, tokens and private material out of this shared folder.
3. Ask for the result you need. For a behavior test give an example input and expected result. Ask for a handoff by project name before ending a work session.
4. Click **View results** or look in **Results** for new work. Every build, revision, browser report and handoff has its own folder. In a new conversation say “Resume RateDemo” or “Where did we leave off?” to see recent options. Naming the original Inbox folder explicitly starts from the original.

## Read a screenshot with Qwen

With [optional CPU vision](../../docs/VISION.md#set-up-qwen-on-windows) configured, click **Add files** in the RC5 app (or **Add files.cmd** in a source installation) to put a screenshot in the Workshop Inbox. Ask “Use inspect_image to read the labels in Inbox/panel.png and flag anything unclear.” Substitute the filename you received. Qwen loads on demand and exits after five idle minutes by default. Your main chat model stays selected.

## New in RC3

- “Run the tests in Inbox/MyTool and fix whatever fails.” Glimmer runs the project in a temporary copy, reads the output, edits a copy in Results and runs it again.
- “Apply that to my real project.” It shows the changes, backs up and writes them. “Undo it” reverses the last one. Use **Link project.cmd** once to connect a folder outside Inbox.
- “Plan this out and keep going until it works.” The plan is saved. In a new chat say “Resume MyTool.”
- “Import owner/repo from GitHub and explain how it starts.” Public repositories only.

Running a project starts real programs with your Windows permissions. Read the approval request first. **Run settings.json** can turn this off. See [the RC3 record](../../docs/RC3.md).

## New in RC4

- Glimmer remembers what fixed earlier mistakes, which test commands work for each project and how finished tasks were done. Open **Learning.cmd** to see, delete or switch off anything it learned.
- **Speed test.cmd** checks whether other settings are faster on your graphics card. Load your usual model first. It asks before keeping a change.
- “In orders.csv, what is the total of qty times price for the bolts?” Glimmer filters, multiplies and groups table rows exactly.
- “Write tests for this and prove they catch a bug.” Glimmer breaks a temporary copy on purpose and checks that the tests notice.

## What happens automatically

New code revisions and CAD builds save a small .workshop.json record in their own output folder. It contains the project name, source, changed file names, time and a hash of the verification record. A follow-up can locate the latest tracked copy without a timestamped path. The helper rechecks recorded file hashes and looks for browser reports belonging to that exact manifest. It shows the last four matching checks. A changed or missing tracked file invalidates the reported pass. Added files outside the manifest are not covered. No conversation log, cloud index, startup service or background folder watcher is created.

Use the Inbox folder name as the project name. For new standalone work, name the project in your request to avoid unrelated projects sharing a default name. Older outputs from before tracking have no automatic associations. Name their Results folder once and request a new revision with a project name to start tracking. Use “Save a handoff for DryBox” to preserve decisions and next steps. Automatic file tracking cannot infer your decisions.

For stable conventions, copy **Project notes template.md** to **Inbox/YourProject/WORKSHOP.md** and personalize it. Workshop can surface the first 1,800 characters when mapping or resuming that folder. The notes guide work and cannot grant permissions. A project can also be resumed from a handoff alone.

## Document questions

Say “Find the tolerance in my drawing PDF and cite the page” or “Which bin has 17 washers? Give the Excel sheet and cell.” Use the actual file name when several could match. Workshop uses local text extraction. It can search PDF text, DOCX body paragraphs including table text, and stored XLSX values from visible sheets, with page, paragraph or cell references. Treat hidden material as sensitive even if omitted from normal reading.

Documents must be trusted, unlocked and at most 16 MB. Extraction is capped at 250 PDF pages or 2 million text characters. No OCR, diagram interpretation, Word layout analysis, spreadsheet formula refresh or macro execution. Office files can contain information beyond visible text. The picker is a copy aid, not a secret scanner. Only select files suitable for the local model to see. An Unsloth Studio chat attachment does not automatically become a Workshop file.

## Examples

| Request | Output |
| --- | --- |
| “Diagnose Inbox/RateDemo. It gives 24 instead of 48 for 12 grams over 6 hours. Fix a copy and browser-test it on mobile and desktop.” | The practice app contains two deliberate faults. Look for a new Code folder, a diff, verification.json and a separate browser report. |
| “Measure the bracket. Will it fit inside 61 × 33 × 30.5 mm with 0.35 mm on each side?” | Measured dimensions, limiting axis and required space. The original examples are bracket, plate, tray_body, tray_lid and tray_assembly. For other parts give the actual Inbox filename. |
| “Calculate both XY points in one call. Use [(3+4, -2), (5, sqrt(16))].” | The points [7, -2] and [5, 4] in the same order. |
| “Can a centered 3 × 4 mm rectangle turn through 90° inside a 4.8 × 5 mm pocket? Check the whole turn.” | It needs 5 mm along X during the turn, so it hits a wall even though both end positions fit. |
| “Make a 60 × 40 × 5 mm plate with 2 mm corner radii. Mirror the X coordinates of these [x, y, diameter] holes about the plate center using hole_transform. Use [-12, 5, 4] and [10, -4, 6] in mm.” | Checked STEP and STL files. Compare the input in source-spec.json with the final hole centers and diameters in spec.json. |
| “Make the original DryBox tray with 12 slots. Deliver checked STEP and STL.” | STEP and STL for both pieces, the STEP assembly and checks.json. Plates and joined or cut boxes and cylinders are supported too. |
| “Summarize WorkshopDemo.csv and flag missing data.” | Numeric statistics and missing counts. |
| “Save a handoff for DryBox with decisions and next steps.” Later, “Resume DryBox.” | A Markdown note and recall of up to three recent matching handoffs. |
| “Review recent commits in the public unslothai/unsloth repository.” | Read-only public metadata and links. Unsloth Studio web search is available for public research. Public queries leave this PC. |

## What the tools check

- Text projects support up to 400 text files, 4,000,000 decoded characters and 12 folder levels. Code copies are normalized to UTF-8. Up to 120 local PNG, JPEG, WebP, GIF or ICO files totaling 24 MB can accompany the text. Workshop carries package.json, requirements.txt and setup.py as text without executing package scripts. It can omit unsupported assets, hidden or generated folders and interpreter startup files. Check the omission list. run_project can install packages and run builds and backends for the length of one run.
- Browser checks use temporary Chromium contexts with restricted networking at 360, 390 and 1280 pixels. Layout tests default to JavaScript off. Requested interactive tests run the staged site's JavaScript. Use only trusted sites. Tests cover loaded content, horizontal overflow, errors and up to twenty requested steps using simple element IDs. They can fill, click, select, check, uncheck or compare exact visible text. A pass covers only the measured conditions.
- The staging tools check Python, JSON, JS and HTML where supported. Staging does not run programs. Use run_project for that. Individual text inputs are limited to 2 MB. CAD inputs are limited to 25 MB. STL coordinates are assumed to be mm.
- inspect_cad checks aligned bounding boxes. For rectangular parts, ask check_fit to include rotation about the center Z axis, size tolerances and center drift. Give each tolerance as a ± amount, in X, Y and optionally Z order. A negative side margin means the required gap is missing. This calculation cannot establish strength, printability or fit around fillets, clips or other irregular features.
- Unsloth Studio can offer an enabled connector to other chats with MCP selected. Use it with a trusted local model. The helper uses 127.0.0.1 port 18871, checks a local credential and runs until disabled or Windows signs out. No startup task is required.

## Web research and shopping

Start a fresh chat in the same assistant. Try any of these.

- “Do a deep dive on PLA Basic nozzle temperatures. Cross-check manufacturer guidance with independent tests. Cite each source and flag conflicting claims.”
- “Compare black LDO Voron 2.4 350 frame kits at Fabreeko and West3D. Exclude full printer kits and flag uncertain stock or shipping.”
- “Find 6 inch stainless digital calipers on Amazon.com. Give me product links. Which details still need checking?”
- “Read only this public product category URL and follow up to five product pages.” Include the full HTTPS link.

Public queries go to search providers and public links go to the sites. Leave names, private URLs, tokens and project data out. Workshop checks up to eight pages per call, with up to four store domains or three focused follow-up searches. Ask for another batch for more stores. The reader follows relevant same-site links, checks robots rules and handles static text, HTML and text PDFs. JavaScript-only stores, inaccessible pages and search index gaps can leave missing information.

Open **Results → Shopping-… or Research-… → Review.html** for a dated report with clickable sources. **sources.json** keeps the selected evidence and search coverage. **offers.csv** holds extracted candidates, with up to ten ranked variants per page. Check the variant and delivery region on the original page. An empty column means unknown. Stock, taxes, coupons, member discounts, pack sizes and shipping require separate evidence. Demo store offers are synthetic.

### Amazon and verification

Amazon discovery looks for indexed product IDs and removes tracking parameters. Follow the original link to check the current offer. Search titles can describe the wrong product. If no product ID is found, use the supplied store search link. Workshop checks access per URL and can read permitted public listings. A challenge or missing offer leaves pricing unverified. It uses no account.

If a page shows an age, sign-in or human check, answer personally on that site if appropriate. Some popups appear only in a browser. Workshop has no access to your answer, ID, browser cookies or logged-in page. Continue in chat with only the public product details. Example prompt follows.

> I checked these offers myself. Compare the same pack sizes using item price plus shipping, before tax. A costs $24 with $4 shipping for two units. B costs $16 with free shipping for one. No web searches.

### Import public offer data offline

An export from another tool can be a JSON array or have an offers, products or results array. Copy a redacted JSON file with **Add files.cmd**. Ask “Compare Inbox/Offers.json offline using the shopping tool.” An example with fictional data follows.

```json
[{"title":"Example pair","url":"https://example.com/products/pair","price":"24.00","currency":"USD","shipping":4,"pack":2,"availability":"InStock","seller":"Demo"}]
```

An Amazon ASIN can replace the URL for the US store. Use a numeric price, a three-letter currency, shipping for the package and a positive integer pack count. Leave unknown shipping out. These are user-supplied snapshots. This import accepts public offer fields only. Never include identity documents, birth dates, cookies or order history.

## Browser reading and discussions

Try “Show me three book covers from https://books.toscrape.com/ and link the source.” Look for the pictures in the **browser_read** tool result. An ordinary link opens the source. Ask for “the next two covers” to continue, or “titles only” for text. If a picture is missing, check the reported attachment count and source. The site might require a sign-in, or the file may be too large or in an unsupported format.

Picture requests can contact the public image host separately from the page. An interactive browser request can also need your decision in the Unsloth Studio browser panel.

Try “Use the browser to open https://books.toscrape.com/ and follow Tipping the Velvet. Cite the product page.” Workshop reads a public HTTPS page and can navigate a unique matching same-site link. A request uses fresh Chromium sessions. It can scroll, expand standard reply sections and extract visible links, text and reply relationships. No browser profile or extension setup is needed.

For a saved thread, use **Add files.cmd** with a redacted UTF-8 HTML copy under 2 MB. Ask “Read Inbox/Thread.html offline. Which replies challenge the first suggestion? Cite comment IDs.” TXT and Markdown copies supply passages only. You can also paste selected public comments in chat. Avoid saving account pages, personal information or login data.

- Public Chromium sessions request live resources through the checked HTTPS transport. They scroll, open reply sections, click a matching visible link or submit a simple public GET search. Example request — “Use the browser to open this page, search the site for insulated panels and cite the resulting URL.” A second navigation needs another call. Each call starts fresh.
- The browser accepts up to 28 same-origin resource requests and 9 MB of resource data within a time budget, including JavaScript, styles, fonts, images and fetch/XHR. It does not send credentials, POST forms or use a signed-in profile. Cross-origin embeds, downloads, account actions and some JavaScript applications remain outside this reader. Saved files run offline without JavaScript.
- When site rules prohibit an automated request the result identifies robots_denied. A returned HTTP denial, an actual prompt, a local limit and a network failure are distinct. A site that blocks a reader may still be accessible personally. Never supply login details or ID. Only the loaded or supplied portion of a discussion is available. Use next_comment for more replies.
- To analyze a saved thread, add a redacted HTML copy to Inbox. Ordinary references to age checks, hidden dialogs and simple informational alerts should leave visible text readable. Handle genuine verification yourself.

## Preferences

Run **Workshop settings.cmd** to review or change search filtering and the assistant's native Unsloth Studio tools. Start a new chat after changing Unsloth Studio defaults. New installations request SafeSearch off for Workshop web searches and shopping. Choose moderate or on to change this. Updates keep saved choices. Example — “Use shop_compare with safe_search on for this search.” The request is recorded in sources.json. Providers decide what they return. Unsloth Studio's own search is separate. Search preference changes do not require a browser restart.

Native web fetch and code tools are enabled for this Workshop. Use code tools for requested calculations and isolated code tests. Unsloth Studio controls actual availability and permissions. The separate native full-report Deep Research workflow is optional. It can steer ordinary questions to a full report. The Workshop deep_research tool remains available independently.

## Learning across chats

See the [memory guide](../../docs/LEARNING.md) for setup, project boundaries, the optional Pi advisor and the test results. Use an unused practice name for these examples.

Use an exact project name. Try “Remember for TrayDemo that the lid gap is 0.62 mm per side. Use key lid_gap.” Later ask “What gap did I save for TrayDemo?” To revise it say “Remember 0.58 mm per side instead for TrayDemo, key lid_gap.” List saved keys or forget one by name. A verified write replaces the prior value under the same key.

Project memory is plain local data in Memory beside Inbox. Keep it private. Only save non-sensitive preferences. Forget removes a live key. Chat history, earlier handoffs, test receipts and backups are separate. Deleting a key does not redact those. No model training, background transcript collection or cloud account is involved.

The latest verified CAD report can supply numeric design inputs. Ask “Resume my tray and show the last clearance setting.” This is a record of the last design, not proof of physical fit.

Resume and project mapping surface saved notes and up to two recent checked numeric browser scenarios from matching project builds. These are suggested tests. Rerun them to check a new copy. Ask to pause or resume test suggestions for a named project. To use Pi optionally, open **Pi project advice.cmd**, name your project and ask one question. This passes scoped notes and test hints to local Glimmer for advice. It does not edit files or run tools. Workshop works independently of Pi.

## Diagnostics and recovery

Use **Check Workshop.cmd** with Unsloth Studio open to check the saved assistant, selected connector, registered tool names, helper identity, local dependencies and sample hashes. This check does not run a model task. **Disable Workshop.cmd** stops the helper and disconnects the tools. **Enable Workshop.cmd** reconnects and refreshes them. Leave Unsloth Studio open and wait for active requests to finish first.

To undo an update, use [the restore steps](../../docs/SETUP.md#update-a-source-installation). Your projects, Memory and Learning folders stay in place. The older **Recovery** launchers on the original PC are for builds from before RC3 and do not work after an update.

[Review continuity checks](Continuity%20checks.md) · [Review the earlier merge tests and known limitations](Verification.md).
