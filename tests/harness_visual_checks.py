"""Offline unit & loopback-worker tests for visual test_page and 4-view STL CAD verification."""
import base64
import hashlib
import io
import json
from pathlib import Path
import shutil
import struct
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[1]
STUDIO = ROOT / "outputs/Glimmer-Studio"
sys.path[:0] = [str(STUDIO), str(ROOT / "tests")]

from harness_browser_stack import _install_offline_stubs
from harness_vision import FAKE_SERVER_CODE


def _make_sample_png(width: int, height: int, color: tuple[int, int, int]) -> bytes:
    im = Image.new("RGB", (width, height), color)
    draw = ImageDraw.Draw(im)
    draw.rectangle((16, 16, width - 16, min(height - 16, 72)), fill=(25, 35, 55))
    draw.rectangle((24, 96, width - 24, height - 24), fill=(240, 244, 248))
    buf = io.BytesIO()
    im.save(buf, format="PNG")
    return buf.getvalue()


def _make_ascii_box_stl(dx: float, dy: float, dz: float) -> bytes:
    # 12 triangles forming an axis-aligned [0,dx] x [0,dy] x [0,dz] box.
    v = [
        (0, 0, 0), (dx, 0, 0), (dx, dy, 0), (0, dy, 0),
        (0, 0, dz), (dx, 0, dz), (dx, dy, dz), (0, dy, dz),
    ]
    faces = [
        (0, 2, 1), (0, 3, 2),
        (4, 5, 6), (4, 6, 7),
        (0, 1, 5), (0, 5, 4),
        (2, 3, 7), (2, 7, 6),
        (0, 4, 7), (0, 7, 3),
        (1, 2, 6), (1, 6, 5),
    ]
    lines = ["solid box"]
    for a, b, c in faces:
        lines.append("  facet normal 0 0 0")
        lines.append("    outer loop")
        for idx in (a, b, c):
            x, y, z = v[idx]
            lines.append(f"      vertex {x:.4f} {y:.4f} {z:.4f}")
        lines.append("    endloop")
        lines.append("  endfacet")
    lines.append("endsolid box")
    return "\n".join(lines).encode("utf8")


def _invert_binary_stl(raw: bytes) -> bytes:
    header = raw[:80]
    count = struct.unpack_from("<I", raw, 80)[0]
    out = bytearray(header)
    out.extend(struct.pack("<I", count))
    for rec in struct.iter_unpack("<12fH", memoryview(raw)[84:]):
        nx, ny, nz = -rec[0], -rec[1], -rec[2]
        # Swap v1 and v2 to invert triangle winding.
        out.extend(struct.pack(
            "<12fH",
            nx, ny, nz,
            rec[3], rec[4], rec[5],
            rec[9], rec[10], rec[11],
            rec[6], rec[7], rec[8],
            rec[12],
        ))
    return bytes(out)


class VisualChecksTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.w, cls.r, cls.br = _install_offline_stubs()
        import cad_preview
        import vision_worker
        cls.cp = cad_preview
        cls.vw = vision_worker

    def setUp(self):
        self.tmp = Path(self.enterContext(tempfile.TemporaryDirectory())).resolve()
        self.box = self.tmp / "Inbox"
        self.out = self.tmp / "Results"
        self.box.mkdir()
        self.out.mkdir()
        self.enterContext(patch.object(self.w, "BOX", self.box))
        self.enterContext(patch.object(self.w, "OUT", self.out))
        self._stop_worker()

    def tearDown(self):
        self._stop_worker()

    def _stop_worker(self):
        try:
            self.vw.MANAGER.unload()
        except Exception:
            pass
        self.vw.MANAGER._cache.clear()

    def _setup_fake_vision_worker(self):
        script = self.tmp / "fake_llama_server.py"
        script.write_text(FAKE_SERVER_CODE, encoding="utf8")
        # Launch Python directly on all platforms. A POSIX wrapper fails on Windows,
        # and a cmd.exe wrapper can leave a server running after unload.
        manager = self.vw.MANAGER
        command = manager._build_command
        self.enterContext(patch.object(manager, "_build_command", side_effect=lambda target, port: [
            sys.executable, "-I", "-B", str(script), *command(target, port)[1:]]))
        model = self.tmp / "tiny-vl.gguf"
        mmproj = self.tmp / "mmproj-tiny-vl.gguf"
        model.write_bytes(b"GGUF" + b"\x00" * 1024)
        mmproj.write_bytes(b"GGUF" + b"\x00" * 512)
        settings = dict(
            self.vw.DEFAULT_SETTINGS,
            enabled="auto",
            backend="llama_server",
            device="cpu",
            llama_server_path=sys.executable,
            model_path=str(model),
            mmproj_path=str(mmproj),
            idle_ttl_seconds=60,
            request_timeout_seconds=20,
            startup_timeout_seconds=15,
            default_detail="fast",
            threads=2,
            batch_threads=2,
            ctx_size=2048,
        )
        self.enterContext(patch.object(self.vw, "load_settings", return_value=settings))
        return settings

    def test_cad_preview_real_stls_ascii_inverted_and_errors(self):
        expected = {
            "outputs/Bracket/part.stl": [60.0, 32.0, 30.0],
            "outputs/Plate/plate.stl": [80.0, 44.0, 4.0],
            "outputs/DryBox-Tray/body.stl": [100.0, 62.0, 23.0],
            "outputs/DryBox-Tray/lid.stl": [100.0, 62.0, 5.2],
        }
        for rel_path, exp_ext in expected.items():
            out_png = self.tmp / f"{Path(rel_path).stem}.png"
            png_bytes, meta = self.cp.render_stl_file(ROOT / rel_path, out_png, title=rel_path)
            self.assertTrue(png_bytes.startswith(b"\x89PNG\r\n\x1a\n"))
            self.assertTrue(out_png.is_file())
            self.assertEqual(out_png.read_bytes(), png_bytes)
            self.assertEqual(meta["views"], ["front", "right", "top", "iso"])
            self.assertEqual(meta["size"], [800, 800])
            self.assertEqual(meta["format"], "binary")
            for a, b in zip(meta["extents_mm"], exp_ext):
                self.assertAlmostEqual(a, b, places=2)
            with Image.open(io.BytesIO(png_bytes)) as im:
                self.assertEqual(im.size, (800, 800))
                # Confirm shaded steel-blue pixels exist (not a blank white canvas).
                colors = im.getcolors(maxcolors=50000) or []
                self.assertGreater(len(colors), 8)
        # Ensure atomic writes left no temp files behind
        self.assertEqual(list(self.tmp.glob(".preview-*.png")), [])

        # ASCII STL support
        ascii_raw = _make_ascii_box_stl(10.0, 20.0, 30.0)
        png_ascii, meta_ascii = self.cp.render_stl_views(ascii_raw, title="ascii-box")
        self.assertEqual(meta_ascii["format"], "ascii")
        self.assertEqual(meta_ascii["triangles_total"], 12)
        self.assertEqual(meta_ascii["extents_mm"], [10.0, 20.0, 30.0])
        self.assertTrue(png_ascii.startswith(b"\x89PNG\r\n\x1a\n"))

        # Inverted-winding binary STL still renders cleanly
        inverted = _invert_binary_stl((ROOT / "outputs/Bracket/part.stl").read_bytes())
        png_inv, meta_inv = self.cp.render_stl_views(inverted, title="inverted-bracket")
        self.assertTrue(png_inv.startswith(b"\x89PNG\r\n\x1a\n"))
        self.assertEqual(meta_inv["extents_mm"], [60.0, 32.0, 30.0])
        with Image.open(io.BytesIO(png_inv)) as im:
            self.assertGreater(len(im.getcolors(maxcolors=50000) or []), 8)

        # Corrupt / empty data raises ValueError cleanly
        with self.assertRaises(ValueError):
            self.cp.render_stl_views(b"")
        with self.assertRaises(ValueError):
            self.cp.render_stl_views(b"not an stl file at all")

    def test_screenshot_reading_and_mixed_requests(self):
        self.assertLessEqual(250 + len(self.w._OCR_NOTE), self.vw.MAX_QUESTION_CHARS)
        for q in ("Read the connection status.", "Please transcribe the visible text.", "OCR this."):
            self.assertEqual(self.w._screenshot_mode(q), "ocr")
        for q in ("Is the logo visible?", "Read the heading and check alignment.",
                  "Read the text color.", "Readability?", "Read this and identify overlapping text."):
            self.assertEqual(self.w._screenshot_mode(q), "ui")

    def test_read_field_names(self):
        self.assertEqual(self.w._ocr_fields("Read the channel and connection status."),["channel","connection status"])
        self.assertEqual(self.w._ocr_fields("Please read the pressure, the flow rate."),["pressure","flow rate"])
        for question in ("Read the pressure and", "What time is it?", "Transcribe all text."):
            self.assertEqual(self.w._ocr_fields(question),[])

    def test_blind_hole_count_needs_agreement(self):
        layout = {"lower left": "TOP (X-Y)", "lower right": "ISOMETRIC"}
        claim = "Does the bottom left top view show exactly three mounting holes?"
        self.assertEqual(self.cp.hole_claim(claim,layout), dict(position="lower left", claimed=3))
        self.assertEqual(self.cp.hole_claim("Does the top view have 2 holes?",layout)["claimed"], 2)
        for q in ("Does the bottom right top view have 3 holes?", "Does the top view have at least 3 holes?",
                  "Does the top view show 3 holes or 2?", "Does the isometric view show three holes?",
                  "Does the top view show 3 holes of diameter 4?"):
            self.assertIsNone(self.cp.hole_claim(q,layout))
        def fixture(shape=None):
            im = Image.new("RGB", (800,800), self.cp.PANEL_BACKGROUND)
            draw = ImageDraw.Draw(im)
            draw.rectangle((48,480,350,730),fill="#305080")
            for x in (97,192,281):
                draw.ellipse((x,540,x+24,564),fill=self.cp.PANEL_BACKGROUND)
            if shape:
                draw.rectangle(shape,fill=self.cp.PANEL_BACKGROUND)
            data = io.BytesIO()
            im.save(data,format="PNG")
            return data.getvalue()
        meta = dict(view_layout=layout,extents_mm=[80,44,4],triangles_total=60,triangles_rendered=60)
        for number,expected in ((3,"match"),(4,"uncertain"),(None,"uncertain")):
            fake = dict(status="inspected",visually_verified=True,model_count=number,observation=str(number),verdict="match")
            with patch.object(self.vw,"inspect_bytes",return_value=fake):
                row = self.w._cad_vision(fixture(),meta,claim,"fast")
                self.assertEqual(row["projection"]["round_openings"],3)
                self.assertEqual(row["vision"]["observation"],str(number))
                self.assertEqual(row["vision"]["verdict"],expected)
                self.assertEqual(row["visually_verified"],number==3)
        with patch.object(self.vw,"inspect_bytes",return_value=dict(status="vision_unavailable")):
            for shape in ((125,610,161,627),(125,610,126,611),(125,610,145,630)):
                row = self.w._cad_vision(fixture(shape),meta,claim,"fast")
                self.assertIsNone(row["projection"]["round_openings"])
                self.assertFalse(row["visually_verified"])
            meta["triangles_rendered"]=40
            row = self.w._cad_vision(fixture(),meta,claim,"fast")
            self.assertIsNone(row["projection"]["round_openings"])

    def test_outline_needs_mesh_pixels_and_independent_observation(self):
        layout = {"upper left": "FRONT (X-Z)", "upper right": "RIGHT (Y-Z)", "lower left": "TOP (X-Y)"}
        question = "Is the top view taller than wide?"
        for other in ("Is the top view wider than tall and flat?", "Is the iso view taller than wide?",
                      "Is the front view 2x wider than tall?", "Is the top view not taller than wide?"):
            self.assertIsNone(self.cp.aspect_claim(other, layout))
        def fixture(rect):
            im = Image.new("RGB", (800, 800), self.cp.PANEL_BACKGROUND)
            ImageDraw.Draw(im).rectangle(rect, fill="#305080")
            buf = io.BytesIO()
            im.save(buf, format="PNG")
            return buf.getvalue()
        png = fixture((40, 480, 339, 629))
        meta = dict(view_layout=layout, extents_mm=[80, 40, 4], triangles_total=50, triangles_rendered=50)
        fake = dict(status="inspected", visually_verified=True, model_shape="wider", verdict="mismatch")
        with patch.object(self.vw, "inspect_bytes", return_value=fake):
            row = self.w._cad_vision(png, meta, question, "fast")
            self.assertTrue(row["visually_verified"])
            self.assertEqual(row["outline"]["verdict"], "mismatch")
            for rect in ((40, 480, 191, 629), (2, 480, 300, 629), (30, 480, 210, 629)):
                row = self.w._cad_vision(fixture(rect), meta, question, "fast")
                self.assertFalse(row["visually_verified"])
            for change in (dict(extents_mm=[40, 80, 4]), dict(triangles_rendered=40)):
                row = self.w._cad_vision(png, dict(meta, **change), question, "fast")
                self.assertFalse(row["visually_verified"])
            fake.update(model_shape="taller", verdict="match")
            row = self.w._cad_vision(png, meta, question, "fast")
            self.assertFalse(row["outline"]["model_agrees"])
            self.assertEqual(row["vision"]["verdict"], "uncertain")
            self.assertFalse(row["visually_verified"])

    def test_panel_identity_is_limited_to_renderer_facts(self):
        layout = {"upper left": "FRONT (X-Z)", "upper right": "RIGHT (Y-Z)",
                  "lower left": "TOP (X-Y)", "lower right": "ISOMETRIC"}
        for question in ("Is the lower left panel the top view?", "Is bottom-right isometric?",
                         "Is the TOP LEFT the front view?", "Is the upper right the right view?"):
            self.assertEqual(self.cp.panel_identity(question, layout)["verdict"], "match")
        for question in ("Is the lower left panel the isometric view or the top view?",
                         "Is the top left view missing a hole?", "Is the right panel the top view?",
                         "Is the top left panel not the front view?", "Is the bottom-left corner visible?"):
            self.assertIsNone(self.cp.panel_identity(question, layout))
        fake = dict(status="inspected", visually_verified=True, verdict="match", observation="Answer: Yes")
        meta = dict(view_layout=layout, extents_mm=[80, 44, 4], triangles_total=80, triangles_rendered=50)
        with patch.object(self.vw, "inspect_bytes", return_value=fake):
            check = self.w._cad_vision(b"mock", meta, "Is the lower-left panel the isometric view?", "fast")
            self.assertEqual(check["panel_identity"]["verdict"], "mismatch")
            self.assertFalse(check["panel_identity"]["model_agrees"])
            self.assertEqual(check["vision"]["verdict"], "match")
            self.assertEqual(check["triangles_rendered"], 50)
        with patch.object(self.vw, "inspect_bytes", return_value=dict(status="vision_unavailable")):
            check = self.w._cad_vision(b"mock", meta, "Is the bottom right isometric?", "fast")
            self.assertEqual(check["panel_identity"]["verdict"], "match")
            self.assertNotIn("model_agrees", check["panel_identity"])
            self.assertFalse(check["visually_verified"])

    def test_inspect_cad_readonly_visual_check_and_step_fallback(self):
        self._setup_fake_vision_worker()
        fake_measure = {
            "extents": [100.0, 62.0, 5.2],
            "volume_mm3": 14500.0,
            "watertight": True,
        }
        with patch.object(self.w, "cad", return_value=fake_measure):
            # 1. Default call without vision_question stays backward-compatible
            plain = json.loads(self.w.inspect_cad("tray_lid"))
            self.assertNotIn("visual_check", plain)
            self.assertEqual(list(self.out.iterdir()), [])

            # 2. With vision_question on STL: read-only in-memory 4-view render + loopback verification
            vis = json.loads(self.w.inspect_cad(
                "tray_lid",
                vision_question="Are the 15 vent slots centered inside the lid?",
                vision_detail="balanced",
            ))
            vc = vis["visual_check"]
            self.assertTrue(vc["visually_verified"])
            self.assertEqual(vc["views"], ["front", "right", "top", "iso"])
            self.assertEqual(vc["view_layout"], {"upper left": "FRONT (X-Z)", "upper right": "RIGHT (Y-Z)",
                                                "lower left": "TOP (X-Y)", "lower right": "ISOMETRIC"})
            self.assertEqual(vc["extents_mm"], [100.0, 62.0, 5.2])
            self.assertEqual(vc["vision"]["status"], "inspected")
            self.assertEqual(vc["vision"]["verdict"], "match")
            self.assertEqual(vc["vision"]["verified_by"], "local_vision_worker")
            # Crucial: readOnlyHint=True — zero files written under Results/!
            self.assertEqual(list(self.out.iterdir()), [])

            # 3. With vision_question on .step file: honest stl_required fallback
            step_res = json.loads(self.w.inspect_cad(
                "tray_assembly",
                vision_question="Does the lid sit flush on the body?",
            ))
            self.assertEqual(step_res["visual_check"]["status"], "stl_required")
            self.assertFalse(step_res["visual_check"]["visually_verified"])

            # 4. Validation errors
            with self.assertRaises(self.w.Feedback):
                self.w.inspect_cad("tray_lid", vision_question="ok", vision_detail="ultra")
            with self.assertRaises(self.w.Feedback):
                self.w.inspect_cad("tray_lid", vision_question="x" * 251)

    def _assert_cancelled_vision(self, vision):
        self.assertEqual(vision["status"], "vision_error")
        self.assertFalse(vision["visually_verified"])
        self.assertIn("unload", vision["reason"])
        self.assertNotIn("observation", vision)
        self.assertEqual(self.vw.MANAGER.status()["worker_state"], "stopped")

    def test_unload_during_cad_measurement_preserves_dimensions(self):
        self._setup_fake_vision_worker()

        def measure(*args):
            self.vw.MANAGER.unload()
            return {"extents": [100, 62, 5.2]}

        with patch.object(self.w, "cad", side_effect=measure):
            report = json.loads(self.w.inspect_cad("tray_lid", vision_question="Is the lid visible?"))
        self.assertEqual(report["measurements"]["extents"][2], 5.2)
        self._assert_cancelled_vision(report["visual_check"]["vision"])
        self.assertFalse(report["visual_check"]["visually_verified"])
        self.assertEqual(list(self.out.iterdir()), [])

    def test_build_cad_preview_and_vision_preserves_parts_integrity(self):
        self._setup_fake_vision_worker()
        plate_stl = ROOT / "outputs/Plate/plate.stl"

        def fake_cad(mode, src, dest=None):
            assert mode == "plate" and dest is not None
            dest.mkdir(parents=True, exist_ok=True)
            dst_stl = dest / "plate.stl"
            shutil.copyfile(plate_stl, dst_stl)
            sha = hashlib.sha256(dst_stl.read_bytes()).hexdigest()
            checks = {
                "kind": "plate",
                "extents": [80.0, 44.0, 4.0],
                "watertight": True,
                "sha256": {"plate.stl": sha},
            }
            (dest / "checks.json").write_text(json.dumps(checks), encoding="utf8")
            return checks

        params = json.loads(plate_stl.with_name("checks.json").read_bytes())["parameters"]
        self.assertEqual(len(params["holes"]), 4)
        with patch.object(self.w, "cad", side_effect=fake_cad):
            # 1. Default build_cad (preview=False) unchanged
            plain = json.loads(self.w.build_cad("plate", params, project="MountPlate"))
            self.assertNotIn("preview_images", plain)
            self.assertNotIn("visual_checks", plain)

            # 2. build_cad with preview=True + vision_question saves sibling preview PNG and verifies
            vis = json.loads(self.w.build_cad(
                "plate",
                params,
                project="MountPlate",
                preview=True,
                vision_question="Are all four mounting holes cleanly cut through?",
                vision_detail="balanced",
            ))
            self.assertEqual(len(vis["preview_images"]), 1)
            preview_rel = vis["preview_images"][0]
            self.assertTrue(preview_rel.endswith("/preview-plate.png"))
            self.assertNotIn("/parts/", preview_rel)
            preview_file = self.tmp / preview_rel
            self.assertTrue(preview_file.is_file())
            self.assertTrue(preview_file.read_bytes().startswith(b"\x89PNG\r\n\x1a\n"))
            self.assertEqual(vis["visually_verified_count"], 1)
            self.assertEqual(vis["vision_matches"], 1)
            self.assertEqual(vis["visual_checks"][0]["vision"]["verdict"], "match")
            row = vis["visual_checks"][0]
            self.assertEqual(row["view_layout"]["lower left"], "TOP (X-Y)")
            self.assertEqual(row["triangles_total"], row["triangles_rendered"])

            # 3. latest_summary() CAD integrity still passes ('recorded files match')
            cad_root = preview_file.parent
            rec = self.w.load_record(cad_root)
            summary = self.w.latest_summary(cad_root, rec)
            self.assertEqual(summary["integrity"], "recorded files match")
            self.assertEqual(len(summary["files"]), 1)

            # Unload after geometry completes. The preview still belongs to the user.
            def finish_and_unload(*args):
                result = fake_cad(*args)
                self.vw.MANAGER.unload()
                return result

            with patch.object(self.w, "cad", side_effect=finish_and_unload):
                cancelled = json.loads(self.w.build_cad(
                    "plate", params, preview=True, vision_question="Is the plate visible?"))
            self.assertTrue((self.tmp / cancelled["preview_images"][0]).is_file())
            self.assertEqual(cancelled["visually_verified_count"], 0)
            self.assertEqual(cancelled["vision_matches"], 0)
            self._assert_cancelled_vision(cancelled["visual_checks"][0]["vision"])

    def test_test_page_screenshots_vision_and_saved_tests_compat(self):
        self._setup_fake_vision_worker()
        # Create a verified staged Results/Code-... folder directly (no lxml required offline)
        staged_name = "Code-20261222-120000-abcdef"
        staged_root = self.out / staged_name
        staged_root.mkdir()
        html_bytes = b"<!doctype html><html><body><h1 id='title'>Hello</h1></body></html>"
        (staged_root / "index.html").write_bytes(html_bytes)
        html_rel = f"Results/{staged_name}/index.html"
        manifest = {
            html_rel: {
                "sha256": hashlib.sha256(html_bytes).hexdigest(),
                "bytes": len(html_bytes),
                "lines": 1,
                "check": "parsed HTML",
            }
        }
        (staged_root / "verification.json").write_text(json.dumps(manifest), encoding="utf8")

        shot_390 = base64.b64encode(_make_sample_png(390, 640, (235, 240, 248))).decode("ascii")
        shot_1280 = base64.b64encode(_make_sample_png(1280, 720, (235, 240, 248))).decode("ascii")

        def fake_run(cmd, cwd=None, env=None, input=b"", capture_output=True, timeout=65, creationflags=0):
            payload = json.loads(input.decode("utf8"))
            capture = payload.get("capture_screenshots", False)
            rows = [
                {"width": 360, "overflow_px": 0, "console_errors": [], "page_errors": [], "broken_images": 0, "observed": [], "passed": True},
                {"width": 390, "overflow_px": 0, "console_errors": [], "page_errors": [], "broken_images": 0, "observed": [], "passed": True},
                {"width": 1280, "overflow_px": 0, "console_errors": [], "page_errors": [], "broken_images": 0, "observed": [], "passed": True},
            ]
            if capture:
                rows[1]["_screenshot_b64"] = shot_390
                rows[2]["_screenshot_b64"] = shot_1280
            return subprocess.CompletedProcess(cmd, 0, stdout=json.dumps(rows).encode("utf8"), stderr=b"")

        with patch.object(self.w.subprocess, "run", side_effect=fake_run):
            # 1. Default test_page without screenshots stays unchanged
            plain = json.loads(self.w.test_page(html_rel))
            self.assertTrue(plain["passed"])
            self.assertNotIn("screenshots", plain)
            for s in plain["screens"]:
                self.assertNotIn("_screenshot_b64", s)
                self.assertNotIn("screenshot", s)

            # 2. Visual test_page with screenshots=True + vision_question
            vis = json.loads(self.w.test_page(
                html_rel,
                screenshots=True,
                vision_question="Is the header aligned without overlapping text?",
                vision_detail="balanced",
            ))
            self.assertTrue(vis["passed"])
            self.assertEqual(len(vis["screenshots"]), 2)
            self.assertEqual(vis["visually_verified_count"], 2)
            for shot_rel in vis["screenshots"]:
                p = self.tmp / shot_rel
                self.assertTrue(p.is_file())
                self.assertTrue(p.read_bytes().startswith(b"\x89PNG\r\n\x1a\n"))
            for s in vis["screens"]:
                self.assertNotIn("_screenshot_b64", s)
            self.assertIn("vision", vis["screens"][1])
            self.assertEqual(vis["screens"][1]["vision"]["status"], "inspected")
            self.assertIn("vision", vis["screens"][2])
            self.assertEqual(vis["screens"][2]["vision"]["status"], "inspected")

            # 3. browser.json stays tiny (<10 KB) with no embedded base64, and saved_tests() still links it!
            report_path = self.tmp / vis["report"]
            raw_report = report_path.read_text("utf8")
            self.assertNotIn("_screenshot_b64", raw_report)
            self.assertLess(len(raw_report), 10000)

            linked = self.w.saved_tests(staged_root, manifest)
            self.assertGreaterEqual(len(linked), 2)
            self.assertTrue(all(item["passed"] for item in linked))

            # 4. Validation errors rejected before spawning Chromium
            with self.assertRaises(self.w.Feedback):
                self.w.test_page(html_rel, vision_question="ok", vision_detail="bad")
            with self.assertRaises(self.w.Feedback):
                self.w.test_page(html_rel, vision_question="x" * 251)

            # Unload as the browser returns screenshots for a field-based OCR request.
            def capture_and_unload(*args, **kwargs):
                self.assertEqual(json.loads(kwargs["input"])["ocr_fields"], ["channel", "connection status"])
                completed = fake_run(*args, **kwargs)
                self.vw.MANAGER.unload()
                return completed

            with patch.object(self.w.subprocess, "run", side_effect=capture_and_unload):
                cancelled = json.loads(self.w.test_page(
                    html_rel, screenshots=True, vision_question="Read the channel and connection status."))
            self.assertTrue(cancelled["passed"])
            self.assertEqual(cancelled["visually_verified_count"], 0)
            self.assertEqual(len(cancelled["screenshots"]), 2)
            for screen in cancelled["screens"][1:]:
                self.assertTrue((self.tmp / screen["screenshot"]).is_file())
                self.assertEqual(screen["vision"]["mode"], "ocr")
                self._assert_cancelled_vision(screen["vision"])

    def test_catalog_count_and_instructions_invariants(self):
        self.assertEqual(len(self.w.server.tools), 27)
        inst = (STUDIO / "Instructions.txt").read_text("utf8").strip()
        self.assertIn("Disclose proposed restrictions", inst)
        # RC3 adds the run, apply and task guidance. Keep the whole prompt under 10,000 characters.
        self.assertLessEqual(len(inst), 10000)
        # Verify the 4 domain sections match work/deferral/catalog.py's exact parser assumptions
        blocks = inst.split("\n\n")
        headings = [b.splitlines()[0] for b in blocks]
        expected_domains = [
            "Engineering and CAD",
            "Code and verification",
            "Browser and discussions",
            "Research and shopping",
        ]
        self.assertEqual(headings[-4:], expected_domains)
        self.assertIn("preview=true", blocks[-4])
        self.assertIn("screenshots=true", blocks[-3])


if __name__ == "__main__":
    unittest.main(verbosity=2)
