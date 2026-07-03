import json
import sys
from pathlib import Path

import chromadb
import fitz
from fastapi.testclient import TestClient

sys.path.insert(0, str(Path(__file__).parent.parent))

import memory.long_term_memory as long_term_memory
import rag.retrieval as retrieval
from app.backend.main import app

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


def _use_fake_backends(monkeypatch):
    retrieval_client = chromadb.EphemeralClient(settings=chromadb.config.Settings(allow_reset=True))
    retrieval_client.reset()
    monkeypatch.setattr(retrieval, "_get_client", lambda: retrieval_client)
    monkeypatch.setattr(retrieval, "embed_texts", _fake_embed)

    memory_client = chromadb.EphemeralClient(settings=chromadb.config.Settings(allow_reset=True))
    memory_client.reset()
    monkeypatch.setattr(long_term_memory, "_get_client", lambda: memory_client)
    monkeypatch.setattr(long_term_memory, "embed_texts", _fake_embed)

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
