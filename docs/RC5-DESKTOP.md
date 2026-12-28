# RC5 on the installed Windows desktop · December 27, 2026

> Earlier RC5 measurements. For the current Windows download, use [Windows setup](SETUP.md). Check the [signed build and hashes](RC5-INSTALLER.md) before comparing packages.

The owner requested a backed-up upgrade from [41ad89d](https://github.com/RyuNinja00/Glimmer-Assistant/tree/41ad89d75c59b75596a0c7adbf0a86cbbb4a3f60) to [fc0b300](https://github.com/RyuNinja00/Glimmer-Assistant/tree/fc0b300f418854c36e05d5efbcba41c91d377264) and a comparison in the real Glimmer Workshop favorite. Both builds completed all six paired tasks. Keep RC5 in a limited pilot. This run adds desktop evidence to the [small-task investigation](RC5-SMALL-TASKS.md), which covers the separate signed package, automated checks and repeated API trials.

## Paired results

Each build used four fresh conversations in Unsloth Studio. The first covered CAD, math and staging. The next three covered continuity, public browsing and filename recovery respectively. The same synthetic inputs ran in the same order, with the pilot first. Times are rounded request durations shown by the desktop API Monitor. They exclude time between prompts. The last two columns sum the elapsed times recorded inside Workshop handlers.

| Task and observed result on both builds | Pilot | Updated | Pilot tools | Updated tools |
| --- | ---: | ---: | ---: | ---: |
| Inspect the tray lid with `inspect_cad` and identify 5.2 mm | 11 s | 8.7 s | 3,154 ms | 3,094 ms |
| Use `calculate` twice and obtain 4.478331 and 0.730000 mm | 11 s | 5.9 s | 0 ms recorded | 0 ms recorded |
| Stage three files with `stage_code` and verify all three hashes | 8.5 s | 4.5 s | 25 ms | 27 ms |
| Resume the latest staged copy and batch-read all three expected values | 11 s | 7.6 s | 58 ms | 92 ms |
| Read [Books to Scrape](https://books.toscrape.com/) and display the first cover, title and price | 23 s | 18 s | 5,911 ms | 5,978 ms |
| Resume, map three files, encounter a missing `lable.txt` and read `label.txt` correctly | 17 s | 10 s | 90 ms | 135 ms |
| **Total** | **81.5 s** | **54.7 s** | **9,238 ms** | **9,326 ms** |

The updated build took 26.8 seconds less (32.9%) in this pass. Each build made 11 tool calls, including 10 successes and the deliberately failed lookup. The updated build grouped the two calculations. Handler time increased by 88 ms overall, so the observed reduction came from time outside the handlers. This comparison cannot separate generation, orchestration, cache reuse, network variation and run order. It has one observation per build per task. Repeat with alternating order before projecting a general speed improvement.

Both staged directories survived. The receipts and all six file hashes matched. In each continuity test the assistant found the latest copy and recovered `rate=17`, `Parcel` and `Blue 24`. The browser returned *A Light in the Attic* at £51.10. The cover visibly rendered on both desktop runs with the model's native vision disabled. That checks display only.

## Follow-up and limits

- Both calculations returned the right numbers. Markdown rendering obscured the double asterisk in `1.001**1500`. A separate updated-build request for inline code displayed `1.001**1500 = 4.478331` correctly in 5.7 seconds. The underlying formatting issue remains. No saved instructions changed.
- A desktop completion observer missed the pilot math reply when an edit control disappeared. The completed reply was checked directly. All twelve times above use the same monitor display.
- An extra pilot `revise_project` request waited for permission. Generation was stopped without deciding the permission. The tool never ran. Neither that wait nor the extra formatting check enters the paired totals. Desktop revision across both versions and the separate denial path remain unverified.

## Upgrade and recovery

The Windows PC used an RTX 4070 Ti with 12 GB VRAM, Muse-Glimmer-1.5-30B-Uncensored-IQ3_XXS, Medium effort, 49,152 context, 53 GPU layers, one slot, q8_0 KV cache and automatic n-gram speculation. These settings, the favorite, saved instructions, connector permissions and 27-tool registration matched after upgrade and after the tests.

Account-encrypted snapshots were checked before testing and immediately before upgrading. The source updater was rehearsed on a copy, then applied to the existing source installation. It updated 13 files, preserved five customizations and left 249 protected files byte-identical at deployment. The runtime changes were confined to `learning.py` and `workshop.py`. The connector refreshed successfully and repeat startup used the existing model and dependencies. The signed installer was tested separately.

Across the desktop tests only the learning database changed among the 242 pre-existing protected files. The new synthetic task gained the expected second staging event and latest-folder pointer. A disposable copy restored the five actual source archives in reverse order, verifying each release and preserving later data. For this upgrade, use the matching source download's `Update Glimmer.cmd --restore` option and check that the most recent unused archive belongs to this update. One restore returns to the pilot. Private paths, backups and chat logs stay on the test PC.
