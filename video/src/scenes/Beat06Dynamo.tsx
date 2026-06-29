// Beat 6 — the dynamo "unit-drive" reveal. A factory schematic self-draws: a single CENTRAL
// MOTOR wired to every machine (the old layout), resolving to the accented UNIT DRIVE insight.
// Exercises FrameworkBuilder. Caption is driven from the Script JSON beat.
//
// TODO (full assembly): rework into a true BEFORE→AFTER REFLOW — the central-drive layout
// (one motor, belts/shafts radiating to clustered machines) should TRANSFORM into the unit-drive
// layout (each machine its own motor, reorganized into a clean production line). The current
// static central→unit hierarchy reads muddled; the payoff is the visible reorganization.
import React from "react";
import { AbsoluteFill, interpolate, useCurrentFrame } from "remotion";

import { FrameworkBuilder, type FwEdge, type FwNode } from "../components/FrameworkBuilder";
import { STUB_SCRIPT, type ScriptProps } from "../script";
import { theme } from "../theme";

// Kept in the upper ~70% so the bottom caption band stays clear.
const NODES: FwNode[] = [
  { id: "central", label: "CENTRAL MOTOR", x: 960, y: 170 },
  { id: "m1", label: "Machine", x: 440, y: 410 },
  { id: "m2", label: "Machine", x: 760, y: 470 },
  { id: "m3", label: "Machine", x: 1160, y: 470 },
  { id: "m4", label: "Machine", x: 1480, y: 410 },
  { id: "unit", label: "UNIT DRIVE", x: 960, y: 660 },
];
const EDGES: FwEdge[] = [
  { from: "central", to: "m1" },
  { from: "central", to: "m2" },
  { from: "central", to: "m3" },
  { from: "central", to: "m4" },
  { from: "m2", to: "unit" },
  { from: "m3", to: "unit" },
];

export const Beat06Dynamo: React.FC<ScriptProps> = (props) => {
  const script = props.beats?.length ? props : STUB_SCRIPT;
  const beat = script.beats[5] ?? script.beats[script.beats.length - 1];
  const frame = useCurrentFrame();
  const capOpacity = interpolate(frame, [150, 180], [0, 1], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });

  return (
    <AbsoluteFill style={{ backgroundColor: theme.colors.background }}>
      <FrameworkBuilder
        nodes={NODES}
        edges={EDGES}
        startFrame={10}
        nodeStep={12}
        drawDuration={20}
        edgeStep={14}
        accentId="unit"
      />
      <AbsoluteFill style={{ justifyContent: "flex-end", alignItems: "center", paddingBottom: theme.space.xxl }}>
        <div
          style={{
            opacity: capOpacity,
            fontFamily: theme.fonts.headline,
            fontWeight: theme.weight.semibold,
            fontSize: theme.type.h2,
            color: theme.colors.text,
            maxWidth: 1500,
            textAlign: "center",
          }}
        >
          The gain came the moment the organization was rebuilt around its logic.
        </div>
        <div
          style={{
            opacity: capOpacity * 0.7,
            fontFamily: theme.fonts.body,
            fontSize: theme.type.caption,
            color: theme.colors.graphite,
            marginTop: theme.space.md,
          }}
        >
          beat {6} · {beat.role}
        </div>
      </AbsoluteFill>
    </AbsoluteFill>
  );
};
