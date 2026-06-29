// HighlightSweep — an amber underline that sweeps left→right under a phrase, timed to land on
// the spoken words (the "signaling" motif). Wraps inline text; reads tokens from theme.
import React from "react";
import { Easing, interpolate, useCurrentFrame } from "remotion";

import { sweepWidthPct } from "../anim";
import { theme } from "../theme";

export const HighlightSweep: React.FC<{
  children: React.ReactNode;
  startFrame?: number;
  durationInFrames?: number;
  color?: string;
  thickness?: number;
  fontSize?: number;
  textColor?: string;
  weight?: number;
}> = ({
  children,
  startFrame = 0,
  durationInFrames = 22,
  color = theme.colors.accent,
  thickness = 8,
  fontSize = theme.type.lead,
  textColor = theme.colors.paper,
  weight = theme.weight.semibold,
}) => {
  const frame = useCurrentFrame();
  const p = interpolate(frame, [startFrame, startFrame + durationInFrames], [0, 1], {
    easing: Easing.bezier(0.16, 1, 0.3, 1),
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });

  return (
    <span
      style={{
        position: "relative",
        display: "inline-block",
        fontFamily: theme.fonts.body,
        fontSize,
        fontWeight: weight,
        color: textColor,
        whiteSpace: "nowrap",
      }}
    >
      {children}
      <span
        style={{
          position: "absolute",
          left: 0,
          bottom: -(thickness + 2),
          height: thickness,
          width: `${sweepWidthPct(p)}%`,
          backgroundColor: color,
          borderRadius: thickness / 2,
        }}
      />
    </span>
  );
};
