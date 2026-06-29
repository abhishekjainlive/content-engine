// Brand theme for Remotion — loads the generated tokens (single source of truth: the Brand Bible)
// plus the design-system type scale/spacing for the "First Principles" editorial register.
// Components import { theme } from "./theme" and never hard-code colors or sizes.
import { loadFont as loadFranklin } from "@remotion/google-fonts/LibreFranklin";
import { loadFont as loadInter } from "@remotion/google-fonts/Inter";

import brand from "./brand-theme.json";

// LOCKED headline: Libre Franklin (Franklin Gothic lineage, Vox newsroom energy) — Black for
// hero display. Body stays Inter (clean humanist sans).
const franklin = loadFranklin("normal", { weights: ["400", "600", "700", "900"], subsets: ["latin"] });
const inter = loadInter("normal", { weights: ["400", "600", "700"], subsets: ["latin"] });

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
    headline: franklin.fontFamily, // Libre Franklin
    body: inter.fontFamily, // Inter
  },
  // Type scale (px at 1080p) — relative, not arbitrary. The brand system's "magazine masthead
  // over a clean dataset": large serif display, restrained sans body, one hero size for the stat.
  type: {
    statHero: 300, // the single number that matters (e.g. 95%)
    display: 150,
    h1: 92,
    h2: 60,
    lead: 40,
    body: 32,
    caption: 24,
    label: 20, // uppercase, tracked
  },
  weight: { regular: 400, semibold: 600, bold: 700, black: 900 },
  space: { xs: 8, sm: 16, md: 24, lg: 40, xl: 64, xxl: 96 },
  radius: { sm: 6, md: 12, lg: 20 },
} as const;

export type Theme = typeof theme;
