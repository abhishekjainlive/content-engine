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
    idea_scorer: str = SONNET        # rubric scoring from given content — Sonnet judgment
    research: str = SONNET           # parallel search + synthesis of findings
    scriptwriter: str = OPUS         # the core craft; thesis + mental model — top tier
    packaging: str = SONNET          # titles, thumbnails copy, descriptions
    production: str = SONNET         # asset/motion direction
    quality: str = OPUS              # evaluator against the rubric — must be sharp
    creative_director: str = OPUS    # governs brand/voice; high judgment


class LoopBudgets(BaseModel):
    """Explicit caps for every agentic loop (§5.4)."""

    quality_max_iterations: int = Field(default=3, ge=1)   # evaluator-optimizer revise cap
    research_max_searches: int = Field(default=12, ge=1)   # deep-research search-depth cap.
    # NOTE: deep research is the expensive stage — each search/fetch is a model turn, so raising
    # this raises both latency and cost. The Research agent derives its turn budget from this.
    creative_director_max_searches: int = Field(default=6, ge=1)  # brand research: grounded, not bloated


class ScoringWeights(BaseModel):
    """Idea Scorer rubric weights — all tunable here (balanced defaults).

    Three buckets, eight attributes. Weights are RELATIVE: the scorer normalizes each bucket's
    weight by the bucket total and each attribute's weight by its bucket total, so they always
    sum to 1.0 in the composite regardless of the raw numbers you set here. The composite is
    100 * Σ(effective_weight * score/5), i.e. percent-of-max. (Math lives in code, not the model.)
    """

    # Bucket weights
    demand: float = 0.40
    reach: float = 0.30
    fit_and_edge: float = 0.30

    # DEMAND attributes (within-bucket weights)
    search_demand_now: float = 1 / 3        # SEAM: model estimate now; trends/keyword API later
    momentum_durability: float = 1 / 3      # SEAM: model estimate now; trends API later
    hook_strength: float = 1 / 3

    # REACH attributes
    cross_domain_breadth: float = 0.5
    relatability: float = 0.5

    # FIT_AND_EDGE attributes
    brand_pillar_fit: float = 1 / 3
    competitive_whitespace: float = 1 / 3
    audience_quality: float = 1 / 3


class QualityWeights(BaseModel):
    """Quality-evaluator dimension weights (balanced defaults — all equal, tunable).

    Weights are RELATIVE: the evaluator normalizes them to sum to 1.0, so the composite is
    100 * Σ(normalized_weight * score/5), percent-of-max. Five dimensions map to STRATEGY §7's
    quality bar; three add engagement/honesty. Raise any weight to emphasize it.
    """

    thesis: float = 1.0                 # §7.1 one sharp, defensible thesis
    mental_model: float = 1.0           # §7.2 reusable mental model
    accuracy_sourcing: float = 1.0      # §7.3 accurate & sourced
    hook: float = 1.0                   # §7.4 hooks hard in ~15s
    net_new: float = 1.0                # §7.5 net-new, not templated
    retention_structure: float = 1.0    # open loops, re-hooks, pacing
    intellectual_honesty: float = 1.0   # honest handling of contested/uncertain claims
    voice_fit: float = 1.0              # voice/style fit (STRATEGY §8)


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

    # Voiceover (ElevenLabs). Key read from ELEVENLABS_API_KEY (no prefix).
    elevenlabs_api_key: str = Field(default="", alias="ELEVENLABS_API_KEY")
    elevenlabs_model_id: str = "eleven_multilingual_v2"   # high-quality narration model
    # "Measured authority" candidates to audition (calm, credible, mid-tone). selected_voice is
    # set once we pick; downstream voiceover uses it.
    # Documentary-narrator picks (middle-aged, formal/mature, narrative/educational use-cases).
    voice_candidates: list[str] = Field(
        default_factory=lambda: ["Daniel", "George", "Brian", "Eric", "Bill"]
    )
    selected_voice: str | None = "Brian"   # LOCKED: Brian — Deep, Resonant and Comforting

    # Stock media (Pexels — free API key from https://www.pexels.com/api/). Key read from
    # PEXELS_API_KEY. Used by the Visual Director's b_roll/photo treatments.
    pexels_api_key: str = Field(default="", alias="PEXELS_API_KEY")

    # A safe default model for ad-hoc calls; per-agent overrides live in `models`.
    default_model: str = OPUS

    models: AgentModels = Field(default_factory=AgentModels)
    budgets: LoopBudgets = Field(default_factory=LoopBudgets)
    scoring: ScoringWeights = Field(default_factory=ScoringWeights)
    quality: QualityWeights = Field(default_factory=QualityWeights)

    # Quality gate: minimum weighted composite (0-100) for a script to PASS (STRATEGY.md §7).
    quality_pass_threshold: float = Field(default=80.0, ge=0, le=100)

    # How many ranked ideas the Ideation agent produces per batch.
    ideation_batch_size: int = Field(default=10, ge=1)

    # Scriptwriter defaults (style is the experimentation seam — see scriptwriter.py).
    script_default_style: str = "measured_authority"
    script_target_minutes_min: int = Field(default=8, ge=1)
    script_target_minutes_max: int = Field(default=14, ge=1)


def load_settings() -> Settings:
    """Load settings from environment / .env. Call once and pass down the pipeline."""
    return Settings()
