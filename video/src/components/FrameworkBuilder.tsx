// FrameworkBuilder — the signature "reasoning gets built" motif. Connectors self-draw via SVG
// stroke-dashoffset and nodes fade/scale in, staggered, as the narration assembles the logic.
import React from "react";
import { Easing, interpolate, useCurrentFrame } from "remotion";

import { dashOffset, progress, staggerStart } from "../anim";
import { theme } from "../theme";

export type FwNode = { id: string; label: string; x: number; y: number };
export type FwEdge = { from: string; to: string };

const dist = (a: FwNode, b: FwNode) => Math.hypot(b.x - a.x, b.y - a.y);

export const FrameworkBuilder: React.FC<{
  nodes: FwNode[];
  edges: FwEdge[];
  width?: number;
  height?: number;
  startFrame?: number;
  nodeStep?: number;
  drawDuration?: number;
  edgeStep?: number;
  accentId?: string;
  nodeWidth?: number;
  nodeHeight?: number;
  faint?: boolean; // background-motif mode: low opacity, no labels
}> = ({
  nodes,
  edges,
  width = 1920,
  height = 1080,
  startFrame = 0,
  nodeStep = 8,
  drawDuration = 18,
  edgeStep = 10,
  accentId,
  nodeWidth = 260,
  nodeHeight = 96,
  faint = false,
}) => {
  const frame = useCurrentFrame();
  const byId = Object.fromEntries(nodes.map((n) => [n.id, n]));
  const nodesDoneAt = staggerStart(startFrame, nodes.length, nodeStep);
  const baseOpacity = faint ? 0.16 : 1;

  return (
    <svg width={width} height={height} viewBox={`0 0 ${width} ${height}`}>
      {/* Edges draw after the nodes have appeared. */}
      {edges.map((e, i) => {
        const a = byId[e.from];
        const b = byId[e.to];
        if (!a || !b) return null;
        const len = dist(a, b);
        const start = staggerStart(nodesDoneAt, i, edgeStep);
        const p = interpolate(frame, [start, start + drawDuration], [0, 1], {
          easing: Easing.bezier(0.16, 1, 0.3, 1),
          extrapolateLeft: "clamp",
          extrapolateRight: "clamp",
        });
        return (
          <line
            key={`${e.from}-${e.to}`}
            x1={a.x}
            y1={a.y}
            x2={b.x}
            y2={b.y}
            stroke={theme.colors.graphite}
            strokeWidth={faint ? 2 : 3}
            strokeDasharray={len}
            strokeDashoffset={dashOffset(p, len)}
            opacity={baseOpacity}
          />
        );
      })}

      {/* Nodes fade + scale in, staggered. */}
      {nodes.map((n, i) => {
        const appear = staggerStart(startFrame, i, nodeStep);
        const p = progress(frame, appear, appear + drawDuration);
        const isAccent = n.id === accentId;
        return (
          <g key={n.id} opacity={p * baseOpacity} transform={`translate(${n.x} ${n.y})`}>
            <rect
              x={-nodeWidth / 2}
              y={-nodeHeight / 2}
              width={nodeWidth}
              height={nodeHeight}
              rx={theme.radius.md}
              fill={theme.colors.background}
              stroke={isAccent ? theme.colors.accent : theme.colors.graphite}
              strokeWidth={isAccent ? 4 : 2}
            />
            {!faint && (
              <text
                x={0}
                y={0}
                fill={isAccent ? theme.colors.accent : theme.colors.text}
                fontFamily={theme.fonts.body}
                fontWeight={theme.weight.semibold}
                fontSize={theme.type.caption}
                textAnchor="middle"
                dominantBaseline="central"
              >
                {n.label}
              </text>
            )}
          </g>
        );
      })}
    </svg>
  );
};
