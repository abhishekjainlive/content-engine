# video/ — Remotion render subproject (Production stage)

The Node + Remotion (TypeScript) engine that turns an approved **Script JSON** + the **locked
brand theme** into an MP4. Driven by the Python `VideoRenderer` seam
(`src/content_engine/production/renderer.py`) via subprocess — the engine is swappable.

**Defaults:** 1920×1080 / 30fps / h264. **Remotion:** 4.0.x. **Node:** ≥18.

> **Licensing:** Remotion is free for individuals / companies ≤3 people; larger/commercial use
> needs a paid Company License. See the note in `renderer.py` (matters for the SaaS pivot).

## Setup

```bash
cd video
npm install
npx skills add remotion-dev/skills           # Remotion agent skill (git-ignored, dev aid)
```

The brand theme is generated from the Brand Bible (single source of truth):

```bash
# from repo root:
python -m content_engine.production.theme_export   # writes video/src/brand-theme.json
```

## Develop / render

```bash
npm run studio                                 # interactive Remotion Studio
npx remotion still Starter out/frame.png --frame=60
npx remotion render Starter out/starter.mp4
```

## Structure

- `src/index.ts` → `registerRoot` · `src/Root.tsx` → registers compositions
- `src/brand-theme.json` — GENERATED tokens (do not hand-edit; re-run `theme_export`)
- `src/theme.ts` — loads tokens + Fraunces/Inter (`@remotion/google-fonts`)
- `src/Starter.tsx` — pipeline/brand-wiring proof (Steps 0–1; **not** the real video)
- _next:_ `src/components/` (ThesisCard, ModelCard, FrameworkBuilder, HighlightSweep, NumberRoll, Chart) + `src/Video.tsx` (beats → `<Series>`)
