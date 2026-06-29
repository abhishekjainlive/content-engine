// ThesisCard — the signature open: a small amber label + the one thesis in editorial serif,
// fading and rising in. Reserved, confident, on the Ink Navy ground.
import React from "react";
import { Easing, interpolate, useCurrentFrame } from "remotion";

import { theme } from "../theme";

export const ThesisCard: React.FC<{
  thesis: string;
  label?: string;
  startFrame?: number;
}> = ({ thesis, label = "THE THESIS", startFrame = 0 }) => {
  const frame = useCurrentFrame();
  const opacity = interpolate(frame, [startFrame, startFrame + 25], [0, 1], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });
  const y = interpolate(frame, [startFrame, startFrame + 30], [40, 0], {
    easing: Easing.bezier(0.16, 1, 0.3, 1),
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });

  return (
    <div style={{ maxWidth: 1400, textAlign: "center", opacity, translate: `0 ${y}px` }}>
      <div
        style={{
          fontFamily: theme.fonts.body,
          fontWeight: theme.weight.semibold,
          fontSize: theme.type.label,
          letterSpacing: 4,
          color: theme.colors.accent,
          marginBottom: theme.space.lg,
        }}
      >
        {label}
      </div>
      <div
        style={{
          fontFamily: theme.fonts.headline,
          fontWeight: theme.weight.semibold,
          fontSize: theme.type.h1,
          lineHeight: 1.1,
          color: theme.colors.text,
        }}
      >
        {thesis}
      </div>
    </div>
  );
};
