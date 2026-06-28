"""Scriptwriter — the channel's craft centerpiece.

Turns a ResearchBrief into a thesis-first video script as labeled beats. Single-turn, tools=[]:
it works entirely from the brief + strategy, never the web. The model writes the creative content;
code stamps metadata (style, experiment tag, target length) and computes the runtime from the
beats — so runtime is auditable, not asserted.

The `style` parameter is the experimentation-register seam: each run is stamped with which
creative variant produced it, so a future register can tie variant -> performance.
"""

from __future__ import annotations

from pathlib import Path

import anyio

from ..trace import trace, warn
from .base import Agent
from .ideation_memory import DEFAULT_DATA_DIR
from .quality_schemas import QualityReport
from .research_schemas import ResearchBrief
from .scriptwriter_schemas import ExperimentTag, Script, ScriptModelOutput

DEFAULT_SCRIPT_PATH = DEFAULT_DATA_DIR / "script.md"
DEFAULT_SCRIPT_JSON = DEFAULT_DATA_DIR / "script.json"
DEFAULT_STRATEGY_PATH = Path(__file__).resolve().parents[3] / "docs" / "STRATEGY.md"

# Style variants — the experimentation register seam. Register new variants here to A/B the craft.
STYLE_GUIDE: dict[str, str] = {
    "measured_authority": (
        "Calm, dense, expert — the smartest analyst in the room speaking quietly. Build "
        "inexorably from premise to conclusion; let the logic and the numbers carry the weight "
        "rather than hype. Controlled cadence, minimal exclamation, high information density."
    ),
    # SEAM: add variants to experiment, e.g.
    # "urgent_provocateur": "Punchy, high-tension, fast turns...",
    # "curious_explorer":   "Warm, first-person discovery, wondering aloud...",
}


class ScriptwriterAgent(Agent[ScriptModelOutput]):
    name = "scriptwriter"
    output_model = ScriptModelOutput
    tools = []              # works from the brief, not the web
    required_tools = []
    max_turns = 8           # headroom for the large structured-output call (§5.4)

    def __init__(self, *, strategy_path: str | Path | None = None, **kwargs) -> None:
        super().__init__(**kwargs)
        self.strategy_path = Path(strategy_path) if strategy_path else DEFAULT_STRATEGY_PATH

    # ── public API ──────────────────────────────────────────────────────────────────────

    async def write(
        self,
        brief: ResearchBrief,
        *,
        style: str | None = None,
        target_length_minutes: tuple[int, int] | None = None,
        experiment_id: str = "exp-1",
        export_path: str | Path | None = None,
    ) -> Script:
        """Write a script from a structured ResearchBrief (the typed pipeline contract)."""
        return await self._write(
            self._format_brief(brief), brief.idea_topic,
            style=style, target_length_minutes=target_length_minutes,
            experiment_id=experiment_id, export_path=export_path,
        )

    async def write_from_markdown(
        self, brief_md_path: str | Path, *, topic: str | None = None, **kwargs
    ) -> Script:
        """Write from an exported Markdown brief (data/research_brief.md) when only it is at hand."""
        text = Path(brief_md_path).read_text(encoding="utf-8")
        return await self._write(text, topic or "(from research brief)", **kwargs)

    async def revise(
        self, prior: Script, report: QualityReport, *,
        brief_text: str | None = None, export_path: str | Path | None = None,
    ) -> Script:
        """Produce an improved Script from a prior Script + the QualityReport's revision notes.

        The optimizer half of the evaluator-optimizer loop. Preserves style, experiment id, and
        target length; addresses the editor's notes while keeping what already works.
        """
        notes = "\n".join(f"- {n.beat_ref}: {n.issue} → FIX: {n.fix}" for n in report.revision_notes) \
            or "(no line-item notes; raise the weakest dimensions below)"
        weak = ", ".join(f"{d}={s.score}/5" for d, s in report.dimensions.items() if s.score <= 3) \
            or "none flagged ≤3"
        trace(self.name, f"revising script (prior composite {report.composite:.1f}; weak: {weak})")

        context_parts = [
            "## CHANNEL STRATEGY (binding)\n" + self.strategy_path.read_text(encoding="utf-8"),
            self._serialize_script(prior),
            f"## EDITOR VERDICT\ncomposite {report.composite:.1f}/100 "
            f"(threshold {report.threshold:.0f}) — FAILED.\nWeak dimensions: {weak}\n"
            f"Overall: {report.overall_comment}",
            "## REVISION NOTES (address each)\n" + notes,
        ]
        if brief_text:
            context_parts.insert(1, brief_text)

        out = await self.run(
            "Revise the script to address EVERY revision note and lift the weak dimensions. Keep "
            "what already works; do not regress strong beats. Preserve the style and target length.",
            "\n\n".join(context_parts),
        )
        script = self._assemble(out, prior.style, prior.experiment.experiment_id,
                                prior.target_minutes_min, prior.target_minutes_max)
        self.export_markdown(script, export_path)
        return script

    def revise_sync(self, prior: Script, report: QualityReport, **kwargs) -> Script:
        return anyio.run(lambda: self.revise(prior, report, **kwargs))

    def _serialize_script(self, s: Script) -> str:
        beats = "\n".join(
            f"[beat {i} | {b.role} | ~{b.approx_seconds}s] {b.narration}"
            for i, b in enumerate(s.beats, 1)
        )
        return (
            "## PRIOR SCRIPT (to revise)\n"
            f"WORKING TITLE: {s.working_title}\nTHESIS: {s.thesis}\nHOOK: {s.hook}\n"
            f"MENTAL-MODEL PAYOFF: {s.mental_model_payoff}\nCTA: {s.cta}\n\nBEATS:\n{beats}"
        )

    def export_json(self, script: Script, path: str | Path | None = None) -> Path:
        """Persist the structured Script so downstream stages consume the typed object."""
        out = Path(path) if path else DEFAULT_SCRIPT_JSON
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(script.model_dump_json(indent=2), encoding="utf-8")
        return out

    def write_sync(self, brief: ResearchBrief, **kwargs) -> Script:
        return anyio.run(lambda: self.write(brief, **kwargs))

    def write_from_markdown_sync(self, brief_md_path: str | Path, **kwargs) -> Script:
        return anyio.run(lambda: self.write_from_markdown(brief_md_path, **kwargs))

    # ── core ──────────────────────────────────────────────────────────────────────────────

    async def _write(
        self, brief_text: str, topic: str, *,
        style: str | None = None,
        target_length_minutes: tuple[int, int] | None = None,
        experiment_id: str = "exp-1",
        export_path: str | Path | None = None,
    ) -> Script:
        style = style or self.settings.script_default_style
        lo, hi = target_length_minutes or (
            self.settings.script_target_minutes_min, self.settings.script_target_minutes_max
        )
        style_desc = STYLE_GUIDE.get(style)
        if style_desc is None:
            warn(self.name, f"unknown style {style!r}; describing it generically")
            style_desc = f"Style '{style}' (no registered description)."

        trace(self.name, f"writing script | style={style} | target {lo}-{hi} min | exp={experiment_id}")
        out = await self.run(
            f"Write a {lo}-{hi} minute thesis-first script from the research brief below. "
            f"STYLE = '{style}': {style_desc}",
            self._context(brief_text),
        )
        script = self._assemble(out, style, experiment_id, lo, hi)
        path = self.export_markdown(script, export_path)
        self.export_json(script)  # typed artifact for downstream stages (pipeline hygiene)
        flag = "within target" if script.within_target else "OUTSIDE target"
        trace(self.name, f"script ready: {len(script.beats)} beats, "
                         f"~{script.total_runtime_seconds // 60}m{script.total_runtime_seconds % 60:02d}s "
                         f"({flag}) -> {path}")
        return script

    def _context(self, brief_text: str) -> str:
        return (
            "## CHANNEL STRATEGY (positioning, voice, quality bar — binding)\n"
            f"{self.strategy_path.read_text(encoding='utf-8')}\n\n"
            f"{brief_text}"
        )

    def _assemble(
        self, out: ScriptModelOutput, style: str, experiment_id: str, lo: int, hi: int
    ) -> Script:
        total = sum(b.approx_seconds for b in out.beats)
        return Script(
            working_title=out.working_title, thesis=out.thesis, style=style,
            experiment=ExperimentTag(experiment_id=experiment_id, variant=style,
                                     note="first scripted run of the AI-productivity-paradox video"),
            target_minutes_min=lo, target_minutes_max=hi,
            hook=out.hook, beats=out.beats, mental_model_payoff=out.mental_model_payoff,
            cta=out.cta, honesty_handling=out.honesty_handling,
            total_runtime_seconds=total,
            within_target=(lo * 60) <= total <= (hi * 60),
        )

    def _format_brief(self, b: ResearchBrief) -> str:
        facts = "\n".join(
            f"  - [{'verified' if f.verified else 'UNVERIFIED'}/{f.source_kind}] {f.statement} "
            f"({f.citation_url})" + (f" — {f.note}" if f.note else "")
            for f in b.key_facts
        )
        examples = "\n".join(f"  - {c.company}: {c.takeaway}" for c in b.company_examples)
        caveats = "\n".join(f"  - [{c.issue}] {c.claim}: {c.detail}" for c in b.caveats) or "  - none"
        sp = b.argument_spine
        cp = b.strongest_counterargument
        s = b.headline_stat_check
        return (
            "## RESEARCH BRIEF (your material — assert nothing beyond this)\n"
            f"TOPIC: {b.idea_topic}\n"
            f"SHARPENED THESIS: {b.sharpened_thesis}\n"
            f"REUSABLE MENTAL MODEL: {b.mental_model}\n"
            f"HEADLINE STAT: {s.statistic} | verified={s.verified} | "
            f"what the primary source actually says: {s.what_primary_says}\n"
            "ARGUMENT SPINE:\n"
            f"  claim: {sp.claim}\n  evidence: {'; '.join(sp.evidence)}\n"
            f"  mechanism: {sp.mechanism}\n  counter: {sp.counter_argument}\n"
            f"  implication: {sp.implication}\n"
            f"KEY FACTS:\n{facts}\n"
            f"COMPANY EXAMPLES:\n{examples}\n"
            f"STRONGEST COUNTER-ARGUMENT: {cp.statement}\n  REBUTTAL: {cp.rebuttal}\n"
            f"  RESIDUAL RISK: {cp.residual_risk}\n"
            f"CAVEATS / UNCERTAIN (handle honestly in-script):\n{caveats}"
        )

    # ── Markdown export ─────────────────────────────────────────────────────────────────────

    def export_markdown(self, script: Script, path: str | Path | None = None) -> Path:
        out = Path(path) if path else DEFAULT_SCRIPT_PATH
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(self._render_markdown(script), encoding="utf-8")
        return out

    def _render_markdown(self, s: Script) -> str:
        mm, ss = divmod(s.total_runtime_seconds, 60)
        L: list[str] = [
            f"# Script — {s.working_title}", "",
            f"**Thesis:** {s.thesis}", "",
            f"**Style:** {s.style}  ·  **Experiment:** {s.experiment.experiment_id} "
            f"({s.experiment.dimension}={s.experiment.variant})", "",
            f"**Estimated runtime:** {mm}m{ss:02d}s  ·  **Target:** {s.target_minutes_min}–"
            f"{s.target_minutes_max} min  ·  **Within target:** {'✓' if s.within_target else '✗'}", "",
            f"**Hook:** {s.hook}", "",
            f"**Mental-model payoff:** {s.mental_model_payoff}", "",
            "---", "", "## Beats", "",
        ]
        for i, b in enumerate(s.beats, 1):
            L += [
                f"### {i}. [{b.role}] · ~{b.approx_seconds}s",
                f"> {b.narration}", "",
                f"- **Retention purpose:** {b.retention_purpose}",
                f"- **Visual cue:** {b.visual_cue}", "",
            ]
        L += ["---", "", f"**CTA:** {s.cta}", "", "## Intellectual-honesty handling"]
        L += [f"- {h}" for h in s.honesty_handling] or ["- (none recorded)"]
        L.append("")
        return "\n".join(L)
