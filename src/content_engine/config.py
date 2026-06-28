"""All settings in one place: models per agent, loop budgets, quality thresholds.

Conventions enforced here:
- §5.7 Right-size the model: each agent gets the cheapest model that clears its bar. Synthesis-
  heavy stages (Script, Quality, Creative Director) get Opus; mechanical stages get Haiku/Sonnet.
- §5.4 Cap every loop: revise/retry budgets are explicit settings, never magic numbers in code.
- §5.5 Evals gate quality: the pass threshold maps to the 5-point rubric in STRATEGY.md §7.

Settings are env-backed via pydantic-settings (Pydantic v2). Secrets (ANTHROPIC_API_KEY) are
read from the environment / .env and never hard-coded.
"""

from __future__ import annotations

from pydantic import BaseModel, Field
from pydantic_settings import BaseSettings, SettingsConfigDict

# ── Model tiers (latest Claude family; right-size per agent, don't default to biggest) ──
OPUS = "claude-opus-4-8"
SONNET = "claude-sonnet-4-6"
HAIKU = "claude-haiku-4-5-20251001"


class AgentModels(BaseModel):
    """Which model each specialized agent uses. Tune toward the cheapest that clears the bar."""

    ideation: str = SONNET           # divergent idea generation — Sonnet is plenty
    research: str = SONNET           # parallel search + synthesis of findings
    scriptwriter: str = OPUS         # the core craft; thesis + mental model — top tier
    packaging: str = SONNET          # titles, thumbnails copy, descriptions
    production: str = SONNET         # asset/motion direction
    quality: str = OPUS              # evaluator against the rubric — must be sharp
    creative_director: str = OPUS    # governs brand/voice; high judgment


class LoopBudgets(BaseModel):
    """Explicit caps for every agentic loop (§5.4)."""

    quality_max_iterations: int = Field(default=3, ge=1)   # evaluator-optimizer revise cap
    research_max_searches: int = Field(default=6, ge=1)    # parallel search fan-out cap


class Settings(BaseSettings):
    """Top-level configuration, populated from environment / .env."""

    model_config = SettingsConfigDict(
        env_prefix="CONTENT_ENGINE_",
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # Secret — read from ANTHROPIC_API_KEY (no prefix, matching SDK convention).
    anthropic_api_key: str = Field(default="", alias="ANTHROPIC_API_KEY")

    # A safe default model for ad-hoc calls; per-agent overrides live in `models`.
    default_model: str = OPUS

    models: AgentModels = Field(default_factory=AgentModels)
    budgets: LoopBudgets = Field(default_factory=LoopBudgets)

    # Quality gate: a video may ship only if it clears all 5 rubric points (STRATEGY.md §7).
    quality_pass_threshold: int = Field(default=5, ge=1, le=5)

    # How many ranked ideas the Ideation agent produces per batch.
    ideation_batch_size: int = Field(default=10, ge=1)


def load_settings() -> Settings:
    """Load settings from environment / .env. Call once and pass down the pipeline."""
    return Settings()
