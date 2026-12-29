# Search a project locally

Use `search_project` to find likely files before reading or editing them. It looks in one Inbox project or staged Results copy and can include documents, project notes, handoffs and project preferences. It works without an extra model.

> Search Inbox/Estimator for the freight surcharge. Show where it is calculated, which files refer to it and any relevant test. Read those lines before suggesting a change.

Check the folder, paths, line ranges and skipped items. Related files are inferred from static links and imports. Confirm which code runs with a test. If a folder was omitted, try searching that subfolder directly.

## Choose a search mode

| Result mode | What it uses |
| --- | --- |
| `lexical_bm25` | SQLite full-text search, words and identifiers. Choose `lexical` to use this alone. |
| `hybrid_subword` | Adds similar word fragments to help with typos. This is the usual result with `auto` and no embedding model. |
| `hybrid_neural` | Also ranks passages by meaning using a configured local embedding model. |

The [search implementation](../outputs/Glimmer-Studio/project_rag.py) splits code by functions or declarations, Markdown by headings and documents by extracted text markers. It checks content hashes and updates changed passages. Repeated searches can reuse section statistics, file relationships and cached vectors. A failed embedding request can leave completed batches cached and return a warning with local word-based results.

## Finding callers and definitions

For Python, `possible_callers` lists up to six likely call sites, including tests and names imported with aliases. Start with the named file and line. Nested packages, shadowed names, dynamic dispatch and small classes indexed as a single unit can hide or misattribute a call. No project code runs during the scan.

For JavaScript, TypeScript, C, C++, Arduino, C#, Go, Java and Rust, search uses a declaration scan or optional Tree-sitter grammars. The scan handles common signatures and ignores local declarations inside recognized functions. Unusual syntax can confuse it. Long functions still use overlapping windows. For compiled parsers, install the [pinned wheels](../work/source-parsers.txt) into `work/source-parsers` with the Studio interpreter and pip's `--target` option. Restart Workshop. To revert, move the folder out and restart. The next search refreshes affected indexes.

## Optional embeddings on Windows

1. Place a compatible embedding GGUF in `Models/Embeddings` under the installation root. You can instead select the file in **outputs/Glimmer-Studio/RAG settings.cmd**.
2. Choose `auto` and `cpu` to keep the chat GPU available. Press Enter to preserve a setting. With the default backend, the local embedding worker starts when needed and normally exits after 300 idle seconds.
3. Ask for a project search. Check the returned retrieval mode and warnings. If `search_project` is missing, [check the connector](OPERATIONS.md#troubleshooting).

If your model expects different text before searches and source passages, set `query_prefix` and `document_prefix` in `outputs/Glimmer-Studio/RAG settings.json`. Use the model's exact strings, including trailing spaces. Both default to empty. A change to the document prefix causes a new embedding pass.

From PowerShell at the installation root, check the embedding configuration without starting a chat.

~~~powershell
$studioPython = Join-Path $env:USERPROFILE '.unsloth\studio\unsloth_studio\Scripts\python.exe'
& $studioPython -I -B outputs/Glimmer-Studio/project_rag.py --status
~~~

`subword_fallback` is expected without an embedding model. If the command fails with `No module named 'project_files'`, [update the source installation](SETUP.md#update-a-source-installation) to include the isolated launcher fix in `a33c84e`. The connector can still search on affected builds.

## Privacy and recovery

Indexes under `outputs/Glimmer-Studio/Index` contain readable passages. Keep them private. Search excludes linked items and sensitive filenames and screens for credential patterns. Keep secrets out of the project. Disabling document or memory search filters results and leaves earlier cached text in place.

Use `search_project` with the exact folder and one of these actions.

- `status` syncs the index and reports omissions, extraction errors and embedding status.
- `rebuild` replaces the selected index from the current sources.
- `clear` removes that index. The next search can recreate it. Original files stay in place.

To stop using embeddings, select `lexical` in **RAG settings.cmd**. Use [source restore](SETUP.md#update-a-source-installation) for an installation rollback.

## Measurements

The [offline suite](../tests/harness_rag.py) uses a simulated embedding server and document extractor. Across seven synthetic questions the expected item appeared in the first five hits for 5/7 lexical, 6/7 subword and 7/7 neural searches. See the [Windows audit](WINDOWS-AUDIT.md) for a separate real GGUF and PDF trial.

The [December 28 comparison](PROJECT-RELIABILITY.md#validation) used 350 Python files and 8,750 sections with embeddings disabled. Warm median search time fell from 6.531 to 0.915 seconds in one run and from 5.934 to 0.731 in a second, with matching results. Initial indexing and embedding time were outside those measurements.
