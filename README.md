# Content Engine

A **faceless, automated video pipeline** that produces top-tier educational content — and
that is engineered, from day one, to become a **multi-platform SaaS** (YouTube + Instagram)
for founders, marketers, and creators.

We prove the pipeline on our own channel first. The product is the **engine**, not the
channel — every component can be repointed at a different brand, niche, and platform without
rewrites. See [`CLAUDE.md`](CLAUDE.md) for project memory and [`docs/STRATEGY.md`](docs/STRATEGY.md)
for the channel's positioning and quality bar.

## Architecture

A **workflow** of specialized agents, with **agentic loops** only where they pay off:

```
Ideation → Research → Scriptwriter → Packaging → Production → Publish → Analytics
                                ↘ Quality (evaluator-optimizer loop) ↗
   Creative Director  ──(governs brand/voice across Packaging + Production)──
```

Each stage is a focused system prompt plus the minimum tools it needs. We use four composable
patterns: prompt chaining, parallelization (research), evaluator–optimizer (Quality), and
orchestrator–workers (the pipeline).

## Tech stack

- **Python 3.11+**
- **[Claude Agent SDK](https://pypi.org/project/claude-agent-sdk/)** — the production harness
- **pydantic / pydantic-settings** for config, **rich** for tracing

## Project layout

```
src/content_engine/
├── config.py      # all settings: models per agent, budgets, thresholds
├── llm.py         # the ONE shared Claude wrapper — every model call goes through here
├── trace.py       # observability: colored tracing + banners
├── agents/        # one file per specialized agent
├── pipeline/      # orchestrator + the capped loops
└── platforms/     # youtube / instagram adapters (the SaaS multi-platform seam)
```

## Quickstart

```bash
# 1. Install (editable, with dev tools)
pip install -e ".[dev]"

# 2. Configure secrets
cp .env.example .env        # then fill in ANTHROPIC_API_KEY

# 3. Sanity check
python -c "import content_engine; print(content_engine.__version__)"
```

## Status

🚧 **Scaffolding.** The foundation (config, shared LLM wrapper, tracing, package skeleton) is
in place. Agent and pipeline logic land next.
