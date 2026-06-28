"""Quality agent — the evaluator in our evaluator-optimizer loop.

Single-turn, tools=[]: it judges a script from the script + STRATEGY, never the web. The model
scores eight dimensions 1-5, each with a QUOTED justification (no black-box numbers); CODE
computes the weighted composite and the pass/fail against config.quality_pass_threshold. The
human stays the final gate — the quoted reasons exist so a human can sanity-check the judge.
"""

from __future__ import annotations

from pathlib import Path

import anyio

from ..config import QualityWeights
from ..trace import trace
from .base import Agent
from .ideation_memory import DEFAULT_DATA_DIR
from .quality_schemas import (
    DIM_ABBREV, DIMENSIONS, QualityModelOutput, QualityReport,
)
from .scriptwriter_schemas import Script

DEFAULT_REPORT_PATH = DEFAULT_DATA_DIR / "quality_report.md"
DEFAULT_STRATEGY_PATH = Path(__file__).resolve().parents[3] / "docs" / "STRATEGY.md"


# ── Scoring math (auditable, in code) ───────────────────────────────────────────────────────

def quality_effective_weights(w: QualityWeights) -> dict[str, float]:
    """Per-dimension weights normalized to sum to 1.0."""
    raw = {d: getattr(w, d) for d in DIMENSIONS}
    total = sum(raw.values())
    return {d: raw[d] / total for d in DIMENSIONS}


def compute_quality_composite(scores: dict[str, int], w: QualityWeights) -> float:
    """0-100 percent-of-max weighted composite."""
    eff = quality_effective_weights(w)
    return 100.0 * sum(eff[d] * (scores[d] / 5) for d in DIMENSIONS)


class QualityAgent(Agent[QualityModelOutput]):
    name = "quality"
    output_model = QualityModelOutput
    tools = []
    required_tools = []
    max_turns = 6

    def __init__(self, *, weights: QualityWeights | None = None,
                 strategy_path: str | Path | None = None, **kwargs) -> None:
        super().__init__(**kwargs)
        self.weights = weights or self.settings.quality
        self.strategy_path = Path(strategy_path) if strategy_path else DEFAULT_STRATEGY_PATH

    # ── public API ──────────────────────────────────────────────────────────────────────

    async def review(self, script: Script, *, export_path: str | Path | None = None) -> QualityReport:
        """Score a Script object (the typed loop contract)."""
        return await self._review(self._format_script(script), export_path)

    async def review_from_markdown(
        self, script_md_path: str | Path, *, export_path: str | Path | None = None
    ) -> QualityReport:
        """Score a rendered script Markdown file (judges the exact current script)."""
        text = Path(script_md_path).read_text(encoding="utf-8")
        return await self._review(f"## SCRIPT (as rendered)\n{text}", export_path)

    def review_sync(self, script: Script, **kwargs) -> QualityReport:
        return anyio.run(lambda: self.review(script, **kwargs))

    # ── core ──────────────────────────────────────────────────────────────────────────────

    async def _review(self, script_block: str, export_path: str | Path | None) -> QualityReport:
        trace(self.name, "scoring script against the quality bar")
        out = await self.run(
            "Score this script on all eight dimensions, each with a quoted justification, and "
            "give actionable revision notes for anything weak.",
            self._context(script_block),
        )
        report = self._build_report(out)
        path = self.export_markdown(report, export_path)
        trace(self.name, f"composite {report.composite:.1f}/100 "
                         f"({'PASS' if report.passed else 'FAIL'} @ {report.threshold:.0f}) "
                         f"| {len(report.revision_notes)} revision notes -> {path}")
        return report

    def _context(self, script_block: str) -> str:
        return (
            "## CHANNEL STRATEGY (quality bar §7, voice §8 — binding)\n"
            f"{self.strategy_path.read_text(encoding='utf-8')}\n\n{script_block}"
        )

    def _build_report(self, out: QualityModelOutput) -> QualityReport:
        dims = {d: getattr(out, d) for d in DIMENSIONS}
        raw = {d: dims[d].score for d in DIMENSIONS}
        composite = compute_quality_composite(raw, self.weights)
        threshold = self.settings.quality_pass_threshold
        eff = quality_effective_weights(self.weights)
        return QualityReport(
            dimensions=dims, composite=round(composite, 1), threshold=threshold,
            passed=composite >= threshold,
            weights_used={d: round(eff[d], 4) for d in DIMENSIONS},
            revision_notes=out.revision_notes, overall_comment=out.overall_comment,
        )

    def _format_script(self, s: Script) -> str:
        beats = "\n".join(
            f"[beat {i} | {b.role} | ~{b.approx_seconds}s] {b.narration}"
            for i, b in enumerate(s.beats, 1)
        )
        return (
            "## SCRIPT TO EVALUATE\n"
            f"WORKING TITLE: {s.working_title}\n"
            f"STATED THESIS: {s.thesis}\n"
            f"HOOK: {s.hook}\n"
            f"MENTAL-MODEL PAYOFF: {s.mental_model_payoff}\n"
            f"CTA: {s.cta}\n"
            f"STYLE: {s.style} | runtime ~{s.total_runtime_seconds}s\n\n"
            f"BEATS:\n{beats}"
        )

    # ── Markdown export ─────────────────────────────────────────────────────────────────────

    def export_markdown(self, report: QualityReport, path: str | Path | None = None) -> Path:
        out = Path(path) if path else DEFAULT_REPORT_PATH
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(self._render_markdown(report), encoding="utf-8")
        return out

    def _render_markdown(self, r: QualityReport) -> str:
        verdict = "✅ PASS" if r.passed else "❌ FAIL"
        L = [
            "# Quality Report", "",
            f"**Composite:** {r.composite:.1f} / 100  ·  **Threshold:** {r.threshold:.0f}  ·  "
            f"**Verdict:** {verdict}", "",
            f"_{r.overall_comment}_", "",
            "| Dimension | Score | Quoted evidence | Why |",
            "| --- | --- | --- | --- |",
        ]
        for d in DIMENSIONS:
            ds = r.dimensions[d]
            L.append(f"| {DIM_ABBREV[d]} ({d}) | {ds.score}/5 | "
                     f"{_esc(_clip(ds.quoted_evidence, 90))} | {_esc(_clip(ds.rationale, 120))} |")
        L += ["", "## Revision notes"]
        if r.revision_notes:
            for n in r.revision_notes:
                L.append(f"- **{n.beat_ref}** — {n.issue} → _{n.fix}_")
        else:
            L.append("- None — script cleared the bar.")
        L.append("")
        return "\n".join(L)


def _clip(text: str, n: int) -> str:
    text = " ".join(text.split())
    return text if len(text) <= n else text[: n - 1] + "…"


def _esc(text: str) -> str:
    return text.replace("|", "/")
