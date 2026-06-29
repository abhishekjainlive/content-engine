import { describe, expect, it } from "vitest";

import { clamp01, countUpValue, dashOffset, formatInt, progress, staggerStart, sweepWidthPct } from "./anim";

describe("anim helpers", () => {
  it("clamp01 bounds to [0,1]", () => {
    expect(clamp01(-0.5)).toBe(0);
    expect(clamp01(0.3)).toBe(0.3);
    expect(clamp01(2)).toBe(1);
  });

  it("progress is clamped linear over the range", () => {
    expect(progress(0, 10, 20)).toBe(0); // before
    expect(progress(15, 10, 20)).toBeCloseTo(0.5);
    expect(progress(25, 10, 20)).toBe(1); // after
    expect(progress(5, 10, 10)).toBe(0); // degenerate range, before end
    expect(progress(10, 10, 10)).toBe(1); // degenerate range, at/after end
  });

  it("countUpValue interpolates and clamps", () => {
    expect(countUpValue(0, 95)).toBe(0);
    expect(countUpValue(0.5, 95)).toBeCloseTo(47.5);
    expect(countUpValue(1, 95)).toBe(95);
    expect(countUpValue(2, 95)).toBe(95); // clamped
    expect(countUpValue(0.5, 100, 50)).toBeCloseTo(75); // with `from`
  });

  it("dashOffset goes full->0 as progress 0->1", () => {
    expect(dashOffset(0, 200)).toBe(200); // undrawn
    expect(dashOffset(0.25, 200)).toBe(150);
    expect(dashOffset(1, 200)).toBe(0); // fully drawn
  });

  it("sweepWidthPct maps progress to percent", () => {
    expect(sweepWidthPct(0)).toBe(0);
    expect(sweepWidthPct(0.75)).toBe(75);
    expect(sweepWidthPct(1)).toBe(100);
  });

  it("formatInt rounds and groups", () => {
    expect(formatInt(47.5)).toBe("48");
    expect(formatInt(1234)).toBe("1,234");
  });

  it("staggerStart spaces items by step", () => {
    expect(staggerStart(10, 0, 8)).toBe(10);
    expect(staggerStart(10, 3, 8)).toBe(34);
  });
});
