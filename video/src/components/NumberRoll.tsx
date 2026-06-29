// NumberRoll — counts up to a figure with an ease-out settle, then (optionally) an amber box.
// Signature for "the number that matters" beats (e.g. the 95%). Reads tokens from theme.
import React from "react";
import { Easing, interpolate, useCurrentFrame } from "remotion";

import { countUpValue, formatInt } from "../anim";
import { theme } from "../theme";

export const NumberRoll: React.FC<{
  to: number;
  suffix?: string;
  startFrame?: number;
  durationInFrames?: number;
  fontSize?: number;
  color?: string;
  boxed?: boolean;
  fontFamily?: string;
  fontWeight?: number;
}> = ({
  to,
  suffix = "",
  startFrame = 0,
  durationInFrames = 45,
  fontSize = theme.type.statHero,
  color = theme.colors.text,
  boxed = false,
  fontFamily = theme.fonts.headline,
  fontWeight = theme.weight.bold,
}) => {
  const frame = useCurrentFrame();
  const p = interpolate(frame, [startFrame, startFrame + durationInFrames], [0, 1], {
    easing: Easing.bezier(0.16, 1, 0.3, 1),
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });
  const value = countUpValue(p, to);
  const settle = interpolate(p, [0, 0.85, 1], [0.96, 1.03, 1], { extrapolateRight: "clamp" });

  // Amber box draws in once the number has essentially settled.
  const boxIn = interpolate(
    frame,
    [startFrame + durationInFrames - 4, startFrame + durationInFrames + 10],
    [0, 1],
    { extrapolateLeft: "clamp", extrapolateRight: "clamp" },
  );

  return (
    <div
      style={{
        display: "inline-flex",
        alignItems: "baseline",
        fontFamily,
        fontWeight,
        fontSize,
        lineHeight: 1,
        color,
        scale: settle.toFixed(3),
        padding: boxed ? `${theme.space.md}px ${theme.space.lg}px` : 0,
        border: boxed ? `${Math.round(6 * boxIn)}px solid ${theme.colors.accent}` : "none",
        borderRadius: boxed ? theme.radius.md : 0,
      }}
    >
      <span>{formatInt(value)}</span>
      {suffix ? <span style={{ fontSize: fontSize * 0.5, marginLeft: 4 }}>{suffix}</span> : null}
    </div>
  );
};
