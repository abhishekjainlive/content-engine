"""Schemas for the Scriptwriter — a thesis-first video script as LABELED BEATS.

Two layers (same discipline as the scorer): the MODEL writes the creative content (beats, hook,
payoff, honesty handling); CODE stamps the metadata (style, experiment tag, target length) and
computes the total runtime from the beats — so runtime is auditable, not model-asserted.
"""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field

# What job a beat does in the script's structure.
BeatRole = Literal["hook", "setup", "turn", "re_hook", "evidence", "payoff", "cta"]


class ScriptBeat(BaseModel):
    role: BeatRole
    narration: str = Field(description="spoken narration — written for the ear")
    retention_purpose: str = Field(description="the specific job this beat does to hold attention")
    visual_cue: str = Field(description="light hand-off to Production — not full art direction")
    approx_seconds: int = Field(ge=1, description="estimated spoken duration of this beat")


class ScriptModelOutput(BaseModel):
    """The creative content the model produces (metadata + runtime are added in code)."""

    working_title: str
    thesis: str = Field(description="the one sharp thesis, stated early and reinforced")
    hook: str = Field(description="the first ~15s hook, called out explicitly")
    beats: list[ScriptBeat]
    mental_model_payoff: str = Field(description="the reusable mental model the viewer carries out")
    cta: str
    honesty_handling: list[str] = Field(
        description="how each contested/uncertain point from the brief was handled honestly in-script"
    )


class ExperimentTag(BaseModel):
    """Experimentation register seam — records which creative variant produced this script.

    v1 just stamps the run; a future register will tie variant -> performance for A/B learning.
    """

    experiment_id: str = Field(description="e.g. 'exp-1'")
    dimension: str = "script_style"
    variant: str = Field(description="the style variant used, e.g. 'measured_authority'")
    note: str | None = None


class Script(BaseModel):
    """The final validated script: model content + code-stamped metadata + computed runtime."""

    working_title: str
    thesis: str
    style: str
    experiment: ExperimentTag
    target_minutes_min: int
    target_minutes_max: int
    hook: str
    beats: list[ScriptBeat]
    mental_model_payoff: str
    cta: str
    honesty_handling: list[str]
    total_runtime_seconds: int = Field(description="sum of beat durations, computed in code")
    within_target: bool = Field(description="does the runtime fall within the target range")
