"""The ONE shared Claude wrapper (CLAUDE.md §5.1).

Every model call in the system goes through here — no scattered SDK calls elsewhere. This is
the single place to centralize model selection, tool confinement, token/cost accounting, and
tracing, so the rest of the codebase stays free of SDK details and the SaaS pivot stays cheap.

Implementation: the Claude Agent SDK runs the Claude Code CLI as a subprocess and streams back
messages; `query()` is the entry point. `arun()` is the general call (tools + structured output);
`complete()` is the single-turn, zero-tool special case of it.

TOOL CONFINEMENT (verified against the installed SDK, step 0): `tools=` controls which tools are
AVAILABLE — it is the security boundary. `allowed_tools=` only auto-approves a subset for
non-interactive runs. We always set `tools` explicitly: an agent scoped to ["WebSearch"] cannot
touch Bash/Edit/Write. (`allowed_tools` alone does NOT confine — unlisted tools still run.)

OBSERVABILITY NOTE: on subscription auth, WebSearch/WebFetch run as CLI client tools, so
`usage.server_tool_use` stays 0. We count tool ToolUseBlocks by name ourselves for real
visibility into research activity. (On API billing the server-tool counters do populate.)

AUTH / ToS CONSTRAINT: locally the SDK falls back to your Claude Code subscription (Keychain
OAuth) when no key is set, but Anthropic's terms forbid using claude.ai/subscription login to
power a product for end users — the SaaS deployment MUST set ANTHROPIC_API_KEY (API billing).
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

import anyio
from claude_agent_sdk import (
    AssistantMessage,
    ClaudeAgentOptions,
    ResultMessage,
    ServerToolUseBlock,
    ToolUseBlock,
    query,
)

from .config import Settings, load_settings
from .trace import trace, warn


class LLMError(RuntimeError):
    """Raised when a completion fails (SDK error, empty result, or auth/billing failure)."""


@dataclass(slots=True)
class LLMResult:
    """Everything a caller might need from one model run.

    `complete()` returns just `.text`; tool/structured callers use the richer fields.
    """

    text: str | None
    structured: Any = None              # validated object when an output_schema was given
    usage: dict[str, Any] = field(default_factory=dict)
    cost_usd: float | None = None
    duration_ms: int = 0
    tool_calls: dict[str, int] = field(default_factory=dict)  # tool name -> times invoked
    is_error: bool = False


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

    # ── Single-turn text (unchanged public contract) ──────────────────────────────────────

    def complete(
        self,
        *,
        prompt: str,
        system: str | None = None,
        model: str | None = None,
        stage: str = "llm",
    ) -> str:
        """Run a single-turn, zero-tool completion and return the model's text.

        Synchronous wrapper for today's sequential pipeline; concurrency-heavy stages can await
        `acomplete`/`arun` directly.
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
        """Async single-turn text. Thin wrapper over `arun` with no tools and no schema."""
        result = await self.arun(prompt=prompt, system=system, model=model, stage=stage)
        if result.text is None:
            raise LLMError(f"{stage}: completion returned no text")
        return result.text

    # ── General call: tools + structured output ───────────────────────────────────────────

    async def arun(
        self,
        *,
        prompt: str,
        system: str | None = None,
        model: str | None = None,
        stage: str = "llm",
        tools: list[str] | None = None,
        allowed_tools: list[str] | None = None,
        max_turns: int = 1,
        output_schema: dict[str, Any] | None = None,
    ) -> LLMResult:
        """Run one Claude call and return a structured `LLMResult`.

        Args:
            prompt: the user/input content.
            system: optional system prompt (agents load these from prompts/*.md).
            model: override model id; defaults to settings.default_model.
            stage: tracing label (e.g. "ideation").
            tools: tools AVAILABLE to the model — the confinement boundary. None/[] => no tools
                (pure text). Pass e.g. ["WebSearch", "WebFetch"] for a research agent.
            allowed_tools: subset auto-approved without a permission prompt. Defaults to `tools`
                so an agent's own toolset runs unattended; nothing outside `tools` can run at all.
            max_turns: agent-loop cap (CLAUDE.md §5.4). 1 for single-shot; raise for tool loops.
            output_schema: JSON Schema; when given, the model must emit matching JSON, returned
                already validated on `LLMResult.structured`.
        """
        chosen = model or self._settings.default_model
        tool_set = tools or []
        allow_set = allowed_tools if allowed_tools is not None else tool_set

        trace(stage, f"calling {chosen} ({len(prompt)} chars in) "
                     f"| tools={tool_set or 'none'} | max_turns={max_turns}")

        options = ClaudeAgentOptions(
            system_prompt=system,
            model=chosen,
            max_turns=max_turns,
            tools=tool_set,          # AVAILABILITY — the security boundary (step-0 finding)
            allowed_tools=allow_set,  # auto-approval within tool_set
            setting_sources=[],      # engine prompts drive the call, not our repo's .claude/
            env=self._auth_env(),
            output_format=(
                {"type": "json_schema", "schema": output_schema} if output_schema else None
            ),
        )

        tool_calls: dict[str, int] = {}
        result: ResultMessage | None = None
        try:
            async for message in query(prompt=prompt, options=options):
                if isinstance(message, AssistantMessage):
                    for block in message.content:
                        if isinstance(block, (ToolUseBlock, ServerToolUseBlock)):
                            tool_calls[block.name] = tool_calls.get(block.name, 0) + 1
                elif isinstance(message, ResultMessage):
                    result = message
        except LLMError:
            raise
        except Exception as e:  # SDK/CLI errors (e.g. max-turns) surface as bare exceptions
            raise LLMError(f"{stage}: SDK call failed: {e}") from e

        if result is None:
            raise LLMError(f"{stage}: no ResultMessage returned from query()")
        if result.is_error:
            raise LLMError(
                f"{stage}: completion failed "
                f"(is_error=True, subtype={result.subtype!r}, errors={result.errors})"
            )
        if output_schema is not None and result.structured_output is None:
            raise LLMError(f"{stage}: structured output requested but none returned")

        cost = f"${result.total_cost_usd:.4f}" if result.total_cost_usd is not None else "n/a"
        trace(stage, f"done in {result.duration_ms}ms | cost {cost} "
                     f"| tool_calls={tool_calls or 'none'}")

        return LLMResult(
            text=result.result,
            structured=result.structured_output,
            usage=result.usage or {},
            cost_usd=result.total_cost_usd,
            duration_ms=result.duration_ms,
            tool_calls=tool_calls,
            is_error=result.is_error,
        )

    # ── Auth ──────────────────────────────────────────────────────────────────────────────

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
