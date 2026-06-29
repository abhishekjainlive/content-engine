import { Composition } from "remotion";

import { Starter } from "./Starter";

// Project render defaults: 1920x1080 / 30fps / h264 (codec set at render time).
export const RemotionRoot: React.FC = () => {
  return (
    <Composition
      id="Starter"
      component={Starter}
      durationInFrames={150}
      fps={30}
      width={1920}
      height={1080}
    />
  );
};
