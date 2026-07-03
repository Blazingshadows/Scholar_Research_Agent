import json
import sys
from pathlib import Path

import chromadb

sys.path.insert(0, str(Path(__file__).parent.parent))

import memory.long_term_memory as long_term_memory
import memory.report_cache as report_cache
import rag.retrieval as retrieval
from orchestrator.graph import run_pipeline

TOPIC_WORDS = ["accuracy", "dataset", "baseline", "transformer"]


def _fake_embed(texts):
    return [[float(t.lower().count(w)) for w in TOPIC_WORDS] for t in texts]


def _fake_llm_dispatch(prompt: str) -> str:
    if "Extract only claims" in prompt:
        return '[{"text": "Our model improves accuracy by 12%", "claim_type": "performance"}]'
    if "assessing how strongly a piece of evidence" in prompt:
        return "Strong"
    if "skeptical peer reviewer" in prompt:
        return json.dumps(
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
    if "executive summary" in prompt.lower():
        return "This paper claims a 12% accuracy improvement backed by one dataset."
    if "Overall Assessment" in prompt:
        return "The claim is supported by strong evidence but limited in scope to one dataset."
    raise AssertionError(f"Unexpected prompt sent to LLM: {prompt[:200]}")


def _use_fake_backends(monkeypatch):
    retrieval_client = chromadb.EphemeralClient(settings=chromadb.config.Settings(allow_reset=True))
    retrieval_client.reset()
    monkeypatch.setattr(retrieval, "_get_client", lambda: retrieval_client)
    monkeypatch.setattr(retrieval, "embed_texts", _fake_embed)

    memory_client = chromadb.EphemeralClient(settings=chromadb.config.Settings(allow_reset=True))
    memory_client.reset()
    monkeypatch.setattr(long_term_memory, "_get_client", lambda: memory_client)
    monkeypatch.setattr(long_term_memory, "embed_texts", _fake_embed)

    cache_client = chromadb.EphemeralClient(settings=chromadb.config.Settings(allow_reset=True))
    cache_client.reset()
    monkeypatch.setattr(report_cache, "_get_client", lambda: cache_client)

    monkeypatch.setattr("agents.llm_client.generate", _fake_llm_dispatch)


def test_full_pipeline_end_to_end(monkeypatch):
    _use_fake_backends(monkeypatch)

    paper_metadata = {"paper_id": "paper_1", "title": "A Transformer Accuracy Paper"}
    sections = {
        "abstract": "We propose a new method.",
        "results": "Our model improves accuracy by 12% on the benchmark dataset.",
    }

    result = run_pipeline(paper_metadata, sections)

    assert len(result.claims) == 1
    assert result.claims[0].text == "Our model improves accuracy by 12%"
    assert len(result.evidence) == 1
    assert result.evidence[0].support_strength.value == "Strong"
    assert len(result.limitations) == 1
    assert len(result.questions) == 1
    assert "## Executive Summary" in result.final_report
    assert "## Overall Assessment" in result.final_report
    assert result.paper_metadata == paper_metadata
    assert result.sections == sections


def test_pipeline_persists_analysis_record_for_future_similarity_retrieval(monkeypatch):
    _use_fake_backends(monkeypatch)

    paper_metadata = {"paper_id": "paper_1", "title": "A Transformer Accuracy Paper"}
    sections = {"results": "Our model improves accuracy by 12% on the benchmark dataset."}

    run_pipeline(paper_metadata, sections)

    similar = long_term_memory.find_similar_papers("transformer accuracy dataset", top_k=5)
    assert any(p.paper_id == "paper_1" for p in similar)


def test_pipeline_handles_empty_sections(monkeypatch):
    _use_fake_backends(monkeypatch)

    result = run_pipeline({"paper_id": "paper_2", "title": "Empty Paper"}, {})

    assert result.claims == []
    assert result.evidence == []
    assert result.limitations == []
    assert result.questions == []
    assert "No claims were extracted." in result.final_report


def test_second_run_with_same_paper_id_is_served_from_cache(monkeypatch):
    _use_fake_backends(monkeypatch)

    paper_metadata = {"paper_id": "paper_1", "title": "A Transformer Accuracy Paper"}
    sections = {"results": "Our model improves accuracy by 12% on the benchmark dataset."}

    first = run_pipeline(paper_metadata, sections)

    def _fail_if_called(prompt):
        raise AssertionError("LLM should not be called on a cache hit")

    monkeypatch.setattr("agents.llm_client.generate", _fail_if_called)

    second = run_pipeline(paper_metadata, sections)

    assert second.final_report == first.final_report
    assert len(second.claims) == len(first.claims)


def test_different_paper_id_is_not_served_from_stale_cache(monkeypatch):
    _use_fake_backends(monkeypatch)

    run_pipeline({"paper_id": "paper_1", "title": "First Paper"}, {"results": "text"})

    calls = []
    original_dispatch = _fake_llm_dispatch

    def _tracking_dispatch(prompt):
        calls.append(prompt)
        return original_dispatch(prompt)

    monkeypatch.setattr("agents.llm_client.generate", _tracking_dispatch)

    run_pipeline({"paper_id": "paper_2", "title": "Second Paper"}, {"results": "text"})

    assert len(calls) > 0  # a genuinely different paper still runs the real pipeline
