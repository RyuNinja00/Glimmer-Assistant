# Windows first-run test · December 21, 2026

> Historical results for the build described below. See [Windows setup](SETUP.md) for downloads, [RC5](RC5.md) for the current preview and the [handoff](../HANDOFF.md) for development status.

**For installation, use the [quick start](../README.md#start-here).** This report records which steps ran on clean Windows machines, where the previous build stopped and what still needs testing.

## Candidate testing

The [manual Windows workflow](../.github/workflows/windows-first-run.yml) now has three targets. Use **public-rc5** for the exact published installer, **source** for a new unsigned build of the selected ref, or **stable** for the two original 1.6.3 jobs. RC5 runs one selected profile on a disposable Windows Server 2025 host. **chat** checks installation of missing prerequisites and chooses IQ4_XS. **full** chooses IQ3_XXS. Both check the Qwen default and download, shortcut restart, 27 registered tools, tray measurement and real CPU image verification. A shortcut restart does not reboot Windows. The desktop check finds the favorite and tries pasting the sample without sending it. Keep physical GPU testing and user-facing desktop permissions separate.

The dated results below only apply to the releases named there.

See the [2.0.0-rc.1 checks](HARNESS-V2.md). These are separate from the hosted 1.6.3 runs. The manual workflow still targets the stable release.

## Current download

**[Both 1.6.3 installation tests passed](https://github.com/RyuNinja00/Glimmer-Assistant/actions/runs/50893592999)** on separate disposable Windows Server 2025 x64 machines with no Glimmer or Unsloth Studio installation. Each used the signed download linked from the tag README. The anonymous download matched the local signed build. The certificate, signature, timestamp countersignature, original image digest and tamper control passed. The 279 embedded files matched the release tree.

| 1.6.3 check | [Chat only with IQ4_XS](https://github.com/RyuNinja00/Glimmer-Assistant/actions/runs/50893592999/job/157095808368) | [Full with IQ3_XXS](https://github.com/RyuNinja00/Glimmer-Assistant/actions/runs/50893592999/job/157095808785) |
| --- | --- | --- |
| Missing Unsloth Desktop detected before extraction | Passed | Passed |
| Node.js and Python 3.12 | Installed both after consent | Already available |
| Download, verify and load model | Passed | Passed |
| One favorite, one connector, all 21 tools listed | Passed | Passed |
| Copy first question and reopen from desktop shortcut | Passed | Passed |
| Additional visible console windows sampled during setup and restart | 0 | 0 |
| Direct tool call through the installed local MCP helper | Lid height 5.2 mm | Lid height 5.2 mm |
| Skip setup → More → Assistants → Glimmer Workshop | Start new chat visible | Start new chat visible |

The script selected the existing favorite and stopped at **Start new chat**. It did not send a message through the desktop composer. The [separate conversation tests](#first-conversation) used the same model files and prompts on earlier builds. IQ3_XXS completed the sample. IQ4_XS did not. The launcher still suggests IQ4_XS for a desktop 5070 Ti. The current online guide recommends IQ3_XXS for a first trial. This is a documentation change only.

The test driver used Python 3.13 so installing Python 3.12 could not replace its interpreter. For the missing-software case it removed Node.js on the disposable machine and hid the development Python commands from the app. No user terminal input was required. One-second window samples cannot exclude a brief flash. The runner automated the vendor installer, so the standard Windows permission dialogs and SmartScreen remain unverified.

The [1.6.3 installer](https://github.com/RyuNinja00/Glimmer-Assistant/releases/tag/workshop-v1.6.3) adds a welcome-screen hint and [bounded discovery retries](CAPABILITIES.md#windows-first-run). The [first manual 1.6.2 trial](https://github.com/RyuNinja00/Glimmer-Assistant/actions/runs/50889967813/attempts/1) stopped during a confirmation check before the connector record was written. The diagnostic could not isolate the exact assertion. No security checks were relaxed.

## 1.6.2 verification

The [1.6.2 installer](https://github.com/RyuNinja00/Glimmer-Assistant/releases/tag/workshop-v1.6.2) packages the simplified first-run guide. The [change from 1.6.1](https://github.com/RyuNinja00/Glimmer-Assistant/compare/workshop-v1.6.1...workshop-v1.6.2) covers documentation, the release manifest and the Windows assembly version. Installer logic, dependencies, models and assistant settings stayed the same. An anonymous download matched the local signed executable and public certificate. All 278 embedded files matched the tagged tree.

Windows reported an untrusted root for the self-signed publisher. The SHA-256 content check, signature, DigiCert timestamp countersignature and altered-byte control passed. The certificate remained outside trusted roots and publishers. No trust settings were changed.

The [two-profile test](https://github.com/RyuNinja00/Glimmer-Assistant/actions/runs/50887939031) had two failed jobs. Both installers reached ready, registered one favorite and one connector, exposed 21 tools and returned 5.2 mm from a direct MCP inspection. No additional console windows were seen in once-per-second samples during setup. Brief flashes between samples are possible.

- With IQ3_XXS, the shortcut passed. A welcome dialog blocked the test driver’s attempt to open More. The public guide now includes **Skip setup**. A [new attempt](https://github.com/RyuNinja00/Glimmer-Assistant/actions/runs/50889967813/attempts/2) passed setup, shortcut and direct inspection, then clicked Skip setup. It stopped because Windows combined the Assistants item and New assistant shortcut into one accessible name. The 1.6.3 driver selects the existing menu row.
- With IQ4_XS, both missing packages installed. The original hosted Python path became unavailable, so the driver could not test that shortcut. Pinning the path alone did not fix the driver. This test deliberately hid an existing development interpreter, which differs from a PC without Python. The installed Unsloth Studio interpreter still worked.

## Repeat the desktop check

Maintainers can run [Windows first run (manual)](../.github/workflows/windows-first-run.yml) from the Actions tab on main. It uses the [pinned test driver](https://github.com/RyuNinja00/Glimmer-Assistant/tree/90084a3d62a72c645920dde460b77f5c549c219e/tests) on a disposable Windows machine. It covers the public 1.6.3 download, both models, both Unsloth Desktop install modes, the shortcut, a direct local CAD call and finding the assistant. The Chat only job simulates missing prerequisites and uses IQ4_XS. The full job uses IQ3_XXS. A separate test covers model-generated replies. The workflow has read-only repository access and no push trigger. The launcher and guide require no GitHub account.

## 1.6.1 installation trials

The [self-signed 1.6.1 release](https://github.com/RyuNinja00/Glimmer-Assistant/releases/tag/workshop-v1.6.1) completed installation and a second launch on two disposable Windows Server 2025 x64 machines. The testers used graphical controls for setup, model selection, consent and restart. A friend following the guide can leave the terminal closed.

| [Clean Windows run](https://github.com/RyuNinja00/Glimmer-Assistant/actions/runs/50880874030) | Chat only | Full Unsloth Desktop |
| --- | --- | --- |
| Selected model | IQ4_XS, 15.2 GB | IQ3_XXS, 11.1 GB |
| Open before installing Unsloth Desktop, decline and verify no extraction | Passed | Passed |
| Select install mode and click Get Started | Passed | Passed |
| Install dependencies, test Chromium, memory and a sample CAD build | Passed | Passed |
| Download, check and load the model on CPU | Passed | Passed |
| Reach Workshop is ready, check the registered assistant, connector and 21 tool names | Passed | Passed |
| Check installed executable, shortcut and Copy first question | Passed | Passed |
| Close Glimmer, open the desktop shortcut and click Start Glimmer | Passed | Passed |
| Approximate time from job start through second launch | 10 min 49 sec | 9 min 7 sec |

Times include test preparation and internet downloads. A home connection may take longer. The larger model ran with the smaller Unsloth Desktop install. These two combinations do not establish the effect of install mode on performance.

## Missing software and consent

- Both model tests started with no Glimmer or Unsloth Studio data. The hosted machines already had development tools. A [separate run](https://github.com/RyuNinja00/Glimmer-Assistant/actions/runs/50881127050) exercised missing Python. A Microsoft Store agreement prevented the test driver from removing Node.js in that run.
- In the [corrected prerequisite test](https://github.com/RyuNinja00/Glimmer-Assistant/actions/runs/50882637700), the test driver selected the WinGet source to remove Node.js on a disposable machine and hid the hosted Python launchers from the app. Clicking **Yes** installed Node.js LTS and Python 3.12 through Windows Package Manager. Browser, memory and CAD checks passed. Clicking **No** at the model download prompt left no Workshop assistant record.
- A [combined trial](https://github.com/RyuNinja00/Glimmer-Assistant/actions/runs/50886096187) accepted both prerequisites and the IQ3_XXS download. The launcher reached ready and the registration check passed. The CI driver's Python command resolved to a Windows Store alias on its next step. The follow-up test records the driver’s executable path before setup. Glimmer already uses a separate, explicit interpreter path.

## First conversation

The [test driver](https://github.com/RyuNinja00/Glimmer-Assistant/blob/4b6dae3/tests/first_chat.py) used the installed favorite and the local Unsloth Studio streaming API to ask the same question as the button. It checked for one favorite and one connector, allowed only the expected tray lid inspection when prompted and required both an actual tool result and a reply containing 5.2. The launcher check alone establishes tool discovery.

**IQ3_XXS passed.** The [full installation](https://github.com/RyuNinja00/Glimmer-Assistant/actions/runs/50880874030/job/157051861544) reported 16,384 tokens and q8_0 cache. It dispatched the inspection and included 5.2 in the final reply in 1,553 seconds on CPU. The UI clipboard check and the streamed answer are separate tests. The driver did not paste and send a message in the desktop composer.

The [first IQ4_XS job](https://github.com/RyuNinja00/Glimmer-Assistant/actions/runs/50880874030/job/157051860932) loaded the model with 16,384 tokens, completed the shortcut and catalog checks and reached the 40-minute job limit during the question. There was no verified tool event before the timeout.

The [1.6.2 retry with a longer limit](https://github.com/RyuNinja00/Glimmer-Assistant/actions/runs/50888516340) passed the desktop shortcut and direct MCP measurement. The local inference stream remained active for over 15 minutes, then reset with Windows error 10054 before a model-initiated inspection was confirmed. There is no verified IQ4_XS reply or confirmed explanation for the reset. IQ3_XXS is the better-supported first trial. The app’s desktop 5070 Ti suggestion stays unchanged.

A separate comparison on the existing Windows 11 RTX 4070 Ti used the published instructions and sample question. The live tool returned 5.2 and the answer included 5.2 in about 14 seconds. That machine has a tuned 49,152-token IQ3_XXS profile and a different model file size from the current download. Keep its results separate from the new profiles.

## Failure history and fix

1. An [initial wait](https://github.com/RyuNinja00/Glimmer-Assistant/actions/runs/50876834474) and [universal installer retry](https://github.com/RyuNinja00/Glimmer-Assistant/actions/runs/50877687004) missed a required **Get Started** click. The guide now explains this second step. The driver also checks that the Chat only checkbox actually changed.
2. Signed 1.6 failed at browser installation with [full](https://github.com/RyuNinja00/Glimmer-Assistant/actions/runs/50879097740) and [Chat only](https://github.com/RyuNinja00/Glimmer-Assistant/actions/runs/50879461214). The [isolated reproduction](https://github.com/RyuNinja00/Glimmer-Assistant/actions/runs/50880179322) found npm 10.9.9 on Node 22.24.0 looking for package.json at the app root despite the prefix option. CAD dependency resolution passed independently.
3. [Version 1.6.1](https://github.com/RyuNinja00/Glimmer-Assistant/commit/ac61b0854da08b7573b7205848813a39d79667e1) runs npm inside `work/tools`, checks for the package manifest and npm, and keeps package scripts disabled. The [regression test](../tests/windows_setup.py) checks the working directory and missing npm. The owner requested a working graphical setup. No changes were made to the model profiles, prompt, tool catalog or user permissions.

## What was tested and what remains

- The signed-out browser check followed the original GitHub download and the [Unsloth website](https://unsloth.ai/download/windows). The website displayed **Download for Windows**. An automated HTTP request received 403. The test used the installer URL from the website. The [Windows driver](https://github.com/RyuNinja00/Glimmer-Assistant/blob/4b6dae3/tests/first_run.py) read the Glimmer link from the 1.6.1 tag README and verified both downloads.
- Test infrastructure launched the official Unsloth Desktop 0.1.940-beta installer silently and automated the desktop controls. Commands in the test logs belong to the driver. The first vendor installer dialogs, browser download warnings, Windows SmartScreen, elevation and a standard non-admin Windows 11 account still need manual testing. The self-signed certificate does not establish a trusted Windows publisher.
- Reopening the shortcut kept Unsloth Studio running. A full reboot, cold launch of both apps, real desktop GPU detection, 5070 Ti memory fit, every individual tool, interrupted live downloads, mixed existing installations, removal and a live rollback remain unverified on the disposable machines. See [GPU guidance](NVIDIA.md) and [the verification and recovery record](CAPABILITIES.md#windows-first-run).
- Local checks covered the packaged app, isolated Chromium, CAD, project memory, installer regressions and simulated registration. The existing workstation’s files, private registration, 21-tool inventory and model profile were checked separately. No replacement of the existing installation was needed.
- For the exact 1.6.3 source and embedded files use the tag. The pinned workflow on main and subsequent guide and evidence updates are separate. The test-only branch is separate and uses disposable hosted runners. The installer includes a manual workflow definition. Its separate test scripts and machine preparation are never run by the installer. No private chats, keys, registration records or model weights are distributed.

| Download | SHA-256 |
| --- | --- |
| Glimmer.exe 1.6.3 | `36fd152fc579b07fc7ad366c6c73dce1c0b641a1e3ba934181b6f332d2025652` |
| Glimmer.exe 1.6.2 | `5767eda55be9aa6ac96fd6535d5079f2e9d204ecb0550bcbe230ee42c5d400c7` |
| Glimmer.exe 1.6.1 | `b2f5dedf50ab0071febf57d9d16e1266b69c2ad860fd859c26e617418326a8a0` |
| Glimmer-Workshop.cer, optional public certificate | `f70155223a85ff276085621e05da6a12e552c120269963f7c3751e1e776d4cf7` |
| [Unsloth Desktop universal installer](https://github.com/unslothai/unsloth/releases/download/v0.1.940-beta/Unsloth-Desktop-Windows.exe) | `c2391f60ad5ab3065555c5e554cfdcd7b7b9798c8c62e6c10b59a6f6eb07daaf` |
