import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from agents.skeptic_agent import SkepticAgent
from schemas.claim import Claim
from schemas.enums import ClaimType, SupportStrength
from schemas.evidence import Evidence
from schemas.similar_paper import SimilarPaper


def _claim(claim_id="claim_1", text="Our model improves accuracy by 12%", section="results"):
    return Claim(id=claim_id, text=text, section=section, claim_type=ClaimType.PERFORMANCE)


def test_empty_claims_returns_empty_without_llm_call(monkeypatch):
    def _fail(prompt):
        raise AssertionError("LLM should not be called with no claims")

    monkeypatch.setattr("agents.skeptic_agent.llm_client.generate", _fail)
    limitations, questions = SkepticAgent().analyze([], [], [])

    assert limitations == []
    assert questions == []


def test_extracts_limitation_and_question(monkeypatch):
    response = json.dumps(
        {
            "assessments": [
                {
                    "related_claim": "claim_1",
                    "limitation": {"type": "potential", "description": "Only one dataset was evaluated"},
                    "question": "Why were stronger baselines omitted?",
                }
            ]
        }
    )
    monkeypatch.setattr("agents.skeptic_agent.llm_client.generate", lambda prompt: response)

    limitations, questions = SkepticAgent().analyze([_claim()], [], [])

    assert len(limitations) == 1
    assert limitations[0].type.value == "potential"
    assert limitations[0].description == "Only one dataset was evaluated"
    assert limitations[0].related_claim == "claim_1"

    assert len(questions) == 1
    assert questions[0].question == "Why were stronger baselines omitted?"
    assert questions[0].related_claim == "claim_1"


def test_assessment_with_only_question_no_limitation(monkeypatch):
    response = json.dumps(
        {"assessments": [{"related_claim": "claim_1", "limitation": None, "question": "Is this reproducible?"}]}
    )
    monkeypatch.setattr("agents.skeptic_agent.llm_client.generate", lambda prompt: response)

    limitations, questions = SkepticAgent().analyze([_claim()], [], [])

    assert limitations == []
    assert len(questions) == 1


def test_assessment_with_only_limitation_no_question(monkeypatch):
    response = json.dumps(
        {
            "assessments": [
                {
                    "related_claim": "claim_1",
                    "limitation": {"type": "explicit", "description": "Authors note limited generalization"},
                    "question": None,
                }
            ]
        }
    )
    monkeypatch.setattr("agents.skeptic_agent.llm_client.generate", lambda prompt: response)

    limitations, questions = SkepticAgent().analyze([_claim()], [], [])

    assert len(limitations) == 1
    assert questions == []


def test_invalid_limitation_type_is_skipped(monkeypatch):
    response = json.dumps(
        {
            "assessments": [
                {
                    "related_claim": "claim_1",
                    "limitation": {"type": "not_a_real_type", "description": "x"},
                    "question": "Still a valid question?",
                }
            ]
        }
    )
    monkeypatch.setattr("agents.skeptic_agent.llm_client.generate", lambda prompt: response)

    limitations, questions = SkepticAgent().analyze([_claim()], [], [])

    assert limitations == []
    assert len(questions) == 1


def test_unknown_related_claim_id_normalized_to_none(monkeypatch):
    response = json.dumps({"assessments": [{"related_claim": "claim_999", "question": "Orphaned question?"}]})
    monkeypatch.setattr("agents.skeptic_agent.llm_client.generate", lambda prompt: response)

    _, questions = SkepticAgent().analyze([_claim()], [], [])

    assert questions[0].related_claim is None


def test_malformed_json_returns_empty(monkeypatch):
    monkeypatch.setattr("agents.skeptic_agent.llm_client.generate", lambda prompt: "not json at all")

    limitations, questions = SkepticAgent().analyze([_claim()], [], [])

    assert limitations == []
    assert questions == []


def test_multiple_claims_multiple_assessments(monkeypatch):
    response = json.dumps(
        {
            "assessments": [
                {"related_claim": "claim_1", "question": "Question about claim 1?"},
                {"related_claim": "claim_2", "question": "Question about claim 2?"},
            ]
        }
    )
    monkeypatch.setattr("agents.skeptic_agent.llm_client.generate", lambda prompt: response)

    claims = [_claim("claim_1", "Claim A"), _claim("claim_2", "Claim B")]
    _, questions = SkepticAgent().analyze(claims, [], [])

    assert len(questions) == 2
    assert {q.related_claim for q in questions} == {"claim_1", "claim_2"}


def test_prompt_includes_evidence_and_similar_papers(monkeypatch):
    captured = {}

    def fake_generate(prompt):
        captured["prompt"] = prompt
        return json.dumps({"assessments": []})

    monkeypatch.setattr("agents.skeptic_agent.llm_client.generate", fake_generate)

    claim = _claim()
    evidence = [
        Evidence(
            claim_id="claim_1",
            evidence_text="91.2% accuracy shown",
            source_section="results",
            support_strength=SupportStrength.STRONG,
        )
    ]
    similar_papers = [SimilarPaper(paper_id="p1", title="Related Transformer Work", similarity_score=0.82)]

    SkepticAgent().analyze([claim], evidence, similar_papers)

    assert "91.2% accuracy shown" in captured["prompt"]
    assert "Related Transformer Work" in captured["prompt"]


def test_prompt_notes_missing_evidence(monkeypatch):
    captured = {}

    def fake_generate(prompt):
        captured["prompt"] = prompt
        return json.dumps({"assessments": []})

    monkeypatch.setattr("agents.skeptic_agent.llm_client.generate", fake_generate)

    SkepticAgent().analyze([_claim()], [], [])

    assert "no evidence retrieved" in captured["prompt"]
