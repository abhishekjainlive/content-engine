// The shape of the Script JSON (subset) handed in as inputProps from the Python pipeline.
// At render we pass videos/<slug>/script.json directly; extra fields are ignored.
export type BeatLike = {
  role: string;
  narration: string;
  visual_cue: string;
  approx_seconds: number;
};

export type ScriptProps = {
  working_title: string;
  thesis: string;
  hook: string;
  mental_model_payoff: string;
  beats: BeatLike[];
};

// Minimal stub so compositions render in Remotion Studio without external props.
export const STUB_SCRIPT: ScriptProps = {
  working_title: "(load videos/<slug>/script.json via --props)",
  thesis: "Sample thesis.",
  hook: "Sample hook.",
  mental_model_payoff: "Sample model.",
  beats: [
    { role: "hook", narration: "Sample hook narration.", visual_cue: "95%", approx_seconds: 33 },
    { role: "setup", narration: "", visual_cue: "", approx_seconds: 42 },
    { role: "turn", narration: "", visual_cue: "", approx_seconds: 38 },
    { role: "setup", narration: "", visual_cue: "", approx_seconds: 36 },
    { role: "evidence", narration: "", visual_cue: "", approx_seconds: 40 },
    { role: "turn", narration: "Unit-drive reveal.", visual_cue: "factory reflow", approx_seconds: 40 },
  ],
};
