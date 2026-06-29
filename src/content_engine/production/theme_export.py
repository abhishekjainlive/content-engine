"""Export the LOCKED brand tokens into the Remotion subproject's theme file.

The Brand Bible (docs/brand_bible.json) is the SINGLE SOURCE OF TRUTH. This module reads the
active/locked direction and writes video/src/brand-theme.json, which Remotion's theme.ts consumes.
Re-run after any brand change (lock/refine) so the video project stays in sync.
"""

from __future__ import annotations

import json
from pathlib import Path

from ..agents.creative_director import load_brand_bible
from ..agents.creative_director_schemas import BrandDirection
from ..trace import trace

_REPO = Path(__file__).resolve().parents[3]
DEFAULT_THEME_PATH = _REPO / "video" / "src" / "brand-theme.json"

# Canonical token -> keywords matched (case-insensitive) against each swatch's name.
# Keeps the export robust to ordering while mapping the locked First Principles palette to the
# fixed token names the Remotion components rely on.
_TOKEN_KEYWORDS: dict[str, tuple[str, ...]] = {
    "background": ("ink navy", "navy"),
    "paper": ("bone paper", "paper"),
    "accent": ("signal amber", "amber"),
    "graphite": ("graphite", "slate"),
    "oxide": ("oxide", "brick", "red"),
    "text": ("chalk", "white"),
}


class ThemeExportError(RuntimeError):
    """Raised when the brand palette cannot be mapped to the canonical theme tokens."""


def _map_colors(direction: BrandDirection) -> dict[str, str]:
    swatches = direction.palette
    colors: dict[str, str] = {}
    for token, keywords in _TOKEN_KEYWORDS.items():
        match = next(
            (s for s in swatches if any(k in s.name.lower() for k in keywords)), None
        )
        if match is None:
            raise ThemeExportError(
                f"no swatch matched token {token!r} (keywords {keywords}) in direction "
                f"{direction.name!r}; palette names: {[s.name for s in swatches]}"
            )
        colors[token] = match.hex
    return colors


def build_theme(direction: BrandDirection) -> dict:
    """Build the brand-theme dict from a BrandDirection (pure; no I/O)."""
    return {
        "$generated_from": "docs/brand_bible.json",
        "$note": "GENERATED — edit the Brand Bible, then re-run theme_export. Do not hand-edit.",
        "direction": direction.name,
        "colors": _map_colors(direction),
        "fonts": {
            "headline": direction.typography.headline_font,
            "body": direction.typography.body_font,
        },
        "palette": [
            {"role": s.role, "name": s.name, "hex": s.hex} for s in direction.palette
        ],
    }


def export_theme(*, bible_path: str | Path | None = None,
                 out_path: str | Path | None = None) -> Path:
    """Read the locked Brand Bible and write video/src/brand-theme.json. Returns the path."""
    bible = load_brand_bible(bible_path)
    theme = build_theme(bible.selected_direction())
    out = Path(out_path) if out_path else DEFAULT_THEME_PATH
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(theme, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    trace("theme_export", f"wrote {theme['direction']} theme -> {out}")
    return out


if __name__ == "__main__":  # python -m content_engine.production.theme_export
    export_theme()
