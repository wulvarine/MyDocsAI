"""
Milestone 3, step 3: persistent vector storage via ChromaDB.

Chroma runs embedded (in-process, no server) and persists to a local
folder (chroma_db/ - gitignored, since it's a build artifact regenerated
from the source documents, not something to version-control).

We compute embeddings ourselves via embedder.py (nomic-embed-text through
Ollama) rather than letting Chroma pick its own default embedding model -
that keeps one consistent embedding model across the whole project instead
of two different ones.
"""

import chromadb

PERSIST_DIR = "chroma_db"
COLLECTION_NAME = "documents"


def get_collection():
    client = chromadb.PersistentClient(path=PERSIST_DIR)
    return client.get_or_create_collection(COLLECTION_NAME)
