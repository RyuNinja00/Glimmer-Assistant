# Workshop capability changes and verification

See [installation and model configuration](SETUP.md), [operations and rollback](OPERATIONS.md) and the [current handoff](../HANDOFF.md). The release includes a [simulated registration test](../tests/registration.py). No runtime defaults changed during the documentation review.

The owner requested permanent change rules, removal of unintended restrictions, tests, recovery and publication. The [development rules](https://github.com/RyuNinja00/Glimmer-Assistant/commit/423f9657f7f25f021f19c4aec8100739a8405ca2) were published before these implementation changes. The root and installed AGENTS.md files carry those rules. The saved assistant also receives the disclosure and testing instruction. The rules guide future work. They cannot enforce decisions by every human, client or model.

## Project memory update

The owner requested investigation and improvements to learning using Pi or other add-ons. The [learning report](LEARNING.md) describes the new project_memory tool, automatic recall, privacy, evidence, remaining limits and rollback. This brings the current total to 21 tools. The current [release](https://github.com/RyuNinja00/Glimmer-Assistant/commit/4d803b803793b4a27d4fe4adcd419515ada1d84f) passed the 20 → 21 → 20 → 21 tool migration with all 102 previous Inbox and Results files unchanged. The [seven fresh-chat checks](../evidence/learning.json) covered saving, correcting, recalling, resuming, isolating and forgetting a preference, followed by a lookup after deletion. The original release figures below remain historical.

## Earlier 20-tool release

| Area | Earlier behavior | Current behavior and checks |
| --- | --- | --- |
| Public access | A domain check locally refused Reddit and Amazon. An overly broad match also affected Amazon-hosted infrastructure. | Each URL goes through site policy, HTTPS, DNS, redirect and response checks. Synthetic allow and deny tests cover both domains. The NOAA S3 explorer opened live. A page response, a site policy decision and a local limit have separate outcomes. |
| Browser | Chromium rendered supplied HTML with limited static assets. | The existing browser_read MCP tool now navigates with Playwright, follows a matching visible link, scrolls, expands replies and can submit a requested public GET search. Its checked transport supplies document and same-origin GET responses including JavaScript and fetch/XHR. Local saved files keep scripts and networking off. |
| Challenges | Keywords and dormant markup could prevent reading ordinary documents or saved copies. | Live checks distinguish prompts from articles, hidden dialogs and ordinary alerts. Tests cover six age prompts and benign mentions. No automated age statement, identification, login or CAPTCHA submission was added. For a challenge, continue personally or provide a redacted copy. Detection is heuristic and can miss unusual wording, overlays or languages. |
| Search | The provider preference was fixed. Ordinary terms and filenames such as Secret Santa could be mistaken for private data. | Workshop settings.cmd controls on, moderate or off. The same values work as safe_search on deep_research and shop_compare. The default is moderate. Non-default modes request providers with explicit filter parameters. Tests inspect the submitted parameter. Results depend on the provider, including whether it honors the request. Native Studio search is separate. Actual credential patterns, private addresses and account action URLs remain protected. |
| Autonomy | Native fetch and code tools were off. Instructions constrained task selection. | Web search, URL fetch, code tools and MCP are enabled on the saved assistant. The settings launcher controls all three native capabilities and full Deep Research. The latter remains off by default because it changes routing of ordinary factual questions. Workshop deep_research remains available. Studio controls confirmations. Treat tool input from web pages as untrusted. |
| Projects | 40 text files and under 450,000 characters. Common manifests could be dropped. | Up to 120 supported text files under 1,200,000 characters, plus 32 images totaling up to 8 MB. package.json, requirements.txt and setup.py can travel as data. No automatic installation or execution of project hooks. A test verified a 50-file project including these manifests. A review found the old 72-entry resume check. The corrected reader verifies all 152 entries and detects one changed image. Originals stay untouched. |
| Public source | Two historical command paths exited unconditionally and the public admin helper omitted local operations. | Continuity verification has a portable suite when private history is unavailable. The historical browser adapter checks for its matching snapshots. Both migration adapters support --check. The admin script includes first, batch, verify, rollback-test, process and url. Setup stays explicit and first runs separately. The test allowlists apply only to their test cases. |

## Evidence from the 20-tool release

[Measured Studio results](../evidence/workshop-capabilities.json) include unsuccessful retrievals. The installed Windows system ran single functional checks through the Studio streaming endpoint with the saved prompt, selected native tools and the registered Workshop connector. Elapsed times include the model. These trials do not establish repeatability, throughput or superiority over another model.

- Python returned 42. The native web tool fetched Python statistics documentation by URL. The browser tool independently supplied two passages quoted exactly by Glimmer. It followed Tipping the Velvet to the correct product URL on the demo store. A direct reader run also loaded JavaScript-generated text at quotes.toscrape.com/js/.
- The tested Reddit thread returned robots_denied. No live comments were recovered. Review [Reddit's access requirements](https://support.reddithelp.com/hc/en-us/articles/42728983564564-Responsible-Builder-Policy) before adding an authorized data source. A synthetic live page produced a reply from JavaScript and a same-origin data request. A separate offline fixture tested ten comments, pagination, parents and blocked scripts.
- Amazon product B07DC3XFYW showed a Continue shopping prompt. The caliper search found one indexed ASIN B0CQ1SZ14Z and the product read also required review. There was no verified price, stock or seller. No pre-existing Amazon MCP server was located or integrated. The shopping and browser tools use the Workshop connector.
- The model used inspect_cad and tray_report to report lid height 5.2 mm, assembly height 25 mm and clearance 0.35 mm per side. A separate two-hole plate test generated STEP and STL, re-opened both at 60 × 40 × 4 mm and checked volume, a valid single solid and a watertight single mesh. Physical fit was not evaluated.
- The public copy passed the core, Chromium, synthetic access, preference and document checks using installed dependencies. The previous tests that required local Amazon refusal were replaced with explicit allow and deny policies. Closed and open dialogs are tested separately. An initially mis-escaped policy fixture was corrected and the suite rerun.
- The earlier local build switched to the previous build and back. Each had 20 tools and eight starters. The final health check found one assistant and one connector. All 99 prior Inbox and Results files were preserved. The 49,152-token model, q8_0 cache, 53 GPU layers, one slot and Auto speculation settings were unchanged. No new 64K, tuning, driver or hardware test is claimed.

## Reproduce and recover the current Workshop

Follow [Windows setup](SETUP.md). With the Studio Python interpreter and the documented dependencies installed, run these from the repository root.

~~~powershell
& $studioPython -I -B tests/check.py --browser
& $studioPython -I -B work/continuity/probe.py
& $studioPython -I -B work/restore/roundtrip.py
& $studioPython -I -B work/learning/check.py full
& $studioPython -I -B work/learning/deploy.py --check
~~~

Only after local registration, the following optional trials use model time, contact public websites and can save new reports. Use a distinct group name for each run. Review the tool events and evidence as well as the answer. The trial runner reports transport failures separately from task outcomes.

~~~powershell
& $studioPython -I -B work/restore/trials.py review01 calc plain fetch follow reddit amazon shop
& $studioPython -I -B work/studio_admin.py batch combo
~~~

Use **Workshop settings.cmd** to change individual preferences. Start a fresh chat after Studio changes. On the installed PC, keep Studio idle with the helper enabled. In Recovery use **Restore previous build.cmd** or **Return to unified Workshop.cmd**. The scripts require the matching private snapshots and verify stored files before replacing the selected Workshop components. Keep the installation and its work folder together. Private exports, IDs, keys, input files, chat history and recovery snapshots are excluded from Git. Public instructions omit the personal name and local assistant link. Registration binds the empty public connector list locally.

## Remaining boundaries

Public browser sessions are disposable, HTTPS only, with a single optional navigation, up to 28 same-origin resource requests, 9 MB of resource data and a 39-second session budget. Some requests may fail and some pages may be incomplete. No authenticated profile, arbitrary POST, cross-origin embeds, downloads, checkout, messaging or unrestricted desktop control. Robots decisions are cached for 15 minutes. The parser, content heuristics and sensitive-data checks can be conservative. Saved copies contain only what was supplied. No authenticated marketplace or Reddit API is bundled.

Project tools operate on supported files and copies. Hidden and generated trees, interpreter startup files, unsupported formats, oversized projects and private values can still be omitted or rejected. Studio code tools have their own permissions. The optional native full-report workflow, terminal execution, new-machine registration, an external account session, every provider's filter enforcement and every possible site or project were not validated. Historical reports describe their original versions. The final resume limit change was checked by the portable suite and installed health and recovery checks. The model trials preceded that isolated correction.
