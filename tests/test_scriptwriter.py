"""Tests for the Scriptwriter.

Offline tests cover runtime computation (in code), target-range flagging, the experiment stamp,
and Markdown rendering. The end-to-end test hits the live SDK and auto-skips without auth.
"""

from __future__ import annotations

import anyio
import pytest

from content_engine.agents.research_schemas import (
    ArgumentSpine, CompanyExample, CounterPoint, KeyFact, ResearchBrief, StatCheck,
)
from content_engine.agents.scriptwriter import STYLE_GUIDE, ScriptwriterAgent
from content_engine.agents.scriptwriter_schemas import ScriptBeat, ScriptModelOutput
from content_engine.llm import LLMError


def _beat(role: str, secs: int) -> ScriptBeat:
    return ScriptBeat(role=role, narration="n", retention_purpose="p", visual_cue="v",
                      approx_seconds=secs)


def _model_out(total_secs: int) -> ScriptModelOutput:
    # one hook beat + one payoff beat splitting the total
    return ScriptModelOutput(
        working_title="T", thesis="th", hook="hook text",
        beats=[_beat("hook", 15), _beat("payoff", total_secs - 15)],
        mental_model_payoff="GPT Diffusion Lag", cta="subscribe",
        honesty_handling=["handled the 95% conflation explicitly"],
    )


def _brief() -> ResearchBrief:
    return ResearchBrief(
        idea_topic="AI productivity paradox",
        sharpened_thesis="Pilots fail for organizational, not technical, reasons.",
        mental_model="GPT Diffusion Lag.",
        headline_stat_check=StatCheck(statistic="95% no P&L", primary_source_title="MIT NANDA",
                                      primary_source_url="https://example.org/nanda", verified=True,
                                      what_primary_says="conflates two distinct claims"),
        argument_spine=ArgumentSpine(claim="c", evidence=["e1"], mechanism="m",
                                     counter_argument="cc", implication="i"),
        key_facts=[KeyFact(statement="f", citation_url="https://example.org", source_kind="primary",
                           verified=True)],
        company_examples=[CompanyExample(company="Klarna", takeaway="t",
                                         citation_url="https://example.com")],
        strongest_counterargument=CounterPoint(statement="cc", rebuttal="rb", residual_risk="3-5y"),
        sources=[], caveats=[],
    )


# ── runtime math + target flagging (code, not model) ────────────────────────────────────────

def test_runtime_summed_in_code_and_within_target():
    agent = ScriptwriterAgent()
    script = agent._assemble(_model_out(600), "measured_authority", "exp-1", 8, 14)
    assert script.total_runtime_seconds == 600          # 480..840 -> within
    assert script.within_target is True


def test_runtime_outside_target_flagged():
    agent = ScriptwriterAgent()
    short = agent._assemble(_model_out(120), "measured_authority", "exp-1", 8, 14)
    assert short.within_target is False                 # 120s < 480s


def test_experiment_tag_recorded():
    agent = ScriptwriterAgent()
    script = agent._assemble(_model_out(600), "measured_authority", "exp-1", 8, 14)
    assert script.experiment.experiment_id == "exp-1"
    assert script.experiment.dimension == "script_style"
    assert script.experiment.variant == "measured_authority"
    assert script.style == "measured_authority"


def test_default_style_registered():
    assert "measured_authority" in STYLE_GUIDE


# ── Markdown rendering ──────────────────────────────────────────────────────────────────────

def test_markdown_render(tmp_path):
    agent = ScriptwriterAgent()
    script = agent._assemble(_model_out(600), "measured_authority", "exp-1", 8, 14)
    out = agent.export_markdown(script, tmp_path / "script.md")
    text = out.read_text()
    assert "# Script — T" in text
    assert "**Hook:** hook text" in text
    assert "**Mental-model payoff:** GPT Diffusion Lag" in text
    assert "[hook]" in text and "[payoff]" in text
    assert "Intellectual-honesty handling" in text
    assert "95% conflation" in text


# ── single-turn config (no web) ─────────────────────────────────────────────────────────────

def test_scriptwriter_is_toolless():
    assert ScriptwriterAgent.tools == []
    assert ScriptwriterAgent.required_tools == []


# ── live end-to-end (auto-skip without auth) ────────────────────────────────────────────────

@pytest.mark.slow
def test_scriptwriter_end_to_end(tmp_path):
    agent = ScriptwriterAgent()
    try:
        script = anyio.run(lambda: agent.write(
            _brief(), style="measured_authority", target_length_minutes=(8, 14),
            export_path=tmp_path / "script.md",
        ))
    except LLMError as e:
        pytest.skip(f"no working Claude auth available: {e}")

    assert script.beats and script.beats[0].role == "hook"
    assert script.thesis and script.mental_model_payoff and script.hook
    assert script.total_runtime_seconds == sum(b.approx_seconds for b in script.beats)
    assert script.honesty_handling
    assert (tmp_path / "script.md").exists()
