import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent.parent))

from agents import llm_client


def test_returns_primary_result_on_success(monkeypatch):
    monkeypatch.setattr(llm_client, "_call_primary", lambda prompt: "primary response")
    monkeypatch.setattr(
        llm_client, "_call_fallback", lambda prompt: (_ for _ in ()).throw(AssertionError("fallback should not run"))
    )

    assert llm_client.generate("prompt") == "primary response"


def test_retries_primary_once_before_fallback(monkeypatch):
    attempts = []

    def flaky_primary(prompt):
        attempts.append(1)
        if len(attempts) < 2:
            raise RuntimeError("transient failure")
        return "primary response after retry"

    monkeypatch.setattr(llm_client, "_call_primary", flaky_primary)
    monkeypatch.setattr(
        llm_client, "_call_fallback", lambda prompt: (_ for _ in ()).throw(AssertionError("fallback should not run"))
    )

    result = llm_client.generate("prompt")

    assert result == "primary response after retry"
    assert len(attempts) == 2  # initial attempt + 1 retry


def test_falls_back_after_primary_exhausts_retries(monkeypatch):
    attempts = []

    def always_fails(prompt):
        attempts.append(1)
        raise RuntimeError("primary down")

    monkeypatch.setattr(llm_client, "_call_primary", always_fails)
    monkeypatch.setattr(llm_client, "_call_fallback", lambda prompt: "fallback response")

    result = llm_client.generate("prompt")

    assert result == "fallback response"
    assert len(attempts) == config_retries_plus_one()


def config_retries_plus_one():
    import config

    return config.LLM_PRIMARY_RETRIES + 1


def test_retries_fallback_once_before_giving_up(monkeypatch):
    monkeypatch.setattr(llm_client, "_call_primary", lambda prompt: (_ for _ in ()).throw(RuntimeError("primary down")))

    attempts = []

    def flaky_fallback(prompt):
        attempts.append(1)
        if len(attempts) < 2:
            raise RuntimeError("transient ollama failure")
        return "fallback response after retry"

    monkeypatch.setattr(llm_client, "_call_fallback", flaky_fallback)

    result = llm_client.generate("prompt")

    assert result == "fallback response after retry"
    assert len(attempts) == 2  # initial attempt + 1 retry


def test_raises_when_both_primary_and_fallback_fail(monkeypatch):
    monkeypatch.setattr(llm_client, "_call_primary", lambda prompt: (_ for _ in ()).throw(RuntimeError("primary down")))
    monkeypatch.setattr(llm_client, "_call_fallback", lambda prompt: (_ for _ in ()).throw(RuntimeError("ollama down")))

    with pytest.raises(llm_client.LLMError) as exc_info:
        llm_client.generate("prompt")

    message = str(exc_info.value)
    assert "Gemini (primary) failed: primary down" in message
    assert "Ollama (fallback) failed: ollama down" in message


def test_fallback_disables_qwen_thinking_mode(monkeypatch):
    captured = {}

    class _FakeResponse:
        def raise_for_status(self):
            pass

        def json(self):
            return {"response": "fallback text"}

    def fake_post(url, json, timeout):
        captured["json"] = json
        return _FakeResponse()

    monkeypatch.setattr(llm_client.httpx, "post", fake_post)

    result = llm_client._call_fallback("prompt")

    assert result == "fallback text"
    assert captured["json"]["think"] is False
