"""The ONE shared Claude wrapper (CLAUDE.md §5.1).

Every model call in the system goes through here — no scattered SDK calls elsewhere. This is
the single place to centralize model selection, retries, token accounting, and tracing, so the
rest of the codebase stays free of SDK details and the SaaS pivot stays cheap.

Implementation: the Claude Agent SDK runs the Claude Code CLI as a subprocess and streams back
messages; `query()` is the single-turn entry point. We force one turn with no tools for plain
text completions; tools get added per-agent later (e.g. the Research agent).

AUTH / ToS CONSTRAINT: locally the SDK falls back to your Claude Code subscription (Keychain
OAuth) when no key is set, but Anthropic's terms forbid using claude.ai/subscription login to
power a product for end users — the SaaS deployment MUST set ANTHROPIC_API_KEY (API billing).
"""

from __future__ import annotations

import anyio
from claude_agent_sdk import ClaudeAgentOptions, ResultMessage, query

from .config import Settings, load_settings
from .trace import trace, warn


class LLMError(RuntimeError):
    """Raised when a completion fails (SDK error, empty result, or auth/billing failure)."""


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
        """Run a single-turn completion and return the model's text output.

        Synchronous wrapper around `acomplete` for today's sequential pipeline; concurrency-
        heavy stages (e.g. parallel research) can await `acomplete` directly.

        Args:
            prompt: the user/input content for this turn.
            system: optional system prompt (agents load these from prompts/*.md).
            model: override model id; defaults to settings.default_model.
            stage: label for tracing (e.g. "Scriptwriter").

        Returns:
            The model's text response.
        """
        return anyio.run(
            lambda: self.acomplete(prompt=prompt, system=system, model=model, stage=stage)
        )

    async def acomplete(
        self,
        *,
        prompt: str,
        system: str | None = None,
        model: str | None = None,
        stage: str = "llm",
    ) -> str:
        """Async core: single-turn, no tools, text in → text out."""
        chosen = model or self._settings.default_model
        trace(stage, f"calling {chosen} ({len(prompt)} chars in)")

        options = ClaudeAgentOptions(
            system_prompt=system,
            model=chosen,
            max_turns=1,         # single turn — no agent loop (CLAUDE.md §5.4)
            allowed_tools=[],    # pure text completion; tools added per-agent later
            setting_sources=[],  # the engine's prompts drive the call, not our repo's .claude/
            env=self._auth_env(),
        )

        result: ResultMessage | None = None
        async for message in query(prompt=prompt, options=options):
            if isinstance(message, ResultMessage):
                result = message

        if result is None:
            raise LLMError(f"{stage}: no ResultMessage returned from query()")
        if result.is_error or result.result is None:
            raise LLMError(
                f"{stage}: completion failed "
                f"(is_error={result.is_error}, subtype={result.subtype!r})"
            )

        cost = f"${result.total_cost_usd:.4f}" if result.total_cost_usd is not None else "n/a"
        trace(stage, f"done in {result.duration_ms}ms | cost {cost} | usage {result.usage}")
        return result.result

    def _auth_env(self) -> dict[str, str]:
        """Pass the API key through if configured; otherwise fall back to the CLI's own auth.

        Empty dict => the SDK uses CLAUDE_CODE_OAUTH_TOKEN or the Keychain subscription login.
        A real key => API billing (required for the SaaS deployment per the ToS note above).
        """
        if self._settings.anthropic_api_key:
            return {"ANTHROPIC_API_KEY": self._settings.anthropic_api_key}
        warn("llm", "no ANTHROPIC_API_KEY set — falling back to Claude Code subscription login")
        return {}


def complete(prompt: str, *, system: str | None = None, model: str | None = None,
             stage: str = "llm") -> str:
    """Module-level convenience wrapper around a default LLM instance."""
    return LLM().complete(prompt=prompt, system=system, model=model, stage=stage)
