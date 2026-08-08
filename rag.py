"""
Milestone 4: the RAG core - retrieve relevant chunks, build a prompt around
them, ask Qwen2.5 to answer using only that material.

This is the first script in the project where the LLM answers a question
about *your documents* rather than just generating from its own training
knowledge (contrast with milestone1_hello_llm.py, which had no context at
all).

Milestone 8: the system prompt's "say I don't know" instruction is a
request the model can, in principle, ignore. NO_MATCH_DISTANCE_THRESHOLD
adds a deterministic backstop in front of it - if even the closest
retrieved chunk is this dissimilar, the question is answered from a fixed
message without ever calling the LLM. Faster (skips a ~30-60s generation
call on a question we already know the documents can't answer) and not
dependent on model compliance.

The threshold (350) was set empirically, not guessed: relevant questions
against the sample docs measured 187-208 (squared L2 distance - Chroma's
default metric here, unbounded and not the familiar 0-1 cosine range);
clearly irrelevant questions ("what's the weather on Mars?") measured
524-566. 350 sits in the gap. Recalibrate if real documents produce a
different distribution than the small sample set this was measured on.
"""

from pathlib import Path

import requests

from retriever import RetrievedChunk, retrieve

OLLAMA_CHAT_URL = "http://localhost:11434/api/chat"
MODEL = "qwen2.5:7b"

NO_MATCH_DISTANCE_THRESHOLD = 350
NO_MATCH_MESSAGE = "I don't know based on the provided documents."

SYSTEM_PROMPT = """You are a helpful assistant that answers questions using ONLY the context provided below.

Rules:
- Only use information found in the context. Do not use any outside knowledge.
- If the context does not contain the answer, say "I don't know based on the provided documents."
- When you state a fact, cite its source in brackets, like [filename, locator]."""


def build_context_block(chunks: list[RetrievedChunk]) -> str:
    parts = []
    for chunk in chunks:
        filename = Path(chunk.source).name
        label = f"[{filename}, {chunk.locator}]" if chunk.locator else f"[{filename}]"
        parts.append(f"{label}\n{chunk.text}")
    return "\n\n".join(parts)


def answer_question(question: str, top_k: int = 4) -> tuple[str, list[RetrievedChunk]]:
    """Returns (answer_text, retrieved_chunks) - callers that just want the
    text can ignore the second value; the API layer needs both, since it
    reports sources as structured data alongside the free-text answer.

    Returns (NO_MATCH_MESSAGE, []) without calling the LLM at all when
    nothing retrieved is close enough to plausibly answer the question."""
    chunks = retrieve(question, top_k=top_k)

    if not chunks or chunks[0].distance > NO_MATCH_DISTANCE_THRESHOLD:
        return NO_MATCH_MESSAGE, []

    context_block = build_context_block(chunks)
    user_content = f"Context:\n{context_block}\n\nQuestion: {question}"

    response = requests.post(
        OLLAMA_CHAT_URL,
        json={
            "model": MODEL,
            "messages": [
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": user_content},
            ],
            "stream": False,
        },
    )
    response.raise_for_status()
    answer = response.json()["message"]["content"]

    # Second, softer backstop: the model can still decide - correctly,
    # using its own judgment - that marginally-relevant retrieved chunks
    # don't actually answer the question, and say so per its instructions.
    # Don't report those chunks as "sources" alongside a non-answer - that
    # reads as a contradiction in the UI.
    if NO_MATCH_MESSAGE.lower() in answer.lower():
        return answer, []

    return answer, chunks


if __name__ == "__main__":
    question = "How much time off do staff receive each year, and is remote work allowed?"
    print(f"Question: {question}\n")

    answer, chunks = answer_question(question)
    print("Retrieved chunks:")
    for c in chunks:
        print(f"  [{Path(c.source).name}, {c.locator}] (distance={c.distance:.2f})")

    print(f"\nAnswer:\n{answer}")
