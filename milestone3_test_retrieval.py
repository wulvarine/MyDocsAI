"""
Milestone 3 proof: query the vector store with a question that shares
almost no exact words with the source text, to demonstrate this is
semantic (meaning-based) search, not keyword search.

Source text (in sample.docx / sample.html): "Employees get 15 days of
paid leave per year." The query below uses none of those words.
"""

from embedder import embed_text
from vectorstore import get_collection

QUESTION = "How much time off do staff receive each year?"

if __name__ == "__main__":
    collection = get_collection()
    query_vector = embed_text(QUESTION)

    results = collection.query(query_embeddings=[query_vector], n_results=3)

    print(f"Question: {QUESTION}\n")
    for text, meta, distance in zip(
        results["documents"][0], results["metadatas"][0], results["distances"][0]
    ):
        print(f"[distance={distance:.4f}] {meta['source']} ({meta['locator']})")
        print(f"  {text}\n")
