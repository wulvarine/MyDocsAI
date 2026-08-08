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

/upload: lets the frontend add real documents to docs/ instead of only
being able to query whatever was manually copied there. Auto-reindexes
after saving the file, so an uploaded document is immediately askable -
the tradeoff is a full reindex pass per upload rather than batching
several uploads before reindexing once.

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

from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from build_index import DOCS_DIR, SUPPORTED_SUFFIXES, build_index
from rag import answer_question
from summarize import run_task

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


class SummarizeRequest(BaseModel):
    filename: str
    instruction: str


class SummarizeResponse(BaseModel):
    result: str
    mode: str
    chunks_processed: int


class UploadResponse(BaseModel):
    filename: str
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


@app.post("/summarize", response_model=SummarizeResponse)
def summarize(request: SummarizeRequest):
    # filename is user input crossing a real boundary (it becomes a filesystem
    # path) - worth validating here, unlike most of this codebase's internal
    # calls where the caller already guarantees valid state.
    path = DOCS_DIR / request.filename
    if not path.exists():
        raise HTTPException(status_code=404, detail=f"No such document: {request.filename}")

    result = run_task(path, request.instruction)
    return SummarizeResponse(**result)


@app.post("/upload", response_model=UploadResponse)
def upload(file: UploadFile = File(...)):
    # Path(...).name strips any directory components a malicious or
    # malformed filename might carry, so this can never write outside
    # DOCS_DIR regardless of what the client sends as the filename.
    filename = Path(file.filename).name
    suffix = Path(filename).suffix.lower()
    if suffix not in SUPPORTED_SUFFIXES:
        raise HTTPException(status_code=400, detail=f"Unsupported file type: {suffix}")

    dest = DOCS_DIR / filename
    dest.write_bytes(file.file.read())

    total_chunks = build_index()
    return UploadResponse(filename=filename, status="ok", total_chunks=total_chunks)


STATIC_DIR = Path(__file__).parent / "static"
app.mount("/", StaticFiles(directory=STATIC_DIR, html=True), name="static")
