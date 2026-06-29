// Pure animation math — no Remotion/React imports, so it is unit-testable without a browser.
// Components compute eased 0..1 progress with Remotion's interpolate()+Easing, then map values here.

export const clamp01 = (x: number): number => Math.max(0, Math.min(1, x));

/** Linear, clamped progress of `frame` across [start, end] → 0..1. */
export const progress = (frame: number, start: number, end: number): number => {
  if (end <= start) return frame >= end ? 1 : 0;
  return clamp01((frame - start) / (end - start));
};

/** Value of a count-up at a given 0..1 progress. */
export const countUpValue = (p: number, to: number, from = 0): number =>
  from + (to - from) * clamp01(p);

/** SVG stroke-dashoffset for a self-drawing path: full length at p=0, 0 at p=1. */
export const dashOffset = (p: number, pathLength: number): number =>
  pathLength * (1 - clamp01(p));

/** Width (%) of a left-to-right sweep at a given 0..1 progress. */
export const sweepWidthPct = (p: number): number => clamp01(p) * 100;

export const formatInt = (n: number): string => Math.round(n).toLocaleString("en-US");

/** Stagger: the start frame of item `i` given a base, per-item step. */
export const staggerStart = (base: number, i: number, step: number): number => base + i * step;
