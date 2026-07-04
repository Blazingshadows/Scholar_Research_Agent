"""Exact-match cache for complete paper analyses, keyed by content hash.

Kept separate from long_term_memory.py's Analysis Memory collection, whose
single responsibility is similarity retrieval for skepticism context. This
cache exists purely so re-analyzing the same paper doesn't re-run the
(expensive, LLM-call-heavy) pipeline from scratch.
"""

import json
from typing import Optional

import chromadb

import config
from schemas.working_memory import WorkingMemory

_client = None

# Chroma requires an embedding per entry, but this cache is only ever looked
# up by exact id (never similarity search), so the value itself is unused.
_DUMMY_EMBEDDING = [0.0]


def _get_client():
    global _client
    if _client is None:
        _client = chromadb.PersistentClient(path=config.CHROMA_PERSIST_DIR)
    return _client


def _get_collection():
    return _get_client().get_or_create_collection(name=config.CHROMA_REPORT_CACHE_COLLECTION)


def get_cached_result(paper_id: str) -> Optional[WorkingMemory]:
    """Return the previously computed WorkingMemory for paper_id, or None if not cached."""
    result = _get_collection().get(ids=[paper_id])
    documents = result.get("documents") or []
    if not documents:
        return None
    return WorkingMemory(**json.loads(documents[0]))


def store_result(paper_id: str, working_memory: WorkingMemory) -> None:
    """Cache the completed WorkingMemory for paper_id, overwriting any prior entry."""
    _get_collection().upsert(
        ids=[paper_id],
        documents=[working_memory.model_dump_json()],
        embeddings=[_DUMMY_EMBEDDING],
    )
