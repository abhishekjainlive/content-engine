"""Visual Director — assigns each beat a visual TREATMENT from its visual_cue.

v1 is a deterministic keyword classifier (transparent, testable, free): it maps each beat's
`visual_cue` to one of five treatments and derives a stock-search query. This is the seam; a
future LLM Visual Director (an agent like the others, reading visual_cue + the Brand Bible) can
replace `classify_beat` for richer, art-directed assignments without changing the interface.

Treatments:
  - motion_graphic : brand schematic/type/diagram (FrameworkBuilder, cards, NumberRoll) — default
  - chart          : data viz (Chart) when the cue is a meter/graph/number
  - b_roll         : real motion footage graded to brand, under the graphics (cue implies action)
  - photo          : a still photo composited under graphics (cue implies a specific object/person)
  - illustration   : AI/vector illustration (cue implies a metaphor/illustrated object)
"""

from __future__ import annotations

import re
from typing import Literal

from pydantic import BaseModel, Field

from ..agents.scriptwriter_schemas import Script, ScriptBeat

Treatment = Literal["motion_graphic", "chart", "b_roll", "photo", "illustration"]

# Ordered: first matching bucket wins (most specific first). v1 heuristic — imperfect by design.
_KEYWORDS: list[tuple[Treatment, tuple[str, ...]]] = [
    ("chart", ("bar chart", "dashboard", "meter", "graph", "axis", "chart", "curve", "plotted",
               "13.8", "flatlin")),
    ("b_roll", ("factory", "office", "machine", "map ", "employees", "rollout", "city",
                "people", "worker", "floor", "pipes", "motor", "assembly", "production line",
                "data center", "server", "booth", "belts")),
    ("illustration", ("chip", "gear", "icon", "logo", "metaphor", "bot", "paper-cut", "ladder",
                      "door", "drawing", "illustrated")),
    ("photo", ("headshot", "portrait", "photo", "screenshot", "magazine cover")),
]

_STOP = {
    "the", "a", "an", "of", "to", "and", "with", "then", "into", "on", "in", "as", "it", "its",
    "that", "this", "from", "over", "under", "out", "up", "down", "for", "at", "by", "big", "bold",
    "small", "screen", "split", "left", "right", "side", "across", "filling", "bleeds", "cracks",
}


class BeatTreatment(BaseModel):
    beat_index: int = Field(description="1-based beat number")
    role: str
    treatment: Treatment
    rationale: str
    stock_query: str | None = Field(default=None, description="search query for b_roll/photo assets")
    visual_cue: str


def _stock_query(visual_cue: str) -> str:
    words = re.findall(r"[a-zA-Z][a-zA-Z\-]+", visual_cue.lower())
    keep = [w for w in words if w not in _STOP and len(w) > 2]
    # Deduplicate preserving order; cap to a tight query.
    seen, out = set(), []
    for w in keep:
        if w not in seen:
            seen.add(w)
            out.append(w)
    return " ".join(out[:5])


def classify_beat(index: int, beat: ScriptBeat) -> BeatTreatment:
    cue = beat.visual_cue.lower()
    treatment: Treatment = "motion_graphic"
    rationale = "default brand motion-graphic treatment (schematic/type/cards)"
    for t, keys in _KEYWORDS:
        if any(k in cue for k in keys):
            treatment = t
            rationale = f"cue matched {t} keyword(s)"
            break
    query = _stock_query(beat.visual_cue) if treatment in ("b_roll", "photo") else None
    return BeatTreatment(
        beat_index=index, role=beat.role, treatment=treatment, rationale=rationale,
        stock_query=query, visual_cue=beat.visual_cue,
    )


def plan_treatments(script: Script) -> list[BeatTreatment]:
    """Assign a treatment to every beat (1-based indexing)."""
    return [classify_beat(i, b) for i, b in enumerate(script.beats, start=1)]
