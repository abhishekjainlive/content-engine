# CLAUDE.md — Project Memory

> This file is read automatically by Claude Code at the start of every session.
> It is the project's long-term memory: what we're building, how it's architected,
> and the conventions every contributor (human or agent) must follow.
> Keep it concise and current. When a convention changes, change it here first.

---

## 1. What we're building

**A faceless, automated video pipeline that produces top-tier educational content** —
and that is engineered, from day one, to become a **multi-platform SaaS** (YouTube + Instagram)
for founders, marketers, and creators.

- We prove the pipeline on **our own channel** first.
- The channel's positioning, voice, and quality bar live in `docs/STRATEGY.md` — read it.
- The product is the **engine**, not the channel. Every component must be repointable at a
  different brand, niche, and platform without rewrites.

## 2. Architecture — a content pipeline of specialized agents

The system is a **workflow** (predefined stages) with **agentic loops** inside specific stages.
This follows Anthropic's "start simple, add autonomy only where it pays" principle.

```
Ideation → Research → Scriptwriter → Packaging → Production → Publish → Analytics
                                ↘ Quality (evaluator-optimizer loop) ↗
   Creative Director  ──(governs brand/voice across Packaging + Production)──
```

Each stage is a **specialized agent**: a focused system prompt + the minimum tools it needs.
We deliberately use four of Anthropic's composable patterns:
- **Prompt chaining** — stages pass structured outputs down the line.
- **Parallelization** — research runs multiple searches concurrently.
- **Evaluator–optimizer** — the Quality agent scores output and sends it back to revise (capped).
- **Orchestrator–workers** — the pipeline orchestrator coordinates the stage agents.

## 3. Tech stack

- **Language:** Python 3.11+.
- **Core:** the **Claude Agent SDK** (the production harness Claude Code itself is built on).
  *(We confirm exact SDK APIs against current docs before using them — never guess an API.)*
- **Secrets:** `.env` (git-ignored). Never commit keys. `.env.example` documents required vars.
- **Dependencies:** declared in `pyproject.toml`.

## 4. Repo structure (target)

```
youtube-engine/
├── CLAUDE.md               # this file — project memory
├── README.md
├── pyproject.toml
├── .env.example
├── docs/
│   ├── STRATEGY.md         # channel positioning, pillars, quality bar
│   └── BRAND_BIBLE.md      # visual identity + emotional promise (Creative Director owns)
├── src/content_engine/
│   ├── config.py           # all settings: models per agent, budgets, thresholds
│   ├── llm.py              # ONE shared Claude wrapper (DRY) — all calls go through here
│   ├── trace.py            # observability: colored tracing + banners
│   ├── agents/             # one file per specialized agent
│   ├── pipeline/           # orchestrator + the capped loops
│   └── platforms/          # youtube / instagram adapters (SaaS multi-platform seam)
├── prompts/                # system prompts as versioned files (editable, reviewable)
├── evals/                  # quality rubric + eval harness
├── videos/<slug>/          # TRACKED approved per-video deliverables (e.g. script.json/.md)
├── data/                   # gitignored transient runtime artifacts (run outputs, JSON twins)
└── .claude/
    ├── agents/             # Claude Code subagents for the DEV workflow
    └── commands/           # custom slash commands
```

## 5. Conventions (non-negotiable)

1. **One shared LLM wrapper.** Every model call goes through `llm.py`. No scattered SDK calls.
2. **Prompts live in files** under `prompts/`, not buried in code. They are versioned and reviewed.
3. **Trace everything.** Each agent logs what it's doing via `trace.py`. Observability is not optional.
4. **Cap every loop.** Any revise/retry loop has an explicit max-iteration budget (loop engineering).
5. **Evals gate quality.** The Quality agent scores against the rubric in `docs/STRATEGY.md` §7.
6. **Modular & platform-agnostic.** Core logic never hard-codes "YouTube." Platform specifics live
   in `platforms/`. This is what makes the SaaS pivot cheap.
7. **Right-size the model.** Use the cheapest model that clears the quality bar for each agent
   (configured in `config.py`). Don't default everything to the largest model.
8. **Vendor-neutral, no key leakage, clean public-repo hygiene.**
9. **Least privilege.** Every agent declares its minimal toolset via `tools=`; allowlist, never
   denylist. `tools=` is the security boundary (`allowed_tools` only auto-approves — it does not
   confine, and denylists get routed around). All tool scoping goes through `llm.py`.
10. **Deliverables vs. transient artifacts.** Approved per-video deliverables live tracked under
    `videos/<slug>/` (the canonical version-controlled record, e.g. `script.json`/`script.md`);
    `data/` holds gitignored transient runtime artifacts. Promote to `videos/<slug>/` on approval.

## 6. How we work (the agentic loop)

For any non-trivial task, follow: **research → plan → execute → review → ship.**
- **Research/plan first.** Understand the relevant files and state the plan before editing.
- **Small, reviewable changes.** Prefer incremental commits over giant rewrites.
- **Review with evals/tests.** Don't mark work done until it passes its checks.
- **Keep context clean.** Delegate file-heavy or isolated subtasks to subagents that return
  a condensed summary, rather than flooding the main context.

## 7. Definition of done

A change is done when: it follows the conventions above, has a passing check or eval where
applicable, updates docs/CLAUDE.md if a convention changed, and leaks no secrets.

---
*Living document. Start simple, measure, improve. Last anchored to `docs/STRATEGY.md`.*
