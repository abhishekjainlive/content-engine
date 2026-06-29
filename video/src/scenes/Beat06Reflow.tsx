// Beat 6 (dynamo) — the before→after REFLOW, graphics-driven and always in motion. A single
// CENTRAL MOTOR wired to clustered machines (belts) reorganizes into a UNIT-DRIVE production line
// (each machine its own motor), live. Captions reveal in sync with the Brian narration.
import React from "react";
import { AbsoluteFill, Easing, interpolate, useCurrentFrame } from "remotion";

import { KineticBackground } from "../components/KineticBackground";
import { PhraseReveal } from "../components/PhraseReveal";
import { theme } from "../theme";

export type Beat06Moments = {
  centralFrame: number;
  reflowFrame: number;
  payoffFrame: number;
  durationFrames: number;
};

const CENTRAL = { x: 960, y: 220 };
// 5 machines: clustered under the central motor (before) → even production line (after).
const BEFORE = [
  { x: 560, y: 470 }, { x: 760, y: 540 }, { x: 960, y: 560 }, { x: 1160, y: 540 }, { x: 1360, y: 470 },
];
const AFTER = [
  { x: 360, y: 540 }, { x: 660, y: 540 }, { x: 960, y: 540 }, { x: 1260, y: 540 }, { x: 1560, y: 540 },
];
const lerp = (a: number, b: number, t: number) => a + (b - a) * t;

const windowOpacity = (frame: number, start: number, end: number, fade = 12) =>
  Math.min(
    interpolate(frame, [start, start + fade], [0, 1], { extrapolateLeft: "clamp", extrapolateRight: "clamp" }),
    interpolate(frame, [end - fade, end], [1, 0], { extrapolateLeft: "clamp", extrapolateRight: "clamp" }),
  );

export const Beat06Reflow: React.FC<Beat06Moments> = (m) => {
  const frame = useCurrentFrame();
  const reflowP = interpolate(frame, [m.reflowFrame, m.reflowFrame + 55], [0, 1], {
    easing: Easing.bezier(0.16, 1, 0.3, 1),
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });
  const beltDraw = interpolate(frame, [m.centralFrame, m.centralFrame + 28], [0, 1], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
  const beltFade = interpolate(reflowP, [0, 0.5], [1, 0], { extrapolateRight: "clamp" });
  const centralFade = interpolate(reflowP, [0, 0.5], [1, 0], { extrapolateRight: "clamp" });
  const unitIn = interpolate(reflowP, [0.45, 1], [0, 1], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
  const nodes = BEFORE.map((b, i) => ({
    x: lerp(b.x, AFTER[i].x, reflowP) + Math.sin(frame * 0.05 + i) * 3,
    y: lerp(b.y, AFTER[i].y, reflowP) + Math.cos(frame * 0.045 + i) * 3,
  }));

  return (
    <AbsoluteFill>
      <KineticBackground />
      <svg width={1920} height={1080} viewBox="0 0 1920 1080" style={{ position: "absolute" }}>
        {/* BEFORE: belts from the central motor to each machine (draw in, then fade on reflow). */}
        {nodes.map((n, i) => {
          const len = Math.hypot(n.x - CENTRAL.x, n.y - CENTRAL.y);
          return (
            <line
              key={`belt-${i}`} x1={CENTRAL.x} y1={CENTRAL.y} x2={n.x} y2={n.y}
              stroke={theme.colors.graphite} strokeWidth={3} opacity={beltFade}
              strokeDasharray={len} strokeDashoffset={len * (1 - beltDraw)}
            />
          );
        })}
        {/* AFTER: production-line connectors between machines (draw in during reflow). */}
        {nodes.slice(0, -1).map((n, i) => {
          const next = nodes[i + 1];
          const len = Math.hypot(next.x - n.x, next.y - n.y);
          const dp = interpolate(frame, [m.reflowFrame + 20 + i * 6, m.reflowFrame + 45 + i * 6], [0, 1], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
          return (
            <line
              key={`flow-${i}`} x1={n.x} y1={n.y} x2={next.x} y2={next.y}
              stroke={theme.colors.accent} strokeWidth={3} opacity={unitIn}
              strokeDasharray={len} strokeDashoffset={len * (1 - dp)}
            />
          );
        })}
        {/* Central motor (fades out as the reflow completes). */}
        <g opacity={centralFade} transform={`translate(${CENTRAL.x} ${CENTRAL.y})`}>
          <rect x={-150} y={-48} width={300} height={96} rx={12} fill={theme.colors.background} stroke={theme.colors.graphite} strokeWidth={2} />
          <text x={0} y={0} fill={theme.colors.text} fontFamily={theme.fonts.body} fontWeight={600} fontSize={26} textAnchor="middle" dominantBaseline="central">CENTRAL MOTOR</text>
        </g>
        {/* Machines (always present; reflow + idle bob). Each gains its own motor after reflow. */}
        {nodes.map((n, i) => (
          <g key={`m-${i}`} transform={`translate(${n.x} ${n.y})`}>
            <circle cx={0} cy={-78} r={18} fill={theme.colors.accent} opacity={unitIn} />
            <rect x={-90} y={-40} width={180} height={80} rx={12} fill={theme.colors.background} stroke={theme.colors.graphite} strokeWidth={2} />
            <text x={0} y={0} fill={theme.colors.text} fontFamily={theme.fonts.body} fontWeight={600} fontSize={22} textAnchor="middle" dominantBaseline="central">Machine</text>
          </g>
        ))}
      </svg>

      {/* Kinetic captions, synced to narration. */}
      <AbsoluteFill style={{ justifyContent: "flex-end", alignItems: "center", paddingBottom: 150 }}>
        <div style={{ position: "relative", width: 1500, height: 150 }}>
          <div style={{ position: "absolute", inset: 0, opacity: windowOpacity(frame, m.centralFrame, m.reflowFrame), display: "flex", justifyContent: "center", alignItems: "center" }}>
            <PhraseReveal text="One central source. Same old layout." startFrame={m.centralFrame} fontSize={theme.type.h2} accentWords={["central"]} />
          </div>
          <div style={{ position: "absolute", inset: 0, opacity: windowOpacity(frame, m.reflowFrame, m.payoffFrame), display: "flex", justifyContent: "center", alignItems: "center" }}>
            <PhraseReveal text="Give every machine its own motor." startFrame={m.reflowFrame} fontSize={theme.type.h2} accentWords={["own", "motor"]} />
          </div>
          <div style={{ position: "absolute", inset: 0, opacity: windowOpacity(frame, m.payoffFrame, m.durationFrames, 16), display: "flex", justifyContent: "center", alignItems: "center" }}>
            <PhraseReveal text="The gain came from the redesign." startFrame={m.payoffFrame} fontSize={theme.type.h2} accentWords={["redesign"]} />
          </div>
        </div>
      </AbsoluteFill>
    </AbsoluteFill>
  );
};
