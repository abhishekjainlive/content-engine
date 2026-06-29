"""Voiceover seam — narration synthesis behind a swappable Narrator interface (§5.6).

ElevenLabs today; another TTS tomorrow without touching the pipeline. Audio-first timing (real
clip durations driving beat lengths) is wired at assembly; this module just synthesizes audio.

Note: ElevenLabs's commercial terms allow monetized use on paid tiers — confirm the plan before
the channel monetizes. The free tier is fine for auditioning voices.
"""

from __future__ import annotations

import base64
from dataclasses import dataclass
from pathlib import Path
from typing import Protocol

from ..config import Settings, load_settings
from ..trace import trace, warn

_OUTPUT_FORMAT = "mp3_44100_128"


@dataclass(slots=True)
class Narration:
    """Synthesized narration with per-character timing, for narration-synced kinetic typography."""

    text: str
    audio_path: Path
    chars: str
    char_starts_s: list[float]

    def phrase_start(self, phrase: str) -> float | None:
        """Start time (seconds) of `phrase` within the narration, or None if not found."""
        i = self.chars.find(phrase)
        if i < 0:
            i = self.chars.lower().find(phrase.lower())
        return self.char_starts_s[i] if 0 <= i < len(self.char_starts_s) else None

    @property
    def duration_s(self) -> float:
        return self.char_starts_s[-1] if self.char_starts_s else 0.0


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

    def _voice_settings(self, voice_settings: dict | None):
        if not voice_settings:
            return None
        from elevenlabs.types import VoiceSettings  # lazy import

        return VoiceSettings(**voice_settings)

    def synthesize(self, text: str, *, voice_id: str, out_path: Path,
                   voice_settings: dict | None = None) -> Path:
        """Synthesize `text` with `voice_id` to an MP3 at `out_path`."""
        try:
            audio = self._client.text_to_speech.convert(
                voice_id=voice_id, text=text, model_id=self.model_id, output_format=_OUTPUT_FORMAT,
                voice_settings=self._voice_settings(voice_settings),
            )
            out_path.parent.mkdir(parents=True, exist_ok=True)
            with open(out_path, "wb") as f:
                for chunk in audio:
                    f.write(chunk)
        except Exception as e:  # surface API/credit/network errors uniformly
            raise NarratorError(f"synthesis failed for voice {voice_id}: {e}") from e
        trace("voiceover", f"wrote {out_path.name} ({out_path.stat().st_size} bytes)")
        return out_path

    def synthesize_with_timestamps(self, text: str, *, voice_id: str, out_path: Path,
                                   voice_settings: dict | None = None) -> Narration:
        """Synthesize with per-character timing (for narration-synced kinetic typography)."""
        try:
            resp = self._client.text_to_speech.convert_with_timestamps(
                voice_id=voice_id, text=text, model_id=self.model_id, output_format=_OUTPUT_FORMAT,
                voice_settings=self._voice_settings(voice_settings),
            )
            out_path.parent.mkdir(parents=True, exist_ok=True)
            out_path.write_bytes(base64.b64decode(resp.audio_base_64))
            al = resp.alignment
            narration = Narration(
                text=text, audio_path=out_path, chars="".join(al.characters),
                char_starts_s=list(al.character_start_times_seconds),
            )
        except Exception as e:
            raise NarratorError(f"timestamped synthesis failed for voice {voice_id}: {e}") from e
        trace("voiceover", f"wrote {out_path.name} (+timestamps, {narration.duration_s:.1f}s)")
        return narration
