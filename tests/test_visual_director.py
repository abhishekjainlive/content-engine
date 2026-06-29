"""Tests for the Visual Director classifier and the stock-media seam (offline)."""

from __future__ import annotations

import pytest

from content_engine.agents.scriptwriter_schemas import ScriptBeat
from content_engine.config import Settings
from content_engine.production.stock import PexelsStock, StockError
from content_engine.production.visual_director import classify_beat


def _beat(cue: str, role: str = "evidence") -> ScriptBeat:
    return ScriptBeat(role=role, narration="n", retention_purpose="p", visual_cue=cue,
                      approx_seconds=30)


def test_classify_chart():
    t = classify_beat(7, _beat("A customer-service dashboard ticks up; a bar chart shows the gain"))
    assert t.treatment == "chart"
    assert t.stock_query is None      # no stock query for non-asset treatments


def test_classify_broll_has_stock_query():
    t = classify_beat(5, _beat("Old factory: a single huge motor replaces a steam engine; belts"))
    assert t.treatment == "b_roll"
    assert t.stock_query and "factory" in t.stock_query and "motor" in t.stock_query
    assert "the" not in t.stock_query.split()   # stopwords removed


def test_classify_illustration():
    t = classify_beat(9, _beat("Klarna logo: 700 agent icons replaced by a bot, then humans return"))
    assert t.treatment == "illustration"


def test_classify_defaults_to_motion_graphic():
    t = classify_beat(1, _beat("Bold '95%' fills the screen, then fractures into headline clippings"))
    assert t.treatment == "motion_graphic"


def test_classify_index_and_role_preserved():
    t = classify_beat(3, _beat("anything", role="turn"))
    assert t.beat_index == 3 and t.role == "turn"


# ── stock seam guard (offline) ──────────────────────────────────────────────────────────────

def test_pexels_requires_key():
    settings = Settings(PEXELS_API_KEY="")  # type: ignore[call-arg]
    settings.pexels_api_key = ""
    with pytest.raises(StockError):
        PexelsStock(settings=settings)
