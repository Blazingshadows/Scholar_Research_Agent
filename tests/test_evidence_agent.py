import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from agents.evidence_agent import EvidenceAgent, NO_EVIDENCE_TEXT
from schemas.claim import Claim
from schemas.enums import ClaimType, SupportStrength


def _claim(claim_id="claim_1", text="Our model improves accuracy by 12%", section="results"):
    return Claim(id=claim_id, text=text, section=section, claim_type=ClaimType.PERFORMANCE)


def test_maps_claim_to_retrieved_evidence(monkeypatch):
    monkeypatch.setattr("agents.evidence_agent.retrieval.index_paper_chunks", lambda paper_id, chunks: None)
    monkeypatch.setattr(
        "agents.evidence_agent.retrieval.retrieve_relevant_chunks",
        lambda paper_id, query, top_k=1: [{"text": "Results show 91.2% accuracy", "section": "results"}],
    )
    monkeypatch.setattr("agents.evidence_agent.llm_client.generate", lambda prompt: "Strong")

    agent = EvidenceAgent()
    evidence = agent.map_evidence("paper_1", {"results": "Results show 91.2% accuracy"}, [_claim()])

    assert len(evidence) == 1
    assert evidence[0].claim_id == "claim_1"
    assert evidence[0].evidence_text == "Results show 91.2% accuracy"
    assert evidence[0].source_section == "results"
    assert evidence[0].support_strength == SupportStrength.STRONG


def test_no_matches_yields_weak_placeholder_evidence(monkeypatch):
    monkeypatch.setattr("agents.evidence_agent.retrieval.index_paper_chunks", lambda paper_id, chunks: None)
    monkeypatch.setattr("agents.evidence_agent.retrieval.retrieve_relevant_chunks", lambda paper_id, query, top_k=1: [])
    monkeypatch.setattr(
        "agents.evidence_agent.llm_client.generate",
        lambda prompt: (_ for _ in ()).throw(AssertionError("LLM should not be called with no evidence")),
    )

    agent = EvidenceAgent()
    evidence = agent.map_evidence("paper_1", {"results": "text"}, [_claim()])

    assert len(evidence) == 1
    assert evidence[0].evidence_text == NO_EVIDENCE_TEXT
    assert evidence[0].source_section == "results"
    assert evidence[0].support_strength == SupportStrength.WEAK


def test_every_claim_attempts_retrieval(monkeypatch):
    calls = []

    def fake_retrieve(paper_id, query, top_k=1):
        calls.append(query)
        return [{"text": f"evidence for {query}", "section": "results"}]

    monkeypatch.setattr("agents.evidence_agent.retrieval.index_paper_chunks", lambda paper_id, chunks: None)
    monkeypatch.setattr("agents.evidence_agent.retrieval.retrieve_relevant_chunks", fake_retrieve)
    monkeypatch.setattr("agents.evidence_agent.llm_client.generate", lambda prompt: "Medium")

    claims = [_claim("claim_1", "Claim A"), _claim("claim_2", "Claim B")]
    agent = EvidenceAgent()
    evidence = agent.map_evidence("paper_1", {"results": "text"}, claims)

    assert len(evidence) == 2
    assert calls == ["Claim A", "Claim B"]
    assert [e.claim_id for e in evidence] == ["claim_1", "claim_2"]


def test_strength_response_defaults_to_weak_when_unparseable(monkeypatch):
    monkeypatch.setattr("agents.evidence_agent.retrieval.index_paper_chunks", lambda paper_id, chunks: None)
    monkeypatch.setattr(
        "agents.evidence_agent.retrieval.retrieve_relevant_chunks",
        lambda paper_id, query, top_k=1: [{"text": "some text", "section": "results"}],
    )
    monkeypatch.setattr("agents.evidence_agent.llm_client.generate", lambda prompt: "I'm not sure honestly")

    agent = EvidenceAgent()
    evidence = agent.map_evidence("paper_1", {"results": "text"}, [_claim()])

    assert evidence[0].support_strength == SupportStrength.WEAK


def test_indexes_chunks_before_retrieving(monkeypatch):
    order = []
    monkeypatch.setattr(
        "agents.evidence_agent.retrieval.index_paper_chunks",
        lambda paper_id, chunks: order.append("index"),
    )
    monkeypatch.setattr(
        "agents.evidence_agent.retrieval.retrieve_relevant_chunks",
        lambda paper_id, query, top_k=1: order.append("retrieve") or [],
    )
    monkeypatch.setattr("agents.evidence_agent.llm_client.generate", lambda prompt: "Weak")

    agent = EvidenceAgent()
    agent.map_evidence("paper_1", {"results": "some text"}, [_claim()])

    assert order == ["index", "retrieve"]
