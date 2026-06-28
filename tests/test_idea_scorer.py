"""Tests for the Idea Scorer.

The math/ranking/export tests are pure and offline. The end-to-end test hits the live SDK and
auto-skips without auth.
"""

from __future__ import annotations

import anyio
import pytest

from content_engine.agents.idea_scorer import (
    IdeaScorerAgent, compute_composite, effective_weights,
)
from content_engine.agents.idea_scorer_schemas import (
    ALL_ATTRS, AttributeScore, IdeaScoring, ScoringModelOutput,
)
from content_engine.agents.ideation_schemas import IdeaCandidate, Pillar, Source
from content_engine.config import ScoringWeights
from content_engine.llm import LLMError


def _idea(topic: str) -> IdeaCandidate:
    return IdeaCandidate(
        rank=1, pillar=Pillar.MONEY_AND_MARKETS, topic=topic,
        title_options=["A", "B"], hook_angle="hook", rationale="why",
        trend_evidence=[Source(title="t", url="https://example.com")],
    )


def _scoring(index: int, score: int = 3, feasible: bool = True) -> IdeaScoring:
    a = AttributeScore(score=score, rationale="r")
    return IdeaScoring(
        index=index,
        search_demand_now=a, momentum_durability=a, hook_strength=a,
        cross_domain_breadth=a, relatability=a,
        brand_pillar_fit=a, competitive_whitespace=a, audience_quality=a,
        feasible_in_format=feasible, feasibility_note="ok", summary=f"verdict {index}",
    )


# ── math ──────────────────────────────────────────────────────────────────────────────────

def test_effective_weights_sum_to_one():
    eff = effective_weights(ScoringWeights())
    assert abs(sum(eff.values()) - 1.0) < 1e-9
    # DEMAND bucket (0.40) split evenly across its 3 attrs.
    assert abs(eff["search_demand_now"] - 0.40 / 3) < 1e-9
    assert abs(eff["relatability"] - 0.30 / 2) < 1e-9


def test_composite_bounds_and_linearity():
    w = ScoringWeights()
    allfive = {a: 5 for a in ALL_ATTRS}
    allone = {a: 1 for a in ALL_ATTRS}
    allthree = {a: 3 for a in ALL_ATTRS}
    assert compute_composite(allfive, w)[0] == pytest.approx(100.0)
    assert compute_composite(allone, w)[0] == pytest.approx(20.0)
    assert compute_composite(allthree, w)[0] == pytest.approx(60.0)


def test_custom_weights_redistribute():
    # All weight on DEMAND: reach/fit scores must not affect the composite.
    w = ScoringWeights(demand=1.0, reach=0.0, fit_and_edge=0.0)
    scores = {a: 1 for a in ALL_ATTRS}
    for a in ("search_demand_now", "momentum_durability", "hook_strength"):
        scores[a] = 5
    assert compute_composite(scores, w)[0] == pytest.approx(100.0)


# ── ranking + scorecard assembly (offline) ──────────────────────────────────────────────────

def test_ranking_orders_by_composite():
    ideas = [_idea("low"), _idea("high"), _idea("mid")]
    model_out = ScoringModelOutput(scorings=[
        _scoring(0, score=1), _scoring(1, score=5), _scoring(2, score=3),
    ])
    card = IdeaScorerAgent()._build_scorecard(ideas, model_out)
    assert [s.topic for s in card.scored] == ["high", "mid", "low"]
    assert [s.rank for s in card.scored] == [1, 2, 3]
    assert card.scored[0].composite == pytest.approx(100.0)


def test_missing_score_is_skipped():
    ideas = [_idea("a"), _idea("b")]
    model_out = ScoringModelOutput(scorings=[_scoring(0)])  # idea 1 unscored
    card = IdeaScorerAgent()._build_scorecard(ideas, model_out)
    assert len(card.scored) == 1 and card.scored[0].topic == "a"


def test_markdown_export(tmp_path):
    ideas = [_idea("Why Coffee Costs So Much")]
    card = IdeaScorerAgent()._build_scorecard(ideas, ScoringModelOutput(scorings=[_scoring(0, 4)]))
    agent = IdeaScorerAgent()
    out = agent.export_markdown(card, tmp_path / "sc.md")
    text = out.read_text()
    assert out.exists()
    assert "# Idea Scorecard" in text
    assert "| Rank | Comp | Feas |" in text
    assert "SDN" in text and "AUD" in text          # attribute columns present
    assert "Why Coffee Costs So Much" in text


def test_score_empty_raises():
    with pytest.raises(ValueError):
        anyio.run(lambda: IdeaScorerAgent().score([]))


# ── live end-to-end (auto-skip without auth) ────────────────────────────────────────────────

@pytest.mark.slow
def test_score_end_to_end(tmp_path):
    ideas = [
        _idea("Why the 30-year mortgage froze the US housing market"),
        _idea("The hidden economics of why concert tickets cost so much"),
    ]
    agent = IdeaScorerAgent()
    try:
        card = anyio.run(lambda: agent.score(ideas, export_path=tmp_path / "sc.md"))
    except LLMError as e:
        pytest.skip(f"no working Claude auth available: {e}")

    assert len(card.scored) == 2
    assert all(0 <= s.composite <= 100 for s in card.scored)
    assert card.scored[0].rank == 1
    assert (tmp_path / "sc.md").exists()
