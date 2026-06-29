// Remotion CLI/Studio configuration. (Render codec/dimensions can also be set per-invocation.)
// Defaults for this project: 1920x1080 / 30fps / h264 — set on the <Composition> and via the
// renderer flags from the Python VideoRenderer seam.
import { Config } from "@remotion/cli/config";

Config.setVideoImageFormat("jpeg");
Config.setOverwriteOutput(true);
