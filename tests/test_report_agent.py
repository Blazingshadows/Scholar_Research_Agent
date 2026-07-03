import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from agents.report_agent import ReportAgent, SECTION_SEPARATOR
from schemas.claim import Claim
from schemas.enums import ClaimType, LimitationType, SupportStrength
from schemas.evidence import Evidence
from schemas.limitation import Limitation
from schemas.question import ReviewerQuestion


def _llm_stub(monkeypatch):
    calls = []

    def fake_generate(prompt):
        calls.append(prompt)
        return f"Generated text for call {len(calls)}"

    monkeypatch.setattr("agents.report_agent.llm_client.generate", fake_generate)
    return calls


def test_report_includes_all_six_section_headings(monkeypatch):
    _llm_stub(monkeypatch)
    report = ReportAgent().generate_report({"title": "Test Paper"}, [], [], [], [], [])

    for heading in [
        "## Executive Summary",
        "## Main Claims",
        "## Evidence Mapping",
        "## Limitations",
        "## Reviewer Questions",
        "## Overall Assessment",
    ]:
        assert heading in report


def test_sections_are_separated_by_horizontal_rules(monkeypatch):
    _llm_stub(monkeypatch)
    report = ReportAgent().generate_report({"title": "Test Paper"}, [], [], [], [], [])

    assert report.count(SECTION_SEPARATOR) == 5


def test_main_claims_rendered_as_table(monkeypatch):
    _llm_stub(monkeypatch)
    claims = [
        Claim(id="claim_1", text="Claim A", section="results", claim_type=ClaimType.PERFORMANCE),
        Claim(id="claim_2", text="Claim B", section="abstract", claim_type=ClaimType.PRACTICAL_IMPACT),
    ]
    report = ReportAgent().generate_report({"title": "Test Paper"}, claims, [], [], [], [])

    assert "| ID | Type | Section | Claim |" in report
    assert "| **claim_1** | Performance | results | Claim A |" in report
    assert "| **claim_2** | Practical Impact | abstract | Claim B |" in report


def test_evidence_mapping_table_shows_strength_and_missing_evidence(monkeypatch):
    _llm_stub(monkeypatch)
    claims = [
        Claim(id="claim_1", text="Claim A", section="results", claim_type=ClaimType.PERFORMANCE),
        Claim(id="claim_2", text="Claim B", section="abstract", claim_type=ClaimType.NOVELTY),
    ]
    evidence = [
        Evidence(claim_id="claim_1", evidence_text="91.2% accuracy", source_section="results", support_strength=SupportStrength.STRONG)
    ]
    report = ReportAgent().generate_report({"title": "Test Paper"}, claims, evidence, [], [], [])

    assert "| **claim_1** | **Strong** | results | 91.2% accuracy |" in report
    assert "| **claim_2** | - | - | no evidence retrieved |" in report


def test_limitations_table_shows_type_and_related_claim(monkeypatch):
    _llm_stub(monkeypatch)
    limitations = [Limitation(type=LimitationType.POTENTIAL, description="Only one dataset", related_claim="claim_1")]
    report = ReportAgent().generate_report({"title": "Test Paper"}, [], [], limitations, [], [])

    assert "| Type | Description | Related Claim |" in report
    assert "| Potential | Only one dataset | claim_1 |" in report


def test_limitation_without_related_claim_shows_dash(monkeypatch):
    _llm_stub(monkeypatch)
    limitations = [Limitation(type=LimitationType.EXPLICIT, description="Authors note this")]
    report = ReportAgent().generate_report({"title": "Test Paper"}, [], [], limitations, [], [])

    assert "| Explicit | Authors note this | - |" in report


def test_reviewer_questions_rendered_as_numbered_list(monkeypatch):
    _llm_stub(monkeypatch)
    questions = [
        ReviewerQuestion(question="Why no stronger baseline?", related_claim="claim_1"),
        ReviewerQuestion(question="Is this reproducible?"),
    ]
    report = ReportAgent().generate_report({"title": "Test Paper"}, [], [], [], questions, [])

    assert "1. Why no stronger baseline? *(related to claim_1)*" in report
    assert "2. Is this reproducible?" in report


def test_table_cells_escape_pipe_and_newlines(monkeypatch):
    _llm_stub(monkeypatch)
    claims = [Claim(id="claim_1", text="A | B\nsecond line", section="results", claim_type=ClaimType.PERFORMANCE)]
    report = ReportAgent().generate_report({"title": "Test Paper"}, claims, [], [], [], [])

    assert "A \\| B second line" in report
    assert "A | B\nsecond line" not in report


def test_empty_state_placeholders(monkeypatch):
    _llm_stub(monkeypatch)
    report = ReportAgent().generate_report({"title": "Test Paper"}, [], [], [], [], [])

    assert "No claims were extracted." in report
    assert "No evidence mapping available." in report
    assert "No limitations identified." in report
    assert "No reviewer questions generated." in report


def test_exactly_two_llm_calls_for_narrative_sections(monkeypatch):
    calls = _llm_stub(monkeypatch)
    ReportAgent().generate_report({"title": "Test Paper"}, [], [], [], [], [])

    assert len(calls) == 2


def test_overall_assessment_prompt_grounded_in_provided_material(monkeypatch):
    calls = _llm_stub(monkeypatch)
    claims = [Claim(id="claim_1", text="Our model improves accuracy", section="results", claim_type=ClaimType.PERFORMANCE)]
    limitations = [Limitation(type=LimitationType.POTENTIAL, description="Only one dataset")]
    questions = [ReviewerQuestion(question="Why no baseline?")]

    ReportAgent().generate_report({"title": "Test Paper"}, claims, [], limitations, questions, [])

    overall_assessment_prompt = calls[1]
    assert "Our model improves accuracy" in overall_assessment_prompt
    assert "Only one dataset" in overall_assessment_prompt
    assert "Why no baseline?" in overall_assessment_prompt
    assert "do not invent" in overall_assessment_prompt.lower()
    assert "### Strength of Evidence" in overall_assessment_prompt
    assert "### Key Concerns" in overall_assessment_prompt
    assert "### Verdict" in overall_assessment_prompt


def test_executive_summary_prompt_grounded_in_provided_material(monkeypatch):
    calls = _llm_stub(monkeypatch)
    claims = [Claim(id="claim_1", text="Our model improves accuracy", section="results", claim_type=ClaimType.PERFORMANCE)]
    limitations = [Limitation(type=LimitationType.POTENTIAL, description="Only one dataset")]

    ReportAgent().generate_report({"title": "My Great Paper"}, claims, [], limitations, [], [])

    executive_summary_prompt = calls[0]
    assert "My Great Paper" in executive_summary_prompt
    assert "Our model improves accuracy" in executive_summary_prompt
    assert "Only one dataset" in executive_summary_prompt
    assert "do not invent" in executive_summary_prompt.lower()


def test_missing_title_defaults_gracefully(monkeypatch):
    calls = _llm_stub(monkeypatch)
    report = ReportAgent().generate_report({}, [], [], [], [], [])

    assert "Untitled Paper" in calls[0]
    assert "## Executive Summary" in report
