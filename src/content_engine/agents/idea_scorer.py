"""Idea Scorer — evaluator that ranks candidate ideas against a weighted rubric.

The MODEL judges each idea on eight 1-5 attributes (with rationale) and a feasibility flag; CODE
applies the configurable weights and computes the 0-100 composite and the ranking. Keeping the
math in code makes the score transparent and auditable, and lets a real trends/keyword data
source later replace the model's demand estimates (seam marked below).

v1 scores from each idea's existing content + trend_evidence — no new web searches (tools=[]),
so it is cheap and fast.
"""

from __future__ import annotations

from pathlib import Path

import anyio

from ..config import ScoringWeights
from ..trace import trace, warn
from .base import Agent
from .ideation_memory import DEFAULT_DATA_DIR, IdeationMemoryStore
from .ideation_schemas import IdeaCandidate
from .idea_scorer_schemas import (
    ALL_ATTRS, ATTR_ABBREV, DEMAND_ATTRS, FIT_EDGE_ATTRS, REACH_ATTRS,
    AttributeScore, IdeaScoring, ScoredIdea, Scorecard, ScoringModelOutput,
)

DEFAULT_SCORECARD_PATH = DEFAULT_DATA_DIR / "idea_scorecard.md"


# ── Scoring math (pure functions, fully auditable) ──────────────────────────────────────────

def effective_weights(w: ScoringWeights) -> dict[str, float]:
    """Normalized per-attribute weights that sum to exactly 1.0.

    Weights in config are relative; we normalize each bucket by the bucket total and each
    attribute by its bucket total, so the composite is independent of the raw scale chosen.
    """
    buckets = {
        "demand": (w.demand, DEMAND_ATTRS),
        "reach": (w.reach, REACH_ATTRS),
        "fit_and_edge": (w.fit_and_edge, FIT_EDGE_ATTRS),
    }
    bucket_total = sum(bw for bw, _ in buckets.values())
    eff: dict[str, float] = {}
    for bucket_weight, attrs in buckets.values():
        within = {a: getattr(w, a) for a in attrs}
        within_total = sum(within.values())
        for a in attrs:
            eff[a] = (bucket_weight / bucket_total) * (within[a] / within_total)
    return eff


def _bucket_subtotal(scores: dict[str, int], attrs: tuple[str, ...], w: ScoringWeights) -> float:
    """0-100 percent-of-max within a single bucket."""
    within = {a: getattr(w, a) for a in attrs}
    total = sum(within.values())
    return 100.0 * sum((within[a] / total) * (scores[a] / 5) for a in attrs)


def compute_composite(scores: dict[str, int], w: ScoringWeights) -> tuple[float, float, float, float]:
    """Return (composite, demand_subtotal, reach_subtotal, fit_edge_subtotal), each 0-100."""
    eff = effective_weights(w)
    composite = 100.0 * sum(eff[a] * (scores[a] / 5) for a in ALL_ATTRS)
    return (
        composite,
        _bucket_subtotal(scores, DEMAND_ATTRS, w),
        _bucket_subtotal(scores, REACH_ATTRS, w),
        _bucket_subtotal(scores, FIT_EDGE_ATTRS, w),
    )


# ── Agent ───────────────────────────────────────────────────────────────────────────────────

class IdeaScorerAgent(Agent[ScoringModelOutput]):
    name = "idea_scorer"
    output_model = ScoringModelOutput
    tools = []              # v1: no web searches — score from given content (cheap & fast)
    required_tools = []
    max_turns = 8           # headroom for the structured-output call on a large batch (§5.4)

    def __init__(self, *, weights: ScoringWeights | None = None, **kwargs) -> None:
        super().__init__(**kwargs)
        self.weights = weights or self.settings.scoring

    # ── public API ──────────────────────────────────────────────────────────────────────

    async def score(
        self,
        ideas: list[IdeaCandidate],
        *,
        export_path: str | Path | None = None,
        demand_provider: object | None = None,  # SEAM: real trends/keyword data — unused in v1
    ) -> Scorecard:
        """Score and rank ideas; write the Markdown scorecard. Returns the validated Scorecard."""
        if not ideas:
            raise ValueError("idea_scorer: no ideas to score")
        if demand_provider is not None:
            warn(self.name, "demand_provider given but ignored (v1 seam, not yet wired)")

        trace(self.name, f"scoring {len(ideas)} ideas")
        model_out = await self.run(
            f"Score these {len(ideas)} candidate video ideas on all eight attributes.",
            self._format_ideas(ideas),
        )
        scorecard = self._build_scorecard(ideas, model_out)
        path = self.export_markdown(scorecard, export_path)
        trace(self.name, f"ranked {len(scorecard.scored)} ideas | scorecard -> {path}")
        return scorecard

    async def score_from_memory(
        self, store: IdeationMemoryStore | None = None, *, export_path: str | Path | None = None
    ) -> Scorecard:
        """Score every idea currently held in the Ideation memory store."""
        store = store or IdeationMemoryStore()
        ideas = [idea for batch in store.data.batches for idea in batch.ideas]
        return await self.score(ideas, export_path=export_path)

    def score_sync(self, ideas: list[IdeaCandidate], **kwargs) -> Scorecard:
        return anyio.run(lambda: self.score(ideas, **kwargs))

    def score_from_memory_sync(self, store: IdeationMemoryStore | None = None, **kwargs) -> Scorecard:
        return anyio.run(lambda: self.score_from_memory(store, **kwargs))

    # ── internals ─────────────────────────────────────────────────────────────────────────

    def _format_ideas(self, ideas: list[IdeaCandidate]) -> str:
        blocks = []
        for i, idea in enumerate(ideas):
            sources = "\n".join(f"  - {s.title} ({s.url})" for s in idea.trend_evidence) or "  - (none)"
            blocks.append(
                f"[index {i}]\n"
                f"PILLAR: {idea.pillar.value}\n"
                f"TOPIC: {idea.topic}\n"
                f"TITLES: {' | '.join(idea.title_options)}\n"
                f"HOOK: {idea.hook_angle}\n"
                f"RATIONALE: {idea.rationale}\n"
                f"EVIDENCE:\n{sources}"
            )
        return "## CANDIDATE IDEAS\n\n" + "\n\n".join(blocks)

    def _build_scorecard(
        self, ideas: list[IdeaCandidate], model_out: ScoringModelOutput
    ) -> Scorecard:
        by_index = {s.index: s for s in model_out.scorings}
        scored: list[ScoredIdea] = []
        for i, idea in enumerate(ideas):
            scoring = by_index.get(i)
            if scoring is None:
                warn(self.name, f"no score returned for idea index {i} ({idea.topic[:40]}); skipped")
                continue
            attrs: dict[str, AttributeScore] = {a: getattr(scoring, a) for a in ALL_ATTRS}
            raw = {a: attrs[a].score for a in ALL_ATTRS}
            composite, dem, reach, fit = compute_composite(raw, self.weights)
            scored.append(ScoredIdea(
                rank=0, index=i, topic=idea.topic, pillar=idea.pillar.value,
                composite=round(composite, 1),
                bucket_demand=round(dem, 1), bucket_reach=round(reach, 1),
                bucket_fit_edge=round(fit, 1),
                attributes=attrs,
                feasible=scoring.feasible_in_format, feasibility_note=scoring.feasibility_note,
                why=scoring.summary,
            ))

        scored.sort(key=lambda s: s.composite, reverse=True)
        for rank, s in enumerate(scored, start=1):
            s.rank = rank

        eff = effective_weights(self.weights)
        return Scorecard(scored=scored, weights_used={a: round(eff[a], 4) for a in ALL_ATTRS})

    # ── Markdown export ─────────────────────────────────────────────────────────────────────

    def export_markdown(self, scorecard: Scorecard, path: str | Path | None = None) -> Path:
        out = Path(path) if path else DEFAULT_SCORECARD_PATH
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(self._render_markdown(scorecard), encoding="utf-8")
        return out

    def _render_markdown(self, scorecard: Scorecard) -> str:
        abbr = [ATTR_ABBREV[a] for a in ALL_ATTRS]
        header = ["Rank", "Comp", "Feas", "Pillar", "Topic", *abbr, "Why"]
        sep = ["---"] * len(header)
        lines = ["# Idea Scorecard", "", "| " + " | ".join(header) + " |",
                 "| " + " | ".join(sep) + " |"]
        for s in scorecard.scored:
            cells = [
                str(s.rank), f"{s.composite:.1f}", "✓" if s.feasible else "✗",
                s.pillar, _clip(s.topic, 64),
                *[str(s.attributes[a].score) for a in ALL_ATTRS],
                _clip(s.why, 90),
            ]
            lines.append("| " + " | ".join(_esc(c) for c in cells) + " |")

        legend = ", ".join(f"{ATTR_ABBREV[a]}={a}" for a in ALL_ATTRS)
        lines += [
            "", "**Composite** = 100 × Σ(weight × score/5), percent-of-max. **Feas** = feasible in "
            "our animated format on a small budget (flag, not weighted).",
            "", f"**Attributes:** {legend}.",
            "", "**Bucket weights:** DEMAND 40% (SDN, MOM, HOOK) · REACH 30% (XDB, REL) · "
            "FIT_AND_EDGE 30% (FIT, WHT, AUD). Tunable in `config.py`.",
        ]
        return "\n".join(lines) + "\n"


def _clip(text: str, n: int) -> str:
    text = " ".join(text.split())
    return text if len(text) <= n else text[: n - 1] + "…"


def _esc(text: str) -> str:
    return text.replace("|", "/")
