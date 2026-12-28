"""Offline unit and real-subprocess integration tests for Option A local vision worker.

Tests deterministic Pillow analysis, blank placeholder fast-path, false-positive protection
for small icons and explicit pixel queries, resolution/token budgeting, real loopback
subprocess lifecycle (cold start, warm reuse, overlapped prewarm, idle auto-unload,
crash recovery, auth header + non-CLI API key), loopback-only endpoint enforcement,
and Workshop MCP inspect_image + browser_read integration.
"""
import base64
import io
import json
import os
from pathlib import Path
import stat
import sys
import tempfile
import textwrap
import time
import threading
import unittest
from unittest.mock import patch

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
STUDIO = ROOT / "outputs/Glimmer-Studio"
sys.path[:0] = [str(ROOT / "tests"), str(STUDIO)]

from harness_v2 import load_workshop_with_stub


FAKE_SERVER_CODE = textwrap.dedent("""\
    import base64, io, json, os, sys, time
    from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
    from pathlib import Path
    from PIL import Image

    args = sys.argv[1:]
    port = int(args[args.index('--port') + 1])
    cfg_file = Path(__file__).with_name('fake_config.json')
    cfg = json.loads(cfg_file.read_text('utf8')) if cfg_file.is_file() else {}
    log_path = cfg.get('log_path', '')
    delay = float(cfg.get('start_delay', 0))
    fail_mode = cfg.get('fail_mode', '')
    expected_key = os.environ.get('LLAMA_API_KEY', '')

    if log_path:
        with open(log_path, 'a', encoding='utf8') as fh:
            fh.write(json.dumps({
                'event': 'start',
                'pid': os.getpid(),
                'argv': args,
                'has_env_key': bool(expected_key),
                'key_in_argv': bool(expected_key and expected_key in ' '.join(args)),
                'leaked_secret': 'CANARY_SECRET' in os.environ,
            }) + '\\n')

    if delay > 0:
        time.sleep(delay)

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, fmt, *a):
            return
        def _auth_ok(self):
            if not expected_key:
                return True
            return self.headers.get('Authorization') == 'Bearer ' + expected_key
        def do_GET(self):
            if self.path == '/health':
                if not self._auth_ok():
                    self.send_response(401); self.end_headers(); return
                self.send_response(200)
                self.send_header('Content-Type', 'application/json')
                self.end_headers()
                self.wfile.write(b'{"status":"ok"}')
                return
            self.send_response(404); self.end_headers()
        def do_POST(self):
            if self.path != '/v1/chat/completions':
                self.send_response(404); self.end_headers(); return
            if not self._auth_ok():
                self.send_response(401); self.end_headers(); return
            if fail_mode == 'http500':
                self.send_response(500); self.end_headers(); self.wfile.write(b'boom'); return
            length = int(self.headers.get('Content-Length', '0'))
            body = json.loads(self.rfile.read(length).decode('utf8'))
            user_parts = body['messages'][-1]['content']
            prompt = user_parts[0]['text']
            data_uri = user_parts[1]['image_url']['url']
            raw = base64.b64decode(data_uri.split(',', 1)[1])
            with Image.open(io.BytesIO(raw)) as im:
                size = list(im.size)
                fmt = im.format
            if log_path:
                with open(log_path, 'a', encoding='utf8') as fh:
                    fh.write(json.dumps({
                        'event': 'infer',
                        'pid': os.getpid(),
                        'prompt': prompt,
                        'system': body['messages'][0]['content'],
                        'temperature': body['temperature'],
                        'size': size,
                        'format': fmt,
                        'max_tokens': body.get('max_tokens'),
                        'enable_thinking': body.get('chat_template_kwargs', {}).get('enable_thinking'),
                        'reasoning_format': body.get('reasoning_format'),
                    }) + '\\n')
            reply = f"Match: observed {size[0]}x{size[1]} {fmt} image for: {prompt}"
            payload = json.dumps({'choices': [{'message': {'content': reply}}]}).encode('utf8')
            self.send_response(200)
            self.send_header('Content-Type', 'application/json')
            self.send_header('Content-Length', str(len(payload)))
            self.end_headers()
            self.wfile.write(payload)

    ThreadingHTTPServer(('127.0.0.1', port), Handler).serve_forever()
""")


def make_png(size, color, mode="RGB"):
    buf = io.BytesIO()
    Image.new(mode, size, color).save(buf, "PNG")
    return buf.getvalue()


def make_patterned_png(size=(240, 160)):
    im = Image.new("RGBA", size, (30, 90, 180, 255))
    for x in range(0, size[0], 4):
        for y in range(0, size[1], 4):
            if (x + y) % 8 == 0:
                im.putpixel((x, y), (240, 220, 60, 255))
    buf = io.BytesIO()
    im.save(buf, "PNG")
    return buf.getvalue()


class VisionWorkerTests(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(self.enterContext(tempfile.TemporaryDirectory())).resolve()
        self.settings_path = self.tmp / "Vision settings.json"
        self.models_dir = self.tmp / "Models" / "Vision"
        self.models_dir.mkdir(parents=True)
        (self.models_dir / "tiny-vlm-q4.gguf").write_bytes(b"fake-gguf")
        (self.models_dir / "mmproj-tiny-vlm-q8.gguf").write_bytes(b"fake-mmproj")
        self.log_path = self.tmp / "server.log"
        self.fake_cfg_path = self.tmp / "fake_config.json"

        self.server_py = self.tmp / "fake_llama_server.py"
        self.server_py.write_text(FAKE_SERVER_CODE, encoding="utf8")
        self._set_fake_server()

        if os.name == "nt":
            self.fake_bin = self.tmp / "llama-server.cmd"
            self.fake_bin.write_text(f'@echo off\r\n"{sys.executable}" -I -B "{self.server_py}" %*\r\n', encoding="utf8")
        else:
            self.fake_bin = self.tmp / "llama-server"
            self.fake_bin.write_text(f'#!/bin/sh\nexec "{sys.executable}" -I -B "{self.server_py}" "$@"\n', encoding="utf8")
            self.fake_bin.chmod(self.fake_bin.stat().st_mode | stat.S_IEXEC)

        import vision_worker
        self.vw = vision_worker
        self.mgr = vision_worker.VisionManager(settings_path=self.settings_path, models_dir=self.models_dir)
        self.addCleanup(self.mgr.unload)
        if os.name == "nt":
            # Terminate the actual fixture server, not a cmd wrapper that orphans Python.
            manager = self.mgr
            original_command = manager._build_command
            manager._build_command = lambda target, port: [
                sys.executable, "-I", "-B", str(self.server_py), *original_command(target, port)[1:]]


    def _set_fake_server(self, start_delay=0.0, fail_mode=""):
        self.fake_cfg_path.write_text(json.dumps({
            "log_path": str(self.log_path),
            "start_delay": start_delay,
            "fail_mode": fail_mode,
        }), encoding="utf8")

    def _write_cfg(self, **overrides):
        cfg = dict(self.vw.DEFAULT_SETTINGS)
        cfg.update(llama_server_path=str(self.fake_bin), idle_ttl_seconds=30, startup_timeout_seconds=15)
        cfg.update(overrides)
        self.vw.save_settings(cfg, self.settings_path)
        return cfg

    def _events(self):
        if not self.log_path.is_file():
            return []
        return [json.loads(line) for line in self.log_path.read_text("utf8").splitlines() if line.strip()]

    def test_deterministic_analysis_and_placeholders(self):
        blank = make_png((1, 1), (0, 0, 0, 0), mode="RGBA")
        stats = self.vw.analyze_image_bytes(blank)
        self.assertTrue(stats["is_fully_transparent"])
        self.assertTrue(stats["is_uniform_blank"])
        self.assertEqual(stats["opaque_pixels"], 0)
        self.assertEqual((stats["width"], stats["height"]), (1, 1))

        # Small 16x16 valid icon must NOT be flagged as transparent placeholder.
        icon = make_patterned_png((16, 16))
        icon_stats = self.vw.analyze_image_bytes(icon)
        self.assertFalse(icon_stats["is_fully_transparent"])
        self.assertFalse(icon_stats["is_uniform_blank"])
        self.assertEqual(icon_stats["opaque_pixels"], 256)
        self.assertGreater(icon_stats["contrast_stddev"], 10.0)

        with self.assertRaises(ValueError):
            self.vw.analyze_image_bytes(b"not an image")

    def test_startup_budget_and_saved_override(self):
        with tempfile.TemporaryDirectory() as tmp:
            config = Path(tmp)/"vision.json"
            defaults = self.vw.load_settings(config)
            self.assertEqual(defaults["startup_timeout_seconds"], 120)
            self.assertEqual(defaults["request_timeout_seconds"], 60)
            self.vw.save_settings(dict(defaults, startup_timeout_seconds=45), config)
            self.assertEqual(self.vw.load_settings(config)["startup_timeout_seconds"], 45)

    def test_loopback_security_and_settings_validation(self):
        self.assertEqual(self.vw.parse_loopback_endpoint("http://127.0.0.1:18872/v1"), ("127.0.0.1", 18872, ""))
        self.assertEqual(self.vw.parse_loopback_endpoint("http://localhost:8090"), ("127.0.0.1", 8090, ""))
        for bad in (
            "https://127.0.0.1:8080/v1",
            "http://example.com:8080/v1",
            "http://192.168.1.20:8080/v1",
            "http://user:pass@127.0.0.1:8080/v1",
            "http://127.0.0.1/v1",
        ):
            with self.assertRaises(ValueError):
                self.vw.parse_loopback_endpoint(bad)

    def test_evidence_then_verdict(self):
        for reply, expected in (
            ("The rectangle is red.\nAnswer: Yes", "match"),
            ("The rectangle is red, not green.\n**Answer: No**", "mismatch"),
            ("No visible text.\nAnswer: Uncertain", "uncertain"),
            ("Yes appears in the picture.", "uncertain"),
            ("Answer: Yes\nAnswer: No", "uncertain"),
            ("Answer: Yes\nMore text", "uncertain"),
            ("Answer: Yesterday", "uncertain"),
            ("Four holes.\nVerdict: Answer: Yes", "match"),
            ("Three holes.\n**Verdict:** Answer: No", "mismatch"),
            ("Verdict: Answer: No\nAnswer: Yes", "uncertain"),
            ("Verdict: Answer: Yes, maybe", "uncertain"),
            ("Match. Answer printed on label.", "match"),
            ("Mismatch: blue", "mismatch"),
        ):
            self.assertEqual(self.vw.verification_verdict(reply), expected)

    def test_timeout_and_partial_answers_never_verify_or_retry(self):
        self._write_cfg()
        img = make_patterned_png((120, 100))
        with patch.object(self.mgr, "_ensure_worker", return_value=("127.0.0.1", 1, "", None, False, 0)):
            for failure in (TimeoutError(), (200, b'{"choices":[{"finish_reason":"length","message":{"content":"MATCH"}}]}')):
                with patch.object(self.mgr, "_http_json", side_effect=[failure]) as post:
                    res = self.mgr.inspect_bytes(img, "Is it red?", "verify")
                    self.assertEqual(post.call_count, 1)
                    self.assertEqual(res["status"], "vision_error")
                    self.assertFalse(res["visually_verified"])
            for content in ("to=self<|message|>hidden", "<think>hidden", "to=self<|message|>hidden<|eom|><|start|>assistant to=user<|message|>Match<|eot|>"):
                body = json.dumps({"choices":[{"message":{"content":content}}]}).encode()
                with patch.object(self.mgr, "_http_json", return_value=(200,body)):
                    res = self.mgr.inspect_bytes(img, "Header " + str(len(content)), "verify")
                    self.assertNotIn("hidden", str(res))
                    self.assertEqual(res.get("observation"), "Match" if "to=user" in content else None)
            for word, verdict in (("MATCH", "match"), ("MISMATCH", "mismatch"), ("maybe", "uncertain")):
                body = json.dumps({"choices":[{"message":{"content":word}}]}).encode()
                with patch.object(self.mgr, "_http_json", return_value=(200,body)):
                    res = self.mgr.inspect_bytes(img, "Test " + word, "verify")
                    self.assertEqual(res["verdict"], verdict)

    def test_cold_warm_cached_budget_and_placeholder_fastpath(self):
        self._write_cfg()
        photo = make_patterned_png((2000, 1000))
        blank = make_png((1, 1), (0, 0, 0, 0), mode="RGBA")
        small_icon = make_patterned_png((16, 16))

        with patch.dict(os.environ, {"CANARY_SECRET": "do-not-leak"}):
            # 1. Previously failing input: 1x1 transparent PNG skips VLM in <5ms, never spawns worker.
            blank_res = self.mgr.inspect_bytes(blank, question="Show me a blue wrench", mode="verify")
            self.assertEqual(blank_res["status"], "blank_placeholder")
            self.assertEqual(blank_res["verified_by"], "deterministic_pixel_check")
            self.assertEqual(self._events(), [])

            # 2. Ordinary cold start on 2000x1000 image with fast detail -> resized to 448x224.
            cold = self.mgr.inspect_bytes(photo, question="What colors appear?", mode="verify", detail="fast")
            self.assertEqual(cold["status"], "inspected")
            self.assertTrue(cold["visually_verified"])
            self.assertTrue(cold["cold_start"])
            self.assertFalse(cold["cached"])
            self.assertEqual(cold["resized_to"], [448, 224])
            self.assertIn("448x224 JPEG", cold["observation"])

            # Verify CPU-only zero-VRAM flags, env-only API key, and secret env stripping.
            starts = [e for e in self._events() if e["event"] == "start"]
            self.assertEqual(len(starts), 1)
            argv = starts[0]["argv"]
            self.assertIn("--no-mmproj-offload", argv)
            self.assertEqual(argv[argv.index("-ngl") + 1], "0")
            self.assertIn("-t", argv)
            self.assertIn("-tb", argv)
            self.assertTrue(starts[0]["has_env_key"])
            self.assertFalse(starts[0]["key_in_argv"])
            self.assertFalse(starts[0]["leaked_secret"])

            # 3. Warm reuse with different detail (high -> 1280x640) uses same PID, 0 load_ms.
            warm = self.mgr.inspect_bytes(photo, question="Read fine text", mode="ocr", detail="high")
            self.assertEqual(warm["status"], "inspected")
            self.assertFalse(warm["cold_start"])
            self.assertEqual(warm["load_ms"], 0.0)
            self.assertEqual(warm["resized_to"], [1280, 640])
            self.assertEqual(len([e for e in self._events() if e["event"] == "start"]), 1)

            # 4. LRU cache hit returns immediately without another HTTP call.
            before_inf = len([e for e in self._events() if e["event"] == "infer"])
            cached = self.mgr.inspect_bytes(photo, question="  what   colors appear? ", mode="verify", detail="fast")
            self.assertTrue(cached["cached"])
            self.assertEqual(cached["inference_ms"], 0.0)
            self.assertEqual(len([e for e in self._events() if e["event"] == "infer"]), before_inf)

            layout = {"lower left": "TOP (X-Y)"}
            specific = self.mgr.inspect_bytes(photo, "What colors appear?", "verify", "fast", cad_layout=layout)
            self.assertFalse(specific["cached"])
            self.assertTrue(self.mgr.inspect_bytes(photo, "What colors appear?", "verify", "fast",
                                                   cad_layout=layout)["cached"])
            inferred = [e for e in self._events() if e["event"] == "infer"]
            self.assertEqual(len(inferred), before_inf + 1)
            self.assertEqual(inferred[0]["temperature"], 0.05)
            self.assertEqual(inferred[-1]["temperature"], 0)
            self.assertIn("lower left = TOP (X-Y)", inferred[-1]["system"])
            self.assertNotIn("Panel positions", inferred[0]["system"])
            question = "Is the bottom-left panel the isometric view?"
            panel = self.mgr.inspect_bytes(photo, question, "verify", "fast", cad_layout=layout)
            inference = [e for e in self._events() if e["event"] == "infer"][-1]
            self.assertNotIn("TOP (X-Y)", inference["system"])
            self.assertNotIn("isometric", inference["prompt"].lower())
            self.assertNotIn("Panel positions", inference["system"])
            self.assertIsNone(panel["panel_read"])  # Fake server only echoes prose.
            self.assertEqual(panel["verdict"], "uncertain")
            self.assertTrue(self.mgr.inspect_bytes(photo, "What colors appear?", "verify", "fast")["cached"])

            for word in ("ABc", "ABC"):
                res = self.mgr.inspect_bytes(small_icon, question="Read " + word, mode="ocr")
                self.assertEqual(res["status"], "inspected")
                self.assertFalse(res["cached"])

            # 5. False positive checks: valid 16x16 icon AND explicit transparent-pixel query both inspect cleanly.
            icon_res = self.mgr.inspect_bytes(small_icon, question="Describe this icon", mode="describe", detail="fast")
            self.assertEqual(icon_res["status"], "inspected")
            self.assertEqual(icon_res["resized_to"], [16, 16])

            explicit_blank = self.mgr.inspect_bytes(blank, question="Is this a transparent 1x1 pixel?", mode="verify")
            self.assertEqual(explicit_blank["status"], "inspected")

            # Verify thinking disabled and max_tokens respected on wire.
            infers = [e for e in self._events() if e["event"] == "infer"]
            self.assertTrue(all(e["enable_thinking"] is False and e["reasoning_format"] == "none" for e in infers))
            self.assertEqual(infers[0]["max_tokens"], 160)
            self.assertEqual(infers[1]["max_tokens"], 640)

    def test_prewarm_overlap_crash_recovery_and_idle_unload(self):
        self._write_cfg(idle_ttl_seconds=2)
        self._set_fake_server(start_delay=0.35)
        img = make_patterned_png((300, 200))

        self.assertTrue(self.mgr.prewarm_async())
        time.sleep(0.12)
        # Concurrent inspect must ride the in-flight prewarm without double-spawning!
        res = self.mgr.inspect_bytes(img, question="Check overlap", mode="verify")
        self.assertEqual(res["status"], "inspected")
        starts = [e for e in self._events() if e["event"] == "start"]
        self.assertEqual(len(starts), 1, f"Expected single startup, saw {starts}")

        # Simulate unexpected worker crash -> next call recovers automatically.
        self._set_fake_server(start_delay=0.0)
        self.mgr._proc.kill()
        self.mgr._proc.wait(timeout=3)
        self.mgr.clear_cache()
        recovered = self.mgr.inspect_bytes(img, question="After crash", mode="verify")
        self.assertEqual(recovered["status"], "inspected")
        self.assertTrue(recovered["cold_start"])
        self.assertEqual(len([e for e in self._events() if e["event"] == "start"]), 2)

        # Wait for idle watchdog auto-unload (idle_ttl_seconds=2, watchdog ticks every 2s).
        deadline = time.monotonic() + 7.0
        while time.monotonic() < deadline and self.mgr.status()["worker_state"] != "stopped":
            time.sleep(0.25)
        self.assertEqual(self.mgr.status()["worker_state"], "stopped")

    def test_unload_cancels_prewarm_before_worker_starts(self):
        self._write_cfg()
        entered, proceed, finished = threading.Event(), threading.Event(), threading.Event()
        original = self.mgr._ensure_worker

        def delayed(*args, **kwargs):
            entered.set()
            self.assertTrue(proceed.wait(3))
            try:
                return original(*args, **kwargs)
            finally:
                finished.set()

        with patch.object(self.mgr, "_ensure_worker", side_effect=delayed):
            self.assertTrue(self.mgr.prewarm_async())
            self.assertTrue(entered.wait(3))
            receipt = self.mgr.unload()
            self.assertIsNone(receipt["process_id"])
            proceed.set()
            self.assertTrue(finished.wait(3))
        self.assertEqual(self.mgr.status()["worker_state"], "stopped")
        self.assertFalse(self._events())

    def test_explicit_unload_prevents_active_request_retry(self):
        self._write_cfg()
        entered, proceed = threading.Event(), threading.Event()
        original = self.mgr._http_json
        result = []

        def interrupted(host, port, method, path, *args, **kwargs):
            if method == "POST":
                entered.set()
                if not proceed.wait(5):
                    raise RuntimeError("fixture timed out")
                raise OSError("connection ended")
            return original(host, port, method, path, *args, **kwargs)

        with patch.object(self.mgr, "_http_json", side_effect=interrupted):
            task = threading.Thread(target=lambda: result.append(
                self.mgr.inspect_bytes(make_patterned_png(), question="Check color")), daemon=True)
            task.start()
            try:
                self.assertTrue(entered.wait(5))
                self.assertTrue(self.mgr.unload()["exit_confirmed"])
            finally:
                proceed.set()
                task.join(5)
            self.assertFalse(task.is_alive())
        self.assertEqual(result[0]["status"], "vision_error")
        self.assertIn("cancelled by unload", result[0]["reason"])
        self.assertEqual(self.mgr.status()["worker_state"], "stopped")
        self.assertEqual(len([e for e in self._events() if e["event"] == "start"]), 1)

    def test_unload_during_preprocessing_fences_old_inspection(self):
        self._write_cfg()
        img = make_patterned_png()
        entered, proceed = threading.Event(), threading.Event()
        original = self.vw.preprocess_for_vision
        result = []

        def delayed(*args, **kwargs):
            entered.set()
            if not proceed.wait(5):
                raise RuntimeError("fixture timed out")
            return original(*args, **kwargs)

        with patch.object(self.vw, "preprocess_for_vision", side_effect=delayed):
            task = threading.Thread(target=lambda: result.append(
                self.mgr.inspect_bytes(img, question="Old inspection")), daemon=True)
            task.start()
            try:
                self.assertTrue(entered.wait(5))
                self.assertIsNone(self.mgr.unload()["process_id"])
            finally:
                proceed.set()
                task.join(5)
            self.assertFalse(task.is_alive())
        self.assertEqual(result[0]["status"], "vision_error")
        self.assertFalse(result[0]["visually_verified"])
        self.assertIn("cancelled by unload", result[0]["reason"])
        self.assertFalse(self._events(), "Old inspection spawned or used a worker")
        self.assertEqual(self.mgr.status()["cache_entries"], 0)
        self.assertEqual(self.mgr.status()["worker_state"], "stopped")
        fresh = self.mgr.inspect_bytes(img, question="Fresh inspection")
        self.assertEqual(fresh["status"], "inspected")
        self.assertTrue(fresh["cold_start"])
        self.assertTrue(self.mgr.inspect_bytes(img, question="Fresh inspection")["cached"])

    def test_unload_before_success_publication_fences_cache_and_result(self):
        self._write_cfg()
        img = make_patterned_png()
        entered, proceed = threading.Event(), threading.Event()
        original = self.mgr._http_json
        result = []

        def buffered(host, port, method, path, *args, **kwargs):
            response = original(host, port, method, path, *args, **kwargs)
            if method == "POST":
                self.assertEqual(response[0], 200)
                entered.set()
                if not proceed.wait(5):
                    raise RuntimeError("fixture timed out")
            return response

        with patch.object(self.mgr, "_http_json", side_effect=buffered):
            task = threading.Thread(target=lambda: result.append(
                self.mgr.inspect_bytes(img, question="Buffered inspection")), daemon=True)
            task.start()
            try:
                self.assertTrue(entered.wait(5))
                self.assertTrue(self.mgr.unload()["exit_confirmed"])
            finally:
                proceed.set()
                task.join(5)
            self.assertFalse(task.is_alive())
        self.assertEqual(result[0]["status"], "vision_error")
        self.assertFalse(result[0]["visually_verified"])
        self.assertIn("cancelled by unload", result[0]["reason"])
        self.assertEqual(self.mgr.status()["cache_entries"], 0)
        self.assertEqual(self.mgr.status()["worker_state"], "stopped")
        fresh = self.mgr.inspect_bytes(img, question="Buffered inspection")
        self.assertEqual(fresh["status"], "inspected")
        self.assertFalse(fresh["cached"])

    def test_unmanaged_endpoint_not_cancelled_by_managed_unload(self):
        self._write_cfg(backend="openai_loopback", endpoint_url="http://127.0.0.1:19099/v1")
        entered, proceed = threading.Event(), threading.Event()
        result = []

        def buffered(*args, **kwargs):
            entered.set()
            if not proceed.wait(5):
                raise RuntimeError("fixture timed out")
            return 200, b'{"choices":[{"message":{"content":"A neutral fixture"}}]}'

        with patch.object(self.mgr, "_http_json", side_effect=buffered):
            task = threading.Thread(target=lambda: result.append(
                self.mgr.inspect_bytes(make_patterned_png(), question="External fixture")), daemon=True)
            task.start()
            try:
                self.assertTrue(entered.wait(5))
                self.assertIsNone(self.mgr.unload()["process_id"])
            finally:
                proceed.set()
                task.join(5)
            self.assertFalse(task.is_alive())
        self.assertEqual(result[0]["status"], "inspected")
        self.assertEqual(self.mgr.status()["cache_entries"], 1)
        self.assertFalse(self._events())

    def test_old_prewarm_configuration_cannot_start_after_unload(self):
        self._write_cfg()
        entered, proceed = threading.Event(), threading.Event()
        original = self.mgr._resolve_target
        result = []

        def delayed(cfg):
            entered.set()
            if not proceed.wait(5):
                raise RuntimeError("fixture timed out")
            return original(cfg)

        with patch.object(self.mgr, "_resolve_target", side_effect=delayed):
            task = threading.Thread(target=lambda: result.append(self.mgr.prewarm_async()), daemon=True)
            task.start()
            try:
                self.assertTrue(entered.wait(5))
                self.mgr.unload()
            finally:
                proceed.set()
                task.join(5)
            self.assertFalse(task.is_alive())
        self.assertEqual(result, [False])
        self.assertEqual(self.mgr.status()["worker_state"], "stopped")
        self.assertFalse(self._events())

    def test_unload_old_request_does_not_pin_replacement_idle_worker(self):
        self._write_cfg(idle_ttl_seconds=2)
        img = make_patterned_png()
        entered, proceed = threading.Event(), threading.Event()
        original = self.mgr._http_json
        result = []

        def buffered(host, port, method, path, *args, **kwargs):
            response = original(host, port, method, path, *args, **kwargs)
            if method == "POST" and not entered.is_set():
                entered.set()
                if not proceed.wait(10):
                    raise RuntimeError("fixture timed out")
            return response

        with patch.object(self.mgr, "_http_json", side_effect=buffered):
            task = threading.Thread(target=lambda: result.append(
                self.mgr.inspect_bytes(img, question="Old request")), daemon=True)
            task.start()
            try:
                self.assertTrue(entered.wait(5))
                self.assertTrue(self.mgr.unload()["exit_confirmed"])
                fresh = self.mgr.inspect_bytes(img, question="New request")
                self.assertEqual(fresh["status"], "inspected")
                self.assertEqual(self.mgr.status()["active_requests"], 1)
                deadline = time.monotonic() + 7
                while time.monotonic() < deadline and self.mgr.status()["worker_state"] != "stopped":
                    time.sleep(0.1)
                self.assertEqual(self.mgr.status()["worker_state"], "stopped")
            finally:
                proceed.set()
                task.join(5)
            self.assertFalse(task.is_alive())
        self.assertEqual(result[0]["status"], "vision_error")
        self.assertEqual(self.mgr.status()["active_requests"], 0)
        self.assertEqual(self.mgr.status()["cache_entries"], 1)

    def test_batch_remaining_images_do_not_restart_after_unload(self):
        self._write_cfg()
        w, _ = load_workshop_with_stub()
        box = self.tmp / "Inbox"
        out = self.tmp / "Results"
        box.mkdir()
        out.mkdir()
        (box / "one.png").write_bytes(make_patterned_png((100, 80)))
        (box / "two.png").write_bytes(make_patterned_png((120, 90)))
        entered, proceed = threading.Event(), threading.Event()
        original = self.vw.preprocess_for_vision
        result = []

        def delayed(*args, **kwargs):
            if not entered.is_set():
                entered.set()
                if not proceed.wait(5):
                    raise RuntimeError("fixture timed out")
            return original(*args, **kwargs)

        with patch.object(w, "BOX", box), patch.object(w, "OUT", out), \
             patch.object(self.vw, "MANAGER", self.mgr), \
             patch.object(self.vw, "preprocess_for_vision", side_effect=delayed):
            task = threading.Thread(target=lambda: result.append(json.loads(
                w.inspect_image(files=["Inbox/one.png", "Inbox/two.png"], question="Batch fixture"))),
                daemon=True)
            task.start()
            try:
                self.assertTrue(entered.wait(5))
                json.loads(w.inspect_image(action="unload"))
            finally:
                proceed.set()
                task.join(5)
            self.assertFalse(task.is_alive())
        self.assertEqual(result[0]["count"], 2)
        self.assertEqual(result[0]["visually_verified_count"], 0)
        self.assertTrue(all(x["status"] == "vision_error" for x in result[0]["results"]))
        self.assertFalse(self._events())
        self.assertEqual(self.mgr.status()["worker_state"], "stopped")

    def test_browser_download_after_unload_does_not_restart_vision(self):
        from types import SimpleNamespace
        self._write_cfg()
        w, _ = load_workshop_with_stub()
        import browser_reader
        fake_types = sys.modules["mcp.types"]
        fake_types.ImageContent = lambda **kw: SimpleNamespace(**kw)
        fake_types.TextContent = lambda **kw: SimpleNamespace(**kw)
        img = make_patterned_png((100, 80))
        entered, proceed = threading.Event(), threading.Event()
        result = []

        def download(*args, **kwargs):
            entered.set()
            if not proceed.wait(8):
                raise RuntimeError("fixture timed out")
            return "image/png", img, (100, 80)

        with patch.object(self.vw, "MANAGER", self.mgr), \
             patch.object(browser_reader, "checked_image", side_effect=download):
            task = threading.Thread(target=lambda: result.append(browser_reader.previews(
                w, "https://media.example.org/fixture.png", "fixture", 1,
                vision_question="Is the grid visible?")), daemon=True)
            task.start()
            try:
                self.assertTrue(entered.wait(5))
                deadline = time.monotonic() + 5
                while time.monotonic() < deadline and self.mgr.status()["worker_state"] != "warm":
                    time.sleep(0.05)
                self.assertEqual(self.mgr.status()["worker_state"], "warm")
                self.assertTrue(self.mgr.unload()["exit_confirmed"])
            finally:
                proceed.set()
                task.join(5)
            self.assertFalse(task.is_alive())
        receipt = json.loads(result[0][0].text)
        self.assertEqual(receipt["attached_count"], 1)
        self.assertEqual(receipt["visually_verified_count"], 0)
        self.assertEqual(receipt["attachments"][0]["vision"]["status"], "vision_error")
        self.assertEqual([e["event"] for e in self._events()], ["start"])
        self.assertEqual(self.mgr.status()["worker_state"], "stopped")

    def test_unconfirmed_exit_retains_worker_handle(self):
        self._write_cfg()
        img = make_patterned_png()
        self.assertEqual(self.mgr.inspect_bytes(img, question="Check color")["status"], "inspected")
        process = self.mgr._proc
        with patch.object(process, "terminate", side_effect=OSError("denied")):
            receipt = self.mgr.unload()
            self.assertFalse(receipt["exit_confirmed"])
            self.assertFalse(receipt["unloaded"])
            self.assertEqual(receipt["worker_state"], "stop_unconfirmed")
            self.assertIs(self.mgr._proc, process)
        receipt = self.mgr.unload()
        self.assertTrue(receipt["exit_confirmed"])
        self.assertIsNotNone(process.poll())

    def test_qwen_auto_discovery_needs_both_files_and_stays_lazy(self):
        # Use the documented filenames with fixture bytes. No network or real model needed.
        cfg = dict(self.vw.DEFAULT_SETTINGS)
        self.assertEqual(cfg["enabled"], "auto")
        self.assertEqual((cfg["model_path"], cfg["mmproj_path"], cfg["endpoint_url"]), ("", "", ""))
        self.assertEqual(cfg["gpu_layers"], 0)
        cfg["llama_server_path"] = str(self.fake_bin)
        self.vw.save_settings(cfg, self.settings_path)
        model = self.models_dir / "Qwen3VL-2B-Instruct-Q4_K_M.gguf"
        projector = self.models_dir / "mmproj-Qwen3VL-2B-Instruct-F16.gguf"
        (self.models_dir / "tiny-vlm-q4.gguf").rename(model)
        pending = (self.models_dir / "mmproj-tiny-vlm-q8.gguf").rename(self.tmp / projector.name)
        before = self.settings_path.read_bytes()
        self.assertFalse(self.mgr.status()["configured"])
        self.assertEqual(self.mgr.inspect_bytes(make_patterned_png())["status"], "vision_unavailable")
        pending.rename(projector)
        ready = self.mgr.status()
        self.assertTrue(ready["configured"])
        self.assertEqual(ready["model"], model.name)
        self.assertEqual((ready["device"], ready["idle_ttl_seconds"]), ("cpu", 300))
        self.assertIsNone(ready["process_id"])
        self.assertEqual(self._events(), [])
        self.assertEqual(self.vw.discover_model_pair(cfg, self.models_dir), (model, projector))
        model.rename(self.tmp / model.name)
        self.assertFalse(self.mgr.status()["configured"])
        self.assertEqual(self.settings_path.read_bytes(), before)
        self.assertEqual(self._events(), [])

    def test_unconfigured_disabled_and_http_error(self):
        img = make_patterned_png((120, 80))

        # Unconfigured (empty models dir)
        empty_models = self.tmp / "EmptyModels"
        empty_models.mkdir()
        mgr_unconf = self.vw.VisionManager(settings_path=self.settings_path, models_dir=empty_models)
        self._write_cfg(model_path="", mmproj_path="")
        res = mgr_unconf.inspect_bytes(img, question="Check")
        self.assertEqual(res["status"], "vision_unavailable")
        self.assertFalse(res["visually_verified"])
        self.assertEqual(res["pixel_stats"]["width"], 120)

        # Explicitly disabled
        self._write_cfg(enabled="off")
        res_off = self.mgr.inspect_bytes(img, question="Check")
        self.assertEqual(res_off["status"], "vision_unavailable")
        self.assertFalse(res_off["visually_verified"])
        self.assertEqual(self.mgr.status()["enabled"], "off")

        # Worker HTTP 500 error returns honest vision_error
        self._write_cfg(enabled="auto")
        self._set_fake_server(fail_mode="http500")
        err = self.mgr.inspect_bytes(img, question="Check failure")
        self.assertEqual(err["status"], "vision_error")
        self.assertFalse(err["visually_verified"])
        self.assertIn("HTTP 500", err["reason"])

    def test_workshop_tool_and_browser_read_integration(self):
        from types import ModuleType, SimpleNamespace
        if "lxml" not in sys.modules:
            try:
                import lxml  # noqa: F401
            except ImportError:
                lxml_mod = ModuleType("lxml")
                lxml_mod.html = SimpleNamespace()
                lxml_mod.etree = SimpleNamespace()
                sys.modules["lxml"] = lxml_mod
                sys.modules["lxml.html"] = lxml_mod.html
                sys.modules["lxml.etree"] = lxml_mod.etree

        w, r = load_workshop_with_stub()
        self._write_cfg()
        box = self.tmp / "Inbox"
        out = self.tmp / "Results"
        box.mkdir()
        out.mkdir()
        (box / "sample.png").write_bytes(make_patterned_png((640, 480)))
        (box / "blank.png").write_bytes(make_png((1, 1), (0, 0, 0, 0), mode="RGBA"))
        (box / "token.png").write_bytes(make_patterned_png((64, 64)))

        with patch.object(w, "BOX", box), patch.object(w, "OUT", out), \
             patch.object(self.vw, "MANAGER", self.mgr):
            # Tool registered in Workshop alongside existing tools -> 27 total.
            self.assertEqual(len(w.server.tools), 27)
            self.assertIn("inspect_image", w.server.tools)
            self.assertIn("search_project", w.server.tools)

            st = json.loads(w.inspect_image(action="status"))
            self.assertTrue(st["configured"])
            self.assertEqual(st["worker_state"], "stopped")

            # Batch inspect of 2 files in one call
            batch = json.loads(w.inspect_image(files=["Inbox/sample.png", "Inbox/blank.png"], question="Check gear", mode="verify"))
            self.assertEqual(batch["count"], 2)
            self.assertEqual(batch["results"][0]["status"], "inspected")
            self.assertEqual(batch["results"][1]["status"], "blank_placeholder")

            # Security boundaries: sensitive filename & traversal refused
            with self.assertRaises(ValueError):
                w.inspect_image(file="Inbox/token.png")
            with self.assertRaises(ValueError):
                w.inspect_image(file="../escape.png")
            with self.assertRaises(ValueError):
                w.inspect_image(file="Inbox/sample.png", files=["Inbox/sample.png"])

            # browser_read integration: vision_question prewarms and attaches vision verification
            import browser_reader
            fake_types = sys.modules["mcp.types"]
            fake_types.ImageContent = lambda **kw: SimpleNamespace(**kw)
            fake_types.TextContent = lambda **kw: SimpleNamespace(**kw)
            sample_bytes = make_patterned_png((500, 300))

            with patch.object(browser_reader, "checked_image", return_value=("image/png", sample_bytes, (500, 300))):
                blocks = browser_reader.previews(
                    w, "https://media.example.org/photo.png", "gear", 1,
                    vision_question="Does it show a blue grid?", vision_detail="fast",
                )
            receipt = json.loads(blocks[0].text)
            self.assertEqual(receipt["attached_count"], 1)
            self.assertEqual(receipt["visually_verified_count"], 1)
            self.assertTrue(receipt["vision_prewarmed"])
            self.assertEqual(receipt["attachments"][0]["vision"]["status"], "inspected")
            self.assertIn("448x269", receipt["attachments"][0]["vision"]["observation"])

            # Without vision_question, visually_verified_count stays 0 honestly.
            with patch.object(browser_reader, "checked_image", return_value=("image/png", sample_bytes, (500, 300))):
                blocks_plain = browser_reader.previews(w, "https://media.example.org/photo.png", "gear", 1)
            receipt_plain = json.loads(blocks_plain[0].text)
            self.assertEqual(receipt_plain["attached_count"], 1)
            self.assertEqual(receipt_plain["visually_verified_count"], 0)
            self.assertNotIn("vision", receipt_plain["attachments"][0])

            # Status/exit receipts refer to the same actual subprocess, not a new CLI manager.
            running = json.loads(w.inspect_image(action="status"))
            proc = self.mgr._proc
            self.assertEqual(running["process_id"], proc.pid)
            self.assertTrue(running["managed_worker"])
            un = json.loads(w.inspect_image(action="unload"))
            self.assertTrue(un["unloaded"])
            self.assertTrue(un["exit_confirmed"])
            self.assertEqual(un["process_id"], running["process_id"])
            self.assertIsNotNone(proc.poll())
            self.assertEqual(un["worker_state"], "stopped")
            after = json.loads(w.inspect_image(action="status"))
            self.assertIsNone(after["process_id"])
            self.assertEqual(after["last_stopped_pid"], running["process_id"])

    def test_second_gpu_flags_and_loopback_endpoint_mode(self):
        cfg_cpu = self._write_cfg(device="cpu", gpu_device="")
        cmd_cpu = self.mgr._build_command(self.mgr._resolve_target(cfg_cpu), 18872)
        self.assertNotIn("-fa", cmd_cpu)
        self.assertEqual(cmd_cpu[cmd_cpu.index("-ngl") + 1], "0")
        self.assertIn("--no-mmproj-offload", cmd_cpu)

        cfg = self._write_cfg(device="gpu", gpu_device="CUDA1", gpu_layers=0)
        target = self.mgr._resolve_target(cfg)
        cmd = self.mgr._build_command(target, 18872)
        self.assertEqual(cmd[cmd.index("-fa") + 1], "on")
        self.assertEqual(cmd[cmd.index("-ngl") + 1], "99")
        self.assertEqual(cmd[cmd.index("--device") + 1], "CUDA1")
        self.assertNotIn("--no-mmproj-offload", cmd)

        # Verify HTTP 4xx client error does NOT kill or restart the warm worker
        self._write_cfg(device="cpu", gpu_device="")
        img = make_patterned_png((160, 120))
        first = self.mgr.inspect_bytes(img, question="Start local server", mode="describe")
        self.assertEqual(first["status"], "inspected")
        pid_before = self.mgr._proc.pid
        with patch.object(self.mgr, "_http_json", return_value=(400, b'{"error":"bad request"}')):
            bad = self.mgr.inspect_bytes(make_patterned_png((170, 120)), question="Trigger 400", mode="describe")
        self.assertEqual(bad["status"], "vision_error")
        self.assertIn("HTTP 400", bad["reason"])
        self.assertIsNotNone(self.mgr._proc)
        self.assertEqual(self.mgr._proc.pid, pid_before)

        # Verify openai_loopback endpoint mode against a live loopback server
        port = self.mgr._port
        api_key = self.mgr._api_key
        # Start a keyless loopback server by launching a separate process without LLAMA_API_KEY
        free_port = self.vw._free_loopback_port()
        import subprocess
        proc = subprocess.Popen(
            [sys.executable, "-I", "-B", str(self.server_py), "--port", str(free_port)],
            stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
        )
        try:
            self.mgr._wait_ready(free_port, None, proc, 10)
            ep_settings = self.tmp / "ep.json"
            self.vw.save_settings({"backend": "openai_loopback", "endpoint_url": f"http://127.0.0.1:{free_port}/v1"}, ep_settings)
            ep_mgr = self.vw.VisionManager(settings_path=ep_settings, models_dir=self.models_dir)
            res = ep_mgr.inspect_bytes(img, question="Check endpoint", mode="verify")
            self.assertEqual(res["status"], "inspected")
            self.assertFalse(res["cold_start"])
            self.assertEqual(res["load_ms"], 0.0)
        finally:
            proc.terminate()
            proc.wait(timeout=3)
        self.assertTrue(port and api_key)

    def test_large_cpu_model_latency_warning_non_blocking(self):
        self._write_cfg(device="cpu", gpu_device="")
        small_st = self.mgr.status()
        self.assertTrue(small_st["configured"])
        self.assertIn("model_size_gb", small_st)
        self.assertNotIn("latency_warning", small_st)

        # Simulate a >6 GB pair on CPU: still configured (non-blocking), with latency_warning
        with patch.object(self.vw, "LARGE_CPU_MODEL_BYTES", 8):
            large_cpu = self.mgr.status()
            self.assertTrue(large_cpu["configured"])
            self.assertIn("latency_warning", large_cpu)
            self.assertIn("2B", large_cpu["latency_warning"])

            # Same pair on dedicated GPU does NOT trigger CPU latency_warning
            self._write_cfg(device="gpu", gpu_device="CUDA1", gpu_layers=99)
            large_gpu = self.mgr.status()
            self.assertTrue(large_gpu["configured"])
            self.assertNotIn("latency_warning", large_gpu)


if __name__ == "__main__":
    assert __debug__, "Run without -O"
    unittest.main(verbosity=2)
