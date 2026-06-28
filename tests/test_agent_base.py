"""Tests for the Agent base.

The guard tests are pure/offline (no auth). The end-to-end test is an integration smoke test
that hits the live SDK and auto-skips without working auth.
"""

from __future__ import annotations

import anyio
import pytest
from pydantic import BaseModel

from content_engine.agents.base import (
    Agent, GroundingError, OutputValidationError,
)
from content_engine.llm import LLM, LLMError, LLMResult


class _Out(BaseModel):
    answer: str
    confident: bool


def _write_prompt(tmp_path, name: str, text: str = "Answer with JSON only."):
    (tmp_path / f"{name}.md").write_text(text, encoding="utf-8")
    return tmp_path


# ── offline guard tests ───────────────────────────────────────────────────────────────────

def test_requires_name_and_output_model():
    class NoName(Agent[_Out]):
        output_model = _Out
    with pytest.raises(ValueError):
        NoName()


def test_required_tools_must_be_subset_of_tools():
    class Bad(Agent[_Out]):
        name = "bad"
        output_model = _Out
        tools = ["WebSearch"]
        required_tools = ["WebFetch"]   # not available -> can never be satisfied
    with pytest.raises(ValueError):
        Bad()


def test_grounding_fails_when_required_tool_not_called(tmp_path):
    _write_prompt(tmp_path, "g")

    class Grounded(Agent[_Out]):
        name = "g"
        output_model = _Out
        tools = ["WebSearch"]
        required_tools = ["WebSearch"]

    agent = Grounded(prompts_dir=tmp_path)
    ungrounded = LLMResult(text="x", structured={"answer": "x", "confident": True}, tool_calls={})
    with pytest.raises(GroundingError):
        agent._enforce_grounding(ungrounded)
    # Passes once the tool was actually invoked.
    agent._enforce_grounding(LLMResult(text="x", structured={}, tool_calls={"WebSearch": 1}))


def test_validate_rejects_bad_structured_output(tmp_path):
    _write_prompt(tmp_path, "v")

    class V(Agent[_Out]):
        name = "v"
        output_model = _Out

    agent = V(prompts_dir=tmp_path)
    with pytest.raises(OutputValidationError):
        agent._validate(LLMResult(text="x", structured={"answer": "only"}))  # missing 'confident'


def test_model_resolves_from_config(tmp_path):
    _write_prompt(tmp_path, "m")

    class M(Agent[_Out]):
        name = "m"
        output_model = _Out
        model_key = "ideation"

    assert M(prompts_dir=tmp_path).model() == LLM().settings.models.ideation


# ── live end-to-end smoke (auto-skip without auth) ──────────────────────────────────────────

def test_single_turn_agent_end_to_end(tmp_path):
    from content_engine.config import HAIKU

    _write_prompt(tmp_path, "demo", "You are terse. Reply with JSON only.")

    class Demo(Agent[_Out]):
        name = "demo"
        output_model = _Out
        model_key = "ideation"

    agent = Demo(prompts_dir=tmp_path)
    # Force the cheap model regardless of config for this liveness check.
    agent.model = lambda: HAIKU  # type: ignore[method-assign]

    try:
        out = anyio.run(lambda: agent.run("Capital of France? confident=true if sure."))
    except LLMError as e:
        pytest.skip(f"no working Claude auth available: {e}")

    assert isinstance(out, _Out)
    assert out.answer.strip()
