"""Stock-media seam — fetches B-roll/photo assets behind a swappable StockProvider interface.

Pexels (free) today; another provider tomorrow without changing callers. The Visual Director's
b_roll/photo treatments produce a `stock_query`; this turns it into a downloadable asset.

Pexels free API: get a key at https://www.pexels.com/api/ (free, ~200 req/hr, 20k/month).
Attribution is appreciated but not required; commercial use is allowed.
"""

from __future__ import annotations

from pathlib import Path
from typing import Protocol

from ..config import Settings, load_settings
from ..trace import trace

_PHOTO_URL = "https://api.pexels.com/v1/search"
_VIDEO_URL = "https://api.pexels.com/videos/search"


class StockError(RuntimeError):
    """Raised when a stock lookup or download fails."""


class StockProvider(Protocol):
    def search_photo(self, query: str) -> str: ...
    def search_video(self, query: str) -> str: ...
    def download(self, url: str, out_path: Path) -> Path: ...


class PexelsStock:
    def __init__(self, settings: Settings | None = None) -> None:
        self._key = (settings or load_settings()).pexels_api_key
        if not self._key:
            raise StockError("PEXELS_API_KEY not set (add it to .env; free key at pexels.com/api)")
        import requests  # lazy import; requests ships with the elevenlabs dep

        self._requests = requests

    def _get(self, url: str, params: dict) -> dict:
        r = self._requests.get(url, headers={"Authorization": self._key}, params=params, timeout=30)
        r.raise_for_status()
        return r.json()

    def search_photo(self, query: str, *, orientation: str = "landscape") -> str:
        data = self._get(_PHOTO_URL, {"query": query, "per_page": 1, "orientation": orientation})
        photos = data.get("photos") or []
        if not photos:
            raise StockError(f"no Pexels photo for {query!r}")
        return photos[0]["src"]["large2x"]

    def search_video(self, query: str, *, orientation: str = "landscape") -> str:
        data = self._get(_VIDEO_URL, {"query": query, "per_page": 5, "orientation": orientation})
        videos = data.get("videos") or []
        if not videos:
            raise StockError(f"no Pexels video for {query!r}")
        files = [f for f in videos[0]["video_files"] if f.get("file_type") == "video/mp4"]
        if not files:
            raise StockError(f"no mp4 file for {query!r}")
        # Prefer the file closest to 1080p so the download stays light but crisp.
        files.sort(key=lambda f: abs((f.get("height") or 0) - 1080))
        return files[0]["link"]

    def download(self, url: str, out_path: Path) -> Path:
        r = self._requests.get(url, timeout=120)
        r.raise_for_status()
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_bytes(r.content)
        trace("stock", f"downloaded {out_path.name} ({len(r.content)} bytes)")
        return out_path
