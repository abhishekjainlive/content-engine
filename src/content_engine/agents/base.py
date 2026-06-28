"""Reusable base for every specialized agent (CLAUDE.md §2, §5).

An Agent is pure compute: prompt + confined tools -> validated Pydantic output. It deliberately
knows nothing about files, web, or persistence — agents that need those (e.g. Ideation's memory)
compose them around this base, keeping the base trivially reusable and testable.

What the base gives every agent:
  - System prompt loaded from prompts/<name>.md          (§5.2 prompts live in files)
  - Model chosen from config by the agent's name         (§5.7 right-size the model)
  - All model/tool calls routed through llm.py            (§5.1 one shared wrapper)
  - Tracing via trace.py                                  (§5.3 trace everything)
  - Validated Pydantic output                             (output discipline)
  - Least-privilege tools via `tools=` (allowlist)        (§5.9 tools= is the boundary)
  - GROUNDING ENFORCED IN CODE: declare `required_tools`; if the model didn't actually call
    them, the run is a hard failure — a strong prompt is not trusted to guarantee research.
"""

from __future__ import annotations

from pathlib import Path
from typing import Generic, TypeVar

import anyio
from pydantic import BaseModel, ValidationError

from ..config import Settings, load_settings
from ..llm import LLM, LLMResult
from ..trace import error, trace, warn

OutputT = TypeVar("OutputT", bound=BaseModel)

# Repo-level prompts/ dir: src/content_engine/agents/base.py -> parents[3] is the repo root.
DEFAULT_PROMPTS_DIR = Path(__file__).resolve().parents[3] / "prompts"


class AgentError(RuntimeError):
    """Base error for agent-layer failures (grounding, validation)."""


class GroundingError(AgentError):
    """A required tool was never invoked — the output is ungrounded and is rejected."""


class OutputValidationError(AgentError):
    """The model's structured output did not match the agent's Pydantic schema."""


class Agent(Generic[OutputT]):
    """Subclass and set the class attributes; the machinery below is shared.

    Class attributes a subclass MUST set:
        name:         e.g. "ideation" -> prompts/ideation.md and config.models.ideation
        output_model: a Pydantic v2 model the result is validated against

    Optional class attributes:
        tools:          tools made AVAILABLE to the model (allowlist). [] = single-turn, no tools.
        required_tools: subset of `tools` that MUST be called or the run fails (grounding).
        max_turns:      agent-loop cap (CLAUDE.md §5.4). 1 for single-shot; raise for tool loops.
        model_key:      override which config.models.* field to use (defaults to `name`).
    """

    name: str = ""
    output_model: type[OutputT]
    tools: list[str] = []
    required_tools: list[str] = []
    max_turns: int = 1
    model_key: str | None = None

    def __init__(
        self,
        llm: LLM | None = None,
        settings: Settings | None = None,
        prompts_dir: str | Path | None = None,
    ) -> None:
        if not self.name:
            raise ValueError(f"{type(self).__name__} must set a class-level `name`")
        if not getattr(self, "output_model", None):
            raise ValueError(f"{type(self).__name__} must set a class-level `output_model`")
        # required_tools must be a subset of the declared (available) tools — else it can never
        # be satisfied, and it would silently mask a misconfiguration.
        missing = set(self.required_tools) - set(self.tools)
        if missing:
            raise ValueError(
                f"{type(self).__name__}: required_tools {sorted(missing)} are not in tools "
                f"{self.tools} — required tools must be available."
            )

        self.settings = settings or load_settings()
        self.llm = llm or LLM(self.settings)
        self.prompts_dir = Path(prompts_dir) if prompts_dir else DEFAULT_PROMPTS_DIR
        # Metrics from the most recent run (cost, tool_calls, usage) — for observability (§5.3).
        self.last_result: LLMResult | None = None

    # ── Resolution hooks (overridable) ────────────────────────────────────────────────────

    def system_prompt(self) -> str:
        """Load the versioned system prompt from prompts/<name>.md."""
        path = self.prompts_dir / f"{self.name}.md"
        try:
            return path.read_text(encoding="utf-8")
        except FileNotFoundError as e:
            raise AgentError(f"{self.name}: system prompt not found at {path}") from e

    def model(self) -> str:
        """Pick this agent's model from config (right-sized per agent)."""
        key = self.model_key or self.name
        chosen = getattr(self.settings.models, key, None)
        if chosen is None:
            warn(self.name, f"no config.models.{key}; using default_model")
            return self.settings.default_model
        return chosen

    def build_prompt(self, task: str, context: str | None = None) -> str:
        """Compose the user-turn prompt. Override to inject strategy/memory/etc.

        Default: the task, optionally followed by a context block.
        """
        if context:
            return f"{task}\n\n{context}"
        return task

    # ── Execution ─────────────────────────────────────────────────────────────────────────

    async def run(
        self,
        task: str,
        context: str | None = None,
        *,
        tools: list[str] | None = None,
        required_tools: list[str] | None = None,
        max_turns: int | None = None,
    ) -> OutputT:
        """Run the agent and return validated, grounded output.

        The keyword overrides default to the class attributes; pass them to vary a single call —
        e.g. a `refine` path that may use tools but should not be *required* to (required_tools=[]).
        """
        result = await self.llm.arun(
            prompt=self.build_prompt(task, context),
            system=self.system_prompt(),
            model=self.model(),
            stage=self.name,
            tools=self.tools if tools is None else tools,
            max_turns=self.max_turns if max_turns is None else max_turns,
            output_schema=self.output_model.model_json_schema(),
        )
        self.last_result = result
        self._enforce_grounding(result, required_tools)
        return self._validate(result)

    def run_sync(self, task: str, context: str | None = None) -> OutputT:
        """Synchronous wrapper around `run` for today's sequential pipeline."""
        return anyio.run(lambda: self.run(task, context))

    # ── Guards ────────────────────────────────────────────────────────────────────────────

    def _enforce_grounding(self, result: LLMResult, required_tools: list[str] | None = None) -> None:
        """Reject output if any required tool was not actually invoked (grounding in code).

        `required_tools` defaults to the class attribute; pass [] to skip the check for one call.
        """
        required = self.required_tools if required_tools is None else required_tools
        not_called = [t for t in required if result.tool_calls.get(t, 0) < 1]
        if not_called:
            error(self.name, f"required tool(s) not called: {not_called} "
                             f"(tool_calls={result.tool_calls or 'none'})")
            raise GroundingError(
                f"{self.name}: required tool(s) {not_called} were not called — output is "
                f"ungrounded and rejected (tool_calls={result.tool_calls or 'none'})."
            )

    def _validate(self, result: LLMResult) -> OutputT:
        """Validate the structured output against the agent's Pydantic model."""
        if result.structured is None:
            raise OutputValidationError(f"{self.name}: no structured output to validate")
        try:
            validated = self.output_model.model_validate(result.structured)
        except ValidationError as e:
            raise OutputValidationError(f"{self.name}: output failed schema validation: {e}") from e
        trace(self.name, f"output validated as {self.output_model.__name__}")
        return validated
