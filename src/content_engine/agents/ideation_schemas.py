"""Ideation output schema — the validated contract for a ranked idea queue.

Steered by docs/STRATEGY.md: the four content pillars (§4) and the quality bar (§7). Each idea
must carry a thesis-shaped topic, high-CTR titles, a hard hook, a rationale, and real sourced
trend evidence — never a fact dump (STRATEGY §2).
"""

from __future__ import annotations

from enum import Enum

from pydantic import BaseModel, Field


class Pillar(str, Enum):
    """The four rotating content pillars (STRATEGY.md §4)."""

    HIDDEN_ECONOMICS = "hidden_economics"               # hidden economics of everyday things
    MONEY_AND_MARKETS = "money_and_markets"             # how money & markets actually work
    WHY_COMPANIES_WIN_OR_LOSE = "why_companies_win_or_lose"  # strategy via a framework
    ECONOMIC_FUTURE = "economic_future"                 # AI, tech, energy, demographics


class Source(BaseModel):
    """A piece of supporting trend/competitor evidence found via research."""

    title: str
    url: str
    note: str | None = Field(default=None, description="why this supports the idea")


class IdeaCandidate(BaseModel):
    """One ranked video idea."""

    rank: int = Field(description="1 = top of the queue")
    pillar: Pillar
    topic: str = Field(description="the thesis-shaped subject of the video")
    title_options: list[str] = Field(
        min_length=2, max_length=3, description="2-3 high-CTR title options"
    )
    hook_angle: str = Field(description="the 15-second hook approach")
    rationale: str = Field(description="why this will work for our audience and the quality bar")
    trend_evidence: list[Source] = Field(
        min_length=1, description="sourced evidence it is trending or likely to trend"
    )
    score: float | None = Field(default=None, description="optional ranking score 0-1")

    # ── SEAM: analytics/performance input — unused in v1 (see STRATEGY §9). ──
    predicted_performance: dict | None = None


class IdeaBatch(BaseModel):
    """A ranked queue of ideas produced by one Ideation run."""

    ideas: list[IdeaCandidate]
    notes: str | None = Field(default=None, description="optional context about this batch")
