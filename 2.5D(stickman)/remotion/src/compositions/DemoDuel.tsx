import React from "react";
import {
  AbsoluteFill,
  Easing,
  Sequence,
  interpolate,
  spring,
  staticFile,
  useCurrentFrame,
  useVideoConfig,
} from "remotion";
import { Audio } from "@remotion/media";
import { TransitionSeries, linearTiming } from "@remotion/transitions";
import { fade } from "@remotion/transitions/fade";
import {
  CameraRig,
  DustBurst,
  ShockwaveRing,
  Stickman,
  blendPoses,
  fallAndImpact,
  fightStrike,
  idleBreathing,
  jumpArc,
  pointGesture,
  runCycle,
  talkGesture,
  walkCycle,
} from "../stickman";

const FLOOR_Y = 1440;

const SharedBackdrop: React.FC<{
  parallaxX?: number;
  dawnProgress?: number;
}> = ({ parallaxX = 0, dawnProgress = 0 }) => {
  const skyTop = dawnProgress > 0.5 ? "#1e293b" : "#0b1120";
  const skyBot = dawnProgress > 0.5 ? "#d97706" : "#1e293b";

  return (
    <g>
      <defs>
        <linearGradient id="sky-grad" x1="0" y1="0" x2="0" y2="1">
          <stop offset="0%" stopColor={skyTop} />
          <stop offset="100%" stopColor={skyBot} />
        </linearGradient>
        <linearGradient id="floor-grad" x1="0" y1="0" x2="0" y2="1">
          <stop offset="0%" stopColor="#1e293b" />
          <stop offset="100%" stopColor="#090d16" />
        </linearGradient>
        <radialGradient id="beacon-glow" cx="50%" cy="50%" r="50%">
          <stop offset="0%" stopColor="rgba(251, 191, 36, 0.55)" />
          <stop offset="100%" stopColor="rgba(251, 191, 36, 0)" />
        </radialGradient>
      </defs>

      {/* Sky */}
      <rect x={-260} y={-160} width={1640} height={FLOOR_Y + 160} fill="url(#sky-grad)" />

      {/* Upper sky stars & moon/sun disc */}
      <g opacity={dawnProgress > 0.5 ? 0.25 : 0.7}>
        {[
          [160, 220], [310, 140], [520, 260], [740, 170], [910, 290], [230, 410], [830, 440],
        ].map(([sx, sy], i) => (
          <circle key={i} cx={sx} cy={sy} r={2.5 + (i % 2)} fill="#e2e8f0" />
        ))}
      </g>
      <circle
        cx={840}
        cy={dawnProgress > 0.5 ? 420 : 280}
        r={dawnProgress > 0.5 ? 95 : 54}
        fill={dawnProgress > 0.5 ? "#fde047" : "#cbd5e1"}
        opacity={dawnProgress > 0.5 ? 0.85 : 0.35}
      />
      {/* Volumetric spotlight shaft */}
      <polygon
        points="840,0 1060,0 1040,1440 720,1440"
        fill="rgba(251, 191, 36, 0.06)"
      />

      {/* Distant skyline (0.25x parallax) */}
      <g transform={`translate(${parallaxX * 0.25}, 0)`} opacity={0.42}>
        {[
          { x: -80, w: 140, h: 280 },
          { x: 90, w: 130, h: 320 },
          { x: 250, w: 150, h: 380 },
          { x: 430, w: 120, h: 250 },
          { x: 580, w: 170, h: 410 },
          { x: 780, w: 140, h: 310 },
          { x: 950, w: 160, h: 290 },
        ].map((b, i) => (
          <rect key={i} x={b.x} y={FLOOR_Y - b.h} width={b.w} height={b.h} fill="#0f172a" />
        ))}
      </g>

      {/* Reflective polished floor */}
      <rect x={-260} y={FLOOR_Y} width={1640} height={680} fill="url(#floor-grad)" />
      <line x1={-260} y1={FLOOR_Y} x2={1380} y2={FLOOR_Y} stroke="rgba(148,163,184,0.3)" strokeWidth={3} />

      {/* High stone ledge + golden pedestal on the right */}
      <rect x={710} y={FLOOR_Y - 190} width={440} height={190} fill="#1e293b" stroke="#0b0f17" strokeWidth={4} />
      <rect x={710} y={FLOOR_Y - 190} width={440} height={10} fill="#f59e0b" opacity={0.8} />
      <circle cx={900} cy={FLOOR_Y - 260} r={190} fill="url(#beacon-glow)" />
      <rect x={865} y={FLOOR_Y - 250} width={70} height={60} rx={6} fill="#334155" stroke="#0b0f17" strokeWidth={3} />
      <polygon points="882,-278 918,-278 928,-250 872,-250" transform={`translate(0, ${FLOOR_Y})`} fill="#fbbf24" />
    </g>
  );
};

// Beat 1: Confrontation — Kai walks in; Vex talks & points mockingly at the high ledge
const Beat1Confrontation: React.FC = () => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();

  const walkT = Math.min(1, frame / (1.8 * fps));
  const kaiX = interpolate(frame, [0, 1.8 * fps], [170, 390], {
    extrapolateRight: "clamp",
    easing: Easing.bezier(0.22, 1, 0.36, 1),
  });
  const kaiPose =
    walkT < 1
      ? blendPoses(walkCycle(frame, fps, 1), idleBreathing(frame, fps, 1), Math.max(0, (walkT - 0.75) / 0.25))
      : idleBreathing(frame, fps, 1);

  const vexPose =
    frame < 2.2 * fps
      ? talkGesture(frame, fps, -1)
      : pointGesture((frame - 2.2 * fps) / (1.2 * fps), -1);

  const zoom = interpolate(frame, [0, 4.5 * fps], [1.0, 1.12], { extrapolateRight: "clamp" });
  const camX = interpolate(frame, [0, 4.5 * fps], [30, -25], { extrapolateRight: "clamp" });
  const blink = frame % 90 > 85;

  return (
    <CameraRig zoom={zoom} x={camX}>
      <svg width={1080} height={1920} viewBox="0 0 1080 1920">
        <SharedBackdrop parallaxX={camX} />
        <Stickman id="kai-r" pose={kaiPose} x={kaiX} y={FLOOR_Y} color="#f8fafc" scale={1.35} isReflection />
        <Stickman id="vex-r" pose={vexPose} x={600} y={FLOOR_Y} color="#a855f7" scale={1.35} facing={-1} isReflection />

        <Stickman
          id="kai"
          pose={kaiPose}
          x={kaiX}
          y={FLOOR_Y}
          color="#f8fafc"
          highlightColor="#ffffff"
          shadowColor="#cbd5e1"
          headbandColor="#ef4444"
          label="KAI"
          scale={1.35}
          blink={blink}
        />
        <Stickman
          id="vex"
          pose={vexPose}
          x={600}
          y={FLOOR_Y}
          color="#a855f7"
          highlightColor="#d8b4fe"
          shadowColor="#6b21a8"
          label="VEX"
          labelColor="#e9d5ff"
          facing={-1}
          scale={1.35}
          blink={blink}
        />
      </svg>
    </CameraRig>
  );
};

// Beat 2: The Clash — Vex strikes; Kai anticipates, leaps over with squash & stretch onto the ledge!
const Beat2ClashAndLeap: React.FC = () => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();

  const strikeT = interpolate(frame, [0.3 * fps, 2.0 * fps], [0, 1], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });
  const vexPose = fightStrike(strikeT, -1);

  const jumpT = interpolate(frame, [0.8 * fps, 3.3 * fps], [0, 1], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });
  const kaiX = interpolate(frame, [1.2 * fps, 3.0 * fps], [390, 770], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
    easing: Easing.bezier(0.22, 1, 0.36, 1),
  });
  const kaiBaseY = interpolate(frame, [1.6 * fps, 3.0 * fps], [FLOOR_Y, FLOOR_Y - 190], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });
  const kaiPose =
    frame < 0.8 * fps
      ? idleBreathing(frame, fps, 1)
      : jumpT < 1
        ? jumpArc(jumpT, 1, 210)
        : idleBreathing(frame, fps, 1);

  // Impact camera shake & shockwave on landing (at ~2.85s)
  const landProgress = interpolate(frame, [2.8 * fps, 3.5 * fps], [0, 1], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });
  const shake = landProgress > 0 && landProgress < 0.6 ? (1 - landProgress / 0.6) * 14 : 0;
  const zoom = interpolate(frame, [0, 2 * fps, 4.5 * fps], [1.12, 1.24, 1.08], { extrapolateRight: "clamp" });

  return (
    <CameraRig zoom={zoom} x={-55} shakeAmount={shake}>
      <svg width={1080} height={1920} viewBox="0 0 1080 1920">
        <SharedBackdrop parallaxX={-55} />
        <Stickman id="vex2-r" pose={vexPose} x={600} y={FLOOR_Y} color="#a855f7" scale={1.35} facing={-1} isReflection />

        <Stickman
          id="vex2"
          pose={vexPose}
          x={600}
          y={FLOOR_Y}
          color="#a855f7"
          highlightColor="#d8b4fe"
          shadowColor="#6b21a8"
          label="VEX"
          labelColor="#e9d5ff"
          facing={-1}
          scale={1.35}
        />
        <Stickman
          id="kai2"
          pose={kaiPose}
          x={kaiX}
          y={kaiBaseY}
          color="#f8fafc"
          highlightColor="#ffffff"
          shadowColor="#cbd5e1"
          headbandColor="#ef4444"
          label="KAI"
          scale={1.35}
        />
        <ShockwaveRing cx={770} cy={FLOOR_Y - 190} progress={landProgress} />
        <DustBurst cx={770} cy={FLOOR_Y - 190} progress={landProgress} />
      </svg>
    </CameraRig>
  );
};

// Beat 3: Payoff — Vex falls in shock while Kai runs to the golden pedestal & raises arms at dawn
const Beat3Payoff: React.FC = () => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();

  const fallT = interpolate(frame, [0, 1.6 * fps], [0, 1], { extrapolateRight: "clamp" });
  const vexPose = fallAndImpact(fallT, -1);

  const runEnd = 1.6 * fps;
  const kaiX = interpolate(frame, [0, runEnd], [770, 900], {
    extrapolateRight: "clamp",
    easing: Easing.bezier(0.22, 1, 0.36, 1),
  });
  const kaiPose =
    frame < runEnd
      ? runCycle(frame, fps, 1)
      : blendPoses(runCycle(frame, fps, 1), { ...idleBreathing(frame, fps, 1), expression: "happy", handL: { x: -46, y: -182 }, handR: { x: 46, y: -182 } }, Math.min(1, (frame - runEnd) / (0.6 * fps)));

  const dawn = interpolate(frame, [0.4 * fps, 2.2 * fps], [0, 1], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });
  const titleScale = spring({ frame: Math.max(0, frame - 1.7 * fps), fps, config: { damping: 14, stiffness: 120 } });
  const zoom = interpolate(frame, [0, 4.0 * fps], [1.14, 1.04], { extrapolateRight: "clamp" });

  return (
    <CameraRig zoom={zoom} x={-20}>
      <svg width={1080} height={1920} viewBox="0 0 1080 1920">
        <SharedBackdrop parallaxX={-40} dawnProgress={dawn} />
        <Stickman id="vex3-r" pose={vexPose} x={560} y={FLOOR_Y} color="#a855f7" scale={1.35} facing={-1} isReflection />
        <Stickman
          id="vex3"
          pose={vexPose}
          x={560}
          y={FLOOR_Y}
          color="#a855f7"
          highlightColor="#d8b4fe"
          shadowColor="#6b21a8"
          label="VEX"
          labelColor="#e9d5ff"
          facing={-1}
          scale={1.35}
        />
        <DustBurst cx={560} cy={FLOOR_Y} progress={interpolate(frame, [0.8 * fps, 1.8 * fps], [0, 1], { extrapolateLeft: "clamp", extrapolateRight: "clamp" })} />

        <Stickman
          id="kai3"
          pose={kaiPose}
          x={kaiX}
          y={FLOOR_Y - 190}
          color="#f8fafc"
          highlightColor="#ffffff"
          shadowColor="#cbd5e1"
          headbandColor="#ef4444"
          label="KAI"
          scale={1.35}
        />
      </svg>

      {frame > 1.7 * fps && (
        <AbsoluteFill
          style={{
            justifyContent: "flex-start",
            alignItems: "center",
            paddingTop: 320,
            pointerEvents: "none",
          }}
        >
          <div
            style={{
              scale: `${titleScale}`,
              color: "#fef08a",
              fontFamily: "Arial, sans-serif",
              fontWeight: 900,
              fontSize: 50,
              letterSpacing: 2,
              textAlign: "center",
              maxWidth: 900,
              textShadow: "0 8px 28px rgba(0,0,0,0.85)",
            }}
          >
            RISE ABOVE THE NOISE.
          </div>
        </AbsoluteFill>
      )}
    </CameraRig>
  );
};

export const DemoDuel: React.FC = () => {
  const { fps } = useVideoConfig();

  return (
    <AbsoluteFill style={{ backgroundColor: "#090d16" }}>
      <Audio src={staticFile("music/motivational_rise.wav")} volume={0.65} />

      <Sequence from={Math.round(0.4 * fps)}>
        <Audio src={staticFile("sfx/footstep.wav")} volume={0.7} />
      </Sequence>
      <Sequence from={Math.round(5.0 * fps)}>
        <Audio src={staticFile("sfx/whoosh.wav")} volume={0.85} />
      </Sequence>
      <Sequence from={Math.round(6.8 * fps)}>
        <Audio src={staticFile("sfx/impact.wav")} volume={0.95} />
      </Sequence>
      <Sequence from={Math.round(10.2 * fps)}>
        <Audio src={staticFile("sfx/chime.wav")} volume={0.9} />
      </Sequence>

      <TransitionSeries>
        <TransitionSeries.Sequence durationInFrames={Math.round(4.6 * fps)}>
          <Beat1Confrontation />
        </TransitionSeries.Sequence>
        <TransitionSeries.Transition
          presentation={fade()}
          timing={linearTiming({ durationInFrames: 8 })}
        />
        <TransitionSeries.Sequence durationInFrames={Math.round(4.6 * fps)}>
          <Beat2ClashAndLeap />
        </TransitionSeries.Sequence>
        <TransitionSeries.Transition
          presentation={fade()}
          timing={linearTiming({ durationInFrames: 12 })}
        />
        <TransitionSeries.Sequence durationInFrames={Math.round(4.6 * fps)}>
          <Beat3Payoff />
        </TransitionSeries.Sequence>
      </TransitionSeries>
    </AbsoluteFill>
  );
};
