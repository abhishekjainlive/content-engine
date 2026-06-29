"""Voiceover seam — narration synthesis behind a swappable Narrator interface (§5.6).

ElevenLabs today; another TTS tomorrow without touching the pipeline. Audio-first timing (real
clip durations driving beat lengths) is wired at assembly; this module just synthesizes audio.

Note: ElevenLabs's commercial terms allow monetized use on paid tiers — confirm the plan before
the channel monetizes. The free tier is fine for auditioning voices.
"""

from __future__ import annotations

from pathlib import Path
from typing import Protocol

from ..config import Settings, load_settings
from ..trace import trace, warn

_OUTPUT_FORMAT = "mp3_44100_128"


class NarratorError(RuntimeError):
    """Raised when narration synthesis cannot proceed (missing key, no voice, API failure)."""


class Narrator(Protocol):
    def synthesize(self, text: str, *, voice_id: str, out_path: Path) -> Path: ...


class ElevenLabsNarrator:
    """ElevenLabs text-to-speech. Confirmed API: text_to_speech.convert() -> Iterator[bytes]."""

    def __init__(self, settings: Settings | None = None) -> None:
        self._settings = settings or load_settings()
        if not self._settings.elevenlabs_api_key:
            raise NarratorError("ELEVENLABS_API_KEY not set (add it to .env)")
        from elevenlabs.client import ElevenLabs  # imported lazily so the dep is optional

        self._client = ElevenLabs(api_key=self._settings.elevenlabs_api_key)
        self.model_id = self._settings.elevenlabs_model_id

    def list_voices(self) -> dict[str, str]:
        """All voices available to this account: {name: voice_id}."""
        res = self._client.voices.get_all()
        return {v.name: v.voice_id for v in res.voices}

    def find_candidates(self, names: list[str]) -> dict[str, str]:
        """Match requested names against available voices by leading name token.

        ElevenLabs names carry a descriptor suffix (e.g. "Daniel - Steady Broadcaster"), so we key
        on the part before " - " and match that (case-insensitive).
        """
        available = self.list_voices()
        index: dict[str, tuple[str, str]] = {}
        for full, vid in available.items():
            lead = full.split(" - ")[0].strip().lower()
            index.setdefault(lead, (full, vid))
        found: dict[str, str] = {}
        for n in names:
            hit = index.get(n.lower())
            if hit:
                found[hit[0]] = hit[1]
            else:
                warn("voiceover", f"candidate voice {n!r} not available on this account")
        return found

    def synthesize(self, text: str, *, voice_id: str, out_path: Path) -> Path:
        """Synthesize `text` with `voice_id` to an MP3 at `out_path`."""
        try:
            audio = self._client.text_to_speech.convert(
                voice_id=voice_id, text=text, model_id=self.model_id, output_format=_OUTPUT_FORMAT,
            )
            out_path.parent.mkdir(parents=True, exist_ok=True)
            with open(out_path, "wb") as f:
                for chunk in audio:
                    f.write(chunk)
        except Exception as e:  # surface API/credit/network errors uniformly
            raise NarratorError(f"synthesis failed for voice {voice_id}: {e}") from e
        trace("voiceover", f"wrote {out_path.name} ({out_path.stat().st_size} bytes)")
        return out_path
