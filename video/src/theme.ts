// Brand theme for Remotion — loads the generated tokens (single source of truth: the Brand Bible)
// and the brand fonts. Components import { theme } from "./theme" and never hard-code colors.
import { loadFont as loadFraunces } from "@remotion/google-fonts/Fraunces";
import { loadFont as loadInter } from "@remotion/google-fonts/Inter";

import brand from "./brand-theme.json";

const fraunces = loadFraunces();
const inter = loadInter();

export const theme = {
  direction: brand.direction,
  colors: brand.colors as {
    background: string;
    paper: string;
    accent: string;
    graphite: string;
    oxide: string;
    text: string;
  },
  fonts: {
    headline: fraunces.fontFamily, // Fraunces (resolved family name)
    body: inter.fontFamily, // Inter
  },
  palette: brand.palette,
} as const;

export type Theme = typeof theme;
