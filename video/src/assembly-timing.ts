// Pure assembly-timing math — no Remotion/theme imports, so it is unit-testable without a browser.
export type BeatItem = { index: number; sceneId: string; audioFile: string; frames: number };

/** Total timeline length: sum of beat frames minus the transition overlaps between them. */
export const assemblyDuration = (beats: BeatItem[], transitionFrames: number): number => {
  const total =
    beats.reduce((s, b) => s + b.frames, 0) - transitionFrames * Math.max(0, beats.length - 1);
  return Math.max(1, total);
};
