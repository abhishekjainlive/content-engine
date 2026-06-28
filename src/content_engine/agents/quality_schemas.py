"""Schemas for the Quality evaluator.

Two layers (same discipline as the scorer): the MODEL judges each dimension 1-5 with a QUOTED
justification (cite the actual beat/line — no black-box numbers) and proposes actionable revision
notes; CODE computes the weighted composite and the pass/fail against the configured threshold.
"""

from __future__ import annotations

from pydantic import BaseModel, Field

# Eight dimensions: §7.1-7.5 of STRATEGY (the quality bar) + engagement/honesty/voice.
DIMENSIONS = (
    "thesis", "mental_model", "accuracy_sourcing", "hook", "net_new",
    "retention_structure", "intellectual_honesty", "voice_fit",
)

DIM_ABBREV = {
    "thesis": "THES", "mental_model": "MODEL", "accuracy_sourcing": "ACC", "hook": "HOOK",
    "net_new": "NEW", "retention_structure": "RET", "intellectual_honesty": "HON", "voice_fit": "VOICE",
}


class DimensionScore(BaseModel):
    score: int = Field(ge=1, le=5)
    quoted_evidence: str = Field(description="the actual beat/line quoted from the script that justifies the score")
    rationale: str = Field(description="why this score, referencing the quoted evidence")


class RevisionNote(BaseModel):
    beat_ref: str = Field(description="which beat(s) to change, e.g. 'beat 4 (setup)'")
    issue: str = Field(description="what is wrong, specifically")
    fix: str = Field(description="the concrete change to make")


class QualityModelOutput(BaseModel):
    """The evaluator's raw judgment (composite + pass/fail are computed in code)."""

    thesis: DimensionScore
    mental_model: DimensionScore
    accuracy_sourcing: DimensionScore
    hook: DimensionScore
    net_new: DimensionScore
    retention_structure: DimensionScore
    intellectual_honesty: DimensionScore
    voice_fit: DimensionScore
    revision_notes: list[RevisionNote] = Field(
        default_factory=list, description="specific, actionable fixes — required when weak, else may be empty"
    )
    overall_comment: str


class QualityReport(BaseModel):
    """Final report: model judgment + code-computed composite and pass/fail."""

    dimensions: dict[str, DimensionScore]
    composite: float = Field(description="0-100 weighted percent-of-max")
    threshold: float
    passed: bool
    weights_used: dict[str, float]
    revision_notes: list[RevisionNote]
    overall_comment: str
