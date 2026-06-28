"""Ideation agent v1 — produces a ranked queue of net-new video ideas.

Pipeline-stage one (CLAUDE.md §2). It:
  - reads the channel strategy (docs/STRATEGY.md) and injects it into the prompt,
  - does trend + competitor research via WebSearch/WebFetch, confined through tools= (§5.9),
  - reads/writes the JSON memory store so it never repeats itself and can build on prior work,
  - returns a validated, ranked IdeaBatch, with grounding enforced in code (a batch with zero
    WebSearch calls is rejected as ungrounded — see Agent.required_tools).

Future seams are present but NOT built (see STRATEGY §9): a performance/analytics input and a
scheduler trigger. They are clearly marked below.
"""

from __future__ import annotations

from pathlib import Path

import anyio

from ..trace import trace, warn
from .base import Agent
from .ideation_memory import IdeationMemoryStore
from .ideation_schemas import IdeaBatch

# Repo-level docs/: src/content_engine/agents/ideation.py -> parents[3] is the repo root.
DEFAULT_STRATEGY_PATH = Path(__file__).resolve().parents[3] / "docs" / "STRATEGY.md"


class IdeationAgent(Agent[IdeaBatch]):
    name = "ideation"
    output_model = IdeaBatch
    tools = ["WebSearch", "WebFetch"]     # least privilege: research only (§5.9)
    required_tools = ["WebSearch"]        # grounding enforced in code: must search or fail
    max_turns = 24                        # room for the research loop + structured output (§5.4):
                                          # several WebSearches + WebFetches across pillars, then
                                          # the final StructuredOutput call for a full batch.

    def __init__(
        self,
        *,
        memory: IdeationMemoryStore | None = None,
        strategy_path: str | Path | None = None,
        **kwargs,
    ) -> None:
        super().__init__(**kwargs)
        self.memory = memory or IdeationMemoryStore()
        self.strategy_path = Path(strategy_path) if strategy_path else DEFAULT_STRATEGY_PATH

    def _strategy(self) -> str:
        return self.strategy_path.read_text(encoding="utf-8")

    def _context_block(self, known_topics: list[str]) -> str:
        if known_topics:
            covered = "\n".join(f"- {t}" for t in known_topics)
        else:
            covered = "(none yet — this is the first batch)"
        return (
            "## CHANNEL STRATEGY (binding)\n"
            f"{self._strategy()}\n\n"
            "## ALREADY PROPOSED OR PUBLISHED — do not repeat these topics\n"
            f"{covered}"
        )

    async def generate(
        self,
        n: int | None = None,
        *,
        created_at: str | None = None,
        analytics_feedback: object | None = None,  # SEAM: analytics input — unused in v1
    ) -> IdeaBatch:
        """Generate, validate, ground-check, and persist one ranked idea batch.

        Args:
            n: how many ideas (defaults to config.ideation_batch_size).
            created_at: timestamp to stamp the stored batch (the SDK has no clock; caller stamps).
            analytics_feedback: SEAM — a future performance signal to bias ideation. Accepted but
                intentionally ignored in v1; wiring this in is the analytics-loop milestone.
        """
        if analytics_feedback is not None:
            warn(self.name, "analytics_feedback provided but ignored (v1 seam, not yet wired)")

        n = n or self.settings.ideation_batch_size
        known = self.memory.known_topics()
        trace(self.name, f"generating {n} ideas | {len(known)} topics already covered")

        task = (
            f"Produce a ranked queue of exactly {n} NET-NEW video ideas, best first (rank 1 = top). "
            "Research first with WebSearch before proposing anything."
        )
        batch = await self.run(task, self._context_block(known))

        # Persist: append the batch and update the dedup index, then flush to disk.
        stored = self.memory.add_batch(batch.ideas, created_at=created_at)
        self.memory.save()
        trace(self.name, f"stored batch #{stored.batch_id} ({len(batch.ideas)} ideas)")
        return batch

    def generate_sync(
        self,
        n: int | None = None,
        *,
        created_at: str | None = None,
        analytics_feedback: object | None = None,
    ) -> IdeaBatch:
        """Synchronous wrapper around `generate`."""
        return anyio.run(
            lambda: self.generate(n, created_at=created_at, analytics_feedback=analytics_feedback)
        )

    # ── SEAM: scheduler trigger (NOT built in v1) ──────────────────────────────────────────
    # A future scheduler would call `generate()` on a cadence (e.g. weekly), possibly passing a
    # fresh `analytics_feedback` signal, and hand the top idea to the Research stage. No
    # scheduling logic lives here yet — see STRATEGY §9.
    #
    # ── SEAM: trends data source (NOT built in v1) ─────────────────────────────────────────
    # v1 grounds on live WebSearch reasoning. A future enhancement can inject a dedicated trends
    # feed (YouTube Data API / Google Trends) as structured evidence alongside web results.
