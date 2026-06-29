"""Tests for the Creative Director.

Offline tests cover the config-capped budget, the grounding contract + per-call override, and
Markdown rendering. The end-to-end test hits the live SDK and auto-skips without auth.
"""

from __future__ import annotations

import anyio
import pytest

from content_engine.agents.creative_director import CreativeDirectorAgent
from content_engine.agents.creative_director_schemas import (
    BrandBible, BrandDirection, ColorSwatch, CompetitiveLandscape, CompetitiveSource,
    CompetitorContrast, ConsistencySystem, Differentiation, MotionLanguage, Recommendation,
    Typography,
)
from content_engine.llm import LLMError, LLMResult


def _direction(name: str) -> BrandDirection:
    return BrandDirection(
        name=name, name_rationale="r",
        palette=[ColorSwatch(hex="#0A2540", name="Ink", role="primary", why="authority"),
                 ColorSwatch(hex="#E8C547", name="Brass", role="accent", why="premium pop")],
        palette_rationale="navy authority + brass insight",
        typography=Typography(headline_font="Inter Tight", body_font="Inter", why="clean, credible"),
        motion=MotionLanguage(pacing="measured", easing="ease-out", signature_motifs=["data wipes"],
                              why="calm authority"),
        differentiation=Differentiation(
            statement="cleaner and more analytical than the field",
            contrasts=[CompetitorContrast(competitor="Kurzgesagt", what_they_do="playful flat illustration",
                                          how_we_differ="restrained, finance-credible")]),
        fit="suits ambitious professionals",
        emotional_promise_onscreen=["a clean reveal of the key number"],
        remotion_notes=["<NumberReveal/> component for stat beats"],
    )


def _bible() -> BrandBible:
    return BrandBible(
        competitive_landscape=CompetitiveLandscape(
            summary="The field splits into playful-explainer and dense-finance.",
            sources=[CompetitiveSource(title="Kurzgesagt", url="https://youtube.com/kurzgesagt",
                                       takeaway="flat illustration sets the explainer norm")]),
        directions=[_direction("Ledger"), _direction("The Mechanism")],
        consistency_system=ConsistencySystem(
            constant_tokens=["logo", "primary navy #0A2540", "headline font"],
            variable_styles=["per-video accent color", "illustration motif"],
            rationale="fixed identity, flexible scenes"),
        recommendation=Recommendation(direction_name="The Mechanism",
                                      rationale="sharpest fit for the systems-thinking promise",
                                      tradeoffs="less warm than Ledger"),
    )


# ── config-capped budget + grounding contract ───────────────────────────────────────────────

def test_budget_capped_from_config():
    agent = CreativeDirectorAgent()
    cap = agent.settings.budgets.creative_director_max_searches
    assert agent.max_searches == cap
    assert agent.max_turns == cap * 2 + 6


def test_grounding_contract():
    assert CreativeDirectorAgent.tools == ["WebSearch", "WebFetch"]
    assert CreativeDirectorAgent.required_tools == ["WebSearch"]


def test_grounding_override_allows_skipping_for_refine():
    agent = CreativeDirectorAgent()
    ungrounded = LLMResult(text=None, structured={}, tool_calls={})
    # Default: WebSearch required -> raises.
    from content_engine.agents.base import GroundingError
    with pytest.raises(GroundingError):
        agent._enforce_grounding(ungrounded)
    # Override (what refine uses): no requirement -> passes.
    agent._enforce_grounding(ungrounded, required_tools=[])


# ── Markdown rendering ──────────────────────────────────────────────────────────────────────

def test_markdown_render(tmp_path):
    agent = CreativeDirectorAgent()
    out = agent.export_markdown(_bible(), tmp_path / "bb.md")
    text = out.read_text()
    assert "# Brand Bible" in text
    assert "## Competitive landscape & rationale" in text
    assert "Direction 1: Ledger" in text and "Direction 2: The Mechanism" in text
    assert "`#0A2540`" in text                       # hex rendered
    assert "vs Kurzgesagt" in text                   # named competitor contrast
    assert "## Consistency system" in text
    assert "## Recommendation" in text and "The Mechanism" in text
    assert "Remotion mapping" in text


def test_bible_requires_directions():
    b = _bible()
    assert 2 <= len(b.directions) <= 3
    assert b.recommendation.direction_name in {d.name for d in b.directions}


# ── active / locked direction ───────────────────────────────────────────────────────────────

def test_selected_direction_falls_back_to_recommendation():
    b = _bible()                                  # active_direction = None
    assert b.active_direction is None
    assert b.selected_direction().name == b.recommendation.direction_name   # "The Mechanism"


def test_selected_direction_uses_locked_when_set():
    b = _bible()
    b.active_direction = "Ledger"                  # lock a non-recommended direction
    assert b.selected_direction().name == "Ledger"


def test_active_direction_must_be_known():
    import pytest as _pytest
    data = _bible().model_dump()
    data["active_direction"] = "Nonexistent"
    with _pytest.raises(ValueError):
        BrandBible.model_validate(data)


def test_locked_direction_marked_in_markdown(tmp_path):
    b = _bible()
    b.active_direction = "Ledger"
    out = CreativeDirectorAgent().export_markdown(b, tmp_path / "bb.md")
    text = out.read_text()
    assert "Active direction (LOCKED): Ledger" in text
    assert "Direction 1: Ledger  ✅ ACTIVE" in text
    assert "The Mechanism" in text                 # alternatives still documented


def test_load_brand_bible_roundtrip(tmp_path):
    from content_engine.agents.creative_director import load_brand_bible
    b = _bible()
    b.active_direction = "Ledger"
    p = tmp_path / "brand_bible.json"
    p.write_text(b.model_dump_json(), encoding="utf-8")
    loaded = load_brand_bible(p)
    assert loaded.active_direction == "Ledger"
    assert loaded.selected_direction().name == "Ledger"


# ── live end-to-end (auto-skip without auth) ────────────────────────────────────────────────

@pytest.mark.slow
def test_develop_end_to_end(tmp_path):
    agent = CreativeDirectorAgent()
    try:
        bible = anyio.run(lambda: agent.develop(export_path=tmp_path / "bb.md"))
    except LLMError as e:
        pytest.skip(f"no working Claude auth available: {e}")

    assert 2 <= len(bible.directions) <= 3
    assert all(d.palette and d.differentiation.contrasts for d in bible.directions)
    assert bible.competitive_landscape.sources
    assert bible.recommendation.direction_name
    assert agent.last_result.tool_calls.get("WebSearch", 0) >= 1   # grounded
    assert (tmp_path / "bb.md").exists()
