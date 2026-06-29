// Assembly — stitches beats with AUDIO-FIRST timing + transitions. Each beat's on-screen length
// is its narration audio length (durationInFrames from the manifest). Driven by the Python
// assembly manifest (inputProps). Scenes hold once their animation lands while narration plays.
import React from "react";
import { AbsoluteFill, Audio, staticFile } from "remotion";
import { TransitionSeries, linearTiming } from "@remotion/transitions";
import { fade } from "@remotion/transitions/fade";

import { Beat01Hook } from "./scenes/Beat01Hook";
import { Beat13Model } from "./scenes/Beat13Model";
import { RichBeatDemo } from "./scenes/RichBeatDemo";
import { type BeatItem } from "./assembly-timing";
import { STUB_SCRIPT, type ScriptProps } from "./script";
import { theme } from "./theme";

export type { BeatItem } from "./assembly-timing";
export { assemblyDuration } from "./assembly-timing";

export type AssemblyProps = {
  fps: number;
  transitionFrames: number;
  script: ScriptProps;
  beats: BeatItem[];
};

const SCENES: Record<string, React.FC<ScriptProps>> = {
  hook: Beat01Hook,
  broll: RichBeatDemo as React.FC<ScriptProps>, // self-contained; ignores script props
  model: Beat13Model,
};

export const Assembly: React.FC<AssemblyProps> = ({ script, beats, transitionFrames }) => {
  const children: React.ReactNode[] = [];
  beats.forEach((b, i) => {
    const Scene = SCENES[b.sceneId] ?? Beat01Hook;
    children.push(
      <TransitionSeries.Sequence key={`seq-${b.index}`} durationInFrames={b.frames}>
        <Scene {...script} />
        <Audio src={staticFile(b.audioFile)} />
      </TransitionSeries.Sequence>,
    );
    if (i < beats.length - 1) {
      children.push(
        <TransitionSeries.Transition
          key={`tr-${b.index}`}
          presentation={fade()}
          timing={linearTiming({ durationInFrames: transitionFrames })}
        />,
      );
    }
  });

  return (
    <AbsoluteFill style={{ backgroundColor: theme.colors.background }}>
      <TransitionSeries>{children}</TransitionSeries>
    </AbsoluteFill>
  );
};

export const ASSEMBLY_STUB: AssemblyProps = {
  fps: 30,
  transitionFrames: 15,
  script: STUB_SCRIPT,
  beats: [],
};
