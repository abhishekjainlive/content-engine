// ModelCard — the signature "here's the model" takeaway lockup: an amber-bordered card on Bone
// Paper that assembles (border draws in, lines stagger). Screenshot-ready — the reusable model.
import React from "react";
import { Easing, interpolate, useCurrentFrame } from "remotion";

import { progress, staggerStart } from "../anim";
import { theme } from "../theme";

export const ModelCard: React.FC<{
  modelName: string;
  lines: string[];
  label?: string;
  startFrame?: number;
}> = ({ modelName, lines, label = "THE MODEL", startFrame = 0 }) => {
  const frame = useCurrentFrame();
  const border = interpolate(frame, [startFrame, startFrame + 18], [0, 8], {
    easing: Easing.bezier(0.16, 1, 0.3, 1),
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });
  const cardIn = progress(frame, startFrame, startFrame + 16);

  return (
    <div
      style={{
        opacity: cardIn,
        backgroundColor: theme.colors.paper,
        border: `${Math.round(border)}px solid ${theme.colors.accent}`,
        borderRadius: theme.radius.lg,
        padding: `${theme.space.xl}px ${theme.space.xxl}px`,
        maxWidth: 1500,
      }}
    >
      <div
        style={{
          fontFamily: theme.fonts.body,
          fontWeight: theme.weight.semibold,
          fontSize: theme.type.label,
          letterSpacing: 4,
          color: theme.colors.oxide,
          marginBottom: theme.space.md,
        }}
      >
        {label}
      </div>
      <div
        style={{
          fontFamily: theme.fonts.headline,
          fontWeight: theme.weight.bold,
          fontSize: theme.type.h2,
          color: theme.colors.background,
          marginBottom: theme.space.lg,
        }}
      >
        {modelName}
      </div>
      {lines.map((line, i) => {
        const lineIn = progress(frame, staggerStart(startFrame + 12, i, 8), staggerStart(startFrame + 12, i, 8) + 14);
        return (
          <div
            key={i}
            style={{
              fontFamily: theme.fonts.body,
              fontSize: theme.type.body,
              color: theme.colors.graphite,
              opacity: lineIn,
              translate: `0 ${(1 - lineIn) * 12}px`,
              marginBottom: theme.space.sm,
            }}
          >
            {line}
          </div>
        );
      })}
    </div>
  );
};
