"""Schemas for the Idea Scorer.

Two layers, deliberately separated:
  - what the MODEL returns: per-attribute 1-5 scores + evidence rationale + a feasibility flag.
  - what CODE computes: weighted bucket subtotals, the 0-100 composite, and the ranking.

Keeping the math out of the model (it only judges attributes) makes the composite transparent
and auditable — see compute in idea_scorer.py.
"""

from __future__ import annotations

from pydantic import BaseModel, Field

# Canonical attribute structure (single source of truth for schema, math, and the prompt).
DEMAND_ATTRS = ("search_demand_now", "momentum_durability", "hook_strength")
REACH_ATTRS = ("cross_domain_breadth", "relatability")
FIT_EDGE_ATTRS = ("brand_pillar_fit", "competitive_whitespace", "audience_quality")
ALL_ATTRS = DEMAND_ATTRS + REACH_ATTRS + FIT_EDGE_ATTRS

# Short labels for the human-readable Markdown table header.
ATTR_ABBREV = {
    "search_demand_now": "SDN",
    "momentum_durability": "MOM",
    "hook_strength": "HOOK",
    "cross_domain_breadth": "XDB",
    "relatability": "REL",
    "brand_pillar_fit": "FIT",
    "competitive_whitespace": "WHT",
    "audience_quality": "AUD",
}


class AttributeScore(BaseModel):
    score: int = Field(ge=1, le=5, description="1 (weak) to 5 (excellent)")
    rationale: str = Field(description="short, evidence-based justification from the idea content")


class IdeaScoring(BaseModel):
    """The model's raw judgment for ONE idea (no composite — code computes that)."""

    index: int = Field(description="0-based index of the input idea this scores")
    # DEMAND
    search_demand_now: AttributeScore
    momentum_durability: AttributeScore
    hook_strength: AttributeScore
    # REACH
    cross_domain_breadth: AttributeScore
    relatability: AttributeScore
    # FIT_AND_EDGE
    brand_pillar_fit: AttributeScore
    competitive_whitespace: AttributeScore
    audience_quality: AttributeScore
    # Feasibility is a FLAG, not a weighted score (can we produce it well, animated, on a budget).
    feasible_in_format: bool
    feasibility_note: str = Field(description="one line on production feasibility")
    # One-line overall verdict, used as the 'why' column in the scorecard.
    summary: str = Field(description="one-line overall verdict")


class ScoringModelOutput(BaseModel):
    """The Idea Scorer agent's validated output: one IdeaScoring per input idea."""

    scorings: list[IdeaScoring]


# ── Code-computed layer ─────────────────────────────────────────────────────────────────────

class ScoredIdea(BaseModel):
    """One idea after code applies the weights: subtotals, composite, rank."""

    rank: int
    index: int
    topic: str
    pillar: str
    composite: float = Field(description="0-100, percent-of-max weighted score")
    bucket_demand: float = Field(description="0-100 within DEMAND")
    bucket_reach: float = Field(description="0-100 within REACH")
    bucket_fit_edge: float = Field(description="0-100 within FIT_AND_EDGE")
    attributes: dict[str, AttributeScore]
    feasible: bool
    feasibility_note: str
    why: str


class Scorecard(BaseModel):
    """Full ranked scorecard for a set of ideas."""

    scored: list[ScoredIdea]   # ranked, best composite first
    weights_used: dict[str, float]
