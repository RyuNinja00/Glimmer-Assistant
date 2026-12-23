"""Opt-in real CPU worker checks with existing GGUFs and temporary settings only."""
import argparse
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


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--embedding", type=Path)
    parser.add_argument("--vision", type=Path, nargs=2, metavar=("MODEL", "PROJECTOR"))
    args = parser.parse_args()
    if not args.embedding and not args.vision:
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
