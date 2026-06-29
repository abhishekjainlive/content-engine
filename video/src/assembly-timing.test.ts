import { describe, expect, it } from "vitest";

import { assemblyDuration, type BeatItem } from "./assembly-timing";

const beat = (frames: number): BeatItem => ({ index: 0, sceneId: "hook", audioFile: "a.mp3", frames });

describe("assemblyDuration", () => {
  it("sums beat frames minus transition overlaps", () => {
    // 100 + 200 + 300 - 2*15 = 570
    expect(assemblyDuration([beat(100), beat(200), beat(300)], 15)).toBe(570);
  });

  it("single beat has no transition subtraction", () => {
    expect(assemblyDuration([beat(120)], 15)).toBe(120);
  });

  it("empty timeline clamps to at least 1 frame", () => {
    expect(assemblyDuration([], 15)).toBe(1);
  });
});
