"""
Milestone 3, step 2: turn text into an embedding vector via Ollama.

Same request/response mechanism as milestone1_hello_llm.py, but hitting
Ollama's embeddings endpoint instead of its generation endpoint, and using
nomic-embed-text instead of qwen2.5. The model doesn't generate new text
here - it outputs one fixed-length list of numbers representing the input's
meaning.
"""

import requests

OLLAMA_EMBED_URL = "http://localhost:11434/api/embeddings"
EMBED_MODEL = "nomic-embed-text"


def embed_text(text: str) -> list[float]:
    response = requests.post(
        OLLAMA_EMBED_URL,
        json={"model": EMBED_MODEL, "prompt": text},
    )
    response.raise_for_status()
    return response.json()["embedding"]
