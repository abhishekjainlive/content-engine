// KineticBackground — an always-alive, on-brand backdrop. Nothing ever freezes: a slowly drifting
// graphite grid, a breathing amber glow, and floating dots. Continuous (sin/modulo) so it loops
// forever without holds. Sits behind every kinetic beat.
import React from "react";
import { AbsoluteFill, useCurrentFrame } from "remotion";

import { theme } from "../theme";

// Deterministic floating dots (no randomness): {x, y, r, phase, amber}.
const DOTS = [
  { x: 220, y: 240, r: 10, phase: 0.0, amber: true },
  { x: 1650, y: 200, r: 7, phase: 1.2, amber: false },
  { x: 1500, y: 820, r: 12, phase: 2.1, amber: false },
  { x: 360, y: 780, r: 8, phase: 3.4, amber: true },
  { x: 960, y: 140, r: 6, phase: 4.0, amber: false },
  { x: 120, y: 520, r: 9, phase: 5.2, amber: false },
  { x: 1780, y: 540, r: 7, phase: 0.7, amber: true },
];

export const KineticBackground: React.FC = () => {
  const frame = useCurrentFrame();
  const drift = (frame * 0.35) % 80;
  const glow = 0.35 + 0.18 * Math.sin(frame * 0.03);

  return (
    <AbsoluteFill style={{ backgroundColor: theme.colors.background }}>
      <AbsoluteFill
        style={{
          backgroundImage: `linear-gradient(${theme.colors.graphite}22 1px, transparent 1px), linear-gradient(90deg, ${theme.colors.graphite}22 1px, transparent 1px)`,
          backgroundSize: "80px 80px",
          backgroundPosition: `${drift}px ${drift * 0.6}px`,
          opacity: 0.5,
        }}
      />
      <AbsoluteFill
        style={{
          background: `radial-gradient(circle at 50% 42%, ${theme.colors.accent}1f, transparent 58%)`,
          opacity: glow,
        }}
      />
      {DOTS.map((d, i) => (
        <div
          key={i}
          style={{
            position: "absolute",
            left: d.x + Math.sin(frame * 0.02 + d.phase) * 22,
            top: d.y + Math.cos(frame * 0.015 + d.phase) * 18,
            width: d.r,
            height: d.r,
            borderRadius: "50%",
            backgroundColor: d.amber ? theme.colors.accent : theme.colors.graphite,
            opacity: 0.22,
          }}
        />
      ))}
    </AbsoluteFill>
  );
};
