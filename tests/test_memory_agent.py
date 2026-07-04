import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from agents.memory_agent import MemoryAgent
from schemas.analysis_record import AnalysisRecord
from schemas.claim import Claim
from schemas.enums import ClaimType, LimitationType
from schemas.limitation import Limitation
from schemas.similar_paper import SimilarPaper


def test_store_analysis_delegates_to_long_term_memory(monkeypatch):
    stored = []
    monkeypatch.setattr(
        "agents.memory_agent.long_term_memory.store_analysis_record", lambda record: stored.append(record)
    )

    record = AnalysisRecord(paper_id="paper_1", title="Test Paper", summary="A summary.")
    MemoryAgent().store_analysis(record)

    assert stored == [record]


def test_retrieve_similar_papers_builds_query_from_title_and_claims(monkeypatch):
    captured = {}

    def fake_find(query_text, exclude_paper_id=None, top_k=None):
        captured["query_text"] = query_text
        captured["exclude_paper_id"] = exclude_paper_id
        return [SimilarPaper(paper_id="paper_2", title="Related Paper", similarity_score=0.8)]

    monkeypatch.setattr("agents.memory_agent.long_term_memory.find_similar_papers", fake_find)

    claims = [Claim(id="c1", text="Our model improves accuracy", section="results", claim_type=ClaimType.PERFORMANCE)]
    results = MemoryAgent().retrieve_similar_papers({"paper_id": "paper_1", "title": "Test Paper"}, claims)

    assert "Test Paper" in captured["query_text"]
    assert "Our model improves accuracy" in captured["query_text"]
    assert captured["exclude_paper_id"] == "paper_1"
    assert results[0].paper_id == "paper_2"


def test_retrieve_similar_papers_includes_limitations_when_given(monkeypatch):
    captured = {}

    def fake_find(query_text, exclude_paper_id=None, top_k=None):
        captured["query_text"] = query_text
        return []

    monkeypatch.setattr("agents.memory_agent.long_term_memory.find_similar_papers", fake_find)

    limitations = [Limitation(type=LimitationType.POTENTIAL, description="Only one dataset was evaluated")]
    MemoryAgent().retrieve_similar_papers({"title": "Test Paper"}, [], limitations=limitations)

    assert "Only one dataset was evaluated" in captured["query_text"]


def test_retrieve_similar_papers_works_without_limitations(monkeypatch):
    monkeypatch.setattr(
        "agents.memory_agent.long_term_memory.find_similar_papers",
        lambda query_text, exclude_paper_id=None, top_k=None: [],
    )

    results = MemoryAgent().retrieve_similar_papers({"title": "Test Paper"}, [])

    assert results == []
