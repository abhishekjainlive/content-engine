"""Tests for Ideation v1.

Offline tests cover the memory store (init-empty, dedup, persistence) and the agent's grounding
guard (an ungrounded batch is rejected without any LLM call). The end-to-end test runs the real
agent and auto-skips without auth.
"""

from __future__ import annotations

import anyio
import pytest

from content_engine.agents.ideation import IdeationAgent
from content_engine.agents.ideation_memory import (
    IdeationMemoryStore, PublishedItem, normalize_topic,
)
from content_engine.agents.ideation_schemas import IdeaBatch, IdeaCandidate, Pillar, Source
from content_engine.llm import LLMError, LLMResult


def _idea(topic: str, rank: int = 1) -> IdeaCandidate:
    return IdeaCandidate(
        rank=rank, pillar=Pillar.MONEY_AND_MARKETS, topic=topic,
        title_options=["A", "B"], hook_angle="hook", rationale="why",
        trend_evidence=[Source(title="t", url="https://example.com")],
    )


# ── memory store ────────────────────────────────────────────────────────────────────────

def test_store_inits_empty(tmp_path):
    store = IdeationMemoryStore(path=tmp_path / "m.json")
    assert store.data.batches == []
    assert store.data.published == []
    assert store.known_topics() == []


def test_store_dedup_and_persistence(tmp_path):
    p = tmp_path / "m.json"
    store = IdeationMemoryStore(path=p)
    store.add_batch([_idea("Why Coffee Costs So Much"), _idea("The Hidden Math of Rent", 2)])
    store.save()

    assert p.exists()
    reloaded = IdeationMemoryStore(path=p)
    assert len(reloaded.data.batches) == 1
    assert reloaded.is_seen("why coffee COSTS so much")          # normalized match
    assert "Why Coffee Costs So Much" in reloaded.known_topics()
    assert reloaded.next_batch_id() == 2


def test_normalize_topic():
    assert normalize_topic("  Why  Coffee Costs $5?! ") == "why coffee costs 5"


def test_mark_published_marks_seen(tmp_path):
    store = IdeationMemoryStore(path=tmp_path / "m.json")
    store.mark_published(PublishedItem(title="X", pillar="money_and_markets", topic="Inflation 101"))
    assert store.is_seen("inflation 101")


# ── grounding guard (offline) ─────────────────────────────────────────────────────────────

def test_ideation_rejects_ungrounded_batch(tmp_path):
    agent = IdeationAgent(memory=IdeationMemoryStore(path=tmp_path / "m.json"))
    batch = IdeaBatch(ideas=[_idea("anything")])
    ungrounded = LLMResult(text=None, structured=batch.model_dump(), tool_calls={})  # no WebSearch
    from content_engine.agents.base import GroundingError
    with pytest.raises(GroundingError):
        agent._enforce_grounding(ungrounded)


def test_ideation_requires_websearch_tool_declared():
    # The agent must keep WebSearch both available and required (config sanity).
    assert "WebSearch" in IdeationAgent.tools
    assert "WebSearch" in IdeationAgent.required_tools


# ── live end-to-end (auto-skip without auth) ───────────────────────────────────────────────

@pytest.mark.slow
def test_ideation_end_to_end(tmp_path):
    agent = IdeationAgent(memory=IdeationMemoryStore(path=tmp_path / "m.json"))
    try:
        batch = anyio.run(lambda: agent.generate(3))   # small batch to keep the test cheap
    except LLMError as e:
        pytest.skip(f"no working Claude auth available: {e}")

    assert len(batch.ideas) == 3
    assert all(2 <= len(i.title_options) <= 3 for i in batch.ideas)
    assert all(i.trend_evidence for i in batch.ideas)
    # the batch was persisted and indexed for dedup
    assert agent.memory.data.batches and agent.memory.known_topics()
