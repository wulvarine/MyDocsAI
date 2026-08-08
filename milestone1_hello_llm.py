"""
Milestone 1: prove the local LLM loop works end to end.

No documents, no retrieval yet - just: send a prompt to Ollama's HTTP API
running on this machine, get a response back from Qwen2.5 7B.

This is the same request/response mechanism every later milestone builds on -
the only thing that changes later is *what text we put in the prompt*
(we'll start stuffing retrieved document chunks into it).
"""

import requests

OLLAMA_URL = "http://localhost:11434/api/generate"
MODEL = "qwen2.5:7b"


def ask(prompt: str) -> str:
    # This is the whole "API call" - a JSON payload over HTTP to Ollama's
    # local server. stream=False means: don't send tokens one at a time,
    # just wait until generation is done and hand back the full text.
    response = requests.post(
        OLLAMA_URL,
        json={
            "model": MODEL,
            "prompt": prompt,
            "stream": False,
        },
    )
    response.raise_for_status()
    # Ollama's response JSON includes the generated text plus metadata
    # (timing, token counts). We only need the text for now.
    return response.json()["response"]


if __name__ == "__main__":
    question = "In one sentence, what is Retrieval-Augmented Generation?"
    print(f"Prompt: {question}\n")
    answer = ask(question)
    print(f"Response:\n{answer}")
