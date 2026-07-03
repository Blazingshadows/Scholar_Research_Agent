from typing import List, Optional

import chromadb

import config
from rag.embeddings import embed_texts
from schemas.analysis_record import AnalysisRecord
from schemas.similar_paper import SimilarPaper

_client = None


def _get_client():
    global _client
    if _client is None:
        _client = chromadb.PersistentClient(path=config.CHROMA_PERSIST_DIR)
    return _client


def _get_collection():
    return _get_client().get_or_create_collection(
        name=config.CHROMA_ANALYSIS_MEMORY_COLLECTION,
        metadata={"hnsw:space": "cosine"},
    )


def store_analysis_record(record: AnalysisRecord) -> None:
    """Embed and upsert an analysis record into the analysis memory collection.

    Uses the paper_id as a deterministic id so re-storing the same paper
    overwrites rather than duplicates its entry.
    """
    query_text = f"{record.title}\n{record.summary}".strip()
    embedding = embed_texts([query_text])[0]

    _get_collection().upsert(
        ids=[record.paper_id],
        embeddings=[embedding],
        documents=[record.model_dump_json()],
        metadatas=[{"paper_id": record.paper_id, "title": record.title}],
    )


def find_similar_papers(
    query_text: str,
    exclude_paper_id: Optional[str] = None,
    top_k: Optional[int] = None,
) -> List[SimilarPaper]:
    """Return the top_k analysis records most similar to query_text, excluding exclude_paper_id."""
    top_k = top_k or config.TOP_K_RETRIEVAL
    query_embedding = embed_texts([query_text])[0]

    # Over-fetch by one in case the excluded paper is itself the closest match.
    n_results = top_k + 1 if exclude_paper_id else top_k

    results = _get_collection().query(
        query_embeddings=[query_embedding],
        n_results=n_results,
    )

    metadatas = results.get("metadatas", [[]])[0]
    distances = results.get("distances", [[]])[0]

    similar: List[SimilarPaper] = []
    for meta, dist in zip(metadatas, distances):
        if exclude_paper_id and meta.get("paper_id") == exclude_paper_id:
            continue
        similar.append(
            SimilarPaper(
                paper_id=meta["paper_id"],
                title=meta["title"],
                similarity_score=max(0.0, min(1.0, 1 - dist)),
            )
        )
        if len(similar) >= top_k:
            break

    return similar
