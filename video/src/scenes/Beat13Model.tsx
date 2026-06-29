// Beat 13 — the "here's the model" takeaway: the ModelCard signature segment landing the
// reusable mental model (the GPT Diffusion Lag). modelName derived from the Script's payoff.
import React from "react";
import { AbsoluteFill } from "remotion";

import { ModelCard } from "../components/ModelCard";
import { STUB_SCRIPT, type ScriptProps } from "../script";
import { theme } from "../theme";

export const Beat13Model: React.FC<ScriptProps> = (props) => {
  const script = props.beats?.length ? props : STUB_SCRIPT;
  const payoff = script.mental_model_payoff || STUB_SCRIPT.mental_model_payoff;
  const modelName = payoff.split(":")[0].trim(); // "The GPT Diffusion Lag"

  return (
    <AbsoluteFill
      style={{
        backgroundColor: theme.colors.background,
        justifyContent: "center",
        alignItems: "center",
        padding: theme.space.xxl,
      }}
    >
      <ModelCard
        modelName={modelName}
        label="THE MODEL"
        startFrame={6}
        lines={[
          "Every general-purpose technology runs a three-act curve:",
          "rapid adoption  →  productivity paradox  →  delayed, steep surge.",
          "The lag between adoption and payoff is organizational, not technological.",
          "So when a technology isn't moving the numbers, ask: has anyone rebuilt the organization around it?",
        ]}
      />
    </AbsoluteFill>
  );
};
