"""Kinetic-style proof build — synthesize narration WITH timestamps and map key phrases to frames.

Drives the graphics-driven Remotion `Kinetic` composition: each beat gets per-moment start frames
derived from the real Brian narration timing, so kinetic typography lands in sync with the words.
Builds the 2 proof beats (1 = hook, 6 = dynamo reflow).
"""

from __future__ import annotations

import json
import math
from pathlib import Path

from ..agents.scriptwriter_schemas import Script
from ..config import Settings, load_settings
from ..trace import trace
from .voiceover import ElevenLabsNarrator, NarratorError, Narration

_REPO = Path(__file__).resolve().parents[3]
VIDEO_PUBLIC = _REPO / "video" / "public"
AUDIO_DIR = VIDEO_PUBLIC / "audio"
KINETIC_MANIFEST = VIDEO_PUBLIC / "kinetic.json"


def _resolve_voice(narrator: ElevenLabsNarrator, settings: Settings) -> str:
    cands = narrator.find_candidates([settings.selected_voice or "Brian"])
    if not cands:
        raise NarratorError(f"selected voice {settings.selected_voice!r} not available")
    return next(iter(cands.values()))


def _moment(narration: Narration, candidates: list[str], default_s: float, fps: int) -> int:
    for c in candidates:
        t = narration.phrase_start(c)
        if t is not None:
            return round(t * fps)
    return round(default_s * fps)


def build_kinetic_proof(script: Script, *, fps: int = 30, tail_frames: int = 30,
                        settings: Settings | None = None) -> dict:
    settings = settings or load_settings()
    narrator = ElevenLabsNarrator(settings)
    voice_id = _resolve_voice(narrator, settings)
    trace("kinetic", f"voice={settings.selected_voice} | synthesizing beats 1 & 6 with timestamps")

    # ── Beat 1 (hook) ──
    n1 = narrator.synthesize_with_timestamps(
        script.beats[0].narration, voice_id=voice_id, out_path=AUDIO_DIR / "k-beat-01.mp3")
    d1 = math.ceil(n1.duration_s * fps) + tail_frames
    beat1 = {
        "index": 1, "sceneId": "hook", "audioFile": "audio/k-beat-01.mp3", "frames": d1,
        "moments": {
            "numberFrame": _moment(n1, ["95%", "95"], 0.8, fps),
            "billionsFrame": _moment(n1, ["billion"], 4.0, fps),
            "turnFrame": _moment(n1, ["Almost no one", "no one has actually"], 18.0, fps),
            "reframeFrame": _moment(n1, ["doesn't say", "AI failed"], 24.0, fps),
            "stakesFrame": _moment(n1, ["next decade", "going to win"], 30.0, fps),
            "durationFrames": d1,
        },
    }

    # ── Beat 6 (dynamo reflow) ──
    n6 = narrator.synthesize_with_timestamps(
        script.beats[5].narration, voice_id=voice_id, out_path=AUDIO_DIR / "k-beat-06.mp3")
    d6 = math.ceil(n6.duration_s * fps) + tail_frames
    beat6 = {
        "index": 6, "sceneId": "reflow", "audioFile": "audio/k-beat-06.mp3", "frames": d6,
        "moments": {
            "centralFrame": _moment(n6, ["steam engine", "factory owners"], 0.6, fps),
            "reflowFrame": _moment(n6, ["unit drive", "one small motor"], 8.0, fps),
            "payoffFrame": _moment(n6, ["redesign", "gain came"], 28.0, fps),
            "durationFrames": d6,
        },
    }

    manifest = {
        "fps": fps,
        "beats": [beat1, beat6],
        "totalChars": len(script.beats[0].narration) + len(script.beats[5].narration),
    }
    KINETIC_MANIFEST.parent.mkdir(parents=True, exist_ok=True)
    KINETIC_MANIFEST.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    trace("kinetic", f"manifest -> {KINETIC_MANIFEST} | {manifest['totalChars']} chars "
                     f"| beat1 {d1}f, beat6 {d6}f")
    return manifest
