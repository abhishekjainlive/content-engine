"""Creative Director — grounded brand strategist that owns the Brand Bible.

Tool-using mode confined to ["WebSearch", "WebFetch"] (§5.9) with the grounding guard enforced on
`develop` (research before proposing). Search depth is CAPPED in config so it is grounded but not
bloated. Output is a validated BrandBible; the human-readable bible is written to
docs/BRAND_BIBLE.md (the Creative Director owns that file — CLAUDE.md §4).

`refine(feedback)` evolves the bible from human feedback; it may search but is not required to
(it builds on already-grounded work).
"""

from __future__ import annotations

from pathlib import Path

import anyio

from ..trace import trace
from .base import Agent
from .creative_director_schemas import BrandBible
from .ideation_memory import DEFAULT_DATA_DIR

_REPO = Path(__file__).resolve().parents[3]
DEFAULT_BRAND_MD = _REPO / "docs" / "BRAND_BIBLE.md"
DEFAULT_BRAND_JSON = _REPO / "docs" / "brand_bible.json"   # tracked typed twin (CD-owned, §4)
DEFAULT_STRATEGY_PATH = _REPO / "docs" / "STRATEGY.md"


def load_brand_bible(path: str | Path | None = None) -> BrandBible:
    """Load the canonical typed Brand Bible (for downstream Packaging/Production)."""
    p = Path(path) if path else DEFAULT_BRAND_JSON
    return BrandBible.model_validate_json(p.read_text(encoding="utf-8"))


class CreativeDirectorAgent(Agent[BrandBible]):
    name = "creative_director"
    output_model = BrandBible
    tools = ["WebSearch", "WebFetch"]      # least privilege: brand research only (§5.9)
    required_tools = ["WebSearch"]         # develop() must ground itself before proposing

    def __init__(self, *, strategy_path: str | Path | None = None, **kwargs) -> None:
        super().__init__(**kwargs)
        self.strategy_path = Path(strategy_path) if strategy_path else DEFAULT_STRATEGY_PATH
        cap = self.settings.budgets.creative_director_max_searches
        self.max_searches = cap
        self.max_turns = cap * 2 + 6   # capped: grounded, not bloated (§5.4)

    # ── public API ──────────────────────────────────────────────────────────────────────

    async def develop(self, *, export_path: str | Path | None = None) -> BrandBible:
        """Research (bounded) then propose 2-3 grounded brand directions. Writes the Brand Bible."""
        trace(self.name, f"developing brand directions | budget ~{self.max_searches} searches")
        bible = await self.run(
            f"Research the landscape (stay within ~{self.max_searches} searches), then propose "
            "2-3 distinct, grounded brand directions with full reasoning, a consistency system, "
            "and your recommendation.",
            self._strategy_context(),
        )
        self._export(bible, export_path)
        return bible

    async def refine(
        self, prior: BrandBible, feedback: str, *, export_path: str | Path | None = None
    ) -> BrandBible:
        """Evolve the Brand Bible from human feedback (may search, but is not required to)."""
        trace(self.name, "refining brand bible from feedback")
        bible = await self.run(
            "Refine the brand bible below per the DIRECTOR FEEDBACK. Keep what works, evolve what "
            "the feedback asks for, and keep every element's reasoning intact and defensible.",
            f"{self._strategy_context()}\n\n## CURRENT BRAND BIBLE\n{self._render_markdown(prior)}"
            f"\n\n## DIRECTOR FEEDBACK\n{feedback}",
            required_tools=[],   # refinement builds on already-grounded work
        )
        self._export(bible, export_path)
        return bible

    def develop_sync(self, **kwargs) -> BrandBible:
        return anyio.run(lambda: self.develop(**kwargs))

    def refine_sync(self, prior: BrandBible, feedback: str, **kwargs) -> BrandBible:
        return anyio.run(lambda: self.refine(prior, feedback, **kwargs))

    # ── internals ─────────────────────────────────────────────────────────────────────────

    def _strategy_context(self) -> str:
        return ("## CHANNEL STRATEGY (audience, positioning, voice, emotional promise — binding)\n"
                + self.strategy_path.read_text(encoding="utf-8"))

    def _export(self, bible: BrandBible, export_path: str | Path | None) -> None:
        md_path = Path(export_path) if export_path else DEFAULT_BRAND_MD
        md_path.parent.mkdir(parents=True, exist_ok=True)
        md_path.write_text(self._render_markdown(bible), encoding="utf-8")
        DEFAULT_BRAND_JSON.parent.mkdir(parents=True, exist_ok=True)
        DEFAULT_BRAND_JSON.write_text(bible.model_dump_json(indent=2), encoding="utf-8")
        trace(self.name, f"{len(bible.directions)} directions | recommends "
                         f"'{bible.recommendation.direction_name}' -> {md_path}")

    # ── Markdown export ─────────────────────────────────────────────────────────────────────

    def export_markdown(self, bible: BrandBible, path: str | Path | None = None) -> Path:
        out = Path(path) if path else DEFAULT_BRAND_MD
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(self._render_markdown(bible), encoding="utf-8")
        return out

    def _render_markdown(self, b: BrandBible) -> str:
        active = b.active_direction or b.recommendation.direction_name
        locked = b.active_direction is not None
        L: list[str] = [
            "# Brand Bible", "",
            "> Owned by the Creative Director agent. Visual identity + emotional promise for the "
            "channel. Generated from grounded research; evolve via `CreativeDirectorAgent.refine`.",
            "",
        ]
        if locked:
            others = [d.name for d in b.directions if d.name != active]
            L += [
                f"## ✅ Active direction (LOCKED): {active}", "",
                f"**{active}** is the channel's canonical direction — downstream Packaging and "
                "Production read it by default. "
                + (f"{' and '.join(others)} remain approved alternative scene-styles the "
                   "consistency system may borrow from (see Recommendation)." if others else ""),
                "",
            ]
        L += ["## Competitive landscape & rationale", "", b.competitive_landscape.summary, "",
              "**Sources:**"]
        for s in b.competitive_landscape.sources:
            L.append(f"- [{s.title}]({s.url}) — {s.takeaway}")
        L += ["", "---", ""]

        for i, d in enumerate(b.directions, 1):
            badge = "  ✅ ACTIVE" if d.name == active and locked else (
                "  ⭐ recommended" if d.name == active else "")
            L += [f"## Direction {i}: {d.name}{badge}", "",
                  f"**Name rationale:** {d.name_rationale}", "",
                  "**Palette:**", "", "| Role | Hex | Name | Why |", "| --- | --- | --- | --- |"]
            for c in d.palette:
                L.append(f"| {c.role} | `{c.hex}` | {c.name} | {_esc(c.why)} |")
            L += ["", f"_Palette rationale:_ {d.palette_rationale}", "",
                  f"**Typography:** {d.typography.headline_font} (headlines) · "
                  f"{d.typography.body_font} (body) — {d.typography.why}", "",
                  f"**Motion:** {d.motion.pacing}; easing — {d.motion.easing}; "
                  f"motifs — {', '.join(d.motion.signature_motifs)}. _{d.motion.why}_", "",
                  "**Differentiation:** " + d.differentiation.statement, ""]
            for con in d.differentiation.contrasts:
                L.append(f"- **vs {con.competitor}** (they: {con.what_they_do}) → {con.how_we_differ}")
            L += ["", f"**Fit:** {d.fit}", "", "**Emotional promise on-screen:**"]
            L += [f"- {x}" for x in d.emotional_promise_onscreen]
            L += ["", "**Remotion mapping:**"]
            L += [f"- {x}" for x in d.remotion_notes]
            L += ["", "---", ""]

        cs = b.consistency_system
        L += ["## Consistency system", "",
              "**Constant across every video (the brand):**"]
        L += [f"- {x}" for x in cs.constant_tokens]
        L += ["", "**Scene-level styles that may vary:**"]
        L += [f"- {x}" for x in cs.variable_styles]
        L += ["", f"_{cs.rationale}_", "", "---", ""]

        r = b.recommendation
        L += ["## Recommendation", "", f"**Recommended direction: {r.direction_name}**", "",
              r.rationale]
        if r.tradeoffs:
            L += ["", f"**Tradeoffs:** {r.tradeoffs}"]
        if b.notes:
            L += ["", "---", "", f"_Notes: {b.notes}_"]
        L.append("")
        return "\n".join(L)


def _esc(text: str) -> str:
    return text.replace("|", "/")
