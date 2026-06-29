// Chart — minimal line/bar built from interpolation. Bars grow by progress; the line self-draws
// via stroke-dashoffset. The highlighted index uses Signal Amber; everything else is graphite.
import React from "react";
import { Easing, interpolate, useCurrentFrame } from "remotion";

import { dashOffset, progress } from "../anim";
import { theme } from "../theme";

export type ChartDatum = { label: string; value: number };

export const Chart: React.FC<{
  kind: "bar" | "line";
  data: ChartDatum[];
  width?: number;
  height?: number;
  startFrame?: number;
  drawDuration?: number;
  highlightIndex?: number;
}> = ({
  kind,
  data,
  width = 1100,
  height = 520,
  startFrame = 0,
  drawDuration = 40,
  highlightIndex,
}) => {
  const frame = useCurrentFrame();
  const max = Math.max(...data.map((d) => d.value), 1);
  const padB = 60;
  const padL = 20;
  const plotH = height - padB;
  const plotW = width - padL;

  const p = interpolate(frame, [startFrame, startFrame + drawDuration], [0, 1], {
    easing: Easing.bezier(0.16, 1, 0.3, 1),
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });

  const points = data.map((d, i) => {
    const x = padL + (i / Math.max(data.length - 1, 1)) * plotW;
    const y = plotH - (d.value / max) * plotH;
    return { x, y };
  });
  const polyLen = points.reduce(
    (acc, pt, i) => (i === 0 ? 0 : acc + Math.hypot(pt.x - points[i - 1].x, pt.y - points[i - 1].y)),
    0,
  );
  const polyline = points.map((pt) => `${pt.x},${pt.y}`).join(" ");

  return (
    <svg width={width} height={height} viewBox={`0 0 ${width} ${height}`}>
      {/* baseline */}
      <line x1={padL} y1={plotH} x2={width} y2={plotH} stroke={theme.colors.graphite} strokeWidth={2} />

      {kind === "bar" &&
        data.map((d, i) => {
          const barW = plotW / data.length / 1.7;
          const x = padL + (i + 0.5) * (plotW / data.length) - barW / 2;
          const full = (d.value / max) * plotH;
          const h = full * p;
          const accent = i === highlightIndex;
          return (
            <rect
              key={d.label}
              x={x}
              y={plotH - h}
              width={barW}
              height={h}
              rx={theme.radius.sm}
              fill={accent ? theme.colors.accent : theme.colors.graphite}
            />
          );
        })}

      {kind === "line" && (
        <polyline
          points={polyline}
          fill="none"
          stroke={theme.colors.accent}
          strokeWidth={5}
          strokeLinejoin="round"
          strokeLinecap="round"
          strokeDasharray={polyLen}
          strokeDashoffset={dashOffset(p, polyLen)}
        />
      )}

      {data.map((d, i) => {
        const x = padL + (i + 0.5) * (plotW / data.length);
        const labelP = progress(frame, startFrame + i * 3, startFrame + i * 3 + 12);
        return (
          <text
            key={`l-${d.label}`}
            x={kind === "bar" ? x : padL + (i / Math.max(data.length - 1, 1)) * plotW}
            y={height - 18}
            fill={i === highlightIndex ? theme.colors.accent : theme.colors.graphite}
            fontFamily={theme.fonts.body}
            fontSize={theme.type.label}
            textAnchor="middle"
            opacity={labelP}
          >
            {d.label}
          </text>
        );
      })}
    </svg>
  );
};
