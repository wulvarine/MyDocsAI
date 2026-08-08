"""
Milestone 5: expose the existing RAG pipeline as an HTTP API.

This file adds no new capability - it's a thin wrapper around rag.py and
build_index.py, so anything that can send an HTTP request (a browser, curl,
a future frontend) can use the pipeline instead of running Python scripts
directly.

Milestone 6: also serves static/index.html at "/" - the frontend and the
API live on the same origin (same host+port), so browser fetch() calls
from the page to /query and /reindex are same-origin and need no CORS
configuration. The StaticFiles mount is registered last, after the
explicit API routes - Starlette matches explicit routes first, so /query,
/reindex, /health always take priority over the static-file catch-all.

Route handlers use plain `def`, not `async def`. Ollama calls (via
`requests`) are blocking; FastAPI runs sync route handlers in a thread
pool automatically, so a blocking call inside one doesn't stall the
server's event loop. Writing `async def` here and calling `requests`
inside it would be a real (very common) mistake - it would block
everything else FastAPI is doing while waiting on Ollama.

No auth, no multi-user handling - this is a local, single-user tool by
design, running on localhost only.
"""

from pathlib import Path

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from build_index import build_index
from rag import answer_question

app = FastAPI(title="MyDocsAI")


class QueryRequest(BaseModel):
    question: str
    top_k: int = 4


class SourceInfo(BaseModel):
    source: str
    locator: str


class QueryResponse(BaseModel):
    answer: str
    sources: list[SourceInfo]


class ReindexResponse(BaseModel):
    status: str
    total_chunks: int


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/query", response_model=QueryResponse)
def query(request: QueryRequest):
    answer, chunks = answer_question(request.question, top_k=request.top_k)

    # Dedupe sources - the same (source, locator) pair can appear only once
    # even though several chunks might be retrieved, if K happens to catch
    # more than one from the same section.
    seen = set()
    sources = []
    for chunk in chunks:
        key = (chunk.source, chunk.locator)
        if key not in seen:
            seen.add(key)
            sources.append(SourceInfo(source=Path(chunk.source).name, locator=chunk.locator))

    return QueryResponse(answer=answer, sources=sources)


@app.post("/reindex", response_model=ReindexResponse)
def reindex():
    total_chunks = build_index()
    return ReindexResponse(status="ok", total_chunks=total_chunks)


STATIC_DIR = Path(__file__).parent / "static"
app.mount("/", StaticFiles(directory=STATIC_DIR, html=True), name="static")
