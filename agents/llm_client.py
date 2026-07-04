"""Shared LLM client used by any agent that needs to call an LLM.

Routing: Gemini (primary) -> retried once -> local Qwen3 via Ollama (fallback).
"""

import httpx

import config


class LLMError(Exception):
    """Raised when both the primary and fallback LLM calls fail."""


def _call_primary(prompt: str) -> str:
    import google.generativeai as genai

    genai.configure(api_key=config.GOOGLE_API_KEY)
    model = genai.GenerativeModel(config.PRIMARY_LLM)
    response = model.generate_content(prompt)
    return response.text


def _call_fallback(prompt: str) -> str:
    # think=False: Qwen3's hybrid thinking mode adds a large reasoning
    # preamble that isn't needed for our structured-output prompts and was
    # blowing past the timeout (~40s vs ~1.5s for the same prompt).
    response = httpx.post(
        f"{config.OLLAMA_BASE_URL}/api/generate",
        json={"model": config.FALLBACK_LLM, "prompt": prompt, "stream": False, "think": False},
        timeout=120,
    )
    response.raise_for_status()
    return response.json()["response"]


def generate(prompt: str) -> str:
    """Generate text for prompt, retrying the primary LLM before falling back, and retrying the fallback too."""
    primary_error: Exception | None = None
    for _ in range(config.LLM_PRIMARY_RETRIES + 1):
        try:
            return _call_primary(prompt)
        except Exception as e:
            primary_error = e

    fallback_error: Exception | None = None
    for _ in range(config.LLM_FALLBACK_RETRIES + 1):
        try:
            return _call_fallback(prompt)
        except Exception as e:
            fallback_error = e

    raise LLMError(
        f"- Gemini (primary) failed: {primary_error}\n- Ollama (fallback) failed: {fallback_error}"
    ) from fallback_error
