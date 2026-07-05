import sys
from pathlib import Path

import httpx
from streamlit.testing.v1 import AppTest

sys.path.insert(0, str(Path(__file__).parent.parent))

from agents.report_agent import SECTION_SEPARATOR

APP_PATH = str(Path(__file__).parent.parent / "app" / "frontend" / "streamlit_app.py")


class _FakeResponse:
    def __init__(self, status_code, payload):
        self.status_code = status_code
        self._payload = payload
        self.text = str(payload)

    def json(self):
        return self._payload


def _successful_payload():
    return {
        "paper_metadata": {"paper_id": "paper_1", "title": "Test Paper"},
        "sections": {"results": "text"},
        "claims": [
            {"id": "claim_1", "text": "Our model improves accuracy", "section": "results", "claim_type": "performance"}
        ],
        "evidence": [],
        "limitations": [],
        "questions": [],
        "similar_papers": [{"paper_id": "paper_2", "title": "Related Paper", "similarity_score": 0.8}],
        "final_report": SECTION_SEPARATOR.join(
            [
                "## Executive Summary\n\nSummary text.",
                "## Main Claims\n\n- claim_1",
            ]
        ),
    }


def _upload_and_run(at):
    at.file_uploader[0].set_value(("paper.pdf", b"fake pdf bytes", "application/pdf"))
    at.run()


def test_page_loads_with_title_and_no_button_before_upload():
    at = AppTest.from_file(APP_PATH)
    at.run()

    assert at.title[0].value == "AI Research Paper Skeptic Agent"
    assert len(at.button) == 0


def test_page_injects_report_styling():
    at = AppTest.from_file(APP_PATH)
    at.run()

    style_blocks = [m.value for m in at.markdown if "<style>" in m.value]
    assert style_blocks
    assert "font-family" in style_blocks[0]
    assert "border-left" in style_blocks[0]  # section heading highlight
    assert "prefers-color-scheme: dark" in style_blocks[0]


def test_button_appears_after_file_upload():
    at = AppTest.from_file(APP_PATH)
    at.run()
    _upload_and_run(at)

    assert len(at.button) == 1


def test_successful_analysis_renders_report(monkeypatch):
    monkeypatch.setattr(httpx, "post", lambda *a, **k: _FakeResponse(200, _successful_payload()))

    at = AppTest.from_file(APP_PATH)
    at.run()
    _upload_and_run(at)
    at.button[0].click().run()

    assert len(at.exception) == 0
    assert any("Summary text." in m.value for m in at.markdown)


def test_report_is_split_into_per_section_expanders(monkeypatch):
    monkeypatch.setattr(httpx, "post", lambda *a, **k: _FakeResponse(200, _successful_payload()))

    at = AppTest.from_file(APP_PATH)
    at.run()
    _upload_and_run(at)
    at.button[0].click().run()

    labels = [e.label for e in at.expander]
    assert "Executive Summary" in labels
    assert "Main Claims" in labels


def test_download_pdf_button_is_offered(monkeypatch):
    monkeypatch.setattr(httpx, "post", lambda *a, **k: _FakeResponse(200, _successful_payload()))

    at = AppTest.from_file(APP_PATH)
    at.run()
    _upload_and_run(at)
    at.button[0].click().run()

    download_buttons = at.get("download_button")
    assert len(download_buttons) == 1
    assert download_buttons[0].proto.label == "Download Full Report as PDF"


def test_similar_papers_shown_in_expander(monkeypatch):
    monkeypatch.setattr(httpx, "post", lambda *a, **k: _FakeResponse(200, _successful_payload()))

    at = AppTest.from_file(APP_PATH)
    at.run()
    _upload_and_run(at)
    at.button[0].click().run()

    assert any("Related Paper" in m.value for m in at.markdown)


def test_no_similar_papers_shows_placeholder(monkeypatch):
    payload = _successful_payload()
    payload["similar_papers"] = []
    monkeypatch.setattr(httpx, "post", lambda *a, **k: _FakeResponse(200, payload))

    at = AppTest.from_file(APP_PATH)
    at.run()
    _upload_and_run(at)
    at.button[0].click().run()

    assert any("No similar papers found" in m.value for m in at.markdown)


def test_backend_error_shows_error_message(monkeypatch):
    monkeypatch.setattr(
        httpx,
        "post",
        lambda *a, **k: _FakeResponse(422, {"detail": "No recognizable sections found in this PDF."}),
    )

    at = AppTest.from_file(APP_PATH)
    at.run()
    _upload_and_run(at)
    at.button[0].click().run()

    assert len(at.error) == 1
    assert "No recognizable sections" in at.error[0].value


def test_request_error_shows_connection_error(monkeypatch):
    def _raise(*a, **k):
        raise httpx.RequestError("connection refused")

    monkeypatch.setattr(httpx, "post", _raise)

    at = AppTest.from_file(APP_PATH)
    at.run()
    _upload_and_run(at)
    at.button[0].click().run()

    assert len(at.error) == 1
    assert "Could not reach the backend" in at.error[0].value


def test_chat_expander_appears_after_analysis(monkeypatch):
    monkeypatch.setattr(httpx, "post", lambda *a, **k: _FakeResponse(200, _successful_payload()))

    at = AppTest.from_file(APP_PATH)
    at.run()
    _upload_and_run(at)
    at.button[0].click().run()

    labels = [e.label for e in at.expander]
    assert "Ask about this paper" in labels


def test_asking_a_question_renders_the_answer(monkeypatch):
    def _fake_post(url, *args, **kwargs):
        if url.endswith("/analyze"):
            return _FakeResponse(200, _successful_payload())
        return _FakeResponse(200, {"answer": "The baseline was a linear model.", "sources": []})

    monkeypatch.setattr(httpx, "post", _fake_post)

    at = AppTest.from_file(APP_PATH)
    at.run()
    _upload_and_run(at)
    at.button[0].click().run()

    at.text_input[0].set_value("What was the baseline?").run()
    at.button(key="chat_submit_paper_1").click().run()

    assert len(at.exception) == 0
    assert any("The baseline was a linear model." in m.value for m in at.markdown)


def test_chat_backend_error_shows_error_message(monkeypatch):
    def _fake_post(url, *args, **kwargs):
        if url.endswith("/analyze"):
            return _FakeResponse(200, _successful_payload())
        return _FakeResponse(404, {"detail": "Paper not yet analyzed."})

    monkeypatch.setattr(httpx, "post", _fake_post)

    at = AppTest.from_file(APP_PATH)
    at.run()
    _upload_and_run(at)
    at.button[0].click().run()

    at.text_input[0].set_value("What was the baseline?").run()
    at.button(key="chat_submit_paper_1").click().run()

    assert len(at.error) == 1
    assert "Paper not yet analyzed" in at.error[0].value
