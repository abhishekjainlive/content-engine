# Content Engine — a multi-agent system for automated video content

> **What it is:** an end-to-end, multi-agent pipeline that turns a niche into research-grounded,
> quality-gated, brand-consistent video content — built to find out *how far fully-automated
> content production can actually go*, and where it hits a wall.
>
> **Why I built it:** to build (and learn, hands-on) a genuinely advanced agentic system —
> the patterns, the harness, the tradeoffs — on the Claude Agent SDK. The most valuable output
> turned out to be the *finding*, not the video. More on that below.

---

## What this demonstrates

A working, tested, multi-agent system exercising the patterns that matter in applied agentic engineering:

- **Multi-agent pipeline** of specialized agents, each a focused system prompt + the *minimum* tools it needs.
- **Anthropic's composable patterns** — prompt chaining, parallelized research, an **evaluator–optimizer loop** (capped), orchestrator/worker coordination.
- **A shared LLM harness** — every model call routes through one wrapper (retries, model selection, tracing, cost accounting).
- **Loop engineering** — every revise/retry loop has an explicit budget and a human-escalation exit; nothing spins forever.
- **Evals as a gate** — an LLM-judge quality agent scores each script against a rubric, with *quoted evidence per dimension* so the (fallible) judge is auditable.
- **Context engineering & memory** — least-context-per-agent, condensed hand-offs, and a persistent **episodic memory** store (so the ideation agent never repeats a past topic).
- **Least-privilege tool security** — each agent declares its exact toolset; `tools=` is the hard allowlist boundary (see the security finding below).
- **Structured I/O** — validated Pydantic schemas flow between stages (prompt chaining on typed objects, not prose).
- **Swappable provider seams** — rendering, narration, and stock-asset sourcing all sit behind interfaces, so vendors are replaceable (the SaaS / portability seam).
- **Right-sized models** — cheapest model that clears each agent's bar, configured in one place.

**Tech:** Python 3.11 · Claude Agent SDK · pydantic / pydantic-settings · rich · Remotion (TypeScript) for programmatic video · ElevenLabs (TTS) · Pexels (stock) · pytest + vitest (~80 tests).

---

## Architecture

```
Ideation → Idea Scorer → Research → Scriptwriter ⇄ Quality (evaluator–optimizer, capped)
                                         │
                          Creative Director (brand) → Production (Remotion)
```

Each stage emits a **validated, typed artifact** and a human-readable Markdown twin. The model
is treated as one node in a data flow: write to storage → retrieve the relevant slice → inject
into context → the next stage consumes the typed output.

**Built and working:** Ideation (idea batches with episodic-memory dedup), **Idea Scorer** (a
configurable weighted rubric, model-rates / code-computes), **Research** (live web search,
primary-source verification, intellectual-honesty flags), **Scriptwriter** (hook + retention
structure + revise path), **Quality** (8-dimension judge + the capped evaluator–optimizer loop),
**Creative Director** (a grounded Brand Bible), and the **Production** scaffolding (brand-token
theme, Remotion component library, TTS voiceover, stock + a visual-director, audio-first assembly).

**Designed as clean seams, not yet built:** a full end-to-end orchestrator, Packaging,
Publishing, the analytics feedback loop, and a creative-experimentation/optimizer layer.

---

## Engineering decisions worth calling out

These are the choices that separate a senior build from a prototype:

1. **One shared `llm.py` wrapper.** Agents never touch the SDK directly, so retries, model
   swaps, and cost tracking live in exactly one place. This is what makes the system portable.
2. **`tools=` is the security boundary — an empirically-verified finding.** A denylist for tool
   restriction *did not hold* (the agent routed around it). Only an **allowlist** via `tools=`
   actually confines an agent. This is now a project-wide convention: least privilege, every
   agent declares its minimal toolset. *(Discovered by testing, not assumed.)*
3. **Grounding enforced in code, not hoped for in the prompt.** Research/ideation runs that make
   zero web-search calls are *rejected* as ungrounded — using the tool-call counter, because
   subscription-mode usage telemetry reads zero and can't be trusted.
4. **Evaluator–optimizer with a human exit.** Quality scores the script; if it fails, the
   scriptwriter revises; capped at N iterations, then it escalates to a human. The LLM judge is
   treated as fallible and must cite quoted evidence for every score.
5. **Audio-first timing.** Real narration durations drive each scene's length (measured from the
   rendered audio), rather than guessed estimates — so voice and visuals stay in sync.
6. **Cost discipline.** Per-agent model right-sizing; the per-call overhead of the SDK harness
   was measured and documented, with the raw Messages API noted as the cheaper path for any
   future high-volume stage.

---

## The finding (the most valuable output)

I set out to fully automate top-tier video. Here is the honest result, and it's the part I'd
actually present in an interview:

**Agentic automation reached top-tier on the *reasoning and synthesis* layer.** The idea
scoring, the research (sourced, with the headline statistic's nuance *caught* — it conflates two
distinct claims — and self-report bias flagged), the 95/100 script, and the quality evals are
genuinely strong, and they automate cleanly and cheaply.

**It hit a hard ceiling on *top-tier audiovisual production*.** Across two distinct approaches
(a stock-footage documentary style and a kinetic-motion-graphics style) plus tuned TTS, the
output read as "competent but AI." Natural voice ultimately needs a human; *gripping* motion is
a taste-and-editing craft that automation imitates but doesn't yet match on a small budget.

**The transferable lesson** — and the one most relevant to advising on real deployments —
is the classic tradeoff stated concretely: *top-tier, fully-autonomous, and cheap — pick two.*
The right place to point agents is the **reasoning, research, structuring, and evaluation**
layers, where they have a genuine edge; keep humans on the **taste-critical last mile**. A
useful product built on this engine would automate everything *through* a polished script and
storyboard, then hand off to a human (or a hybrid) for the final voice and edit.

---

## Repo map

```
src/content_engine/
├── config.py          # all settings: per-agent models, loop budgets, thresholds
├── llm.py             # the ONE shared Claude wrapper (single + tool-using modes)
├── trace.py           # observability
├── agents/            # ideation, idea_scorer, research, scriptwriter, quality, creative_director (+ schemas)
├── pipeline/          # the capped evaluator–optimizer loop
├── production/        # theme export, renderer seam, voiceover, stock, visual director, assembly
└── platforms/         # multi-platform seam
prompts/               # every agent's system prompt, versioned as files
video/                 # Remotion (TypeScript) — brand-token theme + component library
docs/                  # STRATEGY.md (positioning + quality bar), BRAND_BIBLE.md (visual identity)
CLAUDE.md              # project memory: architecture + non-negotiable conventions
```

---

## Getting started

**Python engine**

```bash
pip install -e ".[dev]"          # install (editable, with dev tools)
cp .env.example .env             # then add your keys (see below)
pytest -q -m "not slow"          # run the offline test suite
```

**Video subproject** (Remotion / TypeScript)

```bash
cd video
npm install
npm run check                    # typecheck + unit tests
npm run studio                   # preview the compositions in Remotion Studio
```

**Keys** (`.env`, all git-ignored): `ANTHROPIC_API_KEY` is *optional locally* — the Claude Agent
SDK falls back to a Claude Code / Max subscription login — and *required* for hosted/API use;
`ELEVENLABS_API_KEY` (narration TTS) and `PEXELS_API_KEY` (free stock) are needed only for the
live production stages. You can read and test the bulk of the code without any keys.

---

## What I'd do next

- **Hybrid production**: automate through script + storyboard + assets; human voice + final edit.
- **Repoint the engine** at a domain where the *automated output itself* is the deliverable
  (research briefs, structured content) — playing to where automation actually has the edge.
- Build the deferred stages (orchestrator, analytics feedback, experimentation layer) to close
  the learning loop.

---

## License

[MIT](LICENSE).

*Built with the Claude Agent SDK and Claude Code, directing and reviewing the implementation —
architecture, conventions, and the calls above are mine.*
