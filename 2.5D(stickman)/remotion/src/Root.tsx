import React from "react";
import { Composition } from "remotion";
import { DemoDuel } from "./compositions/DemoDuel";
import { BoxingStory } from "./compositions/BoxingStory";
import { StandOutStory } from "./compositions/StandOutStory";

export const RemotionRoot: React.FC = () => {
  return (
    <>
      <Composition
        id="DemoDuel"
        component={DemoDuel}
        durationInFrames={390}
        fps={30}
        width={1080}
        height={1920}
      />
      <Composition
        id="ObsessionBeatsTalent"
        component={BoxingStory}
        durationInFrames={1080}
        fps={30}
        width={1080}
        height={1920}
      />
      <Composition
        id="StandOutFromCrowd"
        component={StandOutStory}
        durationInFrames={1260}
        fps={30}
        width={1080}
        height={1920}
      />
    </>
  );
};
