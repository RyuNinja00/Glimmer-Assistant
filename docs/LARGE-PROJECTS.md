# Working with larger projects

Use a trusted copy in a named Inbox folder. Start with one change that you can verify. For example, substitute your folder, search term and acceptance test in this request.

> Map Inbox/Estimator. Find the active rate and display label. Check which files the app loads and read the relevant sources, including later pages. Change the rate from 17 to 19 and the label from Parcel to Freight in one staged copy. Keep archived examples intact. Read back both edits. Check that quoting three units shows 57 and give me the Results path.

**If the listing stops early**, compare what you can see with `file_count` and `image_count`. Use `project_map` with a distinctive literal query to bring hits to the top, or page through `list_files` in the relevant subfolder. Check `omitted_count`. For a long line or source file follow `read_file`’s `next` position. If the revision response cuts off, use its Results path to inspect the copy and `verification.json`. A partial listing alone is no reason to submit the edit twice.

**Current project limits** — 1,500 text files, 20,000,000 decoded characters, 120 images totaling 24 MB, 12 relative path components and 6,000 visited entries. Check the omission list. Current source inspects ambiguous folders such as `build` for real code. Map a specific subfolder when needed. For larger repositories, work on a coherent component with its dependencies, assets and tests. Recheck integration in the wider project before adopting changes.

[Search a large project](RAG.md) · [Editing and partial coverage](PROJECT-RELIABILITY.md#working-on-files)

## What the installed assistant did

The earlier test build allowed up to 120 text files, under 1.2 million characters, 32 images totaling 8 MB, four relative path components and 600 entries.

These [observations](../evidence/scale.json) used the [recommended profile](RECOMMENDED.md), the existing favorite's instructions and its 21 registered tools. Each row represents one fresh API conversation. Times include tool calls and confirmation handling. Independent verification followed each conversation.

| Helper | Project | Text files + images | Characters of text | Map hint visible | Turn | Independently verified |
| --- | --- | ---: | ---: | --- | ---: | --- |
| [First release](https://github.com/RyuNinja00/Glimmer-Assistant/commit/e206e9795226dcd640700e0ad13dddc0832768aa) | Estimator | 60 + 12 | 420,000 | Yes | 38.8 s | 72 files and browser |
| First release | Estimator | 120 + 32 | 1,190,000 | **No** | 33.2 s | 152 files and browser |
| Updated | Estimator | 120 + 32 | 1,190,000 | Yes | 33.3 s | 152 files and browser |
| Updated | Estimator | 60 + 12 | 420,000 | Yes | 26.8 s | 72 files and browser |
| Updated | Packing | 84 + 0 | 541,938 | Yes | 29.3 s | 84 files and Python checks |

The first 120-file map lost its trailing guidance in the Unsloth Studio response. That task still succeeded with explicit instructions. The observed event had 16,163 characters including surrounding text. The installed backend defaults to 16,000 characters of result content. We moved critical fields ahead of long lists and put literal search matches first. The full MCP payload retains every supported file. Unsloth Studio still clipped the largest map and the 120-file and 84-file revision events. The updated counts, guidance and change summaries were visible. No client limit was raised.

- **Estimator** used explicit paths and requested source reads and readback. Each turn located the target on line 182 after pagination, read both files before one revision and checked both changed values in Results. Independent checks compared every payload and manifest hash, including identically named archive files. Offline Chromium verified Freight and the 57-unit quote at 360, 390 and 1280 pixels.
- **Packing** supplied a search term and file roles without the target paths. The model found and read the three active sources, changed the Python rule, JSON spec and manual, and preserved archive duplicates, the maximum load, verifier and 77 CSV logs. It did not read the staged files back. After an exact byte comparison, an isolated reconstruction of those known bytes passed four quantity cases and the specification and manual checks.
- **Recovery** verified the latest exact copy on each final run, including linked browser receipts for both estimator runs. All source files remained unchanged. Successful final answers identified their output folders. All five streams contained extra commentary.

## Repeat the checks

Run the [fixture and independent checks](../work/deferral/scale.py) from the checkout using Unsloth Studio Python. Browser checks need the installed Node and Chromium dependencies.

~~~powershell
$studioPython = Join-Path $env:USERPROFILE '.unsloth\studio\unsloth_studio\Scripts\python.exe'
& $studioPython -I -B work/deferral/scale.py --browser
~~~

The script works in temporary folders and never connects to the favorite. It checks pagination, query priority, unchanged copies, byte and manifest equality, text limits at 1,199,999 and 1,200,000, a 121st text file, a 33rd image, excessive depth and ambiguous replacements. Changed script and image bytes invalidated browser checks. Restoring the exact originals recovered the passing copy.

For a separate model trial, the script provides `populate`, `question`, `packing` and `packing_question`. Use a new disposable Inbox subfolder each time. The recorded runs used the Unsloth Studio streaming chat API, Workshop alone, medium effort, temperature 0.15, seed 42, 1,100 output tokens and a ten-call budget. The test client approved matching fixture requests and checked proposed replacements against expected bytes before granting revision confirmations. Those checks belong to the trial client. They do not modify the assistant's permissions. The script reproduces the data and checks, excluding the private API session and confirmation harness.

**Limits.** Two project designs, repeated data, tiny images and one machine cannot predict success on a large production repository. Turn order, warm caches and prompts differ. These times do not establish a speedup. The runs did not exercise arbitrary builds, third-party servers, native tools, desktop rendering, a restart, the maximum combined image size or a model discovering a deliberately corrupted output. Browser checks cover only the listed actions. The maximum-size test does not establish that the model reviewed every file.
