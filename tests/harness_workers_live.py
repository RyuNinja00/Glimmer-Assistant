"""Opt-in real CPU worker checks with existing GGUFs and temporary settings only."""
import argparse
import hashlib
import io
import json
from pathlib import Path
import sys
import tempfile
from unittest.mock import patch

from PIL import Image, ImageDraw, ImageFont
import pymupdf

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT/"outputs/Glimmer-Studio"), str(ROOT/"tests")]
import workshop as w
import project_rag as rag
import vision_worker as vision
from harness_rag import HybridRAGTests, RETRIEVAL_CASES


def embeddings(root, model):
    # Reuse the offline corpus, with a real PDF and no mocked extraction or worker.
    fixture = HybridRAGTests()
    fixture.box, fixture.w = w.BOX, w
    project = fixture._populate_large_project()
    pdf_path = project/"docs/hardware_spec.pdf"
    with pymupdf.open() as pdf:
        pdf.new_page().insert_text((30, 60), "General assembly notes for Estimator tray.")
        pdf.new_page().insert_text((30, 60), "Fastener datasheet specifies M3 stainless bolt torque of 1.25 Nm.")
        pdf_path.write_bytes(pdf.tobytes())
    path = root/"rag.json"
    rag.save_settings({"embedding_model_path": str(model), "threads": 4}, path)
    real = rag.EmbeddingManager(settings_path=path, models_dir=root)
    basic = rag.EmbeddingManager(settings_path=root/"defaults.json", models_dir=root/"absent")
    try:
        for label, mode, worker in (("lexical_bm25", "lexical", basic),
                                    ("hybrid_subword", "hybrid", basic),
                                    ("hybrid_neural", "hybrid", real)):
            ranks, timings, lengths = [], [], []
            for query, expected in RETRIEVAL_CASES:
                result = rag.search(w, folder="Inbox/Estimator", query=query, limit=5, mode=mode, embedder=worker)
                if result["retrieval_mode"] != label:
                    raise RuntimeError(f"Expected {label}, got {result['retrieval_mode']}, {worker.status()['last_error']}")
                ranks.append(next((i for i, item in enumerate(result["results"], 1) if expected in item["file"]), None))
                timings.append(result["elapsed_ms"])
                lengths.append(len(json.dumps(result)))
            print(json.dumps(dict(mode=label, ranks=ranks, hits=sum(bool(r) for r in ranks),
                                  mrr=round(sum(1/r for r in ranks if r)/len(ranks), 3),
                                  elapsed_ms=timings, mean_chars=round(sum(lengths)/len(lengths)))), flush=True)
    finally:
        real.unload()


def pictures(root, model, projector):
    path = root/"vision.json"
    vision.save_settings(dict(vision.DEFAULT_SETTINGS, model_path=str(model), mmproj_path=str(projector),
                              startup_timeout_seconds=120, request_timeout_seconds=180,
                              threads=6, batch_threads=7), path)
    manager = vision.VisionManager(settings_path=path, models_dir=root)
    im = Image.new("RGB", (440, 280), "white")
    draw = ImageDraw.Draw(im)
    draw.rectangle((70, 10, 370, 155), fill="red")
    draw.text((86, 175), "KITE 27", font=ImageFont.truetype("arialbd.ttf", 66), fill="black")
    data = io.BytesIO()
    im.save(data, "PNG")
    passed = []
    try:
        for question, expected in (("Is the rectangle red?", "match"), ("Is the rectangle green?", "mismatch"),
                                   ("Read the code.", "ocr"), ("Is the rectangle red?", "cached")):
            res = manager.inspect_bytes(data.getvalue(), question, "ocr" if expected == "ocr" else "verify")
            good = res["status"] == "inspected"
            if expected == "ocr":
                good &= "KITE 27" in res.get("observation", "").upper()
            elif expected == "cached":
                good &= res["cached"] and res.get("verdict") == "match"
            else:
                good &= res.get("verdict") == expected
            passed.append(good)
            print(json.dumps(dict(expected=expected, correct=good, **{k:res.get(k) for k in
                  ("status", "reason", "verdict", "cached", "load_ms", "inference_ms", "total_ms")})), flush=True)
            if res["status"] != "inspected":
                break
    finally:
        manager.unload()
    if passed != [True]*4:
        raise SystemExit("Vision validation incomplete or incorrect")


def cold_recovery(root, model, projector):
    """Simulate a readiness timeout, then use the unmodified CPU startup and request budgets twice."""
    import psutil
    release = json.loads((ROOT/"evidence/qwen-vision.json").read_bytes())["files"]
    for p in (model, projector):
        with p.open("rb") as f:
            assert hashlib.file_digest(f, "sha256").hexdigest() == release[p.name]["sha256"]
    path = root/"cpu-start.json"
    cfg = vision.load_settings(ROOT/"outputs/Glimmer-Studio/Vision settings.json")
    assert cfg["device"] == "cpu" and cfg["backend"] == "llama_server" and not cfg["endpoint_url"]
    cfg.update(model_path=str(model), mmproj_path=str(projector))
    vision.save_settings(dict(cfg, startup_timeout_seconds=5), path)
    manager = vision.VisionManager(settings_path=path, models_dir=root)
    def probe(index):
        image = Image.new("RGB", (440,280), "white")
        ImageDraw.Draw(image).rectangle((50,20,360,200), fill="red")
        image.putpixel((0,0), (200+index,222,222))
        data = io.BytesIO()
        image.save(data, "PNG")
        return manager.inspect_bytes(data.getvalue(), "Is the rectangle red?", "verify")
    try:
        # The worker process is real. Only the readiness response is made unavailable.
        with patch.object(manager, "_http_json", return_value=(503,b"{}")):
            error = probe(0)
        assert error["status"] == "vision_error" and "timed out waiting for readiness" in error["reason"]
        state = manager.status()
        assert state["worker_state"] == "stopped" and not state["active_requests"] and not state["process_id"]
        assert state["last_stopped_pid"] and not psutil.pid_exists(state["last_stopped_pid"])
        assert manager.unload()["exit_confirmed"] is None  # already stopped on the error path
        print("PASS simulated readiness timeout, automatic cleanup, no stranded worker")
        vision.save_settings(cfg, path)
        for index in (0, 1):
            result = probe(index)
            stopped = manager.unload()
            print("Cold CPU trial", index+1, result["status"], result.get("verdict"),
                  "load_ms", result.get("load_ms"), "inference_ms", result.get("inference_ms"))
            assert result["visually_verified"] and result["verdict"] == "match" and result["cold_start"]
            assert stopped["exit_confirmed"] and not psutil.pid_exists(stopped["process_id"])
        print("PASS recovery on identical image, second cold start and verified exits")
    finally:
        manager.unload()


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Assertions required")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--embedding", type=Path)
    parser.add_argument("--vision", type=Path, nargs=2, metavar=("MODEL", "PROJECTOR"))
    parser.add_argument("--cold-recovery", type=Path, nargs=2, metavar=("MODEL", "PROJECTOR"))
    args = parser.parse_args()
    if not args.embedding and not args.vision and not args.cold_recovery:
        parser.error("Specify --embedding and/or --vision")
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp).resolve()
        with patch.object(w, "BOX", root/"Inbox"), patch.object(w, "OUT", root/"Results"):
            w.BOX.mkdir()
            w.OUT.mkdir()
            if args.embedding:
                embeddings(root, args.embedding.resolve(strict=True))
            if args.vision:
                pictures(root, *(p.resolve(strict=True) for p in args.vision))
            if args.cold_recovery:
                cold_recovery(root, *(p.resolve(strict=True) for p in args.cold_recovery))
