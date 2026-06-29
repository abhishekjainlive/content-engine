// Beat 1 (hook) — GRAPHICS-DRIVEN continuous motion. Nothing freezes: alive background, a hero
// 95% that counts then repositions, and kinetic phrases that reveal in sync with the narration
// (frames come from the real Brian timestamps). Sub-moments: number → spend → the turn → reframe.
import React from "react";
import { AbsoluteFill, Easing, interpolate, useCurrentFrame } from "remotion";

import { KineticBackground } from "../components/KineticBackground";
import { PhraseReveal } from "../components/PhraseReveal";
import { theme } from "../theme";

export type Beat01Moments = {
  numberFrame: number;
  billionsFrame: number;
  turnFrame: number;
  reframeFrame: number;
  stakesFrame: number;
  durationFrames: number;
};

const windowOpacity = (frame: number, start: number, end: number, fade = 12) =>
  Math.min(
    interpolate(frame, [start, start + fade], [0, 1], { extrapolateLeft: "clamp", extrapolateRight: "clamp" }),
    interpolate(frame, [end - fade, end], [1, 0], { extrapolateLeft: "clamp", extrapolateRight: "clamp" }),
  );

export const Beat01Kinetic: React.FC<Beat01Moments> = (m) => {
  const frame = useCurrentFrame();

  // Hero number: counts up, then on the "turn" shrinks and flies to the top as an anchor.
  const value = interpolate(frame, [m.numberFrame, m.numberFrame + 26], [0, 95], {
    easing: Easing.bezier(0.16, 1, 0.3, 1),
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });
  const turnP = interpolate(frame, [m.turnFrame, m.turnFrame + 24], [0, 1], {
    easing: Easing.bezier(0.16, 1, 0.3, 1),
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });
  const numScale = interpolate(turnP, [0, 1], [1, 0.4]) * (1 + 0.012 * Math.sin(frame * 0.08));
  const numY = interpolate(turnP, [0, 1], [0, -380]);
  const numEntrance = interpolate(frame, [m.numberFrame, m.numberFrame + 14], [0, 1], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });

  const billesOpacity = windowOpacity(frame, m.billionsFrame, m.turnFrame + 6, 10);

  return (
    <AbsoluteFill>
      <KineticBackground />

      {/* Hero 95% — always moving (breathe), repositions on the turn. */}
      <AbsoluteFill style={{ justifyContent: "center", alignItems: "center" }}>
        <div style={{ opacity: numEntrance, translate: `0 ${numY}px`, scale: numScale.toFixed(3) }}>
          <div
            style={{
              display: "inline-flex",
              alignItems: "baseline",
              fontFamily: theme.fonts.headline,
              fontWeight: theme.weight.black,
              fontSize: theme.type.statHero,
              color: theme.colors.text,
              padding: `${theme.space.md}px ${theme.space.lg}px`,
              border: `6px solid ${theme.colors.accent}`,
              borderRadius: theme.radius.md,
              lineHeight: 1,
            }}
          >
            {Math.round(value)}
            <span style={{ fontSize: theme.type.statHero * 0.5 }}>%</span>
          </div>
        </div>
      </AbsoluteFill>

      {/* "$30–40 billion spent" chip below the number, before the turn. */}
      <AbsoluteFill style={{ justifyContent: "center", alignItems: "center" }}>
        <div
          style={{
            marginTop: 360,
            opacity: billesOpacity,
            fontFamily: theme.fonts.body,
            fontWeight: theme.weight.semibold,
            fontSize: theme.type.lead,
            letterSpacing: 1,
            color: theme.colors.paper,
          }}
        >
          after <span style={{ color: theme.colors.accent }}>$30–40 billion</span> spent
        </div>
      </AbsoluteFill>

      {/* The phrase stack: turn → reframe → stakes, one at a time, lower third. */}
      <AbsoluteFill style={{ justifyContent: "flex-end", alignItems: "center", paddingBottom: 220 }}>
        <div style={{ position: "relative", width: 1500, height: 220 }}>
          <div style={{ position: "absolute", inset: 0, opacity: windowOpacity(frame, m.turnFrame, m.reframeFrame), display: "flex", justifyContent: "center", alignItems: "center" }}>
            <PhraseReveal text="Almost no one read the report." startFrame={m.turnFrame} fontSize={theme.type.h1} accentWords={["no", "one"]} />
          </div>
          <div style={{ position: "absolute", inset: 0, opacity: windowOpacity(frame, m.reframeFrame, m.stakesFrame), display: "flex", justifyContent: "center", alignItems: "center" }}>
            <PhraseReveal text="It doesn't say AI failed." startFrame={m.reframeFrame} fontSize={theme.type.h1} accentWords={["failed"]} />
          </div>
          <div style={{ position: "absolute", inset: 0, opacity: windowOpacity(frame, m.stakesFrame, m.durationFrames, 16), display: "flex", justifyContent: "center", alignItems: "center" }}>
            <PhraseReveal text="It says who wins the next decade." startFrame={m.stakesFrame} fontSize={theme.type.h1} accentWords={["wins", "decade"]} />
          </div>
        </div>
      </AbsoluteFill>
    </AbsoluteFill>
  );
};
