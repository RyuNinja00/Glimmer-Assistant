# On-demand vision for Glimmer Workshop

**RC5.2 on Windows** can use Qwen3-VL-2B-Instruct to read images on the CPU. Muse-Glimmer stays loaded for chat. You can leave its built-in vision disabled. This is optional and the stable 1.6.3 installer does not provide this setup.

## Set up Qwen on Windows

**[RC5.2 Windows app](SETUP.md).** Leave **Include on-demand Qwen vision** checked. Choose **Set up Glimmer** for a fresh installation or **Update Glimmer** for the supported signed 1.6.3 upgrade. Clear the box if you prefer to skip vision. When upgrading from the original RC5, the box starts clear. Leave it clear to keep your setup or select it to add Qwen. A chat model that is already loaded still takes priority.

**Source installation.** Accept the Qwen offer in **Install Glimmer.cmd** or **Update Glimmer.cmd**. Starting your usual Workshop does not initiate a download.

Setup downloads the model and its matching image projector from Qwen on Hugging Face. Allow about 1.93 GB of data and 2.2 GB of free space in addition to the chat model and tools. Setup checks the size and SHA-256 of each file before placing the verified pair in **Models → Vision**. No account, manual file selection or chat model change is required.

## If the first image takes too long

**Configured** means Glimmer found the files. New RC5.2 installations allow up to two minutes for startup. The original RC5 app allows 45 seconds by default. Updates keep your saved settings. The first request starts Qwen on the CPU. Wait for the tool to finish before sending the same request again. If it reports a timeout, close other memory-intensive apps, check the status of **inspect_image** and try one small image again. If the worker stopped after the error, the next request starts it again. Keep the chat model and verified Qwen files in place.

If the error repeats, record which model you selected and the exact error without sharing private paths or images. You can continue with text tasks. See [the Windows trials](RC5-VALIDATION.md) for what has been verified.

### Repeated startup timeouts after an upgrade to RC5.2

Upgrades preserve the previous **Vision settings.json**. If you have never customized vision and still hit a 45-second startup timeout, you can use the RC5.2 defaults without editing a file.

1. Finish any image tasks. In the installed app, click **Open my files**. Copy **Vision settings.json** to a private backup folder outside Glimmer.
2. Open the [RC5.2 settings file on GitHub](https://github.com/RyuNinja00/Glimmer-Assistant/blob/a297d187182cea0fb7cc6312bd542a8ca78145f2/outputs/Glimmer-Studio/Vision%20settings.json) and choose **Download raw file**. Check that the downloaded filename is **Vision settings.json**. Copy it into the folder from step 1, replacing the original after backing it up.
3. Ask Glimmer to unload the image worker and try your image again. To undo the change, copy your backup back and unload the worker.

**If you customized vision**, keep your file. Replacing it would reset your custom settings. For an advanced repair, back up that file and change only `startup_timeout_seconds` to `120`. The per-image request limit is independent. A startup timeout alone does not require downloading either model again.

## If vision setup pauses

You can keep using chat. In the installed RC5 app, select **Set up or check Qwen vision** and click **Start Glimmer**. Source users can rerun **Install Glimmer.cmd** from the same folder. Setup resumes interrupted transfers when the server supports it and reuses verified files. A failed download check leaves the unverified file out of the vision folder.

If an existing file fails verification, move that file somewhere safe before retrying. If you use custom paths, another model, a local endpoint, GPU mode or disabled vision, setup keeps your choice. See [existing configurations](#existing-configurations). Restoring 1.6.3 keeps downloaded models and projects.

## Try it

Click **Add files** in the Windows app to copy a screenshot into the Workshop Inbox. For a source installation, use **Add files.cmd** in **outputs → Glimmer-Studio**. Use the filename it gives you. For example, ask **“Use inspect_image to read the text in Inbox/panel.png. Tell me which words are unclear.”** A chat attachment and a Workshop Inbox file are separate. A displayed image alone does not mean Qwen analyzed it.

The first request loads Qwen. Follow-up requests reuse the worker. A repeated question about the same image can reuse a cached answer. After five minutes of inactivity the default CPU worker exits. To stop it sooner, ask **“Unload the local vision worker and confirm it stopped.”** This cancels unfinished managed vision work. The next new image can load it again.

If status says `configured: false`, check that you put both completed files in the active installation, alongside each other in **Models → Vision**. Check that Unsloth Studio is installed. If the tool reports only pixel statistics, it has not read the image with Qwen. A fully transparent image can be identified without starting Qwen.

## Existing configurations

For the Windows app, the installation folder is `%LOCALAPPDATA%\GlimmerWorkshop`. Paste that path into File Explorer’s address bar. For a source installation, open the folder containing **Start Glimmer.cmd**.

The default `auto` setting discovers one local model and a matching projector. Explicit file paths, a separate endpoint or a disabled worker take precedence. **Vision settings.cmd** in **outputs → Glimmer-Studio** can point to an existing pair. Keep your current paths for rollback. To choose another pair, select both matching files together. Avoid mixing pairs in the discovery folder.

Source updates preserve the model folder and existing vision settings. To undo the automatic setup, unload the worker and move the two files you added out of **Models → Vision**. Check status again. Moving the files back restores automatic discovery. No change to your main model is needed.

## Manual setup for earlier RC5 source builds

1. Open your usual Glimmer folder in File Explorer. Find **Start Glimmer.cmd** and **work**. Create a folder named **Models** here if needed, then a folder named **Vision** inside it.
2. Download both files below from [Qwen on Hugging Face](https://huggingface.co/Qwen/Qwen3-VL-2B-Instruct-GGUF/tree/52d6c8ffea26cc873ac5ad116f8631268d7eb503). Together they take about **1.93 GB**. Keep the filenames unchanged. The projector lets the model interpret images.
3. Put the two finished downloads in **Models → Vision**. Use only this pair in that folder. If you already use another vision model or a custom endpoint, keep it intact and see [existing configurations](#existing-configurations).
4. Open your **Glimmer Workshop** favorite in Unsloth Studio. Ask **“Check the status of inspect_image. Which model and device are configured?”** Expect the Qwen filename, `cpu` and `configured: true`. A stopped worker is ready to load. With the default settings you can add the files while Workshop is running.

| Download both files | Size |
| --- | ---: |
| [Qwen3VL-2B-Instruct-Q4_K_M.gguf](https://huggingface.co/Qwen/Qwen3-VL-2B-Instruct-GGUF/resolve/52d6c8ffea26cc873ac5ad116f8631268d7eb503/Qwen3VL-2B-Instruct-Q4_K_M.gguf?download=true) | 1,107 MB |
| [mmproj-Qwen3VL-2B-Instruct-F16.gguf](https://huggingface.co/Qwen/Qwen3-VL-2B-Instruct-GGUF/resolve/52d6c8ffea26cc873ac5ad116f8631268d7eb503/mmproj-Qwen3VL-2B-Instruct-F16.gguf?download=true) | 819 MB |

The links download the exact revision tested on Windows. [File sizes and SHA-256 checksums](../evidence/qwen-vision.json) are available for verification. GitHub ships the worker and instructions. The model files stay on your PC.

## Installed Windows results

On December 27, 2026, the installed RC5 Workshop connector used the two files above on CPU with Muse-Glimmer loaded. A transparent placeholder left Qwen stopped. A generated red rectangle with the label **KITE 27** produced these results.

| Request | Result | Seconds |
| --- | --- | ---: |
| First image, including model startup | Correctly identified red | 5.85 |
| Same image, new question | Correctly rejected green | 3.05 |
| Read the label | KITE 27 | 2.65 |
| Repeat the first request | Cached answer | 0.08 |

The worker exited after **300.6 seconds** idle. The connector stayed configured with 27 tools. The process used zero GPU layers and CPU projector processing. The favorite, tool permissions and text model profile stayed unchanged. These are single observations through the installed tool connector. Desktop chat latency, VRAM savings and performance on a second GPU were not measured. Check important text against the image and use measured geometry for dimensions.

## How Workshop uses images

[Integrated Windows checks](WINDOWS-PROMPT-REUSE.md) exercise the CPU model through the actual screenshot and CAD tools. For screenshots, direct transcription requests such as “Read the headings” use OCR and ask the worker to mark absent labels. For a layout review, ask about alignment, clipping or overlap. Check `vision.mode` and verify important text independently. For generated CAD previews, `view_layout` lists the four panel positions. A simple question such as “Is the lower-left panel isometric?” also returns `panel_identity` from the renderer. The model reads the printed name from that panel alone. Code compares the transcribed name in `vision.panel_read` with the claim. Use the renderer’s label if they disagree.

Glimmer Workshop supports an optional, decoupled local vision worker (`outputs/Glimmer-Studio/vision_worker.py`) exposed through the read-only `inspect_image` tool and optional `vision_question` verification on `browser_read`, `test_page`, `inspect_cad`, and `build_cad`.

A separate CPU model lets you keep the existing GPU allocation for chat on 12 GB and 16 GB systems. CPU vision still needs system memory and competes for CPU time.

## How the separate image worker runs

1. **CPU by default.** Workshop hides CUDA devices from the CPU child and requests `-ngl 0 --no-mmproj-offload`. It leaves the main text model settings alone. The two processes still share host RAM, CPU and memory bandwidth. Check actual GPU usage on your hardware.
2. **Automatic unload.** A new image request starts the process when needed. The default idle interval is 300 seconds. Setting `idle_ttl_seconds` to zero keeps the worker loaded until it is stopped explicitly.
3. **Overlapped background prewarm:** Passing `vision_question` on `browser_read` (with `image_count`), `test_page`, `inspect_cad` (for `.stl`), or `build_cad` starts `prewarm_async()` *before* Chromium or CadQuery finishes, hiding cold-start load time behind browser/CAD work. Concurrent callers ride the same startup cleanly without double-spawning.
4. **Resolution & token budgeting (`detail` profiles):** Pillow normalizes, strips EXIF, composites alpha on neutral gray, and resizes before base64 encoding:
   - `fast` *(default)*: 448 px max edge, JPEG q82, 160 max tokens — lowest CPU patch-encoding latency for photo checks and verification.
   - `balanced`: 768 px max edge, JPEG q88, 320 max tokens — UI layouts, charts, diagrams, 4-view CAD renders (`cad_preview.py`).
   - `high`: 1280 px max edge, JPEG q92, 640 max tokens — dense OCR, screenshots, fine labels.
5. **Answer handling.** The worker requests direct answers. Muse-Glimmer image requests also ask for low reasoning effort because its template can ignore the thinking switch. This only affects the image worker. A timeout, truncated answer or missing final response produces an error. A model may still be wrong. Only a `match` verdict counts toward `vision_matches`.
6. **CPU threads & model-size guidance.** The default tries to leave capacity for the main model. Running a 30B model on CPU took 88–118 s per uncached image in the Windows audit and exceeded the 60 s default timeout; `vision_worker.py --status` now reports `model_size_gb` and adds a non-blocking `latency_warning` when a CPU model+mmproj pair exceeds 6 GB.
7. **Pixel checks and cache.** Pillow examines transparency first, including PNG color keys. Invisible placeholders can be identified without inference. Explicit pixel questions and small visible icons still work. Repeated inspections can reuse a cache entry. OCR and UI text retain case. Time varies with image size and hardware.
8. **Single-call batching & built-in visual checks:** `inspect_image(files=[...])` inspects up to 4 local images in one turn. `test_page(..., screenshots=true, vision_question=...)` saves 390/1280px PNGs in `Results/Check-.../` and checks UI layout. `build_cad(..., preview=true)` and `inspect_cad(..., vision_question=...)` use `cad_preview.py` (pure Python + Pillow) to render 4-view shaded STL PNGs (Front, Right, Top, Isometric).

<a id="setup-on-windows"></a>

## Other models and devices

For the tested combination, follow [Set up Qwen on Windows](#set-up-qwen-on-windows). Workshop looks for the local `llama-server.exe` supplied by Unsloth Studio. Alternative compact models include Qwen3.5-2B and Gemma-4-E2B. Assess their accuracy, memory and latency separately. To use a second GPU, verify its device ID before changing **Vision settings.cmd**. Leave CPU selected for the setup measured here.

## Benchmarking on physical hardware

The [Windows compact CPU test](WINDOWS-VISUAL-VALIDATION.md) measured Qwen3-VL-2B-Instruct Q4_K_M with its F16 projector. It passed the corrected basic fixture in 3.56–6.16 seconds per uncached request but misidentified one CAD view. The [earlier 30B trial](WINDOWS-AUDIT.md) exceeded the default timeout. Keep visual checks optional and use geometry tools for measurements. The other suggested compact models have not been validated here.

Run the built-in cold / warm / cached latency benchmark against a local image using Unsloth Studio's Python interpreter:

```powershell
$studioPython = Join-Path $env:USERPROFILE '.unsloth\studio\unsloth_studio\Scripts\python.exe'
& $studioPython -I -B outputs/Glimmer-Studio/vision_worker.py --status
& $studioPython -I -B outputs/Glimmer-Studio/vision_worker.py --benchmark "outputs/Glimmer-Studio/Inbox/sample.png" --mode verify --detail fast --question "What is clearly visible?"
```

Before relying on visual verification for a new model, test three known local fixtures per [HARNESS-DEVELOPMENT.md](HARNESS-DEVELOPMENT.md#next-engineering-work):
1. A clear **match** example.
2. A **near miss** (similar object with a different color/detail).
3. An **uncertain / low-resolution** example (confirming the worker reports `Uncertain` instead of guessing).

<a id="verify-the-running-studio-connector-releases-memory"></a>

## Verify worker shutdown in Unsloth Studio

The CLI above starts its own Python process and therefore its own vision manager. Its
status and unload cannot prove that a different, already running Unsloth Studio connector
has stopped. Use the following calls in one **actual Workshop connector session**,
on a disposable copy of the configuration and known non-private image fixtures.

1. Keep the same 49,152-token Glimmer text profile and the compact Qwen3-VL-2B
   Q4_K_M + F16 projector on CPU as the initial 12 GB GPU comparison. Leave
   the text model loaded. Keep other model workloads idle. Select a positive
   test idle TTL (for example 15 seconds); 0 means **never** expire, not unload
   immediately. GPU mode with 0 TTL now reports a warning. Existing defaults
   and explicit settings are not silently changed.
2. Call `inspect_image(action="status")` before a vision task. A stopped owned
   manager should have `process_id: null`. Run a fixed text-only task in a fresh
   chat and record first-token latency and generated tokens/s. Repeat its text
   timing with the same model, context and sampling settings, not a new model.
3. Call `inspect_image(file="Inbox/fixture-a.png", question="Read the label", mode="ocr")`,
   then inspect a different known image before the TTL expires. Record
   `cold_start`, `load_ms`, `inference_ms`, `total_ms` and correctness.
   Repeat the exact second request to distinguish cache latency from inference.
   Include a near miss and a low-resolution uncertain example.
4. Use `inspect_image(action="status")` to capture the managed worker PID and
   active request count. While the image worker is warm, repeat the matched
   text timing. Observe dedicated VRAM and host RAM with Windows Task Manager
   and a separate terminal; for total GPU usage use:
   `nvidia-smi --query-gpu=memory.used,memory.total --format=csv -l 1`.
   Windows WDDM may not expose per-process GPU memory through nvidia-smi.
   Check the managed PID in Task Manager or
   `Get-Process -Id <worker-pid> -ErrorAction SilentlyContinue`.
5. Let the TTL expire without further image calls. Status should return
   `process_id: null` and `last_stopped_pid` matching the old PID; independently
   verify the process exited. Inspect a previously unused image to confirm
   a new cold start. Test explicit `inspect_image(action="unload")` too. Its
   `exit_confirmed: true` means the owned process exited, not that a GPU counter
   was measured. `stop_unconfirmed` means the handle is retained for cleanup;
   check status again. An externally owned loopback endpoint is not stopped.
   Managed unload also invalidates vision work already preparing images or
   waiting for a response, including remaining images in a batch. Such work
   cannot restart the owned worker or publish a new verified observation
   after the unload fence; an old call may still unwind before returning.
   A fresh image request can start a new worker as usual, and completed
   cached results remain valid.
6. Repeat text timing after release and compare cold/warm/post-release VRAM,
   RAM, first-token latency and generation rate across matched runs. Record any
   loss of text context or accuracy. Do not report a speed improvement based
   on fixture servers, cache hits alone or unverified memory configuration.

Process exit confirms that the worker stopped. Use a separate measurement
to assess GPU memory or changes to chat speed.

## Security boundaries & honesty

- **Strictly local loopback:** `llama-server` binds only to `127.0.0.1` on an ephemeral port, uses a per-process random `LLAMA_API_KEY` passed only via environment variable (never CLI arguments), strips unrelated environment variables from the child process, and rejects any non-loopback `endpoint_url`.
- **File boundaries:** `inspect_image` resolves paths solely through Workshop's `locate(..., ASSETS)` checks (regular `Inbox/` or `Results/` files only, no symlinks/hardlinks, no sensitive filenames, 8 MB cap).
- **Honest provenance:** Every reply distinguishes `visually_verified: true/false`, `verified_by` (`local_vision_worker`, `deterministic_pixel_check`, or `pixel_stats_only`), and `visually_verified_count` separately from `attached_count`. If no model is configured, deterministic pixel stats return cleanly with `visually_verified: false`.

## Rollback

For automatic setup, follow [the removal steps](#existing-configurations). To keep the files but disable local inference, unload the worker and choose `off` in **Vision settings.cmd**. All tools stay registered. To switch back, choose `auto`. For a source version rollback, use the [matching source update backup](SETUP.md#update-a-source-installation).
