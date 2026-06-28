"""Tests for the Research agent.

Offline tests cover idea selection, turn-budget derivation, the grounding contract, and Markdown
rendering. The end-to-end test hits the live SDK and auto-skips without auth.
"""

from __future__ import annotations

import anyio
import pytest

from content_engine.agents.ideation_memory import IdeationMemoryStore
from content_engine.agents.ideation_schemas import IdeaCandidate, Pillar, Source
from content_engine.agents.research import ResearchAgent, find_idea
from content_engine.agents.research_schemas import (
    ArgumentSpine, CompanyExample, CounterPoint, KeyFact, ResearchBrief, StatCheck,
    VerificationFlag, VettedSource,
)
from content_engine.llm import LLMError


def _idea(topic: str) -> IdeaCandidate:
    return IdeaCandidate(
        rank=1, pillar=Pillar.ECONOMIC_FUTURE, topic=topic,
        title_options=["A", "B"], hook_angle="hook", rationale="why",
        trend_evidence=[Source(title="t", url="https://example.com")],
    )


def _brief() -> ResearchBrief:
    return ResearchBrief(
        idea_topic="AI productivity paradox",
        sharpened_thesis="Most enterprise AI pilots fail for organizational, not technical, reasons.",
        mental_model="General-purpose technology diffusion lag.",
        headline_stat_check=StatCheck(
            statistic="95% of enterprise AI pilots show zero P&L impact",
            primary_source_title="MIT Project NANDA", primary_source_url="https://example.org/nanda",
            verified=True, what_primary_says="95% of pilots had no measurable P&L effect.",
        ),
        argument_spine=ArgumentSpine(
            claim="Pilots fail on organizational adoption.", evidence=["e1", "e2"],
            mechanism="GPT diffusion requires restructuring.",
            counter_argument="Maybe the tech just isn't ready.", implication="Invest in process, not tools.",
        ),
        key_facts=[KeyFact(statement="95% figure", citation_url="https://example.org/nanda",
                           source_kind="primary", verified=True)],
        company_examples=[CompanyExample(company="Acme", takeaway="reorg beat tooling",
                                         citation_url="https://example.com/acme")],
        strongest_counterargument=CounterPoint(statement="Survivorship bias", rebuttal="Controlled for it",
                                               residual_risk="Sample skew possible"),
        sources=[VettedSource(title="NANDA", url="https://example.org/nanda", kind="primary",
                              credibility="original study"),
                 VettedSource(title="Reporting", url="https://example.com/news", kind="secondary",
                              credibility="reputable outlet")],
        caveats=[VerificationFlag(claim="exact %", issue="sources_conflict", detail="some cite 90%")],
    )


# ── idea selection ──────────────────────────────────────────────────────────────────────────

def test_find_idea_matches_substring(tmp_path):
    store = IdeationMemoryStore(path=tmp_path / "m.json")
    store.add_batch([_idea("The AI productivity paradox in 2026"), _idea("Something else")])
    assert find_idea(store, "ai productivity paradox").topic.startswith("The AI productivity")
    assert find_idea(store, "nonexistent topic") is None


def test_research_from_memory_raises_when_missing(tmp_path):
    store = IdeationMemoryStore(path=tmp_path / "m.json")
    with pytest.raises(ValueError):
        anyio.run(lambda: ResearchAgent().research_from_memory("nope", store=store))


# ── config-driven budget + grounding contract ───────────────────────────────────────────────

def test_turn_budget_derived_from_config():
    agent = ResearchAgent()
    cap = agent.settings.budgets.research_max_searches
    assert agent.max_searches == cap
    assert agent.max_turns == cap * 2 + 8


def test_grounding_requires_websearch():
    assert ResearchAgent.tools == ["WebSearch", "WebFetch"]
    assert ResearchAgent.required_tools == ["WebSearch"]


# ── Markdown rendering (truth/material, no hooks) ────────────────────────────────────────────

def test_markdown_render_has_sections_and_no_script_copy(tmp_path):
    agent = ResearchAgent()
    out = agent.export_markdown(_brief(), tmp_path / "brief.md")
    text = out.read_text()
    for heading in ["# Research Brief", "## Sharpened thesis", "## Reusable mental model",
                    "## Headline statistic", "## Logical argument spine", "## Key facts",
                    "## Concrete company examples", "## Strongest counter-argument & rebuttal",
                    "## Sources", "## Caveats"]:
        assert heading in text
    assert "[primary]" in text and "[secondary]" in text
    assert "sources_conflict" in text          # caveat surfaced


# ── live end-to-end (auto-skip without auth) ────────────────────────────────────────────────

@pytest.mark.slow
def test_research_end_to_end(tmp_path):
    agent = ResearchAgent()
    idea = _idea("Why concert ticket prices keep rising: the economics of live events")
    try:
        brief = anyio.run(lambda: agent.research(idea, export_path=tmp_path / "brief.md"))
    except LLMError as e:
        pytest.skip(f"no working Claude auth available: {e}")

    assert brief.sharpened_thesis and brief.argument_spine.mechanism
    assert brief.sources and brief.key_facts
    assert agent.last_result.tool_calls.get("WebSearch", 0) >= 1   # grounded
    assert (tmp_path / "brief.md").exists()
