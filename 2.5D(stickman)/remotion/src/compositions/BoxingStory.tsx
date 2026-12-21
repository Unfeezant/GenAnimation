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
  fallAndImpact,
  idleBreathing,
  pointGesture,
  talkGesture,
} from "../stickman";
import {
  ARENA_FLOOR_Y,
  BasementGymBackground,
  BoxingImpactBurst,
  ChampionshipArena,
  GoldenConfetti,
  HeavyBag,
  VIPLoungeBackground,
} from "../boxing/BoxingAssets";
import {
  boxingGuard,
  duckSlip,
  jabCrossCombo,
  jumpRopeBounce,
  loungeSofa,
  uppercutStrike,
} from "../boxing/boxingMotions";

const HERO_STYLE = {
  color: "#f8fafc",
  highlightColor: "#ffffff",
  shadowColor: "#cbd5e1",
  headbandColor: "#ef4444",
  gloveColor: "#dc2626",
  gloveHighlight: "#fca5a5",
  gloveShadow: "#7f1d1d",
  wrapColor: "#f8fafc",
  label: "OBSESSION",
  labelColor: "#fecaca",
};

const TALENT_STYLE = {
  color: "#a855f7",
  highlightColor: "#e9d5ff",
  shadowColor: "#581c87",
  headbandColor: "#facc15",
  gloveColor: "#eab308",
  gloveHighlight: "#fef08a",
  gloveShadow: "#854d0e",
  wrapColor: "#fef9c3",
  label: "TALENT",
  labelColor: "#fde047",
};

// ---------------------------------------------------------------------------
// SCENE 1 (5.5s): THE HOOK — Knocked Down at 0:15 of Round 1
// ---------------------------------------------------------------------------
const Scene1Round1Loss: React.FC = () => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();

  const strikeT = interpolate(frame, [0.4 * fps, 1.8 * fps], [0, 1], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });
  const impactFrame = 1.05 * fps;
  const hitProg = interpolate(frame, [impactFrame, impactFrame + 0.55 * fps], [0, 1], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });
  const fallT = interpolate(frame, [impactFrame, impactFrame + 1.3 * fps], [0, 1], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });

  const obsX = interpolate(frame, [impactFrame, impactFrame + 1.1 * fps], [415, 315], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
    easing: Easing.bezier(0.22, 1, 0.36, 1),
  });
  const obsPose =
    frame < impactFrame ? boxingGuard(frame, fps, 1) : fallAndImpact(fallT, 1);

  const talPose =
    frame < 2.2 * fps
      ? jabCrossCombo(strikeT, -1, false)
      : frame < 3.6 * fps
        ? pointGesture((frame - 2.2 * fps) / (0.8 * fps), -1)
        : talkGesture(frame, fps, -1);

  const shake = hitProg > 0 && hitProg < 0.65 ? (1 - hitProg / 0.65) * 18 : 0;
  const zoom = interpolate(frame, [0, impactFrame, 5.5 * fps], [1.04, 1.18, 1.06], {
    extrapolateRight: "clamp",
  });
  const camX = interpolate(frame, [0, 5.5 * fps], [0, 12], { extrapolateRight: "clamp" });

  return (
    <CameraRig zoom={zoom} x={camX} shakeAmount={shake}>
      <svg width={1080} height={1920} viewBox="0 0 1080 1920">
        <ChampionshipArena
          scoreboardTop="ROUND 1  •  0:15"
          scoreboardMain={frame > 2.2 * fps ? "KNOCKOUT" : "CHAMPIONSHIP"}
          scoreboardAccent="#f87171"
          flashSeed={frame}
          parallaxX={camX}
        />

        {/* Floor reflections */}
        <Stickman id="s1-o-r" {...HERO_STYLE} label="" pose={obsPose} x={obsX} y={ARENA_FLOOR_Y} scale={1.42} isReflection />
        <Stickman id="s1-t-r" {...TALENT_STYLE} label="" pose={talPose} x={665} y={ARENA_FLOOR_Y} scale={1.42} facing={-1} isReflection />

        {/* Fighters */}
        <Stickman
          id="s1-obs"
          {...HERO_STYLE}
          pose={obsPose}
          x={obsX}
          y={ARENA_FLOOR_Y}
          scale={1.42}
          sweatIntensity={frame > impactFrame ? 0.9 : 0.3}
        />
        <Stickman
          id="s1-tal"
          {...TALENT_STYLE}
          pose={talPose}
          x={665}
          y={ARENA_FLOOR_Y}
          scale={1.42}
          facing={-1}
        />

        <BoxingImpactBurst cx={495} cy={ARENA_FLOOR_Y - 195} progress={hitProg} color="#fde047" scale={1.25} />
        <DustBurst cx={315} cy={ARENA_FLOOR_Y} progress={interpolate(frame, [impactFrame + 0.65 * fps, impactFrame + 1.4 * fps], [0, 1], { extrapolateLeft: "clamp", extrapolateRight: "clamp" })} />
      </svg>

      {frame > 2.5 * fps && (
        <AbsoluteFill style={{ alignItems: "center", paddingTop: 515, pointerEvents: "none" }}>
          <div
            style={{
              scale: `${spring({ frame: Math.max(0, frame - 2.5 * fps), fps, config: { damping: 14, stiffness: 140 } })}`,
              color: "#f87171",
              fontFamily: "Arial, sans-serif",
              fontWeight: 900,
              fontSize: 48,
              letterSpacing: 3,
              textShadow: "0 8px 24px rgba(0,0,0,0.9)",
            }}
          >
            TALENT WON EASY.
          </div>
        </AbsoluteFill>
      )}
    </CameraRig>
  );
};

// ---------------------------------------------------------------------------
// SCENE 2 (6.0s): 4:30 AM — 2-Tier Split Screen Contrast
// ---------------------------------------------------------------------------
const Scene2SplitContrast: React.FC = () => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();

  const talPose = loungeSofa(frame, fps, 1);
  const obsPose = boxingGuard(frame, fps, 1, 0.25);
  const zoom = interpolate(frame, [0, 6.0 * fps], [1.0, 1.08], { extrapolateRight: "clamp" });

  return (
    <CameraRig zoom={zoom}>
      <svg width={1080} height={1920} viewBox="0 0 1080 1920">
        {/* TOP TIER: TALENT in neon VIP Lounge */}
        <clipPath id="top-tier">
          <rect x={0} y={0} width={1080} height={952} />
        </clipPath>
        <g clipPath="url(#top-tier)">
          <VIPLoungeBackground floorY={780} height={952} frame={frame} />
          <Stickman id="s2-tal" {...TALENT_STYLE} gloveColor={undefined} pose={talPose} x={430} y={760} scale={1.28} />
          {/* Glowing smartphone in Talent's hands */}
          <rect x={464} y={626} width={18} height={30} rx={3} fill="#38bdf8" stroke="#0b0f17" strokeWidth={2} />
          {/* Floating notification dots */}
          {[0, 1, 2].map((ni) => {
            const floatY = 580 - ((frame * 1.4 + ni * 32) % 90);
            return (
              <circle
                key={ni}
                cx={490 + (ni - 1) * 28}
                cy={floatY}
                r={10}
                fill={ni === 0 ? "#fb7185" : ni === 1 ? "#facc15" : "#38bdf8"}
                opacity={0.75}
              />
            );
          })}
        </g>

        {/* Crisp split divider */}
        <rect x={0} y={948} width={1080} height={24} fill="#020617" />
        <line x1={0} y1={960} x2={1080} y2={960} stroke="#f59e0b" strokeWidth={4} />

        {/* BOTTOM TIER: OBSESSION in Rainy 4:30 AM Basement Gym */}
        <clipPath id="bot-tier">
          <rect x={0} y={972} width={1080} height={948} />
        </clipPath>
        <g clipPath="url(#bot-tier)">
          <BasementGymBackground clockText="4:30 AM" floorY={1750} topY={972} height={1920} frame={frame} />
          <HeavyBag anchorX={690} anchorY={1014} swingDeg={Math.sin(frame * 0.08) * 3} scale={0.95} />
          <Stickman
            id="s2-obs"
            {...HERO_STYLE}
            pose={obsPose}
            x={470}
            y={1750}
            scale={1.32}
            sweatIntensity={0.85}
          />
        </g>
      </svg>
    </CameraRig>
  );
};

// ---------------------------------------------------------------------------
// SCENE 3 (7.0s): DAY 1 -> DAY 365 — Snappy Heavy Bag & Jump Rope Montage
// ---------------------------------------------------------------------------
const Scene3GrindMontage: React.FC = () => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();

  const phase = frame < 2.5 * fps ? "bag1" : frame < 4.7 * fps ? "rope" : "bag2";
  const dayNum = Math.round(
    interpolate(frame, [0, 7.0 * fps], [1, 365], { extrapolateRight: "clamp" }),
  );
  const clockLabel = phase === "bag1" ? "4:45 AM" : phase === "rope" ? "6:00 AM" : "11:45 PM";

  const floorY = 1490;
  const comboCycle = ((frame / fps) * 2.2) % 1;
  const isLeft = Math.floor((frame / fps) * 2.2) % 2 === 0;
  const bagImpact = comboCycle > 0.36 && comboCycle < 0.72;
  const bagSwing =
    phase === "rope"
      ? 2
      : bagImpact
        ? -Math.sin(((comboCycle - 0.36) / 0.36) * Math.PI) * (phase === "bag2" ? 20 : 12)
        : -Math.sin(comboCycle * Math.PI) * 3;

  const obsPose =
    phase === "rope"
      ? jumpRopeBounce(frame, fps, 1)
      : phase === "bag2"
        ? uppercutStrike(comboCycle, 1)
        : jabCrossCombo(comboCycle, 1, isLeft);

  const hitProg = bagImpact ? (comboCycle - 0.36) / 0.36 : 0;
  const shake = phase !== "rope" && hitProg > 0 && hitProg < 0.55 ? (1 - hitProg / 0.55) * (phase === "bag2" ? 14 : 9) : 0;
  const zoom = phase === "bag2" ? 1.15 : phase === "rope" ? 1.05 : 1.10;

  // Full dynamic jump rope arc anchored to hands
  const ropePhase = ((frame / fps) * 2.8) % 1;
  const ropeCtrlY = floorY - 125 + Math.sin(ropePhase * Math.PI * 2) * 255;

  return (
    <CameraRig zoom={zoom} x={-16} shakeAmount={shake}>
      <svg width={1080} height={1920} viewBox="0 0 1080 1920">
        <BasementGymBackground clockText={clockLabel} floorY={floorY} topY={0} height={1920} frame={frame} />

        <HeavyBag anchorX={635} anchorY={780} swingDeg={bagSwing} scale={1.1} />

        {/* Subtle floor reflection */}
        <Stickman id="s3-o-r" {...HERO_STYLE} label="" pose={obsPose} x={475} y={floorY} scale={1.45} isReflection />

        <Stickman
          id="s3-obs"
          {...HERO_STYLE}
          pose={obsPose}
          x={475}
          y={floorY}
          scale={1.45}
          sweatIntensity={1}
        />

        {/* Jump rope arc sweeping cleanly overhead & under feet */}
        {phase === "rope" && (
          <path
            d={`M 432 ${floorY - 140} Q 478 ${ropeCtrlY} 524 ${floorY - 140}`}
            fill="none"
            stroke="#f1f5f9"
            strokeWidth={5.5}
            strokeLinecap="round"
            opacity={0.9}
          />
        )}

        {phase !== "rope" && (
          <>
            <BoxingImpactBurst cx={585} cy={floorY - 210} progress={hitProg} color={phase === "bag2" ? "#f87171" : "#fef08a"} scale={phase === "bag2" ? 1.25 : 0.9} />
            <ShockwaveRing cx={635} cy={floorY} progress={hitProg} color="#fca5a5" maxRadius={120} />
          </>
        )}
      </svg>

      {/* Bold Day Counter badge */}
      <AbsoluteFill style={{ alignItems: "center", paddingTop: 250, pointerEvents: "none" }}>
        <div
          style={{
            backgroundColor: "rgba(15, 23, 42, 0.88)",
            border: "3px solid #ef4444",
            borderRadius: 16,
            padding: "14px 40px",
            color: "#fef08a",
            fontFamily: "Arial, sans-serif",
            fontWeight: 900,
            fontSize: 52,
            letterSpacing: 3,
          }}
        >
          DAY {dayNum}
        </div>
      </AbsoluteFill>
    </CameraRig>
  );
};

// ---------------------------------------------------------------------------
// SCENE 4 (5.5s): THE REMATCH — Round 12, Obsession Slips Talent's Haymaker!
// ---------------------------------------------------------------------------
const Scene4RematchSlip: React.FC = () => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();

  const strikeT = interpolate(frame, [1.4 * fps, 3.0 * fps], [0, 1], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });
  const slipT = interpolate(frame, [1.85 * fps, 3.25 * fps], [0, 1], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });

  const talPose =
    frame < 1.4 * fps
      ? boxingGuard(frame, fps, -1, 0.7) // tired & sweating!
      : frame < 3.0 * fps
        ? jabCrossCombo(strikeT, -1, false)
        : { ...boxingGuard(frame, fps, -1, 0.85), expression: "shocked" as const, mouthOpen: 0.7 };

  const obsPose =
    frame < 1.85 * fps
      ? boxingGuard(frame, fps, 1, 0)
      : frame < 3.25 * fps
        ? duckSlip(slipT, 1)
        : boxingGuard(frame, fps, 1, 0);

  const zoom = interpolate(frame, [0, 2.2 * fps, 5.5 * fps], [1.08, 1.28, 1.20], {
    extrapolateRight: "clamp",
  });

  return (
    <CameraRig zoom={zoom} x={15}>
      <svg width={1080} height={1920} viewBox="0 0 1080 1920">
        <ChampionshipArena
          scoreboardTop="REMATCH  •  ROUND 12"
          scoreboardMain="FINAL ROUND"
          scoreboardAccent="#facc15"
          flashSeed={frame}
          parallaxX={15}
        />

        <Stickman id="s4-o-r" {...HERO_STYLE} label="" pose={obsPose} x={400} y={ARENA_FLOOR_Y} scale={1.42} isReflection />
        <Stickman id="s4-t-r" {...TALENT_STYLE} label="" pose={talPose} x={665} y={ARENA_FLOOR_Y} scale={1.42} facing={-1} isReflection />

        <Stickman id="s4-tal" {...TALENT_STYLE} pose={talPose} x={665} y={ARENA_FLOOR_Y} scale={1.42} facing={-1} sweatIntensity={0.9} />
        <Stickman id="s4-obs" {...HERO_STYLE} pose={obsPose} x={400} y={ARENA_FLOOR_Y} scale={1.42} sweatIntensity={0.35} />

        {/* Clean miss swoosh arc */}
        {frame > 2.0 * fps && frame < 2.8 * fps && (
          <path
            d={`M 595 ${ARENA_FLOOR_Y - 210} Q 495 ${ARENA_FLOOR_Y - 235} 405 ${ARENA_FLOOR_Y - 195}`}
            fill="none"
            stroke="rgba(253,224,71,0.72)"
            strokeWidth={7}
            strokeLinecap="round"
            strokeDasharray="16 10"
          />
        )}
      </svg>
    </CameraRig>
  );
};

// ---------------------------------------------------------------------------
// SCENE 5 (6.0s): THE KNOCKOUT — Body Hook, Rising Uppercut & Timber!
// ---------------------------------------------------------------------------
const Scene5Knockout: React.FC = () => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();

  const bodyHit = 1.0 * fps;
  const koHit = 2.4 * fps;

  const obsPose =
    frame < 1.6 * fps
      ? jabCrossCombo((frame - 0.3 * fps) / (1.1 * fps), 1, true)
      : uppercutStrike((frame - 1.6 * fps) / (1.3 * fps), 1);

  const talX = interpolate(frame, [koHit, koHit + 1.3 * fps], [655, 735], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
    easing: Easing.bezier(0.22, 1, 0.36, 1),
  });
  const talPose =
    frame < koHit
      ? boxingGuard(frame, fps, -1, 0.85)
      : fallAndImpact((frame - koHit) / (1.4 * fps), -1);

  const hit1Prog = interpolate(frame, [bodyHit, bodyHit + 0.5 * fps], [0, 1], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
  const hit2Prog = interpolate(frame, [koHit, koHit + 0.65 * fps], [0, 1], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
  const shake =
    (hit1Prog > 0 && hit1Prog < 0.5 ? (1 - hit1Prog / 0.5) * 12 : 0) +
    (hit2Prog > 0 && hit2Prog < 0.7 ? (1 - hit2Prog / 0.7) * 24 : 0);

  const zoom = interpolate(frame, [0, koHit, 6.0 * fps], [1.08, 1.22, 1.05], { extrapolateRight: "clamp" });

  return (
    <CameraRig zoom={zoom} x={-10} shakeAmount={shake}>
      <svg width={1080} height={1920} viewBox="0 0 1080 1920">
        <ChampionshipArena
          scoreboardTop="ROUND 12  •  2:58"
          scoreboardMain="TIMBER!"
          scoreboardAccent="#fde047"
          flashSeed={frame}
          parallaxX={-10}
          goldenFinale={hit2Prog * 0.4}
        />

        <Stickman id="s5-o-r" {...HERO_STYLE} label="" pose={obsPose} x={410} y={ARENA_FLOOR_Y} scale={1.42} isReflection />
        <Stickman id="s5-t-r" {...TALENT_STYLE} label="" pose={talPose} x={talX} y={ARENA_FLOOR_Y} scale={1.42} facing={-1} isReflection />

        <Stickman id="s5-tal" {...TALENT_STYLE} pose={talPose} x={talX} y={ARENA_FLOOR_Y} scale={1.42} facing={-1} sweatIntensity={1} />
        <Stickman id="s5-obs" {...HERO_STYLE} pose={obsPose} x={410} y={ARENA_FLOOR_Y} scale={1.42} sweatIntensity={0.6} />

        <BoxingImpactBurst cx={585} cy={ARENA_FLOOR_Y - 140} progress={hit1Prog} color="#fca5a5" scale={1.0} />
        <BoxingImpactBurst cx={595} cy={ARENA_FLOOR_Y - 230} progress={hit2Prog} color="#fef08a" scale={1.65} />
        <ShockwaveRing cx={595} cy={ARENA_FLOOR_Y} progress={hit2Prog} color="#fde047" maxRadius={180} />
        <DustBurst cx={735} cy={ARENA_FLOOR_Y} progress={interpolate(frame, [koHit + 0.7 * fps, koHit + 1.5 * fps], [0, 1], { extrapolateLeft: "clamp", extrapolateRight: "clamp" })} />
      </svg>
    </CameraRig>
  );
};

// ---------------------------------------------------------------------------
// SCENE 6 (6.0s): THE FINAL BELL — Golden Victory & Payoff
// ---------------------------------------------------------------------------
const Scene6VictoryPayoff: React.FC = () => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();

  const raise = interpolate(frame, [0.4 * fps, 1.4 * fps], [0, 1], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
    easing: Easing.bezier(0.22, 1, 0.36, 1),
  });
  const obsPose = {
    ...idleBreathing(frame, fps, 1),
    expression: "happy" as const,
    handL: { x: -24 - raise * 24, y: -96 - raise * 88 },
    handR: { x: 24 + raise * 24, y: -96 - raise * 88 },
  };
  const talPose = fallAndImpact(1, -1);
  const zoom = interpolate(frame, [0, 6.0 * fps], [1.14, 1.02], { extrapolateRight: "clamp" });

  return (
    <CameraRig zoom={zoom}>
      <svg width={1080} height={1920} viewBox="0 0 1080 1920">
        <ChampionshipArena
          scoreboardTop="FINAL BELL"
          scoreboardMain="NEW CHAMPION"
          scoreboardAccent="#fde047"
          flashSeed={frame}
          goldenFinale={1}
        />

        <GoldenConfetti frame={frame} count={36} />

        <Stickman id="s6-t-r" {...TALENT_STYLE} label="" pose={talPose} x={775} y={ARENA_FLOOR_Y} scale={1.25} facing={-1} isReflection />
        <Stickman id="s6-o-r" {...HERO_STYLE} label="" pose={obsPose} x={495} y={ARENA_FLOOR_Y} scale={1.52} isReflection />

        <Stickman id="s6-tal" {...TALENT_STYLE} pose={talPose} x={775} y={ARENA_FLOOR_Y} scale={1.25} facing={-1} />
        <Stickman id="s6-obs" {...HERO_STYLE} label="CHAMPION" labelColor="#fef08a" pose={obsPose} x={495} y={ARENA_FLOOR_Y} scale={1.52} />
      </svg>

      {frame > 0.8 * fps && (
        <AbsoluteFill style={{ alignItems: "center", paddingTop: 520, pointerEvents: "none" }}>
          <div
            style={{
              scale: `${spring({ frame: Math.max(0, frame - 0.8 * fps), fps, config: { damping: 14, stiffness: 120 } })}`,
              color: "#e2e8f0",
              fontFamily: "Arial, sans-serif",
              fontWeight: 800,
              fontSize: 40,
              letterSpacing: 3,
              textShadow: "0 6px 20px rgba(0,0,0,0.9)",
            }}
          >
            TALENT SLEPT.
          </div>
          {frame > 2.0 * fps && (
            <div
              style={{
                marginTop: 12,
                scale: `${spring({ frame: Math.max(0, frame - 2.0 * fps), fps, config: { damping: 12, stiffness: 130 } })}`,
                color: "#fef08a",
                fontFamily: "Arial, sans-serif",
                fontWeight: 900,
                fontSize: 54,
                letterSpacing: 2,
                textAlign: "center",
                maxWidth: 920,
                textShadow: "0 8px 28px rgba(0,0,0,0.95)",
              }}
            >
              OBSESSION SHOWED UP.
            </div>
          )}
        </AbsoluteFill>
      )}
    </CameraRig>
  );
};

// ---------------------------------------------------------------------------
// Main 36s Composition (1080 frames @ 30fps)
// ---------------------------------------------------------------------------
export const BoxingStory: React.FC = () => {
  const { fps } = useVideoConfig();

  return (
    <AbsoluteFill style={{ backgroundColor: "#060912" }}>
      {/* Main driving beat soundtrack */}
      <Audio src={staticFile("music/dark_grind_drop.wav")} volume={0.62} />

      {/* Synced boxing SFX */}
      <Sequence from={Math.round(0.1 * fps)}>
        <Audio src={staticFile("sfx/boxing_bell.wav")} volume={0.85} />
      </Sequence>
      <Sequence from={Math.round(1.05 * fps)}>
        <Audio src={staticFile("sfx/punch_heavy.wav")} volume={0.95} />
      </Sequence>
      <Sequence from={Math.round(12.2 * fps)}>
        <Audio src={staticFile("sfx/bag_thud.wav")} volume={0.8} />
      </Sequence>
      <Sequence from={Math.round(13.1 * fps)}>
        <Audio src={staticFile("sfx/bag_thud.wav")} volume={0.8} />
      </Sequence>
      <Sequence from={Math.round(14.5 * fps)}>
        <Audio src={staticFile("sfx/rope_whoosh.wav")} volume={0.75} />
      </Sequence>
      <Sequence from={Math.round(16.6 * fps)}>
        <Audio src={staticFile("sfx/bag_thud.wav")} volume={0.9} />
      </Sequence>
      <Sequence from={Math.round(19.2 * fps)}>
        <Audio src={staticFile("sfx/heartbeat.wav")} volume={0.9} />
      </Sequence>
      <Sequence from={Math.round(20.6 * fps)}>
        <Audio src={staticFile("sfx/rope_whoosh.wav")} volume={0.85} />
      </Sequence>
      <Sequence from={Math.round(24.8 * fps)}>
        <Audio src={staticFile("sfx/punch_heavy.wav")} volume={0.92} />
      </Sequence>
      <Sequence from={Math.round(26.2 * fps)}>
        <Audio src={staticFile("sfx/punch_heavy.wav")} volume={1.0} />
      </Sequence>
      <Sequence from={Math.round(29.8 * fps)}>
        <Audio src={staticFile("sfx/boxing_bell.wav")} volume={0.95} />
      </Sequence>
      <Sequence from={Math.round(30.0 * fps)}>
        <Audio src={staticFile("sfx/crowd_roar.wav")} volume={0.68} />
      </Sequence>

      <TransitionSeries>
        <TransitionSeries.Sequence durationInFrames={Math.round(5.7 * fps)}>
          <Scene1Round1Loss />
        </TransitionSeries.Sequence>
        <TransitionSeries.Transition presentation={fade()} timing={linearTiming({ durationInFrames: 10 })} />
        <TransitionSeries.Sequence durationInFrames={Math.round(6.2 * fps)}>
          <Scene2SplitContrast />
        </TransitionSeries.Sequence>
        <TransitionSeries.Transition presentation={fade()} timing={linearTiming({ durationInFrames: 10 })} />
        <TransitionSeries.Sequence durationInFrames={Math.round(7.2 * fps)}>
          <Scene3GrindMontage />
        </TransitionSeries.Sequence>
        <TransitionSeries.Transition presentation={fade()} timing={linearTiming({ durationInFrames: 10 })} />
        <TransitionSeries.Sequence durationInFrames={Math.round(5.7 * fps)}>
          <Scene4RematchSlip />
        </TransitionSeries.Sequence>
        <TransitionSeries.Transition presentation={fade()} timing={linearTiming({ durationInFrames: 8 })} />
        <TransitionSeries.Sequence durationInFrames={Math.round(6.2 * fps)}>
          <Scene5Knockout />
        </TransitionSeries.Sequence>
        <TransitionSeries.Transition presentation={fade()} timing={linearTiming({ durationInFrames: 10 })} />
        <TransitionSeries.Sequence durationInFrames={Math.round(6.6 * fps)}>
          <Scene6VictoryPayoff />
        </TransitionSeries.Sequence>
      </TransitionSeries>
    </AbsoluteFill>
  );
};
