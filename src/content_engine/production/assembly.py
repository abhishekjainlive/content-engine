"""Assembly — stitch beats into a video manifest with AUDIO-FIRST timing.

Synthesizes each beat's narration (Brian), measures the real clip duration, and emits a manifest
(the inputProps for the Remotion `Assembly` composition): per beat the scene id, audio file, and
duration-in-frames. Real audio length drives each beat's on-screen length — the script's
`approx_seconds` are only estimates.

This module does synthesis + timing + manifest; the Remotion side renders the manifest with
transitions. Audio/manifest are written under video/public/ (git-ignored).
"""

from __future__ import annotations

import json
import math
from dataclasses import dataclass
from pathlib import Path

from mutagen.mp3 import MP3

from ..agents.scriptwriter_schemas import Script
from ..config import Settings, load_settings
from ..trace import trace
from .visual_director import classify_beat
from .voiceover import ElevenLabsNarrator

_REPO = Path(__file__).resolve().parents[3]
VIDEO_PUBLIC = _REPO / "video" / "public"
AUDIO_DIR = VIDEO_PUBLIC / "audio"
MANIFEST_PATH = VIDEO_PUBLIC / "assembly.json"

# Which Remotion scene renders a given beat (explicit for the proof beats; else by treatment).
_PROOF_SCENES = {1: "hook", 10: "broll", 13: "model"}
_TREATMENT_SCENES = {"b_roll": "broll", "motion_graphic": "hook", "chart": "hook",
                     "illustration": "hook", "photo": "broll"}


class AssemblyError(RuntimeError):
    """Raised when the assembly manifest cannot be built."""


@dataclass(slots=True)
class BeatPlan:
    index: int
    scene_id: str
    audio_file: str
    duration_seconds: float
    frames: int
    chars: int


def audio_duration_seconds(path: Path) -> float:
    return float(MP3(path).info.length)


def _scene_for(index: int, treatment: str) -> str:
    return _PROOF_SCENES.get(index) or _TREATMENT_SCENES.get(treatment, "hook")


def build_assembly(
    script: Script, beat_indices: list[int], *,
    fps: int = 30, transition_frames: int = 15, settings: Settings | None = None,
) -> dict:
    """Synthesize narration for the given beats and write the audio-first assembly manifest."""
    settings = settings or load_settings()
    narrator = ElevenLabsNarrator(settings)

    cands = narrator.find_candidates([settings.selected_voice or "Brian"])
    if not cands:
        raise AssemblyError(f"selected voice {settings.selected_voice!r} not available")
    voice_name, voice_id = next(iter(cands.items()))
    trace("assembly", f"voice = {voice_name} | beats {beat_indices} | audio-first @ {fps}fps")

    plans: list[BeatPlan] = []
    total_chars = 0
    for idx in beat_indices:
        beat = script.beats[idx - 1]
        text = beat.narration
        total_chars += len(text)
        audio_path = AUDIO_DIR / f"beat-{idx:02d}.mp3"
        narrator.synthesize(text, voice_id=voice_id, out_path=audio_path)
        dur = audio_duration_seconds(audio_path)
        frames = math.ceil(dur * fps)
        treatment = classify_beat(idx, beat).treatment
        plans.append(BeatPlan(idx, _scene_for(idx, treatment), f"audio/beat-{idx:02d}.mp3",
                              dur, frames, len(text)))
        trace("assembly", f"beat {idx}: {dur:.1f}s ({frames}f) -> {plans[-1].scene_id}")

    manifest = {
        "fps": fps,
        "transitionFrames": transition_frames,
        "script": script.model_dump(mode="json"),
        "beats": [
            {"index": p.index, "sceneId": p.scene_id, "audioFile": p.audio_file,
             "frames": p.frames, "durationSeconds": round(p.duration_seconds, 2)}
            for p in plans
        ],
        "totalChars": total_chars,
        "totalFrames": sum(p.frames for p in plans) - transition_frames * (len(plans) - 1),
    }
    MANIFEST_PATH.parent.mkdir(parents=True, exist_ok=True)
    MANIFEST_PATH.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    trace("assembly", f"manifest -> {MANIFEST_PATH} | {manifest['totalChars']} chars "
                      f"| ~{manifest['totalFrames'] / fps:.0f}s")
    return manifest
