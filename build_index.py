"""
Milestone 3: full ingestion pipeline.

For every document in sample_docs/: parse -> chunk -> embed -> store in
Chroma. This is what "indexing your documents" means concretely - after
this runs once, the vector store on disk is the thing later milestones
query against, not the original files directly.
"""

from pathlib import Path

from chunker import chunk_document
from embedder import embed_text
from parsers import parse_document
from vectorstore import get_collection

SAMPLES_DIR = Path(__file__).parent / "sample_docs"
SUPPORTED_SUFFIXES = {".txt", ".md", ".html", ".pdf", ".docx"}


def build_index():
    collection = get_collection()
    files = sorted(p for p in SAMPLES_DIR.iterdir() if p.suffix.lower() in SUPPORTED_SUFFIXES)

    total_chunks = 0
    for path in files:
        doc = parse_document(path)
        chunks = chunk_document(doc)

        if not chunks:
            continue

        embeddings = [embed_text(c.text) for c in chunks]
        collection.upsert(
            ids=[c.chunk_id for c in chunks],
            embeddings=embeddings,
            documents=[c.text for c in chunks],
            metadatas=[{"source": c.source_path, "locator": c.locator, "format": c.format} for c in chunks],
        )
        print(f"Indexed {path.name}: {len(chunks)} chunk(s)")
        total_chunks += len(chunks)

    print(f"\nDone. {total_chunks} chunks indexed across {len(files)} file(s).")
    print(f"Collection now has {collection.count()} total chunks.")
    return collection.count()


if __name__ == "__main__":
    build_index()
