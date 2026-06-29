"""VideoRenderer seam — Python orchestrates, the Remotion subproject renders.

Rendering hides behind the VideoRenderer Protocol so the engine is swappable (§5.6): Remotion
today, something else tomorrow, without touching the pipeline.

LICENSING NOTE (Remotion): Remotion is FREE for individuals and companies of up to 3 people, but
LARGER teams / commercial products need a paid Remotion Company License. Fine for proving the
channel now; the SaaS pivot (CLAUDE.md §1) must budget for the Company License OR swap in a
differently-licensed renderer behind this same VideoRenderer seam. Keeping this boundary clean is
exactly what makes that swap cheap. See https://remotion.dev/license .

Status: Steps 0-1 wire the toolchain + brand theme. `render()` targets the full "Video"
composition, which is built in later steps (signature components + assembly); the pure helpers
(props/manifest) are usable and tested now.
"""

from __future__ import annotations

import hashlib
import json
import subprocess
from dataclasses import dataclass
from pathlib import Path
from typing import Protocol

from ..agents.creative_director_schemas import BrandDirection
from ..agents.scriptwriter_schemas import Script
from ..trace import trace

_REPO = Path(__file__).resolve().parents[3]
VIDEO_DIR = _REPO / "video"
VIDEOS_OUT = _REPO / "videos"   # tracked per-video deliverables (CLAUDE.md §5.10)

# Project render defaults.
WIDTH, HEIGHT, FPS, CODEC = 1920, 1080, 30, "h264"


class VideoRenderer(Protocol):
    """Renders an approved Script + locked brand direction into a video file."""

    def render(self, script: Script, direction: BrandDirection, *, slug: str) -> Path: ...


def build_props(script: Script, direction: BrandDirection) -> dict:
    """The inputProps handed to the Remotion composition (Script + theme tokens)."""
    return {
        "script": script.model_dump(mode="json"),
        "brand": {
            "direction": direction.name,
            "fonts": {
                "headline": direction.typography.headline_font,
                "body": direction.typography.body_font,
            },
            "palette": [{"role": s.role, "name": s.name, "hex": s.hex} for s in direction.palette],
        },
        "render": {"width": WIDTH, "height": HEIGHT, "fps": FPS, "codec": CODEC},
    }


def build_manifest(props: dict, *, slug: str, output: str, generated_at: str | None) -> dict:
    """A tracked record of WHAT was rendered (props hash + specs) — the version-controlled trace.

    The MP4 itself is a git-ignored binary; this manifest is the durable, diffable record.
    """
    props_bytes = json.dumps(props, sort_keys=True).encode("utf-8")
    beats = props["script"].get("beats", [])
    return {
        "slug": slug,
        "composition": "Video",
        "output": output,
        "render": props["render"],
        "brand_direction": props["brand"]["direction"],
        "script_runtime_seconds": props["script"].get("total_runtime_seconds"),
        "beats": len(beats),
        "props_sha256": hashlib.sha256(props_bytes).hexdigest(),
        "generated_at": generated_at,   # stamped by caller (no clock in this layer)
    }


@dataclass(slots=True)
class RemotionRenderer:
    """Invokes the Remotion subproject via subprocess to render the 'Video' composition."""

    video_dir: Path = VIDEO_DIR

    def render(
        self, script: Script, direction: BrandDirection, *, slug: str,
        generated_at: str | None = None,
    ) -> Path:
        out_dir = VIDEOS_OUT / slug
        out_dir.mkdir(parents=True, exist_ok=True)
        mp4 = out_dir / "video.mp4"
        props = build_props(script, direction)
        props_path = out_dir / "render-props.json"     # git-ignored input
        props_path.write_text(json.dumps(props, indent=2), encoding="utf-8")

        trace("production", f"rendering '{slug}' -> {mp4} ({WIDTH}x{HEIGHT}/{FPS}fps/{CODEC})")
        subprocess.run(
            ["npx", "remotion", "render", "Video", str(mp4),
             f"--props={props_path}", f"--codec={CODEC}"],
            cwd=self.video_dir, check=True,
        )

        manifest = build_manifest(props, slug=slug, output="video.mp4", generated_at=generated_at)
        (out_dir / "render-manifest.json").write_text(
            json.dumps(manifest, indent=2) + "\n", encoding="utf-8"
        )
        trace("production", f"wrote render-manifest.json (props {manifest['props_sha256'][:12]})")
        return mp4
