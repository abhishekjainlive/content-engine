// ChartDemo — proves the Chart primitive (bar) in the brand system. Not a real beat.
import React from "react";
import { AbsoluteFill } from "remotion";

import { Chart } from "../components/Chart";
import { theme } from "../theme";

export const ChartDemo: React.FC = () => {
  return (
    <AbsoluteFill
      style={{ backgroundColor: theme.colors.background, justifyContent: "center", alignItems: "center" }}
    >
      <div
        style={{
          fontFamily: theme.fonts.headline,
          fontWeight: theme.weight.semibold,
          fontSize: theme.type.h2,
          color: theme.colors.text,
          marginBottom: theme.space.xl,
        }}
      >
        Enterprise AI ROI within 12 months
      </div>
      <Chart
        kind="bar"
        startFrame={10}
        drawDuration={40}
        highlightIndex={0}
        data={[
          { label: "AI pilots", value: 6 },
          { label: "Standard IT", value: 52 },
          { label: "Top performers", value: 20 },
        ]}
      />
    </AbsoluteFill>
  );
};
