import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from agents.chatbot_agent import ChatbotAgent
from agents.report_agent import SECTION_SEPARATOR
from schemas.chat import ChatMessage


def _report(overall_assessment="### Verdict\n\nThe evidence is weak overall."):
    return SECTION_SEPARATOR.join(
        [
            "## Executive Summary\n\nThis paper claims a 12% accuracy improvement.",
            "## Main Claims\n\n- claim_1",
            f"## Overall Assessment\n\n{overall_assessment}",
        ]
    )


def test_answer_grounds_prompt_in_retrieved_chunks_and_overall_assessment(monkeypatch):
    captured_prompt = {}

    def _fake_retrieve(paper_id, query_text, top_k=None):
        assert paper_id == "paper_1"
        assert query_text == "Why is the evidence weak?"
        return [{"text": "Results show 91.2% accuracy", "section": "results", "similarity": 0.9}]

    def _fake_generate(prompt):
        captured_prompt["value"] = prompt
        return "Because the sample size was small."

    monkeypatch.setattr("agents.chatbot_agent.retrieval.retrieve_relevant_chunks", _fake_retrieve)
    monkeypatch.setattr("agents.chatbot_agent.llm_client.generate", _fake_generate)

    agent = ChatbotAgent()
    answer = agent.answer_question("paper_1", "Why is the evidence weak?", _report(), [])

    assert answer.answer == "Because the sample size was small."
    assert answer.sources == ["Results show 91.2% accuracy"]
    assert "Results show 91.2% accuracy" in captured_prompt["value"]
    assert "The evidence is weak overall." in captured_prompt["value"]
    assert "Why is the evidence weak?" in captured_prompt["value"]


def test_chat_history_is_included_in_prompt(monkeypatch):
    captured_prompt = {}

    monkeypatch.setattr("agents.chatbot_agent.retrieval.retrieve_relevant_chunks", lambda *a, **k: [])
    monkeypatch.setattr(
        "agents.chatbot_agent.llm_client.generate", lambda prompt: captured_prompt.setdefault("value", prompt) or "ok"
    )

    history = [ChatMessage(role="user", content="What is the paper about?")]
    agent = ChatbotAgent()
    agent.answer_question("paper_1", "And the baseline?", _report(), history)

    assert "user: What is the paper about?" in captured_prompt["value"]


def test_no_retrieved_chunks_yields_empty_sources(monkeypatch):
    monkeypatch.setattr("agents.chatbot_agent.retrieval.retrieve_relevant_chunks", lambda *a, **k: [])
    monkeypatch.setattr("agents.chatbot_agent.llm_client.generate", lambda prompt: "answer")

    agent = ChatbotAgent()
    answer = agent.answer_question("paper_1", "question", _report(), [])

    assert answer.sources == []


def test_missing_overall_assessment_section_falls_back_gracefully(monkeypatch):
    captured_prompt = {}

    monkeypatch.setattr("agents.chatbot_agent.retrieval.retrieve_relevant_chunks", lambda *a, **k: [])
    monkeypatch.setattr(
        "agents.chatbot_agent.llm_client.generate", lambda prompt: captured_prompt.setdefault("value", prompt) or "ok"
    )

    report_without_assessment = "## Executive Summary\n\nJust a summary."
    agent = ChatbotAgent()
    agent.answer_question("paper_1", "question", report_without_assessment, [])

    assert "No overall assessment available." in captured_prompt["value"]
