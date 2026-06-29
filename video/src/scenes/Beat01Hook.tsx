// Beat 1 — the hook. The famous "95%" lands via NumberRoll, an amber HighlightSweep underlines
// the trust-turn ("almost no one read the report"), over a faint Graphite framework motif.
// Driven from the Script JSON (working title + beat). NOT the full beat timing (that's audio-first).
import React from "react";
import { AbsoluteFill, interpolate, useCurrentFrame } from "remotion";

import { FrameworkBuilder, type FwEdge, type FwNode } from "../components/FrameworkBuilder";
import { HighlightSweep } from "../components/HighlightSweep";
import { NumberRoll } from "../components/NumberRoll";
import { STUB_SCRIPT, type ScriptProps } from "../script";
import { theme } from "../theme";

// Faint background schematic — "the logic underneath", barely visible.
const NODES: FwNode[] = [
  { id: "a", label: "", x: 360, y: 300 },
  { id: "b", label: "", x: 960, y: 220 },
  { id: "c", label: "", x: 1560, y: 320 },
  { id: "d", label: "", x: 720, y: 760 },
  { id: "e", label: "", x: 1320, y: 800 },
];
const EDGES: FwEdge[] = [
  { from: "a", to: "b" },
  { from: "b", to: "c" },
  { from: "a", to: "d" },
  { from: "b", to: "d" },
  { from: "c", to: "e" },
  { from: "d", to: "e" },
];

export const Beat01Hook: React.FC<
  ScriptProps & { headlineFontFamily?: string; headlineWeight?: number }
> = (props) => {
  const script = props.beats?.length ? props : STUB_SCRIPT;
  const frame = useCurrentFrame();
  const labelOpacity = interpolate(frame, [0, 20], [0, 1], { extrapolateRight: "clamp" });

  return (
    <AbsoluteFill style={{ backgroundColor: theme.colors.background }}>
      <AbsoluteFill style={{ opacity: 1 }}>
        <FrameworkBuilder nodes={NODES} edges={EDGES} faint startFrame={0} nodeStep={4} edgeStep={6} />
      </AbsoluteFill>

      <AbsoluteFill style={{ justifyContent: "center", alignItems: "center" }}>
        <div
          style={{
            opacity: labelOpacity,
            fontFamily: theme.fonts.body,
            fontWeight: theme.weight.semibold,
            fontSize: theme.type.label,
            letterSpacing: 4,
            color: theme.colors.graphite,
            marginBottom: theme.space.lg,
            maxWidth: 1400,
            textAlign: "center",
          }}
        >
          {script.working_title.toUpperCase()}
        </div>

        <NumberRoll
          to={95}
          suffix="%"
          startFrame={10}
          durationInFrames={45}
          boxed
          fontFamily={props.headlineFontFamily ?? theme.fonts.headline}
          fontWeight={props.headlineWeight ?? theme.weight.black}
        />

        <div style={{ marginTop: theme.space.xxl }}>
          <HighlightSweep startFrame={70} durationInFrames={24} fontSize={theme.type.h2}>
            Almost no one read the report.
          </HighlightSweep>
        </div>
      </AbsoluteFill>
    </AbsoluteFill>
  );
};
