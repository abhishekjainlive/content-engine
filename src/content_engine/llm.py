"""The ONE shared Claude wrapper (CLAUDE.md §5.1).

Every model call in the system goes through here — no scattered SDK calls elsewhere. This is
the single place to centralize model selection, retries, token accounting, and tracing, so the
rest of the codebase stays free of SDK details and the SaaS pivot stays cheap.

NOTE: This is the scaffolding seam. The exact Claude Agent SDK call surface is confirmed against
current docs before wiring it in (CLAUDE.md §3 — never guess an API). `complete()` defines the
stable internal contract the agents code against; its body is filled in the next step.
"""

from __future__ import annotations

from .config import Settings, load_settings
from .trace import trace


class LLM:
    """Shared entry point for all Claude calls.

    Construct once (typically from the pipeline orchestrator) and hand to each agent, or use the
    module-level `complete()` helper for simple cases.
    """

    def __init__(self, settings: Settings | None = None) -> None:
        self._settings = settings or load_settings()

    @property
    def settings(self) -> Settings:
        return self._settings

    def complete(
        self,
        *,
        prompt: str,
        system: str | None = None,
        model: str | None = None,
        stage: str = "llm",
    ) -> str:
        """Run a single completion and return the model's text output.

        Args:
            prompt: the user/input content for this turn.
            system: optional system prompt (agents load these from prompts/*.md).
            model: override model id; defaults to settings.default_model.
            stage: label for tracing (e.g. "Scriptwriter").

        Returns:
            The model's text response.
        """
        chosen = model or self._settings.default_model
        trace(stage, f"calling {chosen} ({len(prompt)} chars in)")
        # TODO(scaffolding): wire to the Claude Agent SDK once its call surface is confirmed
        # against current docs. Keeping this contract stable lets agents be built against it now.
        raise NotImplementedError(
            "LLM.complete is a scaffolding stub — Claude Agent SDK wiring lands next."
        )


def complete(prompt: str, *, system: str | None = None, model: str | None = None,
             stage: str = "llm") -> str:
    """Module-level convenience wrapper around a default LLM instance."""
    return LLM().complete(prompt=prompt, system=system, model=model, stage=stage)
