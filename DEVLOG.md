# Dev Log

Architecture decisions and rationale, logged as the project progresses. See [PROJECT.md](PROJECT.md) for scope and milestones.

## 2026-08-08 — Project kickoff
- Created project folder and locked in v1 scope (see PROJECT.md).
- Milestone 1 not started yet: Ollama + Qwen2.5 7B basic prompt/response script.

## 2026-08-08 — LLM runtime: Ollama

**Decision:** Ollama, over llama.cpp (raw), LM Studio, GPT4All, text-generation-webui, or bare Hugging Face `transformers`.

**Why:**
- The FastAPI backend needs to call the LLM over HTTP programmatically, not through a chat window. Ollama runs as a background service and exposes a REST API (`localhost:11434`) with zero server-wiring code, out of the box. LM Studio/GPT4All also expose APIs but are GUI-first tools that happen to have one; Ollama is built to run headless.
- Hardware is CPU-only, 16GB RAM. Ollama wraps llama.cpp (same inference engine, no performance cost) and handles GGUF quantization/model management for you — `ollama pull qwen2.5:7b` vs. hand-converting/quantizing weights yourself.
- The project's learning goal is RAG architecture (chunking, retrieval, prompt design), not building an inference engine. Ollama gets us to an API endpoint fastest so the learning time budget goes toward RAG concepts, not runtime plumbing.

**Tradeoff accepted:** less visibility into the inference internals than raw llama.cpp or `transformers` would give. Since Ollama is a thin layer over llama.cpp, dropping down a level later is straightforward if we ever want that.

## 2026-08-08 — LLM choice: Qwen2.5 7B

**Decision:** Qwen2.5 7B (quantized via Ollama), over Llama 3.1 8B, Mistral 7B, Gemma2 9B, and Phi-3.5 mini.

**Why:**
- **Context length.** Qwen2.5 supports up to 128K context. This matters twice here: the doc summarization/extraction mode (milestone 7) needs whole short documents in context, and even plain RAG wants headroom for several retrieved chunks plus prompt scaffolding. Gemma2 (8K) and Mistral (32K) are meaningfully more constrained.
- **Instruction-following relative to size.** RAG depends on the model reliably citing sources, saying "I don't know" instead of hallucinating, and following extraction formats — Qwen2.5 benchmarks well on instruction adherence for a 7B model, which is exactly the behavior this project leans on.
- **Fits the hardware.** Q4-quantized 7B is ~4.5–5GB resident, comfortable in 16GB RAM alongside OS, Chroma, and FastAPI running at the same time.
- **Available directly in Ollama's model library** — no manual GGUF conversion needed.

**Tradeoff accepted:** Llama 3.1 8B is a close competitor and arguably more "resume-recognizable" (bigger community, more reference material). This was a close call, not a clear win. If Qwen2.5's "I don't know" / no-hallucination behavior turns out weak in practice, Llama 3.1 8B is the natural benchmark swap — same size class, same hardware fit.

## 2026-08-08 — Learning approach corrected

The original PROJECT.md draft said "let me write the conceptually important parts myself." That was wrong — the actual goal is conceptual understanding, not coding practice. Corrected: Claude writes all code; teaching happens via explanation before each step (what's happening, why, what the alternatives were), not via hands-on typing.

## 2026-08-08 — Milestone 1 complete: Ollama + Qwen2.5 round trip

Set up a project-local Python venv (`.venv`, isolates this project's packages) and wrote `milestone1_hello_llm.py`: a plain `requests.post` to Ollama's local REST API (`localhost:11434/api/generate`) with a prompt, printing the model's response.

Ran it successfully — confirmed the full local loop (Python -> Ollama server -> Qwen2.5 7B inference on CPU -> response back) works end to end, no cloud calls, no API keys.

Key concept locked in for the rest of the project: the model only ever sees whatever text is placed in its prompt/context window. It doesn't "read files" - later milestones work by retrieving relevant document chunks and pasting them into the prompt before it reaches the model. This script is the bare version of that same request mechanism, with no retrieval step yet.

## 2026-08-08 — Milestone 2 complete: mixed-format document parsing

Built `parsers.py`: one parser per format (`.txt`, `.md`, `.html`, `.pdf`, `.docx`), all converging on the same output shape — `ParsedDocument` holding a list of `TextBlock`s, each with `text` and a `locator` (page number for PDF, heading text for Markdown/HTML/Word, empty for plain text which has no substructure).

**Design decision:** parsing doesn't just extract one text blob per file. It preserves *where in the document* each piece of text came from. Reason: feature #2 in scope is source citations "which doc/**section**" — without locators, a citation could only ever point at "somewhere in this file." Splitting on headings/pages also sets up milestone 3 (chunking) to work section-by-section instead of blindly slicing one giant string.

Libraries: `pypdf` (PDF text extraction, page-by-page), `python-docx` (Word paragraphs + heading styles), `beautifulsoup4` (HTML, strips `script`/`style`/`nav`/`footer` before extracting text). Markdown and plain text need no external library — markdown headings are split with a simple regex, keeping the heading text as the locator.

**Scope note:** only PDFs with real embedded text work — no OCR (matches "explicitly out of scope for v1").

Verified with `milestone2_test_parsers.py` against one hand-built sample per format (`sample_docs/`, `.docx`/`.pdf` samples generated via `sample_docs/make_samples.py` since those are binary formats) — all five parsed into correct blocks with correct locators.

## 2026-08-08 — Milestone 3 complete: chunking + embeddings + Chroma storage

Three new pieces, chained by `build_index.py`:
- `chunker.py` — splits each parsed block further into ~800-char chunks (~100-char overlap), snapping cuts to whitespace. Never merges across blocks, so every chunk keeps its locator. Overlap exists so an idea landing on a chunk boundary isn't lost from both sides.
- `embedder.py` — calls Ollama's `/api/embeddings` with `nomic-embed-text` to turn chunk text into a 768-dim vector. Same request mechanism as `milestone1_hello_llm.py`'s generation call, different endpoint/model.
- `vectorstore.py` — Chroma `PersistentClient`, storing to local `chroma_db/` (gitignored - it's a regenerable build artifact, not source). We compute embeddings ourselves via `embedder.py` rather than using Chroma's own default embedding function, so there's exactly one embedding model in play across the project.

**Why Chroma over alternatives:** FAISS is similarity search only (no persistence/metadata layer, you'd hand-roll it); Pinecone is a managed cloud service (conflicts with local/offline/no-cost); Weaviate/Qdrant/Milvus need a separate server process (Docker) - real overkill for a laptop project; pgvector needs a Postgres server most personal projects don't already have. Chroma runs embedded in-process with zero extra infra, which matches this project's shape.

**Verified with `milestone3_test_retrieval.py`:** indexed the 5 sample docs (13 chunks total via `build_index.py`), then queried with "How much time off do staff receive each year?" - a paraphrase sharing zero exact words with the source text ("Employees get 15 days of paid leave per year"). Top 2 results were exactly that chunk (from both the .docx and .html versions), correctly outranking the unrelated "Remote Work" chunk. Confirms retrieval works on meaning, not keyword overlap - the mechanism the rest of the app depends on.

## 2026-08-08 — Milestone 4 complete: RAG core (retrieval + prompt construction)

Two new pieces:
- `retriever.py` — embeds the incoming question with the same `nomic-embed-text` model used at ingestion (must match, or the vectors aren't comparable), queries Chroma for the top-K=4 most similar chunks.
- `rag.py` — builds the actual prompt: a system message instructing the model to answer only from the provided context, say "I don't know based on the provided documents" if the context doesn't contain the answer, and cite every fact as `[filename, locator]`; a user message containing the retrieved chunks (labeled with their citation) followed by the question. Sent via Ollama's `/api/chat` endpoint (structured system/user messages) rather than `/api/generate`'s flat prompt string used in milestone 1 - cleaner separation between instructions and content now that both exist.

**Design note:** K=4 and the "say I don't know" instruction are both just prompt-engineering / a tunable default, not a hard technical safeguard - the model could still ignore the rule. A stricter mechanism (e.g. refusing to call the LLM at all when retrieved chunks aren't similar enough to the question) is deliberately deferred to milestone 8, not built here, to keep this milestone scoped to the core retrieve-augment-generate mechanism.

**Verified with `rag.py`** (question: "How much time off do staff receive each year, and is remote work allowed?" - a question spanning two separate facts). Retrieval correctly pulled all 4 relevant chunks (Vacation Policy + Remote Work, from both the .docx and .html copies). Qwen2.5 synthesized a combined answer, citing sources in the exact instructed format, without introducing anything outside the retrieved text. First real proof the whole pipeline (parse -> chunk -> embed -> store -> retrieve -> prompt -> generate) works end to end.

## 2026-08-08 — Milestone 5 complete: FastAPI backend

`main.py` wraps the existing pipeline behind three HTTP endpoints - no new capability added, just an HTTP seam so a future frontend (or curl/Postman) can call it instead of running Python scripts directly:
- `GET /health` - liveness check.
- `POST /query` - `{question, top_k}` -> `{answer, sources}`. `sources` is structured (deduped `{source, locator}` pairs from the retrieved chunks), separate from the inline citations already in the answer text, so a frontend can render "Sources:" as real UI instead of parsing prose.
- `POST /reindex` - wraps `build_index()`, returns the new total chunk count. `build_index()` was changed to `return collection.count()` (previously print-only) so the endpoint has something to report.

**Design note - why FastAPI:** plain type hints give automatic request validation and a free interactive docs page (`/docs`, OpenAPI schema) with zero extra code, unlike Flask (hand-rolled validation) or Django REST Framework (ORM-centric, heavier than this project needs - no relational DB here).

**Design note - sync route handlers, not async:** all three routes use plain `def`, not `async def`. Ollama calls via `requests` are blocking; an `async def` handler calling a blocking function directly would stall FastAPI's whole event loop while waiting on Ollama. FastAPI runs sync handlers in a thread pool automatically, sidestepping the problem with no extra code. Doesn't matter for a single-user local app in practice (no concurrent traffic to stall), but it's the correct pattern rather than a lucky accident.

No auth / no multi-user handling - intentional, this is a localhost-only single-user tool.

**Verified:** ran `uvicorn main:app`, hit all three endpoints with `curl`. `/health` -> `{"status":"ok"}`. `/query` with "How much time off do staff receive each year?" -> correct answer + correct structured sources. `/reindex` -> `{"status":"ok","total_chunks":13}`. Confirmed `/openapi.json` is served (auto-generated docs working).

## 2026-08-08 — Milestone 6 complete: web frontend

`static/index.html` - single file, no build step (vanilla HTML/JS, not React): a question input, Ask button, answer + sources display, and a Reindex button. `main.py` mounts it via `StaticFiles(directory=..., html=True)` at `/`, registered *after* the API routes so `/query`/`/reindex`/`/health` still take priority over the static-file catch-all.

**Design decision - plain HTML/JS over React:** the UI is three interactive elements calling two endpoints - no client-side state complexity that would justify React's component model, and it avoids an entire Node/npm/bundler toolchain for a page this small. Would reconsider if the UI grows real multi-view state later.

**Design decision - same-origin, not a separate frontend server:** serving the page from the same FastAPI app as the API means browser `fetch()` calls are same-origin, so no CORS configuration is needed at all. A separate frontend dev server on a different port would have required explicitly allowing cross-origin requests for no real benefit here.

**Bug caught during verification:** `vectorstore.py` had `PERSIST_DIR = "chroma_db"` - a relative path, resolved against the *actual process working directory*, not the module's location. Running the server via `uvicorn ... --app-dir <path>` changes Python's import path but **not** the real cwd, so when launched from outside `MyDocsAI/`, Chroma silently created/read an empty store in the wrong location - the UI returned "I don't know based on the provided documents" even though the index was populated elsewhere. Same root cause as a mount path issue caught earlier in this same session (`StaticFiles(directory="static")` had the identical bug, fixed first). Both now use `Path(__file__).parent / "..."` - anchored to the file's own location, immune to whatever directory the process actually started in. Worth remembering as a general pattern: any relative filesystem path in code that might run from an unpredictable cwd (a service launched by a process manager, a script invoked from another directory) should be anchored to `__file__`, not left relative.

**Verified in an actual browser** (Chrome via the Browser pane, `mydocsai` entry added to test_flutter's `.claude/launch.json` using `--app-dir` so Uvicorn can be launched from outside the project folder): typed a question, clicked Ask, got the correct answer with inline citation and a rendered sources list; clicked Reindex, got "Reindexed — 13 chunks in the index." Both flows work through the real UI, not just via curl.

## 2026-08-08 — Milestone 7 complete: summarization / list-extraction mode

`summarize.py` - a deliberately separate path from `rag.py`, not a variant of it. Retrieval finds chunks similar to a *question*; "summarize this document" or "list every event with a date" has no meaningful similarity query to embed and needs the whole document, not a handful of matched fragments - retrieval is the wrong tool for this task entirely.

Two paths based on document length:
- **Short (<= `SHORT_DOC_MAX_CHARS` = 3000 chars):** paste the whole document into one prompt, one LLM call. Deliberately conservative relative to Qwen2.5's 128K context - leaves headroom for the instruction + the model's own output, and avoids relying on long-context models' documented "lost in the middle" degradation on a nearly-full context.
- **Long:** map-reduce. Map: split into large chunks (`chunker.split_text`, reused directly but at `MAP_CHUNK_CHARS` = 3000 instead of the ~800 used for embeddings - same splitting mechanism, different size, because map-reduce optimizes for minimizing LLM calls while retrieval chunking optimizes for embedding precision - different purposes, different right answers). Run the same instruction independently on each chunk, producing partial results. Reduce: one more LLM call merges/deduplicates all partial results into a final answer.

`chunker._split_text` renamed to public `split_text` to support this reuse across both milestones.

Wired into the API as `POST /summarize` (`{filename, instruction}` -> `{result, mode, chunks_processed}`), resolved against `SAMPLES_DIR` from `build_index.py`. Added a 404 for an unknown filename - unlike most of this codebase's internal calls, `filename` is real user input crossing a filesystem boundary, so it's one of the few places validation earns its keep. Frontend not extended this milestone - kept scope to the mechanism itself, matching how milestone 7 is scoped separately from milestones 5/6 in the original plan.

**Verified for real, not simulated:** built a new sample doc, `sample_docs/long_events.md` (~3.4K chars, event log across 6 sections), specifically sized to exceed the short-doc threshold. `milestone7_test_summarize.py` ran both paths: `sample.md` (small) correctly took `single_pass`; `long_events.md` correctly took `map_reduce`, actually split into 2 chunks, and the reduced output captured all 14 events across every section with correct dates and no duplicates - proof the map/reduce mechanism genuinely works, not just that the code runs. Re-verified the same case through `POST /summarize` over HTTP with the server running, plus a 404 check for a missing filename.

## 2026-08-08 — Milestone 8 complete: citations + "I don't know" polish

Milestone 4's "I don't know" behavior was purely a prompt instruction - a request the model could, in principle, ignore. Added a deterministic backstop in `rag.py`'s `answer_question`, on top of (not instead of) the existing prompt instruction:

- **Hard backstop, before the LLM is called at all:** if the closest retrieved chunk's distance exceeds `NO_MATCH_DISTANCE_THRESHOLD` (350), return a fixed `NO_MATCH_MESSAGE` and empty sources immediately, skipping generation entirely. Faster (no ~30-60s wasted call) and doesn't depend on the model choosing to comply.
- **Threshold set empirically, not guessed:** ran real questions through `retrieve()` and measured actual distances - genuinely relevant questions against the sample docs scored 187-208; clearly irrelevant ones ("what's the weather on Mars?", "how do I bake a chocolate cake?") scored 524-566. 350 sits in that gap. Chroma's default metric here is squared L2 (unbounded), not the more familiar 0-1 cosine distance - worth remembering if this ever needs recalibrating against a different embedding model or a larger, more varied document set.
- **Softer backstop, after the LLM responds:** even above the hard threshold, the model can still correctly judge (per its own instructions) that marginally-relevant retrieved chunks don't actually answer the question, and say "I don't know" anyway. In that case the code now also returns empty sources - previously the API would show citation chips next to a non-answer, a real UI contradiction (implicitly claiming those sources back the "I don't know," when they don't). Detected via a simple substring check against the model's own instructed phrase.

No changes needed elsewhere - `main.py`'s `/query` handler and the frontend already just forward whatever `answer_question` returns, so both backstops apply automatically everywhere the RAG path is used.

**Verified with `milestone8_test_no_match.py`:** a genuinely answerable question took 65s and returned 4 sources (real LLM call happened); "What's the weather like on Mars?" took 2.4s and returned the exact fixed no-match message with zero sources (LLM call skipped entirely) - confirms the hard backstop fires deterministically rather than relying on the model's judgment.

**v1 scope now complete** - all 8 planned milestones (see PROJECT.md's suggested build order) built and verified: parsing, chunking/embeddings/storage, RAG retrieval, FastAPI backend, web frontend, summarization/extraction mode, and this citation/no-hallucination polish.

## 2026-08-09 — Post-v1: document upload

Ingestion previously only worked by manually copying files into a folder before running/reindexing - not a real "add a document" flow. Added `POST /upload` (multipart file, `python-multipart` dependency) to `main.py`: validates the extension against `SUPPORTED_SUFFIXES`, sanitizes the filename to `Path(...).name` (so a crafted filename can never write outside the docs directory), saves the file, then auto-reindexes so the upload is immediately askable. Frontend gets a plain file input wired to this endpoint.

**Renamed `sample_docs/` -> `docs/`.** The name `sample_docs` was accurate when it only held test fixtures; now that real documents get uploaded there, the old name was actively misleading. Updated `build_index.py` (`SAMPLES_DIR` -> `DOCS_DIR`), `main.py`, and the two test scripts that referenced the old path.

**Privacy consideration - repo is public:** once real documents can land in `docs/` via upload, they must not be swept into a `git add -A` and pushed. Rather than restructure into two folders (added complexity, and would've required parameterizing which folder the actual pipeline vs. the tests point at), the simpler fix: `.gitignore` now excludes everything under `docs/` except the specific already-committed demo fixtures (explicit `!docs/filename` allowlist entries). Git only stops tracking *new* untracked files this way - already-tracked files stay tracked regardless of a later gitignore rule, which is exactly the wanted behavior (freeze the current 7 demo files in history, silently exclude anything uploaded afterward).

**Two real issues caught during verification, not just the intended feature:**
1. An unfamiliar file (`Booking~17.pdf`) turned up in `docs/` during testing that hadn't been created by any action taken this session - flagged to the user directly rather than assumed benign, confirmed as theirs before reindexing over it. Given the repo's public and this folder can now hold real personal documents, treating an unexplained file as sensitive-until-confirmed was the right default, not overcaution.
2. A `curl` call that timed out client-side at 60s was still running server-side when a second `/reindex` was fired concurrently - both hit `build_index()`'s Chroma upsert at the same time, which produced a corrupted/duplicated collection (125 chunks logged, later found to include stale entries; root-caused via `collection.get()` broken down by source rather than guessed at). Fixed by clearing `chroma_db/` (a regenerable artifact) and reindexing once, cleanly. Lesson: don't fire a second request at a long-running endpoint just because the first one's client-side timeout expired - the server-side call may still be in flight, and this app's ingestion pipeline has no concurrency guard.

**Verified:** uploaded a new document (`parking_policy.txt`, content not present anywhere else) via `POST /upload` directly (the file-picker UI itself can't be driven by the browser automation tooling here, due to real browser security restrictions on programmatically setting file input values - tested the endpoint directly instead, which exercises the same code path). Confirmed via `git status` that the uploaded file and the unrelated `Booking~17.pdf` were both correctly excluded from staging. Confirmed the 400 rejection path for an unsupported extension (`.exe`). Confirmed retrieval: asking "How many parking spots does a household get?" correctly cited `parking_policy.txt` with the right answer - proof the upload -> reindex -> retrieve path works end to end, not just that the upload call succeeds.
