# Local Hybrid RAG (`search_project`)

Glimmer Workshop includes a local, reversible, hash-verified Hybrid RAG engine ([`project_rag.py`](../outputs/Glimmer-Studio/project_rag.py)) exposed through the read-only `search_project` MCP tool (added when the catalog had 23 tools, 27 in RC3).

It is designed for larger projects—spanning code repositories, `WORKSHOP.md`, PDF/DOCX/XLSX documents, saved handoffs, and `project_memory`—so Glimmer can pull compact, verified chunks with exact line ranges (size depends on the number and length of matches) before reading full files, without touching main-GPU VRAM or replacing `project_map` and `read_file`.

## Retrieval architecture

1. **Structural chunking (line-accurate to `read_file`):**
   - **Python (`.py`)**: AST-based top-level function and class/method boundaries (`ast.parse`).
   - **JS/TS/C/C++/Rust/C#/OpenSCAD/CSS**: declaration-boundary chunking (`function`, `class`, `const/let/var`, `fn/struct/impl/enum`, rules).
   - **Markdown (`.md`)**: heading-section chunking (`#`–`####`).
   - **Documents (`.pdf`, `.docx`, `.xlsx`)**: extracts text via [`document_text.py`](../outputs/Glimmer-Studio/document_text.py) and groups chunks along its exact `Page N`, `Paragraphs`, and `<Sheet>` markers so `line_start..line_end` align with `read_file`.
   - **Project notes**: indexes scoped `WORKSHOP.md`, saved `Results/Notes-*.md` handoffs, and `project_memory` entries for the selected project only.
2. **SQLite FTS5 BM25 + identifier normalization:**
   - Splits `camelCase`, `snake_case`, and `kebab-case` tokens while preserving original symbols and relative paths (`symbol`, `rel_path`, `search_text` weighted `4.0 / 2.5 / 1.0`) with Porter stemming.
   - Single code identifiers (such as `OLD_TOKEN_991` or `calcFreightSurcharge`) require `AND` across their split parts in FTS5 and stricter vector admission thresholds so edited or deleted identifiers do not false-positive on partial word overlap.
3. **Zero-dependency subword hybrid out of the box (`hybrid_subword`):**
   - Computes IDF-weighted word + character 3-gram cosine similarity in pure Python stdlib and fuses it with BM25 via Reciprocal Rank Fusion (RRF, `k = 30`).
   - Recovers typos, partial names, and morphological variants immediately with **0 MiB VRAM** and **no extra downloads**.
4. **Optional local neural embeddings (`hybrid_neural` — 3-way RRF):**
   - When an embedding GGUF is placed in `Models/Embeddings/` (or configured via `RAG settings.cmd`), Workshop starts Unsloth Studio's bundled `llama-server` on demand with `--embedding -ngl 0` (CPU-only, **0 MiB main-GPU VRAM** by default) on a private `127.0.0.1` loopback port.
   - Chunk vectors are cached in SQLite keyed by `(content_sha256, model_fingerprint)`, so follow-up queries embed **only the query string** (1 embedding call, 0 chunk re-embeds).
   - Fuses **BM25 + neural cosine + subword cosine** (3-way RRF) so neural mode handles pure semantic synonyms while keeping full typo/code-fragment recall, then unloads the worker automatically after `idle_ttl_seconds` (default `300` s).
5. **Static dependency augmentation (`related_files`):**
   - Uses Workshop's static local-link graph (`cross_check`, with a stdlib HTML/JS/Python fallback) to list linked neighbor files (such as `src/app.js` or `index.html`) that are not already in the top chunk hits.
6. **Zero-staleness incremental sync:**
   - Every search hashes current files with SHA-256 (`(size, mtime_ns)` fast-path + SHA-256 check), re-indexes only changed files, and purges removed/deleted chunks (including exact external-content FTS5 deletions) before ranking.

## Setup on Windows

`search_project` works immediately in `hybrid_subword` mode with no extra files. To enable `hybrid_neural` semantic retrieval:

1. Download any compact local embedding GGUF (~50–300 MB RAM, CPU-only):
   - **Fastest (~70–135 MB RAM):** `bge-small-en-v1.5` (Q8_0 / F16) or `all-MiniLM-L6-v2` (F16).
   - **Higher recall / longer context (~140–275 MB RAM):** `nomic-embed-text-v1.5` (Q8_0) or `bge-base-en-v1.5` (Q8_0).
2. Drop the `.gguf` file into `Models/Embeddings/` inside your Glimmer Workshop root—**or** double-click `outputs/Glimmer-Studio/RAG settings.cmd` to pick an existing GGUF, switch modes (`auto` / `hybrid` / `lexical`), or point to a dedicated 2nd GPU (`device: "gpu"`, `gpu_device: "CUDA1"`).
3. Refresh the Workshop connector in Unsloth Studio (`Enable Workshop.cmd` or connector refresh) so Unsloth Studio discovers all tools (27 in RC3) (including `search_project`) and start a fresh chat.

Inspect current configuration and index status from the command line:

```powershell
$studioPython = Join-Path $env:USERPROFILE '.unsloth\studio\unsloth_studio\Scripts\python.exe'
& $studioPython -I -B outputs/Glimmer-Studio/project_rag.py --status
```

## Offline benchmark summary (synthetic 125+ file project)

The [offline test](../tests/harness_rag.py) uses deterministic simulated embeddings and a simulated document extractor. Its seven questions test exact names, multiword search, a typo, a synonym, a PDF, memory and a handoff. See the [Windows audit](WINDOWS-AUDIT.md) for a real GGUF and PDF trial.

| Retrieval mode | Recall@5 | MRR | Avg reply size | Notes |
| --- | --- | --- | --- | --- |
| `lexical_bm25` | 5/7 | 0.714 | 1,057 chars | Misses pure typo (`clearence margn`) and pure synonym (`thermal warp temperature`) |
| `hybrid_subword` *(default zero-dep)* | 6/7 | 0.857 | 1,148 chars | Recovers pure typo with 0 MiB VRAM and no model downloads |
| `hybrid_neural` *(3-way RRF)* | 7/7 | 1.000 | 1,274 chars | Recovers both pure typo and pure synonym; repeat query embeds only 1 query string |

## Security, isolation & reversibility

- **Index scope.** Each resolved folder and project pair gets a local SQLite index under `outputs/Glimmer-Studio/Index/`. It contains readable project passages. Keep this folder private. Document and memory toggles filter searches within that index. Switching them off does not erase previously indexed text. Use `clear` to remove it. If a folder and project conflict, check the folder name or omit the project and let Workshop infer it.
- **Credential and path boundaries:** Sensitive filenames (`.env`, `token.json`, keys, etc.), symlinks/hardlinks, and outside-root targets are excluded before indexing. Credential values inside other files are replaced with `[redacted]` and never written to SQLite.
- **Strictly local loopback:** Optional neural embedding workers bind only to `127.0.0.1` with an env-only random `LLAMA_API_KEY`, strip unrelated child environment variables, and reject non-loopback `endpoint_url` values.
- **Exact tools and originals untouched:** `project_map`, `read_file`, `project_memory`, and `find_handoffs` remain intact; original files are never modified.
- **Reversible index lifecycle:** Call `search_project(folder=..., action="status")`, `action="rebuild"`, or `action="clear"` (or delete `outputs/Glimmer-Studio/Index/`) at any time without losing any project data.

## Rollback

- **Switch to lexical-only or disable neural embeddings:** Set `"mode": "lexical"` (or remove the `.gguf` from `Models/Embeddings/`) in `outputs/Glimmer-Studio/RAG settings.json` or via `RAG settings.cmd`.
- **Clear cached indexes:** Run `search_project(folder=..., action="clear")` or delete `outputs/Glimmer-Studio/Index/`.
- **Full rollback.** Restore the previous Workshop helper and settings from the backup, then refresh its connector. Preserve any custom settings and projects separately. Clear indexes through the tool before reverting if needed.
