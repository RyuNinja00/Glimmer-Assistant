"""Offline unit, security, staleness, isolation, and hybrid benchmark tests for project_rag.py.

Runs with Python 3.12+ stdlib + Pillow (no external embedding server or network required).
Exercises:
- Structural chunking (Python AST, JS declarations, Markdown headings, PDF/XLSX doc markers)
- Lexical BM25 vs Hybrid Subword vs Hybrid Neural (real loopback /v1/embeddings subprocess)
- Static dependency augmentation (related_files)
- Zero stale results after live edits & deletions (SHA-256 incremental re-indexing)
- Strict cross-project isolation (code, handoffs, project_memory)
- Security & privacy screening (sensitive filenames, embedded secrets, non-loopback rejection)
- Reversible index lifecycle (status, rebuild, clear) and preservation of project_map/read_file
"""
import hashlib
import json
import os
from pathlib import Path
import stat
import subprocess
import sys
import tempfile
import textwrap
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
STUDIO = ROOT / "outputs/Glimmer-Studio"
sys.path[:0] = [str(STUDIO), str(ROOT / "tests")]

from harness_browser_stack import _install_offline_stubs


RETRIEVAL_CASES = [
    ("calcFreightSurcharge", "src/rate.js"),
    ("freight surcharge delivery", "src/rate.js"),
    ("clearence margn", "src/enclosure.py"),                     # pure typo (zero exact lexical matches)
    ("thermal warp temperature", "src/enclosure.py"),            # pure synonym ("heat_swelling_allowance")
    ("M3 bolt torque datasheet", "docs/hardware_spec.pdf"),      # extracted PDF page
    ("lid_gap 0.58", "project_memory:Estimator"),                # project_memory
    ("recheck fastener handoff", "Results/Notes-"),              # saved handoff
]


FAKE_EMBED_SERVER = textwrap.dedent("""\
    import json, os, sys
    from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
    from pathlib import Path

    args = sys.argv[1:]
    port = int(args[args.index('--port') + 1])
    cfg_file = Path(__file__).with_name('embed_cfg.json')
    cfg = json.loads(cfg_file.read_text('utf8')) if cfg_file.is_file() else {}
    log_path = cfg.get('log_path', '')
    expected_key = os.environ.get('LLAMA_API_KEY', '')

    if log_path:
        with open(log_path, 'a', encoding='utf8') as fh:
            fh.write(json.dumps({
                'event': 'start',
                'argv': args,
                'has_env_key': bool(expected_key),
                'key_in_argv': bool(expected_key and expected_key in ' '.join(args)),
                'leaked_secret': 'CANARY_SECRET' in os.environ,
            }) + '\\n')

    # Deterministic 6-D semantic concept space so synonyms map to the same basis vectors:
    # dim 0: thermal/heat/swelling/expansion
    # dim 1: freight/shipping/delivery/surcharge
    # dim 2: clearance/tolerance/lid/gap
    # dim 3: auth/login/session/permission
    # dim 4: pdf/datasheet/torque/bolt
    # dim 5: fallback baseline
    CONCEPTS = [
        ('thermal', 'heat', 'swelling', 'expansion', 'temperature', 'warp'),
        ('freight', 'shipping', 'delivery', 'surcharge', 'parcel', 'carrier'),
        ('clearance', 'tolerance', 'lid', 'gap', 'fit', 'hinge'),
        ('auth', 'login', 'session', 'permission', 'oauth'),
        ('torque', 'bolt', 'fastener', 'datasheet', 'newton', 'm3'),
    ]

    import hashlib

    def embed_one(text):
        low = text.lower()
        vec = [0.0] * 256
        for i, words in enumerate(CONCEPTS):
            hits = sum(1 for w in words if w in low)
            if hits:
                vec[i] += float(hits * 2)
        if not any(vec[:5]):
            raw = b''.join(hashlib.sha256(f'{low}:{k}'.encode('utf8')).digest() for k in range(8))
            for j in range(251):
                vec[5 + j] = (raw[j] / 255.0) - 0.5
        return vec

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, fmt, *a):
            return
        def _auth_ok(self):
            return (not expected_key) or self.headers.get('Authorization') == 'Bearer ' + expected_key
        def do_GET(self):
            if self.path == '/health' and self._auth_ok():
                self.send_response(200); self.end_headers(); self.wfile.write(b'{"status":"ok"}'); return
            self.send_response(401 if not self._auth_ok() else 404); self.end_headers()
        def do_POST(self):
            if self.path != '/v1/embeddings' or not self._auth_ok():
                self.send_response(401 if not self._auth_ok() else 404); self.end_headers(); return
            length = int(self.headers.get('Content-Length', '0'))
            body = json.loads(self.rfile.read(length).decode('utf8'))
            inputs = body.get('input', [])
            if isinstance(inputs, str):
                inputs = [inputs]
            if log_path:
                with open(log_path, 'a', encoding='utf8') as fh:
                    fh.write(json.dumps({'event': 'embed', 'count': len(inputs)}) + '\\n')
            data = [{'index': i, 'embedding': embed_one(txt)} for i, txt in enumerate(inputs)]
            out = json.dumps({'data': data}).encode('utf8')
            self.send_response(200)
            self.send_header('Content-Type', 'application/json')
            self.send_header('Content-Length', str(len(out)))
            self.end_headers()
            self.wfile.write(out)

    ThreadingHTTPServer(('127.0.0.1', port), Handler).serve_forever()
""")


class SettingsLauncherTests(unittest.TestCase):
    def test_isolated_settings_entry_point(self):
        # RAG settings.cmd and the documented status check start an isolated interpreter.
        with tempfile.TemporaryDirectory() as work:
            run = subprocess.run(
                [sys.executable, "-I", "-B", str(STUDIO / "project_rag.py"), "--status"],
                cwd=work, capture_output=True, text=True, timeout=30,
            )
        self.assertEqual(run.returncode, 0, run.stderr)
        status = json.loads(run.stdout)
        self.assertIn(status["mode"], ("auto", "hybrid", "lexical"))
        self.assertIsInstance(status["neural_configured"], bool)


class HybridRAGTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.w, cls.r, cls.br = _install_offline_stubs()
        import project_rag as rag
        cls.rag = rag

    def setUp(self):
        self.tmp = Path(self.enterContext(tempfile.TemporaryDirectory())).resolve()
        self.box = self.tmp / "Inbox"
        self.out = self.tmp / "Results"
        self.box.mkdir()
        self.out.mkdir()
        self.enterContext(patch.object(self.w, "BOX", self.box))
        self.enterContext(patch.object(self.w, "OUT", self.out))

        self.settings_path = self.tmp / "RAG settings.json"
        self.models_dir = self.tmp / "Models" / "Embeddings"
        self.models_dir.mkdir(parents=True)
        (self.models_dir / "mini-embed-q8.gguf").write_bytes(b"fake-embed-gguf")
        self.log_path = self.tmp / "embed.log"
        self.embed_cfg = self.tmp / "embed_cfg.json"
        self.embed_cfg.write_text(json.dumps({"log_path": str(self.log_path)}), encoding="utf8")
        self.server_py = self.tmp / "fake_embed_server.py"
        self.server_py.write_text(FAKE_EMBED_SERVER, encoding="utf8")

        if os.name == "nt":
            self.fake_bin = self.tmp / "llama-server.cmd"
            self.fake_bin.write_text(f'@echo off\r\n"{sys.executable}" -I -B "{self.server_py}" %*\r\n', encoding="utf8")
        else:
            self.fake_bin = self.tmp / "llama-server"
            self.fake_bin.write_text(f'#!/bin/sh\nexec "{sys.executable}" -I -B "{self.server_py}" "$@"\n', encoding="utf8")
            self.fake_bin.chmod(self.fake_bin.stat().st_mode | stat.S_IEXEC)

        self.embedder_subword = self.rag.EmbeddingManager(
            settings_path=self.tmp / "subword_settings.json",
            models_dir=self.tmp / "EmptyEmbedModels",
        )
        self.embedder_neural = self.rag.EmbeddingManager(
            settings_path=self.settings_path,
            models_dir=self.models_dir,
        )
        self.addCleanup(self.embedder_neural.unload)
        if os.name == "nt":
            # Terminate the actual fixture server, not a cmd wrapper that orphans Python.
            manager = self.embedder_neural
            original_command = manager._build_command
            manager._build_command = lambda target, port: [
                sys.executable, "-I", "-B", str(self.server_py), *original_command(target, port)[1:]]


    def _populate_large_project(self, name="Estimator"):
        proj = self.box / name
        (proj / "src").mkdir(parents=True)
        (proj / "src" / "noise").mkdir(parents=True)
        (proj / "docs").mkdir(parents=True)

        # Core linked web + Python files
        (proj / "index.html").write_text(
            '<!doctype html><html><body><script src="src/app.js"></script></body></html>\n',
            encoding="utf8",
        )
        (proj / "src" / "app.js").write_text(
            'import { calcFreightSurcharge } from "./rate.js";\n'
            'export function renderQuote(weight) { return calcFreightSurcharge(weight); }\n',
            encoding="utf8",
        )
        (proj / "src" / "rate.js").write_text(
            'export const BASE_RATE = 17;\n'
            'export function calcFreightSurcharge(kg) {\n'
            '  // OLD_TOKEN_991 parcel delivery multiplier\n'
            '  return kg * BASE_RATE + 4.5;\n'
            '}\n',
            encoding="utf8",
        )
        (proj / "src" / "enclosure.py").write_text(
            'class EnclosureSpec:\n'
            '    def heat_swelling_allowance(self, length_mm):\n'
            '        """Allowance for warm PLA wall growth in mm."""\n'
            '        return round(length_mm * 0.004, 3)\n'
            '\n'
            '    def lid_clearance_margin(self):\n'
            '        return 0.62\n',
            encoding="utf8",
        )
        (proj / "src" / "obsolete.py").write_text(
            'def legacy_helper():\n    return "GHOST_SYMBOL_555"\n',
            encoding="utf8",
        )
        (proj / "WORKSHOP.md").write_text(
            '# Estimator conventions\n\n## Units\nAlways report dimensions in mm and currency in USD.\n',
            encoding="utf8",
        )
        # Synthetic binary PDF placeholder (extracted via patched _extract_doc_text)
        (proj / "docs" / "hardware_spec.pdf").write_bytes(b"%PDF-1.4\nsynthetic-pdf-v1\n")

        # 120 realistic noise files so the project exceeds normal chat context
        for i in range(120):
            (proj / "src" / "noise" / f"mod_{i:03d}.py").write_text(
                f'def helper_module_{i}(x):\n'
                f'    """Utility helper number {i} for catalog formatting."""\n'
                f'    return x + {i}\n',
                encoding="utf8",
            )

        # Save project memory & handoff scoped to this project
        self.w.project_memory(name, "remember", "lid_gap", "0.58 mm per side")
        self.w.save_handoff(name, "Verified enclosure hinge geometry.", ["Recheck M3 fastener torque"])
        return proj

    def test_structural_chunking_and_document_markers(self):
        py_src = "import math\n\nclass Box:\n    def volume(self, x):\n        return x**3\n\ndef area(r):\n    return math.pi * r * r\n"
        py_chunks = self.rag.chunk_document("pkg/geom.py", py_src, "code")
        syms = [c[2] for c in py_chunks]
        self.assertIn("Box", syms)
        self.assertIn("area", syms)

        doc_text = "Page 1: Introduction overview.\nPage 1: Safety summary.\nPage 2: Fastener M3 bolt torque is 1.2 Nm.\n"
        doc_chunks = self.rag.chunk_document("docs/spec.pdf", doc_text, "document")
        self.assertEqual([c[2] for c in doc_chunks], ["Page 1", "Page 2"])
        self.assertEqual((doc_chunks[1][0], doc_chunks[1][1]), (3, 3))

    def test_benchmark_lexical_vs_subword_vs_neural_and_dependencies(self):
        proj = self._populate_large_project("Estimator")
        self.rag.save_settings({"llama_server_path": str(self.fake_bin), "idle_ttl_seconds": 30}, self.settings_path)
        fake_pdf_text = (
            "Page 1: General assembly notes for Estimator tray.\n"
            "Page 2: Fastener datasheet specifies M3 stainless bolt torque of 1.25 Nm.\n"
        )

        # Evaluation benchmark covering exact code, multi-word lexical, pure typo (zero exact words),
        # pure semantic synonym (zero shared words/stems), PDF doc, project memory, and handoff.
        eval_cases = RETRIEVAL_CASES

        summary = {}
        with patch.object(self.rag, "_extract_doc_text", return_value=fake_pdf_text), \
             patch.dict(os.environ, {"CANARY_SECRET": "must-not-leak"}):
            for label, mode, emb in (
                ("lexical_bm25", "lexical", self.embedder_subword),
                ("hybrid_subword", "hybrid", self.embedder_subword),
                ("hybrid_neural", "hybrid", self.embedder_neural),
            ):
                hits_at_5 = 0
                mrr_total = 0.0
                resp_chars = 0
                for q, expected_sub in eval_cases:
                    res = self.rag.search(self.w, folder="Inbox/Estimator", query=q, limit=5, mode=mode, embedder=emb)
                    self.assertEqual(res["retrieval_mode"], label)
                    resp_chars += len(json.dumps(res))
                    rank = next((i for i, item in enumerate(res["results"], 1) if expected_sub in item["file"]), None)
                    if rank is not None:
                        hits_at_5 += 1
                        mrr_total += 1.0 / rank
                summary[label] = {
                    "hits_at_5": hits_at_5,
                    "recall_at_5": f"{hits_at_5}/{len(eval_cases)}",
                    "mrr": round(mrr_total / len(eval_cases), 3),
                    "avg_reply_chars": round(resp_chars / len(eval_cases)),
                }

            # Verify strict progression: lexical_bm25 < hybrid_subword < hybrid_neural == 7/7
            self.assertLess(summary["lexical_bm25"]["hits_at_5"], summary["hybrid_subword"]["hits_at_5"])
            self.assertLess(summary["hybrid_subword"]["hits_at_5"], summary["hybrid_neural"]["hits_at_5"])
            self.assertEqual(summary["hybrid_neural"]["recall_at_5"], "7/7")
            self.assertGreater(summary["hybrid_subword"]["mrr"], summary["lexical_bm25"]["mrr"])
            self.assertGreater(summary["hybrid_neural"]["mrr"], summary["hybrid_subword"]["mrr"])

            # Verify dependency augmentation surfaces src/app.js for BASE_RATE (only in src/rate.js)
            # and index.html when both src/rate.js and src/app.js are already in results.
            dep_rate = self.rag.search(self.w, folder="Inbox/Estimator", query="BASE_RATE", limit=3,
                                       mode="hybrid", embedder=self.embedder_subword)
            self.assertIn("Inbox/Estimator/src/rate.js", [r["file"] for r in dep_rate["results"]])
            self.assertIn("Inbox/Estimator/src/app.js", dep_rate["related_files"])
            dep_res = self.rag.search(self.w, folder="Inbox/Estimator", query="calcFreightSurcharge", limit=3,
                                      mode="hybrid", embedder=self.embedder_subword)
            self.assertIn("Inbox/Estimator/src/rate.js", [r["file"] for r in dep_res["results"]])
            self.assertIn("Inbox/Estimator/index.html", dep_res["related_files"])

            # Verify embedding server security (CPU -ngl 0, --embedding, env-only key, no secret leak)
            events = [json.loads(ln) for ln in self.log_path.read_text("utf8").splitlines() if ln.strip()]
            starts = [e for e in events if e["event"] == "start"]
            self.assertEqual(len(starts), 1)
            self.assertIn("--embedding", starts[0]["argv"])
            self.assertEqual(starts[0]["argv"][starts[0]["argv"].index("-ngl") + 1], "0")
            self.assertTrue(starts[0]["has_env_key"])
            self.assertFalse(starts[0]["key_in_argv"])
            self.assertFalse(starts[0]["leaked_secret"])

            # Verify embedding cache: repeating a query only embeds 1 query string (0 chunk re-embeds!)
            before_embeds = [e for e in events if e["event"] == "embed"]
            self.rag.search(self.w, folder="Inbox/Estimator", query="thermal expansion", limit=3,
                            mode="hybrid", embedder=self.embedder_neural)
            after_embeds = [json.loads(ln) for ln in self.log_path.read_text("utf8").splitlines() if ln.strip() and json.loads(ln)["event"] == "embed"]
            self.assertEqual(after_embeds[-1]["count"], 1)
            self.assertEqual(len(after_embeds), len(before_embeds) + 1)

        print("BENCHMARK_SUMMARY:", json.dumps(summary))

    def test_zero_stale_results_after_edit_and_deletion(self):
        proj = self._populate_large_project("Estimator")
        with patch.object(self.rag, "_extract_doc_text", return_value="Page 1: Spec text"):
            r1 = self.rag.search(self.w, folder="Inbox/Estimator", query="OLD_TOKEN_991", embedder=self.embedder_subword)
            self.assertEqual(r1["result_count"], 1)
            self.assertIn("OLD_TOKEN_991", r1["results"][0]["snippet"])

            # Modify one file and delete obsolete.py
            rate_file = proj / "src" / "rate.js"
            rate_file.write_text(rate_file.read_text("utf8").replace("OLD_TOKEN_991", "NEW_TOKEN_774"), encoding="utf8")
            (proj / "src" / "obsolete.py").unlink()

            # Old token and deleted symbol must return 0 hits immediately!
            stale_old = self.rag.search(self.w, folder="Inbox/Estimator", query="OLD_TOKEN_991", embedder=self.embedder_subword)
            self.assertEqual(stale_old["result_count"], 0)
            self.assertEqual(stale_old["index_stats"]["files_reindexed"], 1)
            self.assertEqual(stale_old["index_stats"]["files_removed"], 1)

            stale_del = self.rag.search(self.w, folder="Inbox/Estimator", query="GHOST_SYMBOL_555", embedder=self.embedder_subword)
            self.assertEqual(stale_del["result_count"], 0)

            fresh = self.rag.search(self.w, folder="Inbox/Estimator", query="NEW_TOKEN_774", embedder=self.embedder_subword)
            self.assertEqual(fresh["result_count"], 1)
            self.assertIn("NEW_TOKEN_774", fresh["results"][0]["snippet"])

    def test_cross_project_isolation_security_and_reversibility(self):
        alpha = self.box / "Alpha"
        beta = self.box / "Beta"
        alpha.mkdir()
        beta.mkdir()
        (alpha / "core.py").write_text('def alpha_calc():\n    return "ALPHA_PINE_111"\n', encoding="utf8")
        (beta / "core.py").write_text('def beta_calc():\n    return "BETA_CEDAR_222"\n', encoding="utf8")
        # Sensitive files inside Alpha that must NEVER enter the index
        (alpha / "token.json").write_text('{"secret":"TOPSECRET_TOKEN_JSON"}', encoding="utf8")
        (alpha / ".env").write_text('PASSWORD=TOPSECRET_DOTENV', encoding="utf8")
        (alpha / "leaked.py").write_text('api_key = "sk-1234567890abcdefghijklmnop"\n', encoding="utf8")

        self.w.project_memory("Alpha", "remember", "material", "PETG-CF")
        self.w.project_memory("Beta", "remember", "material", "ABS-BETA-ONLY")
        self.w.save_handoff("Beta", "Secret beta handoff BETA_HANDOFF_999", ["Next beta"])

        orig_alpha_sha = hashlib.sha256((alpha / "core.py").read_bytes()).hexdigest()

        # Cross-project isolation: Alpha never sees Beta code, memory, or handoffs
        res_a = self.rag.search(self.w, folder="Inbox/Alpha", query="BETA_CEDAR_222 ABS-BETA-ONLY BETA_HANDOFF_999",
                                embedder=self.embedder_subword)
        self.assertEqual(res_a["result_count"], 0)
        self.assertGreaterEqual(res_a["index_stats"]["omitted_count"], 2)  # token.json and .env. leaked.py is indexed without its key
        self.assertNotIn("Beta", json.dumps(res_a))

        # Sensitive data never appears in search results or on disk in SQLite index
        idx_dir = self.out.parent / "Index"
        db_bytes = b"".join(p.read_bytes() for p in idx_dir.glob("*.sqlite3"))
        for secret in (b"TOPSECRET_TOKEN_JSON", b"TOPSECRET_DOTENV", b"sk-1234567890abcdefghijklmnop"):
            self.assertNotIn(secret, db_bytes)

        # Non-loopback endpoint rejected
        with self.assertRaises(ValueError):
            self.rag.save_settings({"endpoint_url": "http://10.0.0.5:8080/v1"}, self.tmp / "bad_rag.json")

        # Reversible index: status, rebuild, clear; original files & exact tools preserved
        st = self.rag.search(self.w, folder="Inbox/Alpha", action="status", embedder=self.embedder_subword)
        self.assertTrue(st["reversible_index"])
        self.assertEqual(st["index_stats"]["files_indexed"], 3)  # core.py, redacted leaked.py, project_memory:Alpha

        rb = self.rag.search(self.w, folder="Inbox/Alpha", action="rebuild", embedder=self.embedder_subword)
        self.assertEqual(rb["index_stats"]["files_reindexed"], 3)

        cl = self.rag.search(self.w, folder="Inbox/Alpha", action="clear", embedder=self.embedder_subword)
        self.assertTrue(cl["cleared"])
        self.assertEqual(list(idx_dir.glob("*.sqlite3")), [])

        # Originals byte-identical and exact project_map + read_file preserved
        self.assertEqual(hashlib.sha256((alpha / "core.py").read_bytes()).hexdigest(), orig_alpha_sha)
        self.assertNotIn("sk-1234567890", self.w.project_map("Inbox/Alpha", query="api_key"))
        (alpha / "leaked.py").unlink()
        pm = json.loads(self.w.project_map("Inbox/Alpha", query="ALPHA_PINE_111"))
        self.assertEqual(pm["files"][0]["matches"], 1)
        rf = json.loads(self.w.read_file("Inbox/Alpha/core.py"))
        self.assertIn("ALPHA_PINE_111", "\n".join(rf["lines"]))

        # MCP tool registration smoke check + Feedback error boundary
        mcp_out = json.loads(self.w.search_project(folder="Inbox/Alpha", query="PETG-CF"))
        self.assertEqual(mcp_out["result_count"], 1)
        self.assertEqual(mcp_out["results"][0]["source_kind"], "memory")
        with self.assertRaises(self.w.Feedback):
            self.rag.search(self.w, folder="Inbox/Alpha", query="", action="search")

    def test_audit_regressions_paths_caching_doc_purge_and_flags(self):
        proj = self._populate_large_project("Estimator")
        pdf = proj / "docs" / "hardware_spec.pdf"
        extract_calls = []

        def fake_extract(w, path):
            extract_calls.append(path.name)
            raw = path.read_bytes()
            if b"CORRUPT" in raw:
                raise ValueError("Document extraction failed")
            return "Page 1: Titanium M4 flange bolt torque is 3.4 Nm.\n"

        with patch.object(self.rag, "_extract_doc_text", side_effect=fake_extract):
            # 1. Windows backslash folder normalization
            win_res = self.rag.search(self.w, folder=r"Inbox\Estimator", query="BASE_RATE", embedder=self.embedder_subword)
            self.assertEqual(win_res["folder"], "Inbox/Estimator")
            self.assertIn("Inbox/Estimator/src/rate.js", [r["file"] for r in win_res["results"]])
            self.assertIn("Inbox/Estimator/src/app.js", win_res["related_files"])
            self.assertEqual(len(extract_calls), 1)

            # 2. Toggling include_docs=False / include_memory=False filters results WITHOUT deleting cached PDF
            no_docs = self.rag.search(self.w, folder="Inbox/Estimator", query="Titanium flange torque",
                                      include_docs=False, include_memory=False, embedder=self.embedder_subword)
            self.assertFalse(any(r["source_kind"] in ("document", "memory", "handoff") for r in no_docs["results"]))
            re_docs = self.rag.search(self.w, folder="Inbox/Estimator", query="Titanium flange torque",
                                      include_docs=True, embedder=self.embedder_subword)
            self.assertEqual(re_docs["results"][0]["source_kind"], "document")
            # Cached PDF was NOT purged and re-extracted!
            self.assertEqual(len(extract_calls), 1)

            # 3. Overwriting a previously indexed PDF with an unreadable/secret PDF purges stale v1 chunks!
            pdf.write_bytes(b"%PDF-1.4\nCORRUPT-PAYLOAD\n")
            after_corrupt = self.rag.search(self.w, folder="Inbox/Estimator", query="Titanium flange torque",
                                            include_docs=True, embedder=self.embedder_subword)
            self.assertEqual(after_corrupt["index_stats"]["doc_extract_errors"], 1)
            self.assertFalse(any("hardware_spec.pdf" in r["file"] for r in after_corrupt["results"]))

        # 4. Native GGUF pooling preserved (--pooling NOT hardcoded) and -b/-ub 2048 passed
        self.rag.save_settings({"llama_server_path": str(self.fake_bin)}, self.settings_path)
        target = self.embedder_neural.resolve_target()
        cmd = self.embedder_neural._build_command(target, 18873)
        self.assertNotIn("--pooling", cmd)
        self.assertEqual(cmd[cmd.index("-b") + 1], "2048")
        self.assertEqual(cmd[cmd.index("-ub") + 1], "2048")


if __name__ == "__main__":
    assert __debug__, "Run without -O"
    unittest.main(verbosity=2)
