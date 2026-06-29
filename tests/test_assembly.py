"""Tests for assembly scene mapping (offline; synthesis/render not exercised here)."""

from __future__ import annotations

from content_engine.production.assembly import _scene_for


def test_proof_beats_have_explicit_scenes():
    assert _scene_for(1, "chart") == "hook"        # beat 1 override wins regardless of treatment
    assert _scene_for(10, "b_roll") == "broll"
    assert _scene_for(13, "motion_graphic") == "model"


def test_other_beats_map_by_treatment():
    assert _scene_for(5, "b_roll") == "broll"
    assert _scene_for(7, "chart") == "hook"
    assert _scene_for(9, "illustration") == "hook"
    assert _scene_for(99, "unknown") == "hook"     # safe default
