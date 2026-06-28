"""Persistent memory for the Ideation agent — past idea batches + a published list.

A tiny JSON store under data/ so Ideation never repeats itself and can build on prior work. It
holds the history of generated batches, a published list, and a normalized index of seen topics
used for dedup. Initialized empty on first use.

The live store (data/ideation_memory.json) is git-ignored runtime state; only data/.gitkeep is
tracked. This is plain persistence — it does no model calls.
"""

from __future__ import annotations

import json
import re
from pathlib import Path

from pydantic import BaseModel, Field

from .ideation_schemas import IdeaCandidate

# Repo-level data/ dir: src/content_engine/agents/ideation_memory.py -> parents[3] is repo root.
DEFAULT_DATA_DIR = Path(__file__).resolve().parents[3] / "data"
DEFAULT_STORE_PATH = DEFAULT_DATA_DIR / "ideation_memory.json"


def normalize_topic(topic: str) -> str:
    """Normalize a topic to a dedup key (lowercased, alphanumeric words joined by single spaces)."""
    return " ".join(re.findall(r"[a-z0-9]+", topic.lower()))


class StoredBatch(BaseModel):
    batch_id: int
    created_at: str | None = None       # stamped by the caller (the SDK has no clock)
    ideas: list[IdeaCandidate]


class PublishedItem(BaseModel):
    title: str
    pillar: str
    published_at: str | None = None
    topic: str | None = None


class IdeationMemory(BaseModel):
    """The full on-disk document."""

    version: int = 1
    batches: list[StoredBatch] = Field(default_factory=list)
    published: list[PublishedItem] = Field(default_factory=list)
    seen_topics: list[str] = Field(default_factory=list)  # normalized dedup keys


class IdeationMemoryStore:
    """Load/save wrapper around the JSON document. Creates an empty store on first use."""

    def __init__(self, path: str | Path | None = None) -> None:
        self.path = Path(path) if path else DEFAULT_STORE_PATH
        self.data = self._load()

    def _load(self) -> IdeationMemory:
        if self.path.exists():
            return IdeationMemory.model_validate_json(self.path.read_text(encoding="utf-8"))
        return IdeationMemory()  # empty init

    def save(self) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.path.write_text(self.data.model_dump_json(indent=2), encoding="utf-8")

    # ── reads ───────────────────────────────────────────────────────────────────────────

    def known_topics(self) -> list[str]:
        """Human-readable list of topics already proposed or published (for prompt exclusions)."""
        proposed = [idea.topic for b in self.data.batches for idea in b.ideas]
        published = [p.topic for p in self.data.published if p.topic]
        # de-dup while preserving order
        seen, out = set(), []
        for t in proposed + published:
            k = normalize_topic(t)
            if k and k not in seen:
                seen.add(k)
                out.append(t)
        return out

    def is_seen(self, topic: str) -> bool:
        return normalize_topic(topic) in set(self.data.seen_topics)

    # ── writes ──────────────────────────────────────────────────────────────────────────

    def next_batch_id(self) -> int:
        return max((b.batch_id for b in self.data.batches), default=0) + 1

    def add_batch(self, ideas: list[IdeaCandidate], created_at: str | None = None) -> StoredBatch:
        """Append a new batch and update the seen-topics index. Caller persists via save()."""
        batch = StoredBatch(batch_id=self.next_batch_id(), created_at=created_at, ideas=ideas)
        self.data.batches.append(batch)
        seen = set(self.data.seen_topics)
        for idea in ideas:
            seen.add(normalize_topic(idea.topic))
        self.data.seen_topics = sorted(seen)
        return batch

    def mark_published(self, item: PublishedItem) -> None:
        self.data.published.append(item)
        self.data.seen_topics = sorted(set(self.data.seen_topics) |
                                       ({normalize_topic(item.topic)} if item.topic else set()))
