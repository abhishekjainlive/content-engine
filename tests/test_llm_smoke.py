"""Smoke test: one real single-turn call through the shared LLM wrapper.

This is an integration test — it hits the live Claude Agent SDK and therefore needs working
auth (an ANTHROPIC_API_KEY, a CLAUDE_CODE_OAUTH_TOKEN, or a Claude Code subscription login).
It is skipped automatically if the SDK can't find any credentials, so the unit suite stays green
in environments without auth (e.g. CI without secrets).

Run explicitly:  pytest tests/test_llm_smoke.py -s
"""

from __future__ import annotations

import pytest

from content_engine.config import HAIKU
from content_engine.llm import LLM, LLMError


def test_single_turn_completion() -> None:
    llm = LLM()

    prompt = "Reply with exactly the word: pong"
    try:
        # Use the cheapest model — this is a liveness check, not a quality check.
        out = llm.complete(prompt=prompt, model=HAIKU, stage="smoke")
    except LLMError as e:
        pytest.skip(f"no working Claude auth available, skipping live smoke test: {e}")

    assert isinstance(out, str)
    assert out.strip(), "expected non-empty text from the model"
    assert "pong" in out.lower(), f"expected 'pong' in response, got: {out!r}"
