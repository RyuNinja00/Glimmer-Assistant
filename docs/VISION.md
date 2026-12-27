# On-demand local vision (Option A)

[Integrated Windows checks](WINDOWS-PROMPT-REUSE.md) exercise the CPU model through the actual screenshot and CAD tools. For screenshots, direct transcription requests such as “Read the headings” use OCR and ask the worker to mark absent labels. For a layout review, ask about alignment, clipping or overlap. Check `vision.mode` and verify important text independently. For generated CAD previews, `view_layout` lists the four panel positions. A simple question such as “Is the lower-left panel isometric?” also returns `panel_identity` from the renderer. The model reads the printed name from that panel alone. Code compares the transcribed name in `vision.panel_read` with the claim. Use the renderer’s label if they disagree.

Glimmer Workshop supports an optional, decoupled local vision worker (`outputs/Glimmer-Studio/vision_worker.py`) exposed through the read-only `inspect_image` tool and optional `vision_question` verification on `browser_read`, `test_page`, `inspect_cad`, and `build_cad`.

It is designed specifically for **12 GB–16 GB consumer NVIDIA GPUs** (RTX 4070 Ti / RTX 5070 Ti) where loading Muse-Glimmer 1.5's own 2.06–3.85 GB vision projector into VRAM would evict LLM layers or KV cache and slow down text generation.

## How the separate image worker runs

1. **CPU by default.** Workshop hides CUDA devices from the CPU child and requests `-ngl 0 --no-mmproj-offload`. It leaves the main text model settings alone. The two processes still share host RAM, CPU and memory bandwidth. Check actual GPU usage on your hardware.
2. **Warm-on-demand sidecar with idle auto-unload:** The worker stays stopped (0 bytes RAM, 0% CPU) until the first vision request. Once started, it remains warm in system RAM across follow-up calls for `idle_ttl_seconds` (default `300` seconds = 5 minutes), then terminates automatically to reclaim RAM.
3. **Overlapped background prewarm:** Passing `vision_question` on `browser_read` (with `image_count`), `test_page`, `inspect_cad` (for `.stl`), or `build_cad` starts `prewarm_async()` *before* Chromium or CadQuery finishes, hiding cold-start load time behind browser/CAD work. Concurrent callers ride the same startup cleanly without double-spawning.
4. **Resolution & token budgeting (`detail` profiles):** Pillow normalizes, strips EXIF, composites alpha on neutral gray, and resizes before base64 encoding:
   - `fast` *(default)*: 448 px max edge, JPEG q82, 160 max tokens — lowest CPU patch-encoding latency for photo checks and verification.
   - `balanced`: 768 px max edge, JPEG q88, 320 max tokens — UI layouts, charts, diagrams, 4-view CAD renders (`cad_preview.py`).
   - `high`: 1280 px max edge, JPEG q92, 640 max tokens — dense OCR, screenshots, fine labels.
5. **Answer handling.** The worker requests direct answers. Muse-Glimmer image requests also ask for low reasoning effort because its template can ignore the thinking switch. This only affects the image worker. A timeout, truncated answer or missing final response produces an error. A model may still be wrong. Only a `match` verdict counts toward `vision_matches`.
6. **CPU threads & model-size guidance.** The default tries to leave capacity for the main model. Running a 30B model on CPU took 88–118 s per uncached image in the Windows audit and exceeded the 60 s default timeout; `vision_worker.py --status` now reports `model_size_gb` and adds a non-blocking `latency_warning` when a CPU model+mmproj pair exceeds 6 GB.
7. **Pixel checks and cache.** Pillow examines transparency first, including PNG color keys. Invisible placeholders can be identified without inference. Explicit pixel questions and small visible icons still work. Repeated inspections can reuse a cache entry. OCR and UI text retain case. Time varies with image size and hardware.
8. **Single-call batching & built-in visual checks:** `inspect_image(files=[...])` inspects up to 4 local images in one turn. `test_page(..., screenshots=true, vision_question=...)` saves 390/1280px PNGs in `Results/Check-.../` and checks UI layout. `build_cad(..., preview=true)` and `inspect_cad(..., vision_question=...)` use `cad_preview.py` (pure Python + Pillow) to render 4-view shaded STL PNGs (Front, Right, Top, Isometric).

## Setup on Windows

Workshop has a dedicated vision worker. A source upgrade does not download vision weights or change the vision settings of your main text model. To check your actual connector, ask Workshop to call `inspect_image(action="status")`. With automatic local setup, `configured: false` means the worker could not resolve a usable model, projector and server. A stopped, configured worker starts on demand. Displaying a cover in chat works independently of these model files.

No extra inference runtime is required—Workshop auto-discovers Unsloth Studio's bundled `llama-server.exe` under `~/.unsloth/llama.cpp` or `~/.unsloth/studio`.

1. Select a compact multimodal GGUF and its matching projector (target **<4 GB total** for responsive CPU inference; check available RAM, compatible llama.cpp version and accuracy on your hardware):
   - **Recommended compact CPU sidecars (~1.5–2.5 GB total):** `Qwen3-VL-2B-Instruct` (Q4_K_M + Q8_0/F16 mmproj), `Qwen3.5-2B`, or `Gemma-4-E2B`.
   - **Sharper OCR / UI detail (~2.8–4.0 GB total):** `Qwen3-VL-4B`, `Qwen3.5-4B`, or `Gemma-4-E4B` (benchmark CPU latency vs the 60 s timeout or run on a second GPU).
2. Drop the single model `.gguf` and matching `mmproj*.gguf` into `Models/Vision/` inside your Glimmer Workshop root—**or** double-click `outputs/Glimmer-Studio/Vision settings.cmd` to point to existing files or a separate local GPU (`device: "gpu"`, `gpu_device: "CUDA1"`).
3. Refresh the Workshop connector in Unsloth Studio (`Enable Workshop.cmd` or connector refresh) so Unsloth Studio discovers all tools (27 in RC3) (including `inspect_image`, `search_project`, and the updated `browser_read` schema) and start a fresh chat.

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

## Verify the running Studio connector releases memory

The CLI above starts its own Python process and therefore its own vision manager. Its
status and unload cannot prove that a different, already running Studio connector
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

The subprocess receipts are intended to make residency measurable; they do not
change inference defaults or measure real GPU memory themselves. The compact
CPU worker's earlier measurements are a separate baseline, not a new result.

## Security boundaries & honesty

- **Strictly local loopback:** `llama-server` binds only to `127.0.0.1` on an ephemeral port, uses a per-process random `LLAMA_API_KEY` passed only via environment variable (never CLI arguments), strips unrelated environment variables from the child process, and rejects any non-loopback `endpoint_url`.
- **File boundaries:** `inspect_image` resolves paths solely through Workshop's `locate(..., ASSETS)` checks (regular `Inbox/` or `Results/` files only, no symlinks/hardlinks, no sensitive filenames, 8 MB cap).
- **Honest provenance:** Every reply distinguishes `visually_verified: true/false`, `verified_by` (`local_vision_worker`, `deterministic_pixel_check`, or `pixel_stats_only`), and `visually_verified_count` separately from `attached_count`. If no model is configured, deterministic pixel stats return cleanly with `visually_verified: false`.

## Rollback

- **Disable without reverting code:** Set `"enabled": "off"` in `outputs/Glimmer-Studio/Vision settings.json` (or via `Vision settings.cmd`)—zero worker processes will spawn, while every tool remains registered and `inspect_image` falls back to <5 ms Pillow stats.
- **Full rollback to 21-tool `61ba146`:** Restore your pre-update backup of `outputs/Glimmer-Studio/` (`workshop.py`, `browser_reader.py`, `health.py`, `controls.py`, `Instructions.txt`) and remove `vision_worker.py`, `Vision settings.json`, and `Vision settings.cmd`, then refresh the Workshop connector in Unsloth Studio.
