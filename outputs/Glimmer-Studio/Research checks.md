> Historical record from the test workstation. References to local archives, results, private backups and installed paths describe that run. See the repository README for the current release.

# Workshop research checks

The upgrade adds deep_research and shop_compare to the existing Unsloth Studio assistant. Open [Start here](Start%20here.md) for examples, privacy limits and recovery controls. Start a fresh chat to pick up the revised instructions.

## Live checks on this computer

| Task | Observed result | Evidence |
|---|---|---|
| Read one specified documentation page | The first test retrieved navigation text. After a change to passage selection and tool instructions, the rerun captured both explanations about outliers on the requested Python page in one call. | Saved passages |
| Follow three links from a storefront | The initial model guessed page URLs. The revised instructions routed the same request to shop_compare, which followed three real links. All three demo prices were synthetic GBP amounts. | Demo crawl |
| Find Amazon digital calipers | The first search returned a store search link. Glimmer refined the query and found four indexed product IDs. No Amazon price, stock, shipping or seller was confirmed. | Product leads |
| Compare a black 350 mm Voron frame | The extraction found the West3D variant with SKU LDO0882 on backorder. Fabreeko listed B7-S0350-BLK as out of stock. Its size and color are inferred from the SKU. Check the variant before ordering. Shipping was unknown. | Source report · Offers |

Times in reports are UTC. The reports show observations at the time of the tests. Index results and store availability can change. Public search can return weak matches. Check that each linked source supports the exact product and claim.

## Limits and local checks

- The earlier standalone Amazon server was not located in the available chats, code folders, connector settings or connected repository search. This implementation uses public index discovery. An offline importer accepts simple redacted JSON offer records. No compatibility with an unseen server is assumed.
- Six synthetic age prompts stopped extraction, including hidden offer data. A second store continued. The assistant described the manual handoff correctly when asked. Browser-only dialogs may be invisible to the reader. No verification was submitted.
- Local checks covered private addresses, redirects, robots rules, Amazon URL cleanup, blocked direct Amazon reads, PDF extraction, offline offers, missing shipping, unit costs and escaping report data.
- The previous build was restored and the new build reapplied. The assistant and connector identities were retained. Health checks reported one assistant, one connector, 19 unique tools and eight starters. The original 65 Inbox and Results files matched their recorded hashes.
