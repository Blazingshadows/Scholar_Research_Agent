import sys
from pathlib import Path

import chromadb

sys.path.insert(0, str(Path(__file__).parent.parent))

import memory.long_term_memory as long_term_memory
from schemas.analysis_record import AnalysisRecord

TOPIC_WORDS = ["transformer", "vision", "language", "robotics"]


def _fake_embed(texts):
    return [[float(t.lower().count(w)) for w in TOPIC_WORDS] for t in texts]


def _use_ephemeral_client(monkeypatch):
    client = chromadb.EphemeralClient(settings=chromadb.config.Settings(allow_reset=True))
    client.reset()
    monkeypatch.setattr(long_term_memory, "_get_client", lambda: client)
    monkeypatch.setattr(long_term_memory, "embed_texts", _fake_embed)
    return client


def _record(paper_id, title, summary="A summary."):
    return AnalysisRecord(paper_id=paper_id, title=title, summary=summary)


def test_store_and_find_similar_papers(monkeypatch):
    _use_ephemeral_client(monkeypatch)
    long_term_memory.store_analysis_record(_record("paper_A", "A transformer language paper"))

    results = long_term_memory.find_similar_papers("transformer language model")

    assert len(results) == 1
    assert results[0].paper_id == "paper_A"
    assert results[0].title == "A transformer language paper"
    assert 0.0 <= results[0].similarity_score <= 1.0


def test_excludes_given_paper_id(monkeypatch):
    _use_ephemeral_client(monkeypatch)
    long_term_memory.store_analysis_record(_record("paper_A", "A transformer language paper"))
    long_term_memory.store_analysis_record(_record("paper_B", "A vision robotics paper"))

    results = long_term_memory.find_similar_papers("transformer language", exclude_paper_id="paper_A")

    assert all(r.paper_id != "paper_A" for r in results)
    assert any(r.paper_id == "paper_B" for r in results)


def test_top_k_limits_results(monkeypatch):
    _use_ephemeral_client(monkeypatch)
    for i in range(5):
        long_term_memory.store_analysis_record(_record(f"paper_{i}", f"transformer paper {i}"))

    results = long_term_memory.find_similar_papers("transformer", top_k=2)

    assert len(results) == 2


def test_restoring_same_paper_id_overwrites(monkeypatch):
    _use_ephemeral_client(monkeypatch)
    long_term_memory.store_analysis_record(_record("paper_A", "transformer paper", summary="v1"))
    long_term_memory.store_analysis_record(_record("paper_A", "transformer paper", summary="v2"))

    results = long_term_memory.find_similar_papers("transformer", top_k=10)

    assert len(results) == 1


def test_similarity_score_clamped_to_valid_range(monkeypatch):
    _use_ephemeral_client(monkeypatch)
    long_term_memory.store_analysis_record(_record("paper_A", "vision robotics paper"))

    # Orthogonal query vs. stored vector can push cosine distance outside [0, 1];
    # SimilarPaper's score bounds would reject an unclamped value.
    results = long_term_memory.find_similar_papers("transformer language", top_k=5)

    assert all(0.0 <= r.similarity_score <= 1.0 for r in results)
