// KineticAssembly — stitches the graphics-driven beats. Uses a plain <Series> (sequential), so
// each beat's narration plays back-to-back with NO overlap (fixes the line-to-line audio bug from
// the crossfading TransitionSeries). Each beat fades in over the shared navy for a soft join.
import React from "react";
import { AbsoluteFill, Audio, Series, interpolate, staticFile, useCurrentFrame } from "remotion";

import { Beat01Kinetic, type Beat01Moments } from "./scenes/Beat01Kinetic";
import { Beat06Reflow, type Beat06Moments } from "./scenes/Beat06Reflow";
import { theme } from "./theme";

export type KBeat = {
  index: number;
  sceneId: string;
  audioFile: string;
  frames: number;
  moments: Record<string, number>;
};
export type KineticProps = { fps: number; beats: KBeat[] };

const FadeIn: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const frame = useCurrentFrame();
  const o = interpolate(frame, [0, 12], [0, 1], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
  return <AbsoluteFill style={{ opacity: o }}>{children}</AbsoluteFill>;
};

const renderScene = (b: KBeat) =>
  b.sceneId === "reflow"
    ? <Beat06Reflow {...(b.moments as unknown as Beat06Moments)} />
    : <Beat01Kinetic {...(b.moments as unknown as Beat01Moments)} />;

export const KineticAssembly: React.FC<KineticProps> = ({ beats }) => (
  <AbsoluteFill style={{ backgroundColor: theme.colors.background }}>
    <Series>
      {beats.map((b) => (
        <Series.Sequence key={b.index} durationInFrames={b.frames}>
          <FadeIn>
            {renderScene(b)}
            <Audio src={staticFile(b.audioFile)} />
          </FadeIn>
        </Series.Sequence>
      ))}
    </Series>
  </AbsoluteFill>
);

export const KINETIC_STUB: KineticProps = { fps: 30, beats: [] };
