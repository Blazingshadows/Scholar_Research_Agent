from typing import List, Optional

import chromadb

import config
from rag.embeddings import embed_texts

_client = None


def _get_client():
    global _client
    if _client is None:
        _client = chromadb.PersistentClient(path=config.CHROMA_PERSIST_DIR)
    return _client


def _get_collection():
    return _get_client().get_or_create_collection(
        name=config.CHROMA_KNOWLEDGE_BASE_COLLECTION,
        metadata={"hnsw:space": "cosine"},
    )


def index_paper_chunks(paper_id: str, chunks: List[dict]) -> None:
    """Embed and upsert this paper's chunks into the knowledge base collection.

    Uses deterministic chunk ids so re-indexing the same paper overwrites
    rather than duplicates its entries.
    """
    if not chunks:
        return

    texts = [c["text"] for c in chunks]
    embeddings = embed_texts(texts)
    ids = [f"{paper_id}_chunk_{i}" for i in range(len(chunks))]
    metadatas = [{"paper_id": paper_id, "section": c["section"]} for c in chunks]

    _get_collection().upsert(ids=ids, embeddings=embeddings, documents=texts, metadatas=metadatas)


def retrieve_relevant_chunks(paper_id: str, query_text: str, top_k: Optional[int] = None) -> List[dict]:
    """Return the top_k chunks from this paper most similar to query_text."""
    top_k = top_k or config.TOP_K_RETRIEVAL
    query_embedding = embed_texts([query_text])[0]

    results = _get_collection().query(
        query_embeddings=[query_embedding],
        n_results=top_k,
        where={"paper_id": paper_id},
    )

    documents = results.get("documents", [[]])[0]
    metadatas = results.get("metadatas", [[]])[0]
    distances = results.get("distances", [[]])[0]

    return [
        {"text": doc, "section": meta.get("section"), "similarity": 1 - dist}
        for doc, meta, dist in zip(documents, metadatas, distances)
    ]
