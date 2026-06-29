import { Composition } from "remotion";

import { Beat01Hook } from "./scenes/Beat01Hook";
import { Beat01Grotesk, Beat01Humanist, Beat01Serif } from "./scenes/Beat01Fonts";
import { Beat06Dynamo } from "./scenes/Beat06Dynamo";
import { Beat13Model } from "./scenes/Beat13Model";
import { ChartDemo } from "./scenes/ChartDemo";
import { RichBeatDemo } from "./scenes/RichBeatDemo";
import { STUB_SCRIPT } from "./script";
import { Starter } from "./Starter";

// Project render defaults: 1920x1080 / 30fps / h264 (codec set at render time).
// Beat compositions are previews for the LOOK GATE (Step 3) — short durations, not audio timing.
export const RemotionRoot: React.FC = () => {
  return (
    <>
      <Composition id="Starter" component={Starter} durationInFrames={150} fps={30} width={1920} height={1080} />
      <Composition
        id="Beat01"
        component={Beat01Hook}
        durationInFrames={240}
        fps={30}
        width={1920}
        height={1080}
        defaultProps={STUB_SCRIPT}
      />
      <Composition
        id="Beat06"
        component={Beat06Dynamo}
        durationInFrames={300}
        fps={30}
        width={1920}
        height={1080}
        defaultProps={STUB_SCRIPT}
      />
      <Composition
        id="Beat13"
        component={Beat13Model}
        durationInFrames={150}
        fps={30}
        width={1920}
        height={1080}
        defaultProps={STUB_SCRIPT}
      />
      <Composition id="ChartDemo" component={ChartDemo} durationInFrames={90} fps={30} width={1920} height={1080} />
      {/* Typography comparison — identical layout, headline font swapped. */}
      <Composition id="Beat01Grotesk" component={Beat01Grotesk} durationInFrames={240} fps={30} width={1920} height={1080} defaultProps={STUB_SCRIPT} />
      <Composition id="Beat01Humanist" component={Beat01Humanist} durationInFrames={240} fps={30} width={1920} height={1080} defaultProps={STUB_SCRIPT} />
      <Composition id="Beat01Serif" component={Beat01Serif} durationInFrames={240} fps={30} width={1920} height={1080} defaultProps={STUB_SCRIPT} />
      {/* Visual richness proof-of-concept — real B-roll + photo graded under brand graphics. */}
      <Composition id="RichBeatDemo" component={RichBeatDemo} durationInFrames={150} fps={30} width={1920} height={1080} />
    </>
  );
};
