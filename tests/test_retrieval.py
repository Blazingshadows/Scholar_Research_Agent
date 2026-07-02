import sys
from pathlib import Path

import chromadb

sys.path.insert(0, str(Path(__file__).parent.parent))

import rag.retrieval as retrieval

TOPIC_WORDS = ["accuracy", "baseline", "noise", "dataset"]


def _fake_embed(texts):
    return [[float(t.lower().count(w)) for w in TOPIC_WORDS] for t in texts]


def _use_ephemeral_client(monkeypatch):
    # chromadb caches its in-memory backend across EphemeralClient() instances with
    # matching settings, so without an explicit reset, state leaks between tests.
    client = chromadb.EphemeralClient(settings=chromadb.config.Settings(allow_reset=True))
    client.reset()
    monkeypatch.setattr(retrieval, "_get_client", lambda: client)
    monkeypatch.setattr(retrieval, "embed_texts", _fake_embed)
    return client


def test_index_and_retrieve_returns_chunk(monkeypatch):
    _use_ephemeral_client(monkeypatch)
    chunks = [{"text": "Our accuracy on the dataset improved.", "section": "results"}]

    retrieval.index_paper_chunks("paper_A", chunks)
    results = retrieval.retrieve_relevant_chunks("paper_A", "accuracy dataset", top_k=1)

    assert len(results) == 1
    assert results[0]["text"] == "Our accuracy on the dataset improved."
    assert results[0]["section"] == "results"


def test_indexing_no_chunks_is_a_noop(monkeypatch):
    _use_ephemeral_client(monkeypatch)
    retrieval.index_paper_chunks("paper_A", [])
    results = retrieval.retrieve_relevant_chunks("paper_A", "anything", top_k=5)
    assert results == []


def test_retrieval_is_scoped_to_paper_id(monkeypatch):
    _use_ephemeral_client(monkeypatch)
    retrieval.index_paper_chunks("paper_A", [{"text": "accuracy dataset results", "section": "results"}])
    retrieval.index_paper_chunks("paper_B", [{"text": "accuracy dataset results", "section": "results"}])

    results = retrieval.retrieve_relevant_chunks("paper_A", "accuracy dataset", top_k=5)

    assert len(results) == 1


def test_top_k_limits_number_of_results(monkeypatch):
    _use_ephemeral_client(monkeypatch)
    chunks = [
        {"text": "accuracy dataset one", "section": "results"},
        {"text": "accuracy dataset two", "section": "results"},
        {"text": "accuracy dataset three", "section": "results"},
    ]
    retrieval.index_paper_chunks("paper_A", chunks)

    results = retrieval.retrieve_relevant_chunks("paper_A", "accuracy dataset", top_k=2)

    assert len(results) == 2


def test_most_similar_chunk_ranks_first(monkeypatch):
    _use_ephemeral_client(monkeypatch)
    chunks = [
        {"text": "baseline noise noise noise", "section": "methodology"},
        {"text": "accuracy accuracy dataset dataset", "section": "results"},
    ]
    retrieval.index_paper_chunks("paper_A", chunks)

    results = retrieval.retrieve_relevant_chunks("paper_A", "accuracy dataset", top_k=2)

    assert results[0]["text"] == "accuracy accuracy dataset dataset"


def test_reindexing_same_paper_overwrites_not_duplicates(monkeypatch):
    _use_ephemeral_client(monkeypatch)
    chunks = [{"text": "accuracy dataset v1", "section": "results"}]
    retrieval.index_paper_chunks("paper_A", chunks)
    retrieval.index_paper_chunks("paper_A", chunks)

    results = retrieval.retrieve_relevant_chunks("paper_A", "accuracy dataset", top_k=10)

    assert len(results) == 1
