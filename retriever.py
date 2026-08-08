"""
Milestone 4, step 1: given a question, find the most relevant chunks.

Same embedding model as ingestion (nomic-embed-text) - the question and
the document chunks have to be embedded by the same model to land in the
same vector space and be comparable at all.
"""

from dataclasses import dataclass

from embedder import embed_text
from vectorstore import get_collection

TOP_K = 4


@dataclass
class RetrievedChunk:
    text: str
    source: str
    locator: str
    distance: float


def retrieve(question: str, top_k: int = TOP_K) -> list[RetrievedChunk]:
    collection = get_collection()
    query_vector = embed_text(question)
    results = collection.query(query_embeddings=[query_vector], n_results=top_k)

    chunks = []
    for text, meta, distance in zip(
        results["documents"][0], results["metadatas"][0], results["distances"][0]
    ):
        chunks.append(
            RetrievedChunk(
                text=text,
                source=meta["source"],
                locator=meta["locator"],
                distance=distance,
            )
        )
    return chunks
