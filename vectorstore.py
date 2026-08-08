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

from pathlib import Path

import chromadb

# Anchored to this file's location, not the process's working directory -
# a relative path here breaks the moment this module is imported by a
# process launched from somewhere else (e.g. uvicorn --app-dir only
# changes Python's import path, not the actual cwd).
PERSIST_DIR = str(Path(__file__).parent / "chroma_db")
COLLECTION_NAME = "documents"


def get_collection():
    client = chromadb.PersistentClient(path=PERSIST_DIR)
    return client.get_or_create_collection(COLLECTION_NAME)
