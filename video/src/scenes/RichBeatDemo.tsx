// Richness proof-of-concept (Visual Director "b_roll" treatment) — a real Pexels B-roll clip and
// a supporting photo, graded into the brand (navy duotone + darken + grain) and composited UNDER
// the brand graphics (label, Fraunces headline, amber HighlightSweep, framed photo inset).
// Demonstrates the upgraded look; NOT wired into assembly. Assets in video/public/ are git-ignored.
import React from "react";
import { AbsoluteFill, Img, Loop, OffthreadVideo, interpolate, staticFile, useCurrentFrame } from "remotion";

import { HighlightSweep } from "../components/HighlightSweep";
import { theme } from "../theme";

// Length (frames @30fps) of the current public/broll.mp4 — loops to fill longer beats.
const BROLL_LOOP_FRAMES = 218;

export const RichBeatDemo: React.FC = () => {
  const frame = useCurrentFrame();
  const fade = interpolate(frame, [0, 20], [0, 1], { extrapolateRight: "clamp" });
  const photoIn = interpolate(frame, [24, 48], [0, 1], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
  const photoY = interpolate(frame, [24, 48], [40, 0], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });

  return (
    <AbsoluteFill style={{ backgroundColor: theme.colors.background }}>
      {/* 1. B-roll (looped), desaturated + darkened so the brand grade can take over. */}
      <AbsoluteFill>
        <Loop durationInFrames={BROLL_LOOP_FRAMES}>
          <OffthreadVideo
            src={staticFile("broll.mp4")}
            muted
            style={{ width: "100%", height: "100%", objectFit: "cover",
                     filter: "saturate(0.3) brightness(0.55) contrast(1.05)" }}
          />
        </Loop>
      </AbsoluteFill>

      {/* 2. Navy duotone tint (recolor) + 3. bottom gradient for caption legibility. */}
      <AbsoluteFill style={{ backgroundColor: theme.colors.background, mixBlendMode: "color", opacity: 0.85 }} />
      <AbsoluteFill style={{ backgroundColor: theme.colors.background, opacity: 0.35 }} />
      <AbsoluteFill
        style={{
          background: `linear-gradient(180deg, ${theme.colors.background}cc 0%, transparent 28%, transparent 55%, ${theme.colors.background}f2 100%)`,
        }}
      />

      {/* 4. Subtle grain — the premium "not-slop" texture. */}
      <AbsoluteFill style={{ opacity: 0.06, mixBlendMode: "overlay" }}>
        <svg width="100%" height="100%">
          <filter id="grain">
            <feTurbulence type="fractalNoise" baseFrequency="0.9" numOctaves="2" stitchTiles="stitch" />
          </filter>
          <rect width="100%" height="100%" filter="url(#grain)" />
        </svg>
      </AbsoluteFill>

      {/* 5. Supporting photo — framed inset, bottom-right. */}
      <div
        style={{
          position: "absolute", right: theme.space.xxl, top: 200, width: 560,
          opacity: photoIn, translate: `0 ${photoY}px`,
          border: `2px solid ${theme.colors.graphite}`, borderRadius: theme.radius.md,
          overflow: "hidden", boxShadow: "0 24px 60px rgba(0,0,0,0.45)",
        }}
      >
        <Img src={staticFile("photo.jpg")} style={{ width: "100%", height: 320, objectFit: "cover" }} />
        <div
          style={{
            padding: `${theme.space.sm}px ${theme.space.md}px`, backgroundColor: theme.colors.paper,
            fontFamily: theme.fonts.body, fontSize: theme.type.label, color: theme.colors.graphite,
            display: "flex", justifyContent: "space-between",
          }}
        >
          <span style={{ color: theme.colors.oxide, fontWeight: theme.weight.semibold }}>EXHIBIT</span>
          <span>line managers own the workflow</span>
        </div>
      </div>

      {/* 6. Brand graphics — bottom-left lower-third. */}
      <AbsoluteFill style={{ justifyContent: "flex-end", padding: theme.space.xxl, opacity: fade }}>
        <div style={{ width: 4, height: 120, backgroundColor: theme.colors.accent, marginBottom: theme.space.md }} />
        <div
          style={{
            fontFamily: theme.fonts.body, fontWeight: theme.weight.semibold, fontSize: theme.type.label,
            letterSpacing: 4, color: theme.colors.accent, marginBottom: theme.space.sm,
          }}
        >
          EVIDENCE · JPMORGAN
        </div>
        <div
          style={{
            fontFamily: theme.fonts.headline, fontWeight: theme.weight.semibold, fontSize: theme.type.h1,
            color: theme.colors.text, maxWidth: 1150, lineHeight: 1.05, marginBottom: theme.space.lg,
          }}
        >
          AI reached 200,000 employees in eight months.
        </div>
        <HighlightSweep startFrame={40} durationInFrames={26} fontSize={theme.type.h2}>
          Not a top-down mandate — owned by line managers.
        </HighlightSweep>
      </AbsoluteFill>
    </AbsoluteFill>
  );
};
