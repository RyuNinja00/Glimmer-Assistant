# Original RC5 Windows installer with Qwen vision

**Historical report for RC5, file version 2.0.0.5.** For the current [RC5.2 download](https://github.com/RyuNinja00/Glimmer-Assistant/releases/tag/workshop-v2.0.0-rc.5.2), see the [setup guide](SETUP.md) and [RC5.2 checksums](RC5-VALIDATION.md#identify-rc52). The checksums, buttons and recovery archive below apply to the earlier release.

December 27, 2026 · Windows x64 · Public prerelease

## Get the installer

**[Download Glimmer.exe](https://github.com/RyuNinja00/Glimmer-Assistant/releases/download/workshop-v2.0.0-rc.5/Glimmer.exe)** and follow the [Windows setup guide](SETUP.md). If you already use Glimmer, [check your update path](SETUP.md#already-using-glimmer) first.

The [release page](https://github.com/RyuNinja00/Glimmer-Assistant/releases/tag/workshop-v2.0.0-rc.5) also offers a **Windows-x64.zip** bundle for sharing. It contains the same app, **START HERE.txt** and a checksum. If you choose it, use **Extract All** first. You only need one download.

Leave **Include on-demand Qwen vision** selected to add image reading. Setup downloads the two verified files from Qwen on Hugging Face. Allow **1.93 GB of data and 2.2 GB of extra free space**. No account or manual configuration is needed. Qwen loads on the CPU when an image needs it. The chat model stays in place.

Clear the box to skip the download. If it stops, chat remains available. Open the installed shortcut, select **Set up or check Qwen vision** and choose **Start Glimmer**. [Vision setup, verification and removal](VISION.md) also covers existing settings. The signed upgrade supports the original 1.6.3 app only. Keep source installations and earlier RC5 packages separate.

## Identify the build

The [installer source](https://github.com/RyuNinja00/Glimmer-Assistant/tree/f791d57bd07177416b33461c601e7e44b88b6ab5) has Windows file version `2.0.0.5`. Several RC5 builds have this number. Use the SHA-256 values below to identify the tested files. The release tag points to the exact build source. The [current guide](https://github.com/RyuNinja00/Glimmer-Assistant/blob/main/docs/SETUP.md) includes later publication and upgrade instructions. The [public stable installer](https://github.com/RyuNinja00/Glimmer-Assistant/releases/tag/workshop-v1.6.3) is still 1.6.3 and lacks automatic Qwen setup.

| File | SHA-256 |
| --- | --- |
| Glimmer-Workshop-2.0.0-rc.5-f791d57-Windows-x64.zip | `7bfb68684b5fa13b1c9fded39d953b31a6c4950cb327ed9b9a168b47ca5a5754` |
| Glimmer.exe | `5ea58503057367ff2fa7b072d82c4a57f820dfdc974f7bf966f83b39b2a714e3` |

**Windows trust.** The existing self-signed Glimmer identity, signed image digest and DigiCert timestamp were verified. Changing the test image failed the digest check as expected. Windows returned `UnknownError` because the chain ends in an untrusted root. A timestamp does not establish publisher trust. Expect possible warnings. Verify the source and sender independently, keep Windows protections enabled and do not install a root certificate.

## What was tested

The baseline was [5e78a09](https://github.com/RyuNinja00/Glimmer-Assistant/tree/5e78a09def2ae0798cd999a70a46a110859fe73d). It could already use this model with manual placement. This update adds automatic acquisition and verification. The Workshop runtime, assistant instructions, permissions and hardware profiles under `outputs` are unchanged. The later report and publication updates change documentation and the source manifest only.

| Windows check | Result |
| --- | --- |
| Full Windows regression run | [All 32 suites](../tests/run_all.py) passed twice, including the exact signed build’s source export. Both runs used the managed Unsloth Studio Python environment and local Chromium and CAD dependencies. Neither run reported a skip. |
| Shareable ZIP | Extracted the final ZIP to a new folder, then verified the Windows signature, payload and release manifest again. Four subprocess checks using the packaged helper preserved all files when given malformed settings, disabled vision, a damaged model and a different model. No private sample value appeared in the diagnostics. |
| Build, extraction and dependencies | Passed. The smoke build exercised form controls, card selection, conflict handling, retry, Chromium and a sample CAD build. The signed executable contained all 370 expected release files plus their manifest. Each matched the build export. |
| Installer regressions | All 11 passed. Fixtures covered corrupt or interrupted transfers, range handling, excessive sizes, timeout, off-site redirect, insufficient space, links, settings changes, conflicts, reuse and optional failure. The sandbox denied creation of a test hard link on the first attempt. The unchanged test passed on Windows outside the sandbox. |
| Real network recovery | Stopped a public download after 8 MiB. No incomplete file appeared in the discovery folder. Retry produced both [expected hashes](../evidence/qwen-vision.json). A repeat left modification times unchanged. |
| Signed Windows form | An automated driver invoked the signed form’s vision step in an isolated installation. Clearing the checked box created no model files. A fresh transfer and verification took 26.6 s. Rechecking the pair took 1.8 s. Times reflect one PC and connection. |
| Registration and startup | Passed isolated Unsloth Studio registration, repeated discovery of all 27 tools and temporary profile removal. Repeated six setup, release and restore suites on the signed payload. |
| Live image reading | A private Workshop HTTP connector discovered the fresh download with stock CPU settings. It started with no worker. A red rectangle matched in 5.82 s, a green one correctly failed the red check in 3.06 s, and a cached answer took 0.08 s. OCR returned “KITE 27”. |
| Worker lifecycle | Unloading during a two-image request returned two explicit errors and no cached observations. A cached request after shutdown left the worker stopped. A new blue image started it again and matched in 6.50 s. Explicit exit was verified. [Earlier tests](VISION.md#installed-windows-results) measured automatic idle shutdown. |
| Signed 1.6.3 file switch | The busy check prevented changes. The real updater ran two disposable upgrade and restore cycles, including a repeated update. Original file hashes and synthetic settings were preserved. The original helper was available again with 27 tools and a stopped, configured CPU worker. |
| Upgrade with existing vision choices | Three additional disposable file switches used the signed form’s checked upgrade option. Verified Qwen files survived rollback byte-for-byte with unchanged timestamps. Disabled vision and custom paths each skipped downloads and survived rollback unchanged. |

## Recovery and remaining checks

Keep the exact RC5 download and the original signed installer. Close active work before switching. After an upgrade, use [Restore 1.6.3](SETUP.md#restoring-the-signed-test-app) from the matching download to recover the backed-up release. Use **Refresh 21 tools** if discovery needs a retry. Rollback leaves downloaded models on disk. [Source rollback](SETUP.md#update-a-source-installation) uses its own backup.

See the [later clean Windows trials and RC5.2 upgrade report](RC5-VALIDATION.md) for subsequent testing. The original tests above used an existing Windows development PC and disposable installations. The signed form, installer dependencies, registration, file switch and real connector were tested in separate steps. A person still needs to try the complete first-run sequence on a clean Windows account, including any trust prompts, shortcut launch after reboot and image reading from a new Unsloth Studio chat. Repeat on the 16 GB RTX 5070 Ti profile before stable promotion.
