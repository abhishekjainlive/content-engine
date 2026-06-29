// PhraseReveal — kinetic typography: words rise/fade in, staggered, at a start frame, then keep a
// subtle continuous float so the line is never static. Optional amber keyword emphasis. The core
// "spoken phrase animates on screen in sync with narration" device.
import React from "react";
import { Easing, interpolate, useCurrentFrame } from "remotion";

import { theme } from "../theme";

const norm = (w: string) => w.toLowerCase().replace(/[^a-z0-9]/g, "");

export const PhraseReveal: React.FC<{
  text: string;
  startFrame: number;
  fontSize?: number;
  color?: string;
  weight?: number;
  accentWords?: string[];
  align?: "left" | "center";
  maxWidth?: number;
  staggerPerWord?: number;
}> = ({
  text,
  startFrame,
  fontSize = theme.type.h2,
  color = theme.colors.text,
  weight = theme.weight.bold,
  accentWords = [],
  align = "center",
  maxWidth = 1500,
  staggerPerWord = 2.5,
}) => {
  const frame = useCurrentFrame();
  const words = text.split(" ");
  const accent = new Set(accentWords.map(norm));

  return (
    <div
      style={{
        display: "flex",
        flexWrap: "wrap",
        columnGap: "0.26em",
        rowGap: "0.1em",
        justifyContent: align === "center" ? "center" : "flex-start",
        maxWidth,
        fontFamily: theme.fonts.headline,
        fontWeight: weight,
        fontSize,
        lineHeight: 1.08,
        textAlign: align,
      }}
    >
      {words.map((w, i) => {
        const wStart = startFrame + i * staggerPerWord;
        const p = interpolate(frame, [wStart, wStart + 10], [0, 1], {
          easing: Easing.bezier(0.16, 1, 0.3, 1),
          extrapolateLeft: "clamp",
          extrapolateRight: "clamp",
        });
        const float = Math.sin((frame - wStart) * 0.05 + i) * 2.2; // alive after reveal
        const isAccent = accent.has(norm(w));
        return (
          <span
            key={i}
            style={{
              display: "inline-block",
              opacity: p,
              translate: `0 ${(1 - p) * 20 + float}px`,
              color: isAccent ? theme.colors.accent : color,
            }}
          >
            {w}
          </span>
        );
      })}
    </div>
  );
};
