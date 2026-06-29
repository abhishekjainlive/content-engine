"""Tests for the voiceover seam — offline (no live ElevenLabs calls).

The candidate-matching logic is tested via a subclass that stubs the available-voices list. A
live synthesis test would consume credits, so it is not run here.
"""

from __future__ import annotations

import pytest

from content_engine.config import Settings
from content_engine.production.voiceover import ElevenLabsNarrator, NarratorError


def test_raises_without_api_key():
    settings = Settings(ELEVENLABS_API_KEY="")  # type: ignore[call-arg]
    settings.elevenlabs_api_key = ""
    with pytest.raises(NarratorError):
        ElevenLabsNarrator(settings=settings)


class _StubNarrator(ElevenLabsNarrator):
    # Bypass __init__ (no key/client needed) and stub the voice catalogue.
    def __init__(self, available: dict[str, str]):
        self._available = available

    def list_voices(self) -> dict[str, str]:
        return self._available


def test_find_candidates_matches_leading_name_token():
    # ElevenLabs names carry a descriptor suffix; matching keys on the part before " - ".
    n = _StubNarrator({
        "Daniel - Steady Broadcaster": "v1",
        "George - Warm, Captivating Storyteller": "v2",
        "Sarah - Mature, Reassuring": "v3",
    })
    found = n.find_candidates(["daniel", "GEORGE", "Nonexistent"])
    assert found == {
        "Daniel - Steady Broadcaster": "v1",
        "George - Warm, Captivating Storyteller": "v2",
    }


def test_find_candidates_empty_when_none_match():
    n = _StubNarrator({"Sarah - Mature": "v3"})
    assert n.find_candidates(["Daniel", "Brian"]) == {}
