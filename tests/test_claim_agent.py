import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from agents.claim_agent import ClaimAgent
from schemas.enums import ClaimType


def _mock_generate(responses):
    """Returns a fake llm_client.generate that yields responses in call order.

    Only safe for single-response mocks now that sections are processed
    concurrently - for multi-response cases use _mock_generate_by_section.
    """
    calls = iter(responses)

    def _generate(prompt):
        return next(calls)

    return _generate


def _mock_generate_by_section(responses_by_section):
    """Returns a fake llm_client.generate that replies based on which section's
    prompt it received (looked up via "Section: {name}"), not call order -
    sections now run concurrently, so call order isn't guaranteed."""

    def _generate(prompt):
        for section, response in responses_by_section.items():
            if f"Section: {section}" in prompt:
                return response
        raise AssertionError(f"No mocked response for prompt: {prompt[:100]}")

    return _generate


def test_extracts_claim_from_single_section(monkeypatch):
    monkeypatch.setattr(
        "agents.claim_agent.llm_client.generate",
        _mock_generate(['[{"text": "Our model improves accuracy by 12%", "claim_type": "performance"}]']),
    )
    agent = ClaimAgent()
    claims = agent.extract_claims({"results": "We improve accuracy by 12%."})

    assert len(claims) == 1
    assert claims[0].id == "claim_1"
    assert claims[0].text == "Our model improves accuracy by 12%"
    assert claims[0].section == "results"
    assert claims[0].claim_type == ClaimType.PERFORMANCE


def test_empty_section_skipped_without_llm_call(monkeypatch):
    def _fail(prompt):
        raise AssertionError("LLM should not be called for empty sections")

    monkeypatch.setattr("agents.claim_agent.llm_client.generate", _fail)
    agent = ClaimAgent()
    claims = agent.extract_claims({"abstract": "   ", "introduction": ""})

    assert claims == []


def test_section_with_no_claims_returns_empty(monkeypatch):
    monkeypatch.setattr("agents.claim_agent.llm_client.generate", _mock_generate(["[]"]))
    agent = ClaimAgent()
    claims = agent.extract_claims({"introduction": "Background information only."})

    assert claims == []


def test_deduplicates_across_sections(monkeypatch):
    monkeypatch.setattr(
        "agents.claim_agent.llm_client.generate",
        _mock_generate_by_section(
            {
                "abstract": '[{"text": "Our model improves accuracy by 12%", "claim_type": "performance"}]',
                "results": '[{"text": "our model improves accuracy by 12%", "claim_type": "performance"}]',
            }
        ),
    )
    agent = ClaimAgent()
    claims = agent.extract_claims(
        {
            "abstract": "We improve accuracy by 12%.",
            "results": "We improve accuracy by 12%.",
        }
    )

    assert len(claims) == 1


def test_assigns_sequential_ids_across_sections(monkeypatch):
    monkeypatch.setattr(
        "agents.claim_agent.llm_client.generate",
        _mock_generate_by_section(
            {
                "abstract": '[{"text": "Claim A", "claim_type": "novelty"}]',
                "conclusion": '[{"text": "Claim B", "claim_type": "generalization"}]',
            }
        ),
    )
    agent = ClaimAgent()
    claims = agent.extract_claims({"abstract": "text a", "conclusion": "text b"})

    # extract_claims runs sections concurrently but reassembles results in
    # original section order (ThreadPoolExecutor.map preserves input order),
    # so ids/sections/text should still line up deterministically.
    assert [c.id for c in claims] == ["claim_1", "claim_2"]
    assert [c.section for c in claims] == ["abstract", "conclusion"]
    assert [c.text for c in claims] == ["Claim A", "Claim B"]


def test_filters_out_invalid_claim_type(monkeypatch):
    monkeypatch.setattr(
        "agents.claim_agent.llm_client.generate",
        _mock_generate(['[{"text": "Some claim", "claim_type": "definitely_not_a_type"}]']),
    )
    agent = ClaimAgent()
    claims = agent.extract_claims({"results": "text"})

    assert claims == []


def test_filters_out_missing_text_field(monkeypatch):
    monkeypatch.setattr(
        "agents.claim_agent.llm_client.generate",
        _mock_generate(['[{"claim_type": "performance"}]']),
    )
    agent = ClaimAgent()
    claims = agent.extract_claims({"results": "text"})

    assert claims == []


def test_handles_malformed_json_gracefully(monkeypatch):
    monkeypatch.setattr(
        "agents.claim_agent.llm_client.generate",
        _mock_generate(["not valid json at all"]),
    )
    agent = ClaimAgent()
    claims = agent.extract_claims({"results": "text"})

    assert claims == []


def test_handles_response_with_surrounding_commentary(monkeypatch):
    monkeypatch.setattr(
        "agents.claim_agent.llm_client.generate",
        _mock_generate(
            ['Here is the JSON:\n[{"text": "Claim with commentary", "claim_type": "performance"}]\nDone.']
        ),
    )
    agent = ClaimAgent()
    claims = agent.extract_claims({"results": "text"})

    assert len(claims) == 1
    assert claims[0].text == "Claim with commentary"


def test_sections_are_processed_concurrently(monkeypatch):
    call_delay = 0.2

    def _slow_generate(prompt):
        time.sleep(call_delay)
        return "[]"

    monkeypatch.setattr("agents.claim_agent.llm_client.generate", _slow_generate)
    agent = ClaimAgent()

    sections = {name: "some text" for name in ["abstract", "introduction", "methodology", "results", "conclusion"]}
    start = time.monotonic()
    agent.extract_claims(sections)
    elapsed = time.monotonic() - start

    # 5 sections sequentially would take ~5 * call_delay; concurrently it
    # should take roughly 1 * call_delay plus overhead.
    assert elapsed < call_delay * 3
