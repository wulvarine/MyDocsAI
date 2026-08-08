# MyDocsAI — Project Handoff

## What This Is
A personal project to build a local RAG (Retrieval-Augmented Generation) system that reads a repo of mixed-format documents and answers questions about them, with source citations. Built to learn RAG architecture hands-on and add to my resume.

## Hardware Constraints
- Lenovo Yoga laptop, 16GB RAM, no dedicated GPU (CPU inference only)
- Model choices must fit comfortably in this budget alongside the OS, embeddings, and vector store running simultaneously

## Stack
- **LLM**: Ollama running Qwen2.5 7B (quantized) — local, no API costs
- **Embeddings**: nomic-embed-text via Ollama
- **Vector store**: ChromaDB (embedded, no separate server)
- **Backend**: FastAPI
- **Frontend**: Simple web UI (React or plain HTML — TBD)

## v1 Feature Scope (locked in)
1. Mixed-format document ingestion: `.md`, `.pdf`, `.docx`, `.html`, `.txt`
2. RAG Q&A with source citations (which doc/section an answer came from)
3. "I don't know" handling — model should say when the docs don't contain the answer, not hallucinate
4. Doc summarization / list-extraction mode (e.g., "list all events with dates" from a document) — this is a *separate path* from RAG search, since it needs to see the whole document rather than just top-matching chunks. Short docs: full doc in context. Long docs: chunk + extract per chunk + merge (map-reduce style).
5. Simple web frontend to tie it together

### Explicitly out of scope for v1 (stretch goals, don't build yet)
- Vision/multimodal image understanding or OCR
- Hybrid keyword + semantic search
- Persistent conversation memory across sessions
- Any model fine-tuning

## Suggested Build Order (milestones)
1. Ollama running locally + basic Python script sending a prompt and getting a response
2. Document parsing for mixed formats → clean text
3. Chunking + embeddings + storage in Chroma
4. Retrieval + prompt construction (RAG core)
5. FastAPI backend wiring the above together as an API
6. Simple frontend
7. Summarization / list-extraction mode
8. Source citations + "I don't know" handling polish

## Learning Approach — Important
This is a learning project, not just "get it working." Please build it accordingly:
- **Build in stages, not all at once.** Each milestone above should be a working, testable piece before moving to the next.
- **Explain the "why" before the "how"** at each stage — what problem the component solves, what alternatives existed, and the tradeoffs of the choice made (e.g., why Chroma over another vector store, why this chunk size).
- **I don't want to write code myself.** I want conceptual understanding of how each piece works, not hands-on coding practice. Claude writes all the code; the teaching happens through explanation (what's happening, why it's designed that way, what the alternatives were), not through me typing it. (Corrected 2026-08-08 — original draft of this doc said the opposite.)
- **Keep a short dev log / README** documenting architecture decisions as we go — this becomes resume and interview material (e.g., being able to explain "why did you choose X over Y").
- Pause between milestones to check in rather than building the whole thing end-to-end unprompted.

## Resume Framing (target outcome)
"Built a local RAG pipeline for semantic search over mixed-format document repositories, using self-hosted LLM inference (Ollama/Qwen2.5) and ChromaDB for vector retrieval."
