// Starter composition — exists ONLY to prove the pipeline + brand wiring (Steps 0-1).
// It is NOT the real video; the signature components (ThesisCard, FrameworkBuilder, ...) come next.
import { AbsoluteFill, interpolate, spring, useCurrentFrame, useVideoConfig } from "remotion";

import { theme } from "./theme";

export const Starter: React.FC = () => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();

  const fade = interpolate(frame, [0, 25], [0, 1], { extrapolateRight: "clamp" });
  const rise = spring({ frame, fps, config: { damping: 200 }, durationInFrames: 30 });
  const y = interpolate(rise, [0, 1], [40, 0]);

  // Amber underline sweep — a preview of the HighlightSweep motif.
  const sweep = interpolate(frame, [30, 70], [0, 1], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });

  return (
    <AbsoluteFill
      style={{
        backgroundColor: theme.colors.background,
        justifyContent: "center",
        alignItems: "center",
        fontFamily: theme.fonts.body,
      }}
    >
      <div style={{ textAlign: "center", opacity: fade, transform: `translateY(${y}px)` }}>
        <div
          style={{
            fontFamily: theme.fonts.headline,
            fontSize: 96,
            fontWeight: 600,
            color: theme.colors.text,
            letterSpacing: -1,
          }}
        >
          First Principles
        </div>
        <div
          style={{
            position: "relative",
            display: "inline-block",
            marginTop: 16,
            fontSize: 34,
            color: theme.colors.paper,
          }}
        >
          See the hidden logic behind how the world works
          <div
            style={{
              position: "absolute",
              left: 0,
              bottom: -10,
              height: 6,
              width: `${sweep * 100}%`,
              backgroundColor: theme.colors.accent,
              borderRadius: 3,
            }}
          />
        </div>
        <div style={{ marginTop: 40, fontSize: 22, color: theme.colors.graphite }}>
          brand wiring check · {theme.direction} · {theme.colors.background} /{" "}
          {theme.colors.accent}
        </div>
      </div>
    </AbsoluteFill>
  );
};
