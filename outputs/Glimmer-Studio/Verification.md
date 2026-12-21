> Historical record from the test workstation. References to local archives, results, private backups and installed paths describe that run. See the repository README for the current release.

# Glimmer Workshop verification

**One saved assistant, one enabled connector and 16 distinct tools.** Unsloth Studio had a single registration before this work. The old version switchers and separate Python tool registry caused the apparent split. The deployed helper now serves all 16 tools from workshop.py. The browser runner and CAD engine remain separate implementation dependencies. The previous installation is backed up under work/consolidate.

The normal launcher and the read-only health check passed with Unsloth Studio already running. Switching to the previous installation and back succeeded with the same Unsloth Studio IDs. All 44 pre-existing Inbox and Results files matched their original hashes. Model settings matched the original resident profile, including 49,152 context, 53 GPU layers and Q8_0 KV cache.

## Ten targeted checks

The prior build failed all ten targeted checks. These were selected to reproduce specific gaps and do not measure overall reliability. Each check passed on the installed build.

| Area | Confirmed behavior |
| --- | --- |
| Folder navigation | A returned folder name with a trailing slash can be passed back directly. |
| Long listings | Results beyond item 80 are accessible using the next offset. |
| Long text | A clipped line can be continued after character 2,400. |
| Site images | Supported images are copied byte for byte and checked before browser testing. |
| Package metadata | A package.json file is reported as omitted instead of blocking the entire copy. Staging is for static testing, not package builds. |
| Handoffs | A 94-character project name can be saved and retrieved. |
| Windows line endings | A multiline note using CRLF survives verification. |
| Bounding boxes | Numeric fit checks identify limiting axes and minimum space, just like file-based checks. |
| CSV validation | A whitespace-only header is rejected. |
| Failed CAD builds | Invalid geometry leaves no partial CAD result in Results. |

## Live Unsloth Studio tests

The same saved assistant was tested via Unsloth Studio's streaming chat API with the resident model. Unsloth Studio chose and ran the tools. The test client answered confirmations for the practice files. Eight scenarios covered a site repair, bracket fit, tray measurement, CSV summary, project recall, a missing file, a cylinder calculation and a general STL question. The first definition overstated printability. The revised assistant instructions produced a qualified answer on retest. This remains model guidance, not a physical guarantee.

**Practice app** · Repaired site · Diff · Before · After

Glimmer diagnosed the incorrect result and horizontal scrolling in a copy. It changed the daily conversion factor from 12 to 24 and fixed the CSS width. The repair run took 39.22 seconds. The 12 gram, 6 hour case returned 48 instead of 24 at all three widths. Overflow went from 308, 278 and 0 pixels to zero at widths 360, 390 and 1280. Separate tests passed for zero grams, fractional input and zero and negative durations at all three widths.

The component suite also exercised CAD plate, tray and solid operations, generated STL and STEP inspection, staged Python and JS, malformed inputs, tampered files, script failures and an unavailable external script. A local image, dropdown, checkbox and observed output passed at each width. A changed image was rejected. Two older test clients needed adjustments for the merged module and command arguments. Affected checks were rerun successfully.

## Limits

The browser is intended for trusted static sites. It cannot install packages, verify a backend, run general Python programs or establish visual quality. Unsupported files can be omitted, so check the reported omissions. Browser interactions run the staged JavaScript when enabled. The online research and GitHub tools remain registered. External services, cold boot and the full desktop click path were not retested in this pass. An Unsloth Studio attachment may still need to be copied into Inbox.

[See the prompts, answers and browser checks](Verification.json) · [Daily use and recovery](Start%20here.md)
