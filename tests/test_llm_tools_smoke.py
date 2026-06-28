"""Smoke test: one real tool-using, structured-output call through arun().

Integration test — hits the live Claude Agent SDK and needs working auth (ANTHROPIC_API_KEY,
CLAUDE_CODE_OAUTH_TOKEN, or a Claude Code subscription login). Auto-skips when no auth is
available so the suite stays green in credential-less environments (e.g. CI without secrets).

It exercises three things at once, per the step-0 findings:
  - tool confinement via `tools=` (only WebSearch/WebFetch available),
  - structured output (validated JSON returned on LLMResult.structured),
  - the tool_calls counter actually recording that WebSearch fired (grounding evidence).

Run explicitly:  pytest tests/test_llm_tools_smoke.py -s
"""

from __future__ import annotations

import anyio
import pytest

from content_engine.config import HAIKU
from content_engine.llm import LLM, LLMError

SCHEMA = {
    "type": "object",
    "properties": {
        "headline": {"type": "string"},
        "url": {"type": "string"},
    },
    "required": ["headline", "url"],
    "additionalProperties": False,
}


def test_tool_use_with_structured_output() -> None:
    llm = LLM()

    prompt = (
        "Find one recent (2026) headline about the YouTube creator economy. "
        "You MUST call the WebSearch tool before answering, then return the headline and its URL."
    )
    try:
        result = anyio.run(
            lambda: llm.arun(
                prompt=prompt,
                model=HAIKU,
                stage="tools-smoke",
                tools=["WebSearch", "WebFetch"],
                max_turns=6,
                output_schema=SCHEMA,
            )
        )
    except LLMError as e:
        pytest.skip(f"no working Claude auth available, skipping live tool smoke test: {e}")

    # Structured output came back validated against the schema.
    assert isinstance(result.structured, dict)
    assert result.structured.get("headline"), "expected a headline in structured output"
    assert result.structured.get("url"), "expected a url in structured output"

    # Grounding evidence: the research tool actually fired (not answered from memory).
    assert result.tool_calls.get("WebSearch", 0) >= 1, (
        f"expected WebSearch to be called at least once, got tool_calls={result.tool_calls}"
    )
