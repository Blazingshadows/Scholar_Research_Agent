import json
import sys
from pathlib import Path

import chromadb
import fitz
from fastapi.testclient import TestClient

sys.path.insert(0, str(Path(__file__).parent.parent))

import memory.chat_session as chat_session
import memory.long_term_memory as long_term_memory
import memory.report_cache as report_cache
import rag.retrieval as retrieval
from app.backend.main import app
from schemas.working_memory import WorkingMemory

TOPIC_WORDS = ["accuracy", "dataset", "baseline", "transformer"]

SAMPLE_TEXT = (
    "Abstract\n"
    "This paper studies X.\n"
    "Introduction\n"
    "We introduce Y.\n"
    "Methodology\n"
    "We use Z.\n"
    "Results\n"
    "Our model improves accuracy by 12% on the benchmark dataset.\n"
    "Conclusion\n"
    "We conclude W.\n"
)


def _make_pdf_bytes(text: str, title: str = "Test Paper") -> bytes:
    doc = fitz.open()
    page = doc.new_page()
    page.insert_text((72, 72), text, fontsize=11)
    doc.set_metadata({"title": title})
    data = doc.tobytes()
    doc.close()
    return data


def _fake_embed(texts):
    return [[float(t.lower().count(w)) for w in TOPIC_WORDS] for t in texts]


def _fake_llm_dispatch(prompt: str) -> str:
    if "Extract only claims" in prompt:
        return '[{"text": "Our model improves accuracy by 12%", "claim_type": "performance"}]'
    if "assessing how strongly a piece of evidence" in prompt:
        return "Strong"
    if "skeptical peer reviewer" in prompt:
        return json.dumps({"assessments": [{"related_claim": "claim_1", "question": "Why no stronger baseline?"}]})
    if "executive summary" in prompt.lower():
        return "This paper claims a 12% accuracy improvement."
    if "Overall Assessment" in prompt:
        return "The claim is supported by strong evidence."
    raise AssertionError(f"Unexpected prompt sent to LLM: {prompt[:200]}")


def _use_fake_cache(monkeypatch):
    cache_client = chromadb.EphemeralClient(settings=chromadb.config.Settings(allow_reset=True))
    cache_client.reset()
    monkeypatch.setattr(report_cache, "_get_client", lambda: cache_client)


def _use_fake_backends(monkeypatch):
    retrieval_client = chromadb.EphemeralClient(settings=chromadb.config.Settings(allow_reset=True))
    retrieval_client.reset()
    monkeypatch.setattr(retrieval, "_get_client", lambda: retrieval_client)
    monkeypatch.setattr(retrieval, "embed_texts", _fake_embed)

    memory_client = chromadb.EphemeralClient(settings=chromadb.config.Settings(allow_reset=True))
    memory_client.reset()
    monkeypatch.setattr(long_term_memory, "_get_client", lambda: memory_client)
    monkeypatch.setattr(long_term_memory, "embed_texts", _fake_embed)

    _use_fake_cache(monkeypatch)

    monkeypatch.setattr("agents.llm_client.generate", _fake_llm_dispatch)


client = TestClient(app)


def test_health_endpoint():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_analyze_returns_full_working_memory(monkeypatch):
    _use_fake_backends(monkeypatch)
    pdf_bytes = _make_pdf_bytes(SAMPLE_TEXT)

    response = client.post("/analyze", files={"file": ("paper.pdf", pdf_bytes, "application/pdf")})

    assert response.status_code == 200
    body = response.json()
    assert len(body["claims"]) == 1
    assert body["claims"][0]["text"] == "Our model improves accuracy by 12%"
    assert len(body["evidence"]) == 1
    assert "## Executive Summary" in body["final_report"]
    assert body["paper_metadata"]["title"] == "Test Paper"
    assert "paper_id" in body["paper_metadata"]


def test_analyze_rejects_non_pdf_content_type(monkeypatch):
    _use_fake_backends(monkeypatch)
    response = client.post("/analyze", files={"file": ("paper.txt", b"not a pdf", "text/plain")})

    assert response.status_code == 400


def test_analyze_rejects_empty_file(monkeypatch):
    _use_fake_backends(monkeypatch)
    response = client.post("/analyze", files={"file": ("paper.pdf", b"", "application/pdf")})

    assert response.status_code == 400


def test_analyze_rejects_pdf_with_no_recognizable_sections(monkeypatch):
    _use_fake_backends(monkeypatch)
    pdf_bytes = _make_pdf_bytes("Just some plain text with no section headings at all.")

    response = client.post("/analyze", files={"file": ("paper.pdf", pdf_bytes, "application/pdf")})

    assert response.status_code == 422


def test_analyze_returns_502_when_pipeline_fails(monkeypatch):
    _use_fake_backends(monkeypatch)

    def _broken_llm(prompt):
        raise RuntimeError("simulated total LLM outage")

    monkeypatch.setattr("agents.llm_client.generate", _broken_llm)
    pdf_bytes = _make_pdf_bytes(SAMPLE_TEXT)

    response = client.post("/analyze", files={"file": ("paper.pdf", pdf_bytes, "application/pdf")})

    assert response.status_code == 502


def test_analyze_502_shows_both_primary_and_fallback_failures(monkeypatch):
    # Claim Agent's first LLM call fails before any retrieval/memory backend is
    # touched, so this doesn't need _use_fake_backends - just the real
    # generate() retry/fallback logic, patched at the lowest level. The cache
    # check still runs first though, so it needs mocking regardless.
    _use_fake_cache(monkeypatch)

    import agents.llm_client as llm_client

    monkeypatch.setattr(
        llm_client, "_call_primary", lambda prompt: (_ for _ in ()).throw(RuntimeError("gemini quota exceeded"))
    )
    monkeypatch.setattr(
        llm_client, "_call_fallback", lambda prompt: (_ for _ in ()).throw(RuntimeError("ollama unreachable"))
    )

    pdf_bytes = _make_pdf_bytes(SAMPLE_TEXT)
    response = client.post("/analyze", files={"file": ("paper.pdf", pdf_bytes, "application/pdf")})

    assert response.status_code == 502
    detail = response.json()["detail"]
    assert "Gemini (primary) failed: gemini quota exceeded" in detail
    assert "Ollama (fallback) failed: ollama unreachable" in detail


def test_same_pdf_bytes_get_the_same_paper_id(monkeypatch):
    _use_fake_backends(monkeypatch)
    pdf_bytes = _make_pdf_bytes(SAMPLE_TEXT)

    first = client.post("/analyze", files={"file": ("paper.pdf", pdf_bytes, "application/pdf")})
    second = client.post("/analyze", files={"file": ("paper.pdf", pdf_bytes, "application/pdf")})

    assert first.json()["paper_metadata"]["paper_id"] == second.json()["paper_metadata"]["paper_id"]


def test_reuploading_same_pdf_is_served_from_cache_without_llm_calls(monkeypatch):
    _use_fake_backends(monkeypatch)
    pdf_bytes = _make_pdf_bytes(SAMPLE_TEXT)

    first = client.post("/analyze", files={"file": ("paper.pdf", pdf_bytes, "application/pdf")})
    assert first.status_code == 200

    def _fail_if_called(prompt):
        raise AssertionError("LLM should not be called on a cache hit")

    monkeypatch.setattr("agents.llm_client.generate", _fail_if_called)

    second = client.post("/analyze", files={"file": ("paper.pdf", pdf_bytes, "application/pdf")})

    assert second.status_code == 200
    assert second.json()["final_report"] == first.json()["final_report"]


def test_chat_returns_404_for_unanalyzed_paper(monkeypatch):
    _use_fake_cache(monkeypatch)

    response = client.post("/chat", json={"paper_id": "unknown_paper", "question": "What is this about?"})

    assert response.status_code == 404


def test_chat_answers_grounded_in_cached_report(monkeypatch):
    _use_fake_backends(monkeypatch)
    chat_session._history.clear()

    report_cache.store_result(
        "paper_1",
        WorkingMemory(
            paper_metadata={"paper_id": "paper_1", "title": "Test Paper"},
            final_report="## Executive Summary\n\nSummary.\n\n---\n\n## Overall Assessment\n\nWeak evidence overall.",
        ),
    )
    monkeypatch.setattr("rag.retrieval.retrieve_relevant_chunks", lambda paper_id, query, top_k=None: [])
    monkeypatch.setattr("agents.llm_client.generate", lambda prompt: "The evidence is weak because of a small sample.")

    response = client.post("/chat", json={"paper_id": "paper_1", "question": "Why is the evidence weak?"})

    assert response.status_code == 200
    body = response.json()
    assert body["answer"] == "The evidence is weak because of a small sample."
    assert body["sources"] == []


def test_chat_appends_to_session_history(monkeypatch):
    _use_fake_backends(monkeypatch)
    chat_session._history.clear()

    report_cache.store_result(
        "paper_2",
        WorkingMemory(
            paper_metadata={"paper_id": "paper_2", "title": "Test Paper"},
            final_report="## Overall Assessment\n\nSome assessment.",
        ),
    )
    monkeypatch.setattr("rag.retrieval.retrieve_relevant_chunks", lambda paper_id, query, top_k=None: [])
    monkeypatch.setattr("agents.llm_client.generate", lambda prompt: "An answer.")

    client.post("/chat", json={"paper_id": "paper_2", "question": "A question?"})

    history = chat_session.get_history("paper_2")
    assert [m.role for m in history] == ["user", "assistant"]
    assert history[0].content == "A question?"
    assert history[1].content == "An answer."


def test_chat_returns_502_on_llm_failure(monkeypatch):
    # Deliberately does not use _use_fake_backends: that stubs
    # agents.llm_client.generate wholesale, which would bypass the real
    # retry/fallback logic this test is exercising.
    _use_fake_cache(monkeypatch)
    chat_session._history.clear()

    report_cache.store_result(
        "paper_3",
        WorkingMemory(
            paper_metadata={"paper_id": "paper_3", "title": "Test Paper"},
            final_report="## Overall Assessment\n\nSome assessment.",
        ),
    )
    monkeypatch.setattr("rag.retrieval.retrieve_relevant_chunks", lambda paper_id, query, top_k=None: [])

    import agents.llm_client as llm_client

    monkeypatch.setattr(llm_client, "_call_primary", lambda prompt: (_ for _ in ()).throw(RuntimeError("quota")))
    monkeypatch.setattr(llm_client, "_call_fallback", lambda prompt: (_ for _ in ()).throw(RuntimeError("unreachable")))

    response = client.post("/chat", json={"paper_id": "paper_3", "question": "A question?"})

    assert response.status_code == 502
