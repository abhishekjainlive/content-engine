"""Tests for the kinetic moment-timing helper (offline)."""

from __future__ import annotations

from pathlib import Path

from content_engine.production.kinetic import _moment
from content_engine.production.voiceover import Narration


def _narration() -> Narration:
    # "a b c" -> chars a(0.0) space(0.1) b(0.2) space(0.3) c(0.4)
    return Narration(text="a b c", audio_path=Path("x.mp3"), chars="a b c",
                     char_starts_s=[0.0, 0.1, 0.2, 0.3, 0.4])


def test_moment_uses_phrase_time():
    assert _moment(_narration(), ["b"], default_s=9.0, fps=30) == round(0.2 * 30)  # 6


def test_moment_tries_candidates_in_order():
    assert _moment(_narration(), ["zzz", "c"], default_s=9.0, fps=30) == round(0.4 * 30)  # 12


def test_moment_falls_back_to_default():
    assert _moment(_narration(), ["zzz"], default_s=9.0, fps=30) == 270  # 9s * 30
