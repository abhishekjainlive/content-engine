// Typography comparison — Beat 1 (the 95% hook) in 3 editorial-news headline fonts (Vox energy:
// bold, punchy, slightly condensed — Franklin Gothic lineage). Identical layout; only type changes.
import React from "react";
import { loadFont as loadFranklin } from "@remotion/google-fonts/LibreFranklin";
import { loadFont as loadArchivo } from "@remotion/google-fonts/Archivo";
import { loadFont as loadOswald } from "@remotion/google-fonts/Oswald";

import { Beat01Hook } from "./Beat01Hook";
import type { ScriptProps } from "../script";

// (a) Libre Franklin Black — Franklin Gothic lineage, classic newsroom/Vox feel.
const franklin = loadFranklin("normal", { weights: ["800", "900"], subsets: ["latin"] });
// (b) Archivo Black — modern grotesque, strong and editorial.
const archivo = loadArchivo("normal", { weights: ["700", "900"], subsets: ["latin"] });
// (c) Oswald Bold — condensed, high-impact headline punch.
const oswald = loadOswald("normal", { weights: ["700"], subsets: ["latin"] });

export const Beat01Franklin: React.FC<ScriptProps> = (props) => (
  <Beat01Hook {...props} headlineFontFamily={franklin.fontFamily} headlineWeight={900} />
);

export const Beat01Archivo: React.FC<ScriptProps> = (props) => (
  <Beat01Hook {...props} headlineFontFamily={archivo.fontFamily} headlineWeight={900} />
);

export const Beat01Oswald: React.FC<ScriptProps> = (props) => (
  <Beat01Hook {...props} headlineFontFamily={oswald.fontFamily} headlineWeight={700} />
);
