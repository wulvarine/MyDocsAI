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
