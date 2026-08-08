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
