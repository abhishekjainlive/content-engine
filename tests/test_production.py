"""Tests for the Production seam (theme export + renderer helpers).

All offline/pure — no Node, no subprocess. The brand-theme integration test reads the committed,
LOCKED docs/brand_bible.json to confirm the First Principles tokens flow through unchanged.
"""

from __future__ import annotations

import pytest

from content_engine.agents.creative_director_schemas import (
    BrandDirection, ColorSwatch, CompetitorContrast, Differentiation, MotionLanguage, Typography,
)
from content_engine.agents.scriptwriter_schemas import ExperimentTag, Script, ScriptBeat
from content_engine.production.renderer import build_manifest, build_props
from content_engine.production.theme_export import ThemeExportError, build_theme, export_theme


def _direction() -> BrandDirection:
    return BrandDirection(
        name="First Principles", name_rationale="r",
        palette=[
            ColorSwatch(hex="#0E1A2B", name="Ink Navy", role="primary/background", why="trust"),
            ColorSwatch(hex="#F4EFE6", name="Bone Paper", role="light ground", why="paper"),
            ColorSwatch(hex="#E8A33D", name="Signal Amber", role="accent/highlight", why="signal"),
            ColorSwatch(hex="#5A6675", name="Graphite", role="schematic lines", why="structure"),
            ColorSwatch(hex="#C2452D", name="Oxide Red", role="contrarian accent", why="twist"),
            ColorSwatch(hex="#FFFFFF", name="Chalk", role="text on dark", why="legibility"),
        ],
        palette_rationale="two-ground + one accent",
        typography=Typography(headline_font="Fraunces", body_font="Inter", why="editorial"),
        motion=MotionLanguage(pacing="measured", easing="ease-out", signature_motifs=["line-draw"],
                              why="calm"),
        differentiation=Differentiation(statement="strategy brief", contrasts=[
            CompetitorContrast(competitor="Kurzgesagt", what_they_do="cartoon", how_we_differ="restraint")]),
        fit="ambitious pros", emotional_promise_onscreen=["model card"], remotion_notes=["<ModelCard/>"],
    )


def _script() -> Script:
    beats = [ScriptBeat(role="hook", narration="n", retention_purpose="p", visual_cue="v",
                        approx_seconds=15),
             ScriptBeat(role="payoff", narration="n2", retention_purpose="p", visual_cue="v",
                        approx_seconds=30)]
    return Script(working_title="T", thesis="th", style="measured_authority",
                  experiment=ExperimentTag(experiment_id="exp-1", variant="measured_authority"),
                  target_minutes_min=8, target_minutes_max=14, hook="h", beats=beats,
                  mental_model_payoff="mm", cta="cta", honesty_handling=["x"],
                  total_runtime_seconds=45, within_target=False)


# ── theme export ────────────────────────────────────────────────────────────────────────────

def test_build_theme_maps_canonical_tokens():
    theme = build_theme(_direction())
    assert theme["colors"] == {
        "background": "#0E1A2B", "paper": "#F4EFE6", "accent": "#E8A33D",
        "graphite": "#5A6675", "oxide": "#C2452D", "text": "#FFFFFF",
    }
    assert theme["fonts"] == {"headline": "Fraunces", "body": "Inter"}
    assert theme["direction"] == "First Principles"
    assert len(theme["palette"]) == 6           # full palette preserved


def test_build_theme_raises_on_unmappable_palette():
    d = _direction()
    d.palette = [ColorSwatch(hex="#000000", name="Mystery", role="?", why="?")]
    with pytest.raises(ThemeExportError):
        build_theme(d)


def test_export_theme_from_locked_bible(tmp_path):
    # Reads the committed, locked docs/brand_bible.json -> First Principles tokens.
    out = export_theme(out_path=tmp_path / "brand-theme.json")
    import json
    theme = json.loads(out.read_text())
    assert theme["direction"] == "First Principles"
    assert theme["colors"]["background"] == "#0E1A2B"
    assert theme["colors"]["accent"] == "#E8A33D"
    assert theme["fonts"]["headline"] == "Fraunces"


# ── renderer helpers ────────────────────────────────────────────────────────────────────────

def test_build_props_shape():
    props = build_props(_script(), _direction())
    assert props["render"] == {"width": 1920, "height": 1080, "fps": 30, "codec": "h264"}
    assert props["brand"]["direction"] == "First Principles"
    assert len(props["script"]["beats"]) == 2
    assert len(props["brand"]["palette"]) == 6


def test_build_manifest_is_deterministic_and_descriptive():
    props = build_props(_script(), _direction())
    m1 = build_manifest(props, slug="ai-productivity-paradox", output="video.mp4",
                        generated_at="2026-06-29T00:00:00Z")
    m2 = build_manifest(props, slug="ai-productivity-paradox", output="video.mp4",
                        generated_at="2026-06-29T00:00:00Z")
    assert m1 == m2                                    # deterministic
    assert m1["props_sha256"] == m2["props_sha256"]
    assert m1["beats"] == 2
    assert m1["script_runtime_seconds"] == 45
    assert m1["render"]["codec"] == "h264"
    assert m1["slug"] == "ai-productivity-paradox"
