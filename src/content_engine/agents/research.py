"""Research agent — turns a selected idea into a rigorous, verified ResearchBrief.

Tool-using mode confined to ["WebSearch", "WebFetch"] (§5.9), with the grounding guard enforced
(required_tools=["WebSearch"]): a brief produced without any search is rejected as ungrounded.
Search depth is capped via config (deep research is the expensive stage — see LoopBudgets).

Output is TRUTH and MATERIAL — verified facts, logical argument, honest counter-argument, vetted
sources. Story/hook craft is deliberately left to the Scriptwriter stage.
"""

from __future__ import annotations

from pathlib import Path

import anyio

from ..trace import trace
from .base import Agent
from .ideation_memory import DEFAULT_DATA_DIR, IdeationMemoryStore
from .ideation_schemas import IdeaCandidate
from .research_schemas import ResearchBrief

DEFAULT_BRIEF_PATH = DEFAULT_DATA_DIR / "research_brief.md"


def find_idea(store: IdeationMemoryStore, needle: str) -> IdeaCandidate | None:
    """Find the first idea whose topic contains `needle` (case-insensitive) across all batches."""
    n = needle.lower()
    for batch in store.data.batches:
        for idea in batch.ideas:
            if n in idea.topic.lower():
                return idea
    return None


class ResearchAgent(Agent[ResearchBrief]):
    name = "research"
    output_model = ResearchBrief
    tools = ["WebSearch", "WebFetch"]     # least privilege: research only (§5.9)
    required_tools = ["WebSearch"]        # grounding enforced in code: must search or fail

    def __init__(self, **kwargs) -> None:
        super().__init__(**kwargs)
        # Derive the turn budget from the configured search-depth cap (§5.4). Each search/fetch is
        # roughly one model turn; leave headroom for reading + the final structured-output call.
        cap = self.settings.budgets.research_max_searches
        self.max_searches = cap
        self.max_turns = cap * 2 + 8

    # ── public API ──────────────────────────────────────────────────────────────────────

    async def research(
        self, idea: IdeaCandidate, *, export_path: str | Path | None = None
    ) -> ResearchBrief:
        """Deep-research one idea and return a validated ResearchBrief (also exported to Markdown)."""
        trace(self.name, f"researching: {idea.topic[:70]} | budget ~{self.max_searches} searches")
        brief = await self.run(
            "Research the idea below into a rigorous ResearchBrief. Verify the headline statistic "
            f"at its primary source. Stay within ~{self.max_searches} searches.",
            self._format_idea(idea),
        )
        path = self.export_markdown(brief, export_path)
        trace(self.name, f"brief ready ({len(brief.key_facts)} facts, "
                         f"{len(brief.sources)} sources, {len(brief.caveats)} caveats) -> {path}")
        return brief

    async def research_from_memory(
        self, needle: str, *, store: IdeationMemoryStore | None = None,
        export_path: str | Path | None = None,
    ) -> ResearchBrief:
        """Find an idea by topic substring in the memory store, then research it."""
        store = store or IdeationMemoryStore()
        idea = find_idea(store, needle)
        if idea is None:
            raise ValueError(f"research: no idea matching {needle!r} in memory store")
        return await self.research(idea, export_path=export_path)

    def research_sync(self, idea: IdeaCandidate, **kwargs) -> ResearchBrief:
        return anyio.run(lambda: self.research(idea, **kwargs))

    def research_from_memory_sync(self, needle: str, **kwargs) -> ResearchBrief:
        return anyio.run(lambda: self.research_from_memory(needle, **kwargs))

    # ── internals ─────────────────────────────────────────────────────────────────────────

    def _format_idea(self, idea: IdeaCandidate) -> str:
        sources = "\n".join(f"  - {s.title} ({s.url})" for s in idea.trend_evidence) or "  - (none)"
        return (
            "## SELECTED IDEA (starting points — verify everything)\n"
            f"PILLAR: {idea.pillar.value}\n"
            f"TOPIC: {idea.topic}\n"
            f"HOOK ANGLE (for context only — do not write hooks): {idea.hook_angle}\n"
            f"RATIONALE: {idea.rationale}\n"
            f"TREND EVIDENCE (unverified starting leads):\n{sources}"
        )

    # ── Markdown export ─────────────────────────────────────────────────────────────────────

    def export_markdown(self, brief: ResearchBrief, path: str | Path | None = None) -> Path:
        out = Path(path) if path else DEFAULT_BRIEF_PATH
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(self._render_markdown(brief), encoding="utf-8")
        return out

    def _render_markdown(self, b: ResearchBrief) -> str:
        L: list[str] = [f"# Research Brief — {b.idea_topic}", ""]

        L += ["## Sharpened thesis", b.sharpened_thesis, "",
              "## Reusable mental model", b.mental_model, ""]

        s = b.headline_stat_check
        L += ["## Headline statistic — primary-source check",
              f"- **Statistic:** {s.statistic}",
              f"- **Verified:** {'✓ yes' if s.verified else '✗ NO'}",
              f"- **Primary source:** [{s.primary_source_title}]({s.primary_source_url})",
              f"- **What the primary source actually says:** {s.what_primary_says}", ""]

        sp = b.argument_spine
        L += ["## Logical argument spine", "*(claim → evidence → mechanism → counter → implication — logic, not narrative)*",
              f"1. **Claim:** {sp.claim}",
              "2. **Evidence:**", *[f"   - {e}" for e in sp.evidence],
              f"3. **Mechanism:** {sp.mechanism}",
              f"4. **Counter-argument:** {sp.counter_argument}",
              f"5. **Implication:** {sp.implication}", ""]

        L += ["## Key facts (each cited)"]
        for f in b.key_facts:
            mark = "✓" if f.verified else "⚠ unverified"
            note = f" — _{f.note}_" if f.note else ""
            L.append(f"- {mark} ({f.source_kind}) {f.statement} [source]({f.citation_url}){note}")
        L.append("")

        L += ["## Concrete company examples"]
        for c in b.company_examples:
            L.append(f"- **{c.company}:** {c.takeaway} [source]({c.citation_url})")
        L.append("")

        cp = b.strongest_counterargument
        L += ["## Strongest counter-argument & rebuttal",
              f"- **Counter:** {cp.statement}",
              f"- **Rebuttal:** {cp.rebuttal}"]
        if cp.residual_risk:
            L.append(f"- **Residual risk:** {cp.residual_risk}")
        L.append("")

        L += ["## Sources"]
        for src in [s for s in b.sources if s.kind == "primary"] + \
                   [s for s in b.sources if s.kind == "secondary"]:
            L.append(f"- **[{src.kind}]** [{src.title}]({src.url}) — {src.credibility}")
        L.append("")

        L += ["## Caveats / unverified / conflicts"]
        if b.caveats:
            for c in b.caveats:
                L.append(f"- **{c.issue}** — {c.claim}: {c.detail}")
        else:
            L.append("- None flagged.")
        L.append("")
        return "\n".join(L)
