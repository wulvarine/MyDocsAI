"""
Milestone 4: the RAG core - retrieve relevant chunks, build a prompt around
them, ask Qwen2.5 to answer using only that material.

This is the first script in the project where the LLM answers a question
about *your documents* rather than just generating from its own training
knowledge (contrast with milestone1_hello_llm.py, which had no context at
all).
"""

from pathlib import Path

import requests

from retriever import RetrievedChunk, retrieve

OLLAMA_CHAT_URL = "http://localhost:11434/api/chat"
MODEL = "qwen2.5:7b"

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
    reports sources as structured data alongside the free-text answer."""
    chunks = retrieve(question, top_k=top_k)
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
    return response.json()["message"]["content"], chunks


if __name__ == "__main__":
    question = "How much time off do staff receive each year, and is remote work allowed?"
    print(f"Question: {question}\n")

    answer, chunks = answer_question(question)
    print("Retrieved chunks:")
    for c in chunks:
        print(f"  [{Path(c.source).name}, {c.locator}] (distance={c.distance:.2f})")

    print(f"\nAnswer:\n{answer}")
