"""The evaluator-optimizer loop (capped) — Quality scores, Scriptwriter revises, repeat.

Quality scores the script; if it passes, we're done. If it fails, the Scriptwriter revises using
the report's revision notes, and we re-score — capped at config.budgets.quality_max_iterations
(CLAUDE.md §5.4). If still failing after the cap, we STOP and surface for human review rather
than loop forever. The human is the final gate either way.
"""

from __future__ import annotations

from dataclasses import dataclass

from ..agents.quality import QualityAgent
from ..agents.quality_schemas import QualityReport
from ..agents.scriptwriter import ScriptwriterAgent
from ..agents.scriptwriter_schemas import Script
from ..trace import banner, trace, warn


@dataclass(slots=True)
class LoopResult:
    script: Script               # the best/last script produced
    report: QualityReport        # its quality report
    iterations: int              # how many times Quality scored
    passed: bool                 # did it clear the bar
    escalated: bool              # hit the cap still failing -> needs human review


async def run_quality_loop(
    script: Script,
    *,
    scriptwriter: ScriptwriterAgent,
    quality: QualityAgent,
    max_iterations: int | None = None,
    brief_text: str | None = None,
) -> LoopResult:
    """Run the capped evaluator-optimizer loop over a script. Returns the final LoopResult."""
    cap = max_iterations or quality.settings.budgets.quality_max_iterations
    banner("Quality loop", f"cap = {cap} iterations")

    report = await quality.review(script)
    iterations = 1
    while not report.passed and iterations < cap:
        trace("quality_loop", f"iteration {iterations}: FAIL ({report.composite:.1f}) — revising")
        script = await scriptwriter.revise(script, report, brief_text=brief_text)
        report = await quality.review(script)
        iterations += 1

    escalated = not report.passed
    if report.passed:
        trace("quality_loop", f"PASS at iteration {iterations} (composite {report.composite:.1f})")
    else:
        warn("quality_loop", f"still failing after {iterations} iterations "
                             f"(composite {report.composite:.1f}) — surfacing for HUMAN REVIEW")
    return LoopResult(script=script, report=report, iterations=iterations,
                      passed=report.passed, escalated=escalated)
