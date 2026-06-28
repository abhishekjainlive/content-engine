"""Tests for the Quality evaluator and the capped evaluator-optimizer loop.

Math/report/loop tests are offline (loop uses stub agents — no LLM). The end-to-end review test
hits the live SDK and auto-skips without auth.
"""

from __future__ import annotations

import anyio
import pytest

from content_engine.agents.quality import (
    QualityAgent, compute_quality_composite, quality_effective_weights,
)
from content_engine.agents.quality_schemas import (
    DIMENSIONS, DimensionScore, QualityModelOutput, QualityReport, RevisionNote,
)
from content_engine.agents.scriptwriter_schemas import ExperimentTag, Script, ScriptBeat
from content_engine.config import load_settings
from content_engine.llm import LLMError
from content_engine.pipeline.quality_loop import run_quality_loop


def _dim(score: int) -> DimensionScore:
    return DimensionScore(score=score, quoted_evidence="q", rationale="r")


def _model_out(score: int) -> QualityModelOutput:
    d = _dim(score)
    return QualityModelOutput(
        thesis=d, mental_model=d, accuracy_sourcing=d, hook=d, net_new=d,
        retention_structure=d, intellectual_honesty=d, voice_fit=d,
        revision_notes=[], overall_comment="ok",
    )


def _report(passed: bool, composite: float) -> QualityReport:
    d = _dim(5 if passed else 2)
    return QualityReport(
        dimensions={dim: d for dim in DIMENSIONS}, composite=composite, threshold=80.0,
        passed=passed, weights_used={dim: 0.125 for dim in DIMENSIONS},
        revision_notes=[RevisionNote(beat_ref="beat 1", issue="weak hook", fix="open a loop")],
        overall_comment="c",
    )


def _script() -> Script:
    beat = ScriptBeat(role="hook", narration="n", retention_purpose="p", visual_cue="v",
                      approx_seconds=600)
    return Script(working_title="t", thesis="th", style="measured_authority",
                  experiment=ExperimentTag(experiment_id="exp-1", variant="measured_authority"),
                  target_minutes_min=8, target_minutes_max=14, hook="h", beats=[beat],
                  mental_model_payoff="mm", cta="cta", honesty_handling=["x"],
                  total_runtime_seconds=600, within_target=True)


# ── math ──────────────────────────────────────────────────────────────────────────────────

def test_weights_sum_to_one_and_equal():
    eff = quality_effective_weights(load_settings().quality)
    assert abs(sum(eff.values()) - 1.0) < 1e-9
    assert all(abs(v - 1 / 8) < 1e-9 for v in eff.values())


def test_composite_bounds():
    w = load_settings().quality
    assert compute_quality_composite({d: 5 for d in DIMENSIONS}, w) == pytest.approx(100.0)
    assert compute_quality_composite({d: 1 for d in DIMENSIONS}, w) == pytest.approx(20.0)
    assert compute_quality_composite({d: 3 for d in DIMENSIONS}, w) == pytest.approx(60.0)


def test_pass_fail_against_threshold():
    agent = QualityAgent()
    assert agent._build_report(_model_out(5)).passed is True     # 100 >= 80
    assert agent._build_report(_model_out(3)).passed is False    # 60 < 80


def test_report_has_quoted_evidence_per_dimension():
    report = QualityAgent()._build_report(_model_out(4))
    assert set(report.dimensions) == set(DIMENSIONS)
    assert all(report.dimensions[d].quoted_evidence for d in DIMENSIONS)


def test_markdown_render(tmp_path):
    agent = QualityAgent()
    out = agent.export_markdown(_report(False, 64.0), tmp_path / "q.md")
    text = out.read_text()
    assert "# Quality Report" in text
    assert "64.0 / 100" in text and "FAIL" in text
    assert "THES (thesis)" in text
    assert "open a loop" in text          # revision note rendered


# ── capped loop control flow (stub agents, no LLM) ──────────────────────────────────────────

class _StubQuality:
    def __init__(self, reports):
        self._reports, self.calls = list(reports), 0
        self.settings = load_settings()

    async def review(self, script, **kw):
        r = self._reports[min(self.calls, len(self._reports) - 1)]
        self.calls += 1
        return r


class _StubWriter:
    def __init__(self):
        self.revisions = 0

    async def revise(self, script, report, **kw):
        self.revisions += 1
        return script


def test_loop_passes_immediately_no_revise():
    q, w = _StubQuality([_report(True, 88.0)]), _StubWriter()
    res = anyio.run(lambda: run_quality_loop(_script(), scriptwriter=w, quality=q, max_iterations=3))
    assert res.passed and not res.escalated
    assert res.iterations == 1 and w.revisions == 0


def test_loop_fails_then_passes():
    q = _StubQuality([_report(False, 70.0), _report(True, 85.0)])
    w = _StubWriter()
    res = anyio.run(lambda: run_quality_loop(_script(), scriptwriter=w, quality=q, max_iterations=3))
    assert res.passed and not res.escalated
    assert res.iterations == 2 and w.revisions == 1


def test_loop_escalates_after_cap():
    q = _StubQuality([_report(False, 60.0)])   # always fails
    w = _StubWriter()
    res = anyio.run(lambda: run_quality_loop(_script(), scriptwriter=w, quality=q, max_iterations=3))
    assert not res.passed and res.escalated
    assert res.iterations == 3 and w.revisions == 2   # capped, did not loop forever


# ── live end-to-end (auto-skip without auth) ────────────────────────────────────────────────

@pytest.mark.slow
def test_quality_review_end_to_end(tmp_path):
    agent = QualityAgent()
    try:
        report = anyio.run(lambda: agent.review(_script(), export_path=tmp_path / "q.md"))
    except LLMError as e:
        pytest.skip(f"no working Claude auth available: {e}")

    assert set(report.dimensions) == set(DIMENSIONS)
    assert 0 <= report.composite <= 100
    assert all(report.dimensions[d].quoted_evidence for d in DIMENSIONS)
    assert (tmp_path / "q.md").exists()
