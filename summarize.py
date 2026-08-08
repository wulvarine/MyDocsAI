"""
Milestone 7: document summarization / list-extraction mode.

This is a separate path from rag.py's retrieval-based Q&A, not a variant
of it. RAG deliberately keeps only the handful of chunks most similar to
a specific question - exactly right for "How much time off do employees
get?". But "summarize this document" or "list every event with a date"
has no meaningful similarity query to embed, and needs the model to see
the WHOLE document, not a handful of semantically-matched fragments.
Retrieval is the wrong tool for this task.

Two paths, chosen by document length:

- Short documents: the whole thing fits comfortably in context alongside
  the instructions and the model's own output - paste it in whole, one
  LLM call, done. Simplest and most accurate option when available.

- Long documents: fall back to map-reduce (the same pattern as
  distributed computing, repurposed here to work around a context-window
  budget instead of a compute cluster):
    map:    split the document into large chunks, run the SAME
            instruction independently on each one, producing several
            partial results.
    reduce: hand all the partial results to the model in one more call,
            asking it to merge/deduplicate them into one final answer.

SHORT_DOC_MAX_CHARS is deliberately conservative - Qwen2.5 supports up to
128K tokens of context, but staying well under that leaves headroom for
the instruction and the model's own output, and avoids relying on long-
context models' documented tendency to get less reliable with information
buried deep in a nearly-full context window ("lost in the middle").

MAP_CHUNK_CHARS reuses chunker.split_text's splitting mechanism, but at a
much larger size than the ~800 chars used for embedding chunks - map-
reduce optimizes for minimizing LLM calls while staying in budget, not
for the fine-grained retrieval precision milestone 3's chunker is tuned
for. Same tool, different setting, different purpose.
"""

from pathlib import Path

import requests

from chunker import split_text
from parsers import parse_document

OLLAMA_CHAT_URL = "http://localhost:11434/api/chat"
MODEL = "qwen2.5:7b"

SHORT_DOC_MAX_CHARS = 3000
MAP_CHUNK_CHARS = 3000
MAP_CHUNK_OVERLAP = 200


def _call_llm(system_prompt: str, user_content: str) -> str:
    response = requests.post(
        OLLAMA_CHAT_URL,
        json={
            "model": MODEL,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_content},
            ],
            "stream": False,
        },
    )
    response.raise_for_status()
    return response.json()["message"]["content"]


def _full_document_text(path: str | Path) -> str:
    doc = parse_document(path)
    return "\n\n".join(block.text for block in doc.blocks)


def run_task(path: str | Path, instruction: str) -> dict:
    """instruction is free text, e.g. "Summarize this document in 3
    sentences." or "List every event mentioned, with its date."
    Returns {"result", "mode": "single_pass" | "map_reduce", "chunks_processed"}."""
    text = _full_document_text(path)

    if len(text) <= SHORT_DOC_MAX_CHARS:
        system_prompt = (
            "You complete the requested task using ONLY the document text provided. "
            "Do not use outside knowledge."
        )
        result = _call_llm(system_prompt, f"Document:\n{text}\n\nTask: {instruction}")
        return {"result": result, "mode": "single_pass", "chunks_processed": 1}

    # Map: run the instruction independently on each large chunk.
    chunks = split_text(text, max_chars=MAP_CHUNK_CHARS, overlap_chars=MAP_CHUNK_OVERLAP)
    map_system_prompt = (
        "You are looking at ONE PART of a longer document. Complete the task using "
        "only this part. If this part has nothing relevant, say so briefly."
    )
    partial_results = [
        _call_llm(
            map_system_prompt,
            f"Document part {i + 1} of {len(chunks)}:\n{chunk}\n\nTask: {instruction}",
        )
        for i, chunk in enumerate(chunks)
    ]

    # Reduce: merge the partial results into one final answer.
    reduce_system_prompt = (
        "You are given several partial results, each produced from a different part of "
        "the same document. Merge them into one final answer to the task, removing any "
        "duplicates. Do not add anything not present in the partial results."
    )
    joined_partials = "\n\n".join(f"Partial result {i + 1}:\n{p}" for i, p in enumerate(partial_results))
    final = _call_llm(reduce_system_prompt, f"{joined_partials}\n\nTask: {instruction}")

    return {"result": final, "mode": "map_reduce", "chunks_processed": len(chunks)}
