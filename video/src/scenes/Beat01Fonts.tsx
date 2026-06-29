// Typography comparison — Beat 1 (the 95% hook) rendered in 3 headline fonts, identical layout.
// (a) modern grotesque sans, (b) clean humanist sans, (c) refined serif (different from Fraunces).
import React from "react";
import { loadFont as loadGrotesk } from "@remotion/google-fonts/SpaceGrotesk";
import { loadFont as loadHumanist } from "@remotion/google-fonts/WorkSans";
import { loadFont as loadSerif } from "@remotion/google-fonts/Newsreader";

import { Beat01Hook } from "./Beat01Hook";
import type { ScriptProps } from "../script";

const grotesk = loadGrotesk("normal", { weights: ["500", "700"], subsets: ["latin"] });
const humanist = loadHumanist("normal", { weights: ["600", "700"], subsets: ["latin"] });
const serif = loadSerif("normal", { weights: ["500", "700"], subsets: ["latin"] });

export const Beat01Grotesk: React.FC<ScriptProps> = (props) => (
  <Beat01Hook {...props} headlineFontFamily={grotesk.fontFamily} />
);

export const Beat01Humanist: React.FC<ScriptProps> = (props) => (
  <Beat01Hook {...props} headlineFontFamily={humanist.fontFamily} />
);

export const Beat01Serif: React.FC<ScriptProps> = (props) => (
  <Beat01Hook {...props} headlineFontFamily={serif.fontFamily} />
);
