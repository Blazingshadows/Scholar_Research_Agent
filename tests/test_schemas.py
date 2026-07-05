import sys
from pathlib import Path

import pytest
from pydantic import ValidationError

sys.path.insert(0, str(Path(__file__).parent.parent))

from schemas.analysis_record import AnalysisRecord
from schemas.chat import ChatAnswer, ChatMessage, ChatRequest
from schemas.claim import Claim
from schemas.enums import ClaimType, LimitationType, SupportStrength
from schemas.evidence import Evidence
from schemas.limitation import Limitation
from schemas.question import ReviewerQuestion
from schemas.similar_paper import SimilarPaper
from schemas.working_memory import WorkingMemory

# --- Enums ---


def test_claim_type_values():
    assert ClaimType.PERFORMANCE == "performance"
    assert ClaimType.NOVELTY == "novelty"
    assert ClaimType.GENERALIZATION == "generalization"
    assert ClaimType.PRACTICAL_IMPACT == "practical_impact"


def test_support_strength_values():
    assert SupportStrength.STRONG == "Strong"
    assert SupportStrength.MEDIUM == "Medium"
    assert SupportStrength.WEAK == "Weak"


def test_limitation_type_values():
    assert LimitationType.EXPLICIT == "explicit"
    assert LimitationType.POTENTIAL == "potential"


# --- Claim ---


def test_claim_instantiation():
    claim = Claim(
        id="claim_1",
        text="Our model improves accuracy by 12%",
        section="results",
        claim_type=ClaimType.PERFORMANCE,
    )
    assert claim.id == "claim_1"
    assert claim.text == "Our model improves accuracy by 12%"
    assert claim.section == "results"
    assert claim.claim_type == ClaimType.PERFORMANCE


def test_claim_accepts_string_enum():
    claim = Claim(id="c1", text="x", section="abstract", claim_type="novelty")
    assert claim.claim_type == ClaimType.NOVELTY


def test_claim_rejects_invalid_type():
    with pytest.raises(ValidationError):
        Claim(id="c1", text="x", section="results", claim_type="invalid")


# --- Evidence ---


def test_evidence_instantiation():
    ev = Evidence(
        claim_id="claim_1",
        evidence_text="Results show 91.2% accuracy",
        source_section="results",
        support_strength=SupportStrength.STRONG,
    )
    assert ev.claim_id == "claim_1"
    assert ev.support_strength == SupportStrength.STRONG


def test_evidence_accepts_string_strength():
    ev = Evidence(
        claim_id="c1",
        evidence_text="x",
        source_section="results",
        support_strength="Medium",
    )
    assert ev.support_strength == SupportStrength.MEDIUM


def test_evidence_rejects_invalid_strength():
    with pytest.raises(ValidationError):
        Evidence(
            claim_id="c1",
            evidence_text="x",
            source_section="results",
            support_strength="Excellent",
        )


# --- Limitation ---


def test_limitation_instantiation():
    lim = Limitation(
        type=LimitationType.POTENTIAL,
        description="Only one dataset was evaluated",
        related_claim="claim_1",
    )
    assert lim.type == LimitationType.POTENTIAL
    assert lim.description == "Only one dataset was evaluated"
    assert lim.related_claim == "claim_1"


def test_limitation_related_claim_optional():
    lim = Limitation(type=LimitationType.EXPLICIT, description="Limited to English only")
    assert lim.related_claim is None


def test_limitation_rejects_invalid_type():
    with pytest.raises(ValidationError):
        Limitation(type="unknown", description="x")


# --- ReviewerQuestion ---


def test_question_instantiation():
    q = ReviewerQuestion(
        question="Why were stronger baselines omitted?",
        related_claim="claim_1",
    )
    assert q.question == "Why were stronger baselines omitted?"
    assert q.related_claim == "claim_1"


def test_question_related_claim_optional():
    q = ReviewerQuestion(question="Was statistical significance evaluated?")
    assert q.related_claim is None


# --- SimilarPaper ---


def test_similar_paper_instantiation():
    sp = SimilarPaper(
        paper_id="paper_123",
        title="Transformer Improvements",
        similarity_score=0.89,
    )
    assert sp.paper_id == "paper_123"
    assert sp.similarity_score == 0.89


def test_similar_paper_score_bounds():
    with pytest.raises(ValidationError):
        SimilarPaper(paper_id="p1", title="x", similarity_score=1.5)

    with pytest.raises(ValidationError):
        SimilarPaper(paper_id="p1", title="x", similarity_score=-0.1)


def test_similar_paper_boundary_values():
    SimilarPaper(paper_id="p1", title="x", similarity_score=0.0)
    SimilarPaper(paper_id="p1", title="x", similarity_score=1.0)


# --- AnalysisRecord ---


def test_analysis_record_defaults():
    record = AnalysisRecord(
        paper_id="paper_123",
        title="Transformer Improvements",
        summary="A paper about transformers.",
    )
    assert record.claims == []
    assert record.limitations == []
    assert record.questions == []


def test_analysis_record_with_nested_data():
    claim = Claim(id="c1", text="x", section="results", claim_type=ClaimType.PERFORMANCE)
    lim = Limitation(type=LimitationType.POTENTIAL, description="narrow scope")
    q = ReviewerQuestion(question="Why only one dataset?")
    record = AnalysisRecord(
        paper_id="paper_123",
        title="Test Paper",
        summary="Summary.",
        claims=[claim],
        limitations=[lim],
        questions=[q],
    )
    assert len(record.claims) == 1
    assert len(record.limitations) == 1
    assert len(record.questions) == 1


def test_analysis_record_default_factory_isolation():
    r1 = AnalysisRecord(paper_id="p1", title="A", summary="s")
    r2 = AnalysisRecord(paper_id="p2", title="B", summary="s")
    r1.claims.append(Claim(id="c1", text="x", section="results", claim_type=ClaimType.NOVELTY))
    assert r2.claims == []


# --- WorkingMemory ---


def test_working_memory_all_defaults():
    wm = WorkingMemory()
    assert wm.paper_metadata == {}
    assert wm.sections == {}
    assert wm.claims == []
    assert wm.evidence == []
    assert wm.limitations == []
    assert wm.questions == []
    assert wm.similar_papers == []
    assert wm.final_report == ""


def test_working_memory_default_factory_isolation():
    wm1 = WorkingMemory()
    wm2 = WorkingMemory()
    wm1.claims.append(Claim(id="c1", text="x", section="results", claim_type=ClaimType.NOVELTY))
    assert wm2.claims == []


def test_working_memory_full_population():
    claim = Claim(id="c1", text="x", section="results", claim_type=ClaimType.GENERALIZATION)
    ev = Evidence(claim_id="c1", evidence_text="y", source_section="results", support_strength=SupportStrength.WEAK)
    lim = Limitation(type=LimitationType.POTENTIAL, description="z", related_claim="c1")
    q = ReviewerQuestion(question="?", related_claim="c1")
    sp = SimilarPaper(paper_id="p1", title="Related", similarity_score=0.75)

    wm = WorkingMemory(
        paper_metadata={"title": "Test Paper", "authors": ["A", "B"]},
        sections={"abstract": "This paper..."},
        claims=[claim],
        evidence=[ev],
        limitations=[lim],
        questions=[q],
        similar_papers=[sp],
        final_report="# Report",
    )
    assert wm.paper_metadata["title"] == "Test Paper"
    assert len(wm.claims) == 1
    assert len(wm.evidence) == 1
    assert wm.final_report == "# Report"


def test_working_memory_serializable():
    wm = WorkingMemory(
        paper_metadata={"title": "Test"},
        sections={"abstract": "Abstract text."},
    )
    data = wm.model_dump()
    assert isinstance(data, dict)
    assert data["paper_metadata"] == {"title": "Test"}
    assert data["final_report"] == ""


def test_working_memory_round_trip():
    claim = Claim(id="c1", text="claim text", section="methodology", claim_type=ClaimType.PRACTICAL_IMPACT)
    wm = WorkingMemory(claims=[claim])
    data = wm.model_dump()
    wm2 = WorkingMemory(**data)
    assert wm2.claims[0].id == "c1"
    assert wm2.claims[0].claim_type == ClaimType.PRACTICAL_IMPACT


# --- Chat ---


def test_chat_message_instantiation():
    msg = ChatMessage(role="user", content="What is the baseline?")
    assert msg.role == "user"
    assert msg.content == "What is the baseline?"


def test_chat_request_instantiation():
    req = ChatRequest(paper_id="paper_1", question="What is the baseline?")
    assert req.paper_id == "paper_1"
    assert req.question == "What is the baseline?"


def test_chat_answer_instantiation():
    answer = ChatAnswer(answer="It was a linear model.", sources=["chunk text"])
    assert answer.answer == "It was a linear model."
    assert answer.sources == ["chunk text"]


def test_chat_answer_requires_sources():
    with pytest.raises(ValidationError):
        ChatAnswer(answer="It was a linear model.")
