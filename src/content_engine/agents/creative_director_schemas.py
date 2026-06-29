"""Schemas for the Creative Director's output — a BrandBible.

Every element carries explicit REASONING (a `why`/`rationale`), because a creative director
defends choices with evidence, not vibes. The bible holds: a grounded competitive landscape,
2-3 distinct brand directions, a consistency system (constant tokens vs. scene-level variables),
and the director's own recommendation.
"""

from __future__ import annotations

from pydantic import BaseModel, Field, model_validator


class ColorSwatch(BaseModel):
    hex: str = Field(description="hex code like #1A2B3C")
    name: str
    role: str = Field(description="e.g. primary, accent, background, text, highlight")
    why: str = Field(description="why this color, tied to audience/niche/emotion")


class Typography(BaseModel):
    headline_font: str = Field(description="free/Google font for headlines")
    body_font: str = Field(description="free/Google font for body/captions")
    why: str


class MotionLanguage(BaseModel):
    pacing: str = Field(description="overall rhythm/tempo of motion")
    easing: str = Field(description="easing character, e.g. snappy ease-out vs. smooth")
    signature_motifs: list[str] = Field(description="recurring motion signatures")
    why: str


class CompetitorContrast(BaseModel):
    competitor: str
    what_they_do: str = Field(description="their visual signature (cited/observed)")
    how_we_differ: str


class Differentiation(BaseModel):
    statement: str = Field(description="how this direction stands apart while staying credible")
    contrasts: list[CompetitorContrast]


class BrandDirection(BaseModel):
    name: str = Field(description="proposed channel name")
    name_rationale: str
    palette: list[ColorSwatch]
    palette_rationale: str
    typography: Typography
    motion: MotionLanguage
    differentiation: Differentiation
    fit: str = Field(description="why it suits THIS audience and content")
    emotional_promise_onscreen: list[str] = Field(
        description="the 'excited + I learned something useful' promise as concrete on-screen choices"
    )
    remotion_notes: list[str] = Field(
        description="how this direction maps to Remotion components for Production"
    )


class ConsistencySystem(BaseModel):
    """What stays constant (the brand) vs. what may vary per video (scene-level styles)."""

    constant_tokens: list[str] = Field(description="brand tokens fixed across every video")
    variable_styles: list[str] = Field(description="scene-level styles a video may shift")
    rationale: str = Field(description="why this split keeps the brand intact while allowing variety")


class CompetitiveSource(BaseModel):
    title: str
    url: str
    takeaway: str = Field(description="what this source establishes for our decisions")


class CompetitiveLandscape(BaseModel):
    summary: str = Field(description="grounded synthesis of the landscape + best practices + anti-patterns")
    sources: list[CompetitiveSource]


class Recommendation(BaseModel):
    direction_name: str = Field(description="which proposed direction the director recommends")
    rationale: str = Field(description="a defensible point of view — why this one wins")
    tradeoffs: str | None = Field(default=None, description="honest tradeoffs of the pick")


class BrandBible(BaseModel):
    competitive_landscape: CompetitiveLandscape
    directions: list[BrandDirection] = Field(description="2-3 distinct, grounded directions")
    consistency_system: ConsistencySystem
    recommendation: Recommendation
    # The LOCKED/active direction (a human decision). Downstream Packaging/Production read this.
    # None => not yet locked; falls back to the director's recommendation.
    active_direction: str | None = None
    notes: str | None = None

    @model_validator(mode="after")
    def _active_must_be_known(self) -> "BrandBible":
        if self.active_direction is not None:
            names = {d.name for d in self.directions}
            if self.active_direction not in names:
                raise ValueError(
                    f"active_direction {self.active_direction!r} is not one of {sorted(names)}"
                )
        return self

    def selected_direction(self) -> BrandDirection:
        """The active direction object — the locked one, else the recommended one."""
        target = self.active_direction or self.recommendation.direction_name
        for d in self.directions:
            if d.name == target:
                return d
        raise ValueError(f"no direction named {target!r} in the bible")
