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
  idleBreathing,
  jumpArc,
} from "../stickman";
import {
  BELT_Y,
  DawnHorizonBackdrop,
  FactoryBackdrop,
  GoldenStairTower,
  RoboticVisorArm,
  VisorShatterBurst,
} from "../standout/StandOutAssets";
import {
  awakenShock,
  awakenSwipe,
  braceAgainstCrowd,
  climbStair,
  crowdShuffle,
  ripVisorOff,
} from "../standout/standOutMotions";

const CROWD_GREY = {
  color: "#64748b",
  highlightColor: "#94a3b8",
  shadowColor: "#334155",
  visorColor: "#ef4444",
};

const AWAKENED_WHITE = {
  color: "#f8fafc",
  highlightColor: "#ffffff",
  shadowColor: "#cbd5e1",
  headbandColor: "#facc15",
  auraColor: "#fef08a",
};

// ---------------------------------------------------------------------------
// SHOT 1 (4.2s = 126f): The Assembly Line — Robotic arms stamp red visors
// ---------------------------------------------------------------------------
const Shot1AssemblyLine: React.FC = () => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const beltOffset = frame * 3.8;
  const arm1 = interpolate(frame, [0.4 * fps, 1.0 * fps, 1.7 * fps], [0, 1, 0], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
    easing: Easing.bezier(0.22, 1, 0.36, 1),
  });
  const arm2 = interpolate(frame, [1.8 * fps, 2.4 * fps, 3.1 * fps], [0, 1, 0], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
    easing: Easing.bezier(0.22, 1, 0.36, 1),
  });

  const shake =
    (arm1 > 0.88 ? 8 : 0) + (arm2 > 0.88 ? 8 : 0);
  const camX = interpolate(frame, [0, 126], [35, -35], { extrapolateRight: "clamp" });
  const zoom = interpolate(frame, [0, 126], [1.02, 1.12], { extrapolateRight: "clamp" });

  const labels = ["SAME", "COPY", "OBEY", "SLEEP"];
  return (
    <CameraRig zoom={zoom} x={camX} shakeAmount={shake}>
      <svg width={1080} height={1920} viewBox="0 0 1080 1920">
        <FactoryBackdrop frame={frame} beltOffset={beltOffset} signText="FIT IN" parallaxX={camX} />

        {/* Robotic stamping arms tucked cleanly beneath the sign housing */}
        <g clipPath="url(#below-sign)">
          <defs>
            <clipPath id="below-sign">
              <rect x={-260} y={432} width={1640} height={1500} />
            </clipPath>
          </defs>
          <RoboticVisorArm x={380} extendProgress={arm1} />
          <RoboticVisorArm x={700} extendProgress={arm2} />
        </g>

        {/* Uniform crowd shuffling forward */}
        {[170, 380, 590, 800, 1000].map((cx, i) => {
          const mx = cx + ((frame * 1.4) % 140) - 70;
          const pose = crowdShuffle(frame, fps, i * 0.25, 1);
          const stamped = i !== 1 || frame > 0.95 * fps;
          return (
            <g key={i}>
              <Stickman id={`s1-r-${i}`} {...CROWD_GREY} visorColor={undefined} pose={pose} x={mx} y={BELT_Y} scale={1.34} isReflection />
              <Stickman
                id={`s1-c-${i}`}
                {...CROWD_GREY}
                visorColor={stamped ? "#ef4444" : undefined}
                label={labels[i % labels.length]}
                labelColor="#fca5a5"
                pose={pose}
                x={mx}
                y={BELT_Y}
                scale={1.34}
              />
            </g>
          );
        })}

        {/* Impact ring on stamp */}
        {arm1 > 0.85 && <ShockwaveRing cx={380} cy={BELT_Y - 250} progress={(arm1 - 0.85) / 0.15} color="#ef4444" maxRadius={85} />}
      </svg>
    </CameraRig>
  );
};

// ---------------------------------------------------------------------------
// SHOT 2 (3.67s = 110f): Macro Glitch — Red visor cracks on YOU
// ---------------------------------------------------------------------------
const Shot2VisorCrack: React.FC = () => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();

  const crackProg = interpolate(frame, [0.75 * fps, 2.3 * fps], [0, 1], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });
  const shake = frame > 0.72 * fps && frame < 1.3 * fps ? (1 - (frame - 0.72 * fps) / (0.58 * fps)) * 16 : 0;
  const zoom = interpolate(frame, [0, 0.75 * fps, 110], [1.45, 1.85, 2.05], {
    extrapolateRight: "clamp",
    easing: Easing.bezier(0.16, 1, 0.3, 1),
  });
  const pose = {
    ...crowdShuffle(frame, fps, 0, 1),
    headTilt: frame > 0.75 * fps ? -10 : 12,
    expression: (frame > 0.75 * fps ? "shocked" : "neutral") as "shocked" | "neutral",
    mouthOpen: frame > 0.8 * fps ? 0.5 : 0,
  };

  return (
    <CameraRig zoom={zoom} y={95} shakeAmount={shake}>
      <svg width={1080} height={1920} viewBox="0 0 1080 1920">
        <FactoryBackdrop frame={frame} beltOffset={frame * 2.2} signText="OBEY" />
        {/* Neighboring blurred grey marchers flanking */}
        <g opacity={0.45}>
          <Stickman id="s2-bg-l" {...CROWD_GREY} pose={crowdShuffle(frame, fps, 0.2, 1)} x={250} y={BELT_Y} scale={1.34} />
          <Stickman id="s2-bg-r" {...CROWD_GREY} pose={crowdShuffle(frame, fps, 0.7, 1)} x={830} y={BELT_Y} scale={1.34} />
        </g>

        <Stickman id="s2-you-r" {...CROWD_GREY} visorColor={undefined} pose={pose} x={540} y={BELT_Y} scale={1.48} isReflection />
        <Stickman
          id="s2-you"
          color={crackProg > 0.5 ? "#cbd5e1" : "#64748b"}
          highlightColor={crackProg > 0.5 ? "#ffffff" : "#94a3b8"}
          shadowColor="#334155"
          visorColor="#ef4444"
          visorCrack={crackProg}
          auraColor={crackProg > 0.4 ? "#fde047" : undefined}
          label="YOU"
          labelColor="#fef08a"
          pose={pose}
          x={540}
          y={BELT_Y}
          scale={1.48}
        />

        {/* White spark lines erupting from visor crack */}
        {crackProg > 0.05 && crackProg < 0.75 && (
          <g transform="translate(555, 1175) scale(0.68)">
            <VisorShatterBurst cx={0} cy={0} progress={crackProg} color="#fde047" />
          </g>
        )}
      </svg>

      {frame > 1.2 * fps && (
        <AbsoluteFill style={{ alignItems: "center", paddingTop: 310, pointerEvents: "none" }}>
          <div
            style={{
              scale: `${spring({ frame: Math.max(0, frame - 1.2 * fps), fps, config: { damping: 14, stiffness: 150 } })}`,
              color: "#fef08a",
              fontFamily: "Arial, sans-serif",
              fontWeight: 900,
              fontSize: 42,
              letterSpacing: 4,
              textShadow: "0 6px 20px rgba(0,0,0,0.95)",
            }}
          >
            STOP. LOOK.
          </div>
        </AbsoluteFill>
      )}
    </CameraRig>
  );
};

// ---------------------------------------------------------------------------
// SHOT 3 (4.13s = 124f): Aerial Cliff Reveal — The whole crowd marches off
// ---------------------------------------------------------------------------
const Shot3CliffReveal: React.FC = () => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const zoom = interpolate(frame, [0, 124], [1.22, 1.02], { extrapolateRight: "clamp" });

  // Crowd rows marching relentlessly right and falling over cliffX = 760
  const marchers = Array.from({ length: 8 }, (_, i) => {
    const startX = -40 + i * 115;
    const x = startX + frame * 2.2;
    const offCliff = x > 760;
    const fallDrop = offCliff ? (x - 760) * 1.9 : 0;
    const rot = offCliff ? Math.min(80, (x - 760) * 0.5) : 0;
    return { x, y: BELT_Y + fallDrop, rot, offCliff, i };
  });

  return (
    <CameraRig zoom={zoom} x={-20}>
      <svg width={1080} height={1920} viewBox="0 0 1080 1920">
        <FactoryBackdrop
          frame={frame}
          beltOffset={frame * 4.2}
          signText="FOLLOW →"
          signColor="#ef4444"
          showCliff
          cliffX={760}
        />

        {/* Upper background tier of distant marchers on an elevated conveyor pier */}
        <g opacity={0.42} transform="translate(-80, -340) scale(0.75)">
          <rect x={-160} y={BELT_Y} width={1140} height={28} fill="#1f2937" stroke="#090d16" strokeWidth={3} />
          {[0, 1, 2, 3, 4, 5, 6].map((i) => {
            const mx = 120 + i * 150 + ((frame * 1.8) % 150);
            const drop = mx > 980 ? (mx - 980) * 1.6 : 0;
            return (
              <Stickman
                key={i}
                id={`s3-far-${i}`}
                {...CROWD_GREY}
                pose={crowdShuffle(frame, fps, i * 0.3, 1)}
                x={mx}
                y={BELT_Y + drop}
                scale={0.95}
              />
            );
          })}
        </g>

        {/* Main conveyor pier marchers dropping into abyss */}
        {marchers.map((m) => (
          <g key={m.i} transform={m.offCliff ? `rotate(${m.rot}, ${m.x}, ${m.y - 80})` : undefined}>
            <Stickman
              id={`s3-m-${m.i}`}
              {...CROWD_GREY}
              label={m.i === 4 ? "THE CROWD" : ""}
              labelColor="#fca5a5"
              pose={crowdShuffle(frame, fps, m.i * 0.19, 1)}
              x={m.x}
              y={m.y}
              scale={1.22}
            />
          </g>
        ))}

        {/* Highlighted lone hero noticing the edge */}
        <Stickman
          id="s3-you"
          color="#cbd5e1"
          highlightColor="#ffffff"
          shadowColor="#475569"
          visorColor="#ef4444"
          visorCrack={0.85}
          auraColor="#fde047"
          label="YOU"
          labelColor="#fef08a"
          pose={{ ...idleBreathing(frame, fps, 1), expression: "shocked", mouthOpen: 0.45 }}
          x={250}
          y={BELT_Y}
          scale={1.34}
        />
      </svg>
    </CameraRig>
  );
};

// ---------------------------------------------------------------------------
// SHOT 4 (4.13s = 124f): Ripping It Off — Grey -> Luminous White Transformation!
// ---------------------------------------------------------------------------
const Shot4RipItOff: React.FC = () => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();

  const ripT = interpolate(frame, [0.3 * fps, 2.7 * fps], [0, 1], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });
  const freed = ripT >= 0.62;
  const burstProg = interpolate(ripT, [0.60, 0.98], [0, 1], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });
  const shake = burstProg > 0 && burstProg < 0.55 ? (1 - burstProg / 0.55) * 20 : 0;
  const zoom = interpolate(frame, [0, 1.8 * fps, 124], [1.14, 1.32, 1.18], { extrapolateRight: "clamp" });

  return (
    <CameraRig zoom={zoom} shakeAmount={shake}>
      <svg width={1080} height={1920} viewBox="0 0 1080 1920">
        <FactoryBackdrop frame={frame} beltOffset={frame * 2.5} signText={freed ? "AWAKE" : "FIT IN"} signColor={freed ? "#facc15" : "#ef4444"} />

        {/* Dim grey crowd passing behind */}
        <g opacity={0.42}>
          <Stickman id="s4-bg1" {...CROWD_GREY} pose={crowdShuffle(frame, fps, 0.1, 1)} x={220 + frame * 1.4} y={BELT_Y} scale={1.18} />
          <Stickman id="s4-bg2" {...CROWD_GREY} pose={crowdShuffle(frame, fps, 0.6, 1)} x={760 + frame * 1.2} y={BELT_Y} scale={1.18} />
        </g>

        <Stickman id="s4-r" {...(freed ? AWAKENED_WHITE : CROWD_GREY)} visorColor={undefined} pose={ripVisorOff(ripT, 1)} x={540} y={BELT_Y} scale={1.55} isReflection />
        <Stickman
          id="s4-hero"
          {...(freed ? AWAKENED_WHITE : CROWD_GREY)}
          visorColor={freed ? undefined : "#ef4444"}
          visorCrack={freed ? 0 : Math.min(1, ripT * 1.6)}
          label={freed ? "AWAKE" : "YOU"}
          labelColor="#fef08a"
          pose={ripVisorOff(ripT, 1)}
          x={540}
          y={BELT_Y}
          scale={1.55}
        />

        {/* Explosive red visor shatter + white awakening ring */}
        <VisorShatterBurst cx={555} cy={BELT_Y - 265} progress={burstProg} color="#ef4444" />
        <ShockwaveRing cx={540} cy={BELT_Y} progress={burstProg} color="#fef08a" maxRadius={195} />
      </svg>
    </CameraRig>
  );
};

// ---------------------------------------------------------------------------
// SHOT 5 (3.87s = 116f): Against The Flow — Bracing against oncoming crowd
// ---------------------------------------------------------------------------
const Shot5AgainstFlow: React.FC = () => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();

  const pushX = interpolate(frame, [0, 116], [595, 535], { extrapolateRight: "clamp" });
  const impactBeat = (frame % 26) / 26;
  const shake = impactBeat < 0.3 ? (1 - impactBeat / 0.3) * 10 : 0;
  const zoom = interpolate(frame, [0, 116], [1.08, 1.22], { extrapolateRight: "clamp" });

  return (
    <CameraRig zoom={zoom} x={-10} shakeAmount={shake}>
      <svg width={1080} height={1920} viewBox="0 0 1080 1920">
        <FactoryBackdrop frame={frame} beltOffset={frame * 4.5} signText="OBEY" showCliff cliffX={860} />

        {/* Oncoming conformists shoving right */}
        {[120, 265, 385].map((bx, i) => (
          <Stickman
            key={i}
            id={`s5-c-${i}`}
            {...CROWD_GREY}
            pose={crowdShuffle(frame, fps, i * 0.25, 1)}
            x={bx + (i === 2 ? Math.sin(frame * 0.3) * 12 : 0)}
            y={BELT_Y}
            scale={1.34}
          />
        ))}

        {/* Awakened hero bracing hard facing LEFT against the stream! */}
        <Stickman id="s5-h-r" {...AWAKENED_WHITE} pose={braceAgainstCrowd(frame, fps, -1)} x={pushX} y={BELT_Y} scale={1.45} facing={-1} isReflection />
        <Stickman
          id="s5-hero"
          {...AWAKENED_WHITE}
          label="STAND FIRM"
          labelColor="#fef08a"
          pose={braceAgainstCrowd(frame, fps, -1)}
          x={pushX}
          y={BELT_Y}
          scale={1.45}
          facing={-1}
          sweatIntensity={0.8}
        />

        <DustBurst cx={pushX + 42} cy={BELT_Y} progress={impactBeat} color="rgba(254, 240, 138, 0.72)" />
        <ShockwaveRing cx={pushX - 55} cy={BELT_Y - 140} progress={impactBeat} color="#fef08a" maxRadius={90} />
      </svg>
    </CameraRig>
  );
};

// ---------------------------------------------------------------------------
// SHOT 6 (4.33s = 130f): The Golden Staircase — Leaping off the belt to THINK
// ---------------------------------------------------------------------------
const Shot6GoldenDetour: React.FC = () => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();

  const jumpT = interpolate(frame, [0.5 * fps, 2.5 * fps], [0, 1], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });
  const hx = interpolate(frame, [0.8 * fps, 2.4 * fps], [240, 565], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
    easing: Easing.bezier(0.22, 1, 0.36, 1),
  });
  const hy = interpolate(frame, [1.2 * fps, 2.4 * fps], [BELT_Y, BELT_Y - 136], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });
  const heroPose =
    frame < 0.5 * fps
      ? idleBreathing(frame, fps, 1)
      : jumpT < 1
        ? jumpArc(jumpT, 1, 180)
        : climbStair(frame, fps, 1);

  const landProg = interpolate(frame, [2.3 * fps, 3.0 * fps], [0, 1], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });
  const shake = landProg > 0 && landProg < 0.5 ? (1 - landProg / 0.5) * 12 : 0;

  return (
    <CameraRig zoom={interpolate(frame, [0, 130], [1.04, 1.16], { extrapolateRight: "clamp" })} shakeAmount={shake}>
      <svg width={1080} height={1920} viewBox="0 0 1080 1920">
        <FactoryBackdrop frame={frame} beltOffset={frame * 3.8} signText="THINK ↑" signColor="#facc15" />

        {/* Ascending golden girder staircase */}
        <GoldenStairTower startX={480} startY={BELT_Y} steps={7} stepW={86} stepH={68} />

        {/* Crowd keeps blindly walking past beneath */}
        <g opacity={0.62}>
          <Stickman id="s6-c1" {...CROWD_GREY} pose={crowdShuffle(frame, fps, 0.1, 1)} x={180 + frame * 2.2} y={BELT_Y} scale={1.18} />
          <Stickman id="s6-c2" {...CROWD_GREY} pose={crowdShuffle(frame, fps, 0.5, 1)} x={420 + frame * 2.0} y={BELT_Y} scale={1.18} />
        </g>

        <Stickman
          id="s6-hero"
          {...AWAKENED_WHITE}
          label="CHOOSE UP"
          labelColor="#fef08a"
          pose={heroPose}
          x={hx}
          y={hy}
          scale={1.42}
        />

        <ShockwaveRing cx={565} cy={BELT_Y - 136} progress={landProg} color="#fde047" maxRadius={120} />
        <DustBurst cx={565} cy={BELT_Y - 136} progress={landProg} />
      </svg>
    </CameraRig>
  );
};

// ---------------------------------------------------------------------------
// SHOT 7 (4.33s = 130f): One More Hand — Saving & awakening a marcher
// ---------------------------------------------------------------------------
const Shot7OneMoreHand: React.FC = () => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();

  const swipeT = interpolate(frame, [0.9 * fps, 2.3 * fps], [0, 1], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });
  const saved = frame >= 1.55 * fps;
  const burstProg = interpolate(frame, [1.55 * fps, 2.5 * fps], [0, 1], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });
  const shake = burstProg > 0 && burstProg < 0.45 ? (1 - burstProg / 0.45) * 14 : 0;

  return (
    <CameraRig zoom={interpolate(frame, [0, 1.55 * fps, 130], [1.14, 1.28, 1.18], { extrapolateRight: "clamp" })} shakeAmount={shake}>
      <svg width={1080} height={1920} viewBox="0 0 1080 1920">
        <FactoryBackdrop frame={frame} beltOffset={frame * 2.2} signText={saved ? "AWAKEN" : "SAVE ONE"} signColor="#facc15" showCliff cliffX={840} />

        {/* Hero reaches across and rips visor off marcher #2 */}
        <Stickman id="s7-h-r" {...AWAKENED_WHITE} pose={awakenSwipe(swipeT, 1)} x={420} y={BELT_Y} scale={1.48} isReflection />
        <Stickman
          id="s7-hero"
          {...AWAKENED_WHITE}
          label="YOU"
          labelColor="#fef08a"
          pose={awakenSwipe(swipeT, 1)}
          x={420}
          y={BELT_Y}
          scale={1.48}
        />

        {/* Stranger #2 reacts & transforms into glowing white! */}
        <Stickman
          id="s7-s2-r"
          {...(saved ? AWAKENED_WHITE : CROWD_GREY)}
          visorColor={undefined}
          pose={saved ? awakenShock((frame - 1.55 * fps) / (1.8 * fps), -1) : crowdShuffle(frame, fps, 0.3, 1)}
          x={saved ? 635 : 615}
          y={BELT_Y}
          scale={1.44}
          facing={saved ? -1 : 1}
          isReflection
        />
        <Stickman
          id="s7-s2"
          {...(saved ? AWAKENED_WHITE : CROWD_GREY)}
          visorColor={saved ? undefined : "#ef4444"}
          label={saved ? "FREE" : "#407"}
          labelColor={saved ? "#fef08a" : "#fca5a5"}
          pose={saved ? awakenShock((frame - 1.55 * fps) / (1.8 * fps), -1) : crowdShuffle(frame, fps, 0.3, 1)}
          x={saved ? 635 : 615}
          y={BELT_Y}
          scale={1.44}
          facing={saved ? -1 : 1}
        />

        <VisorShatterBurst cx={615} cy={BELT_Y - 255} progress={burstProg} color="#ef4444" />
        <ShockwaveRing cx={625} cy={BELT_Y} progress={burstProg} color="#fef08a" maxRadius={170} />
      </svg>
    </CameraRig>
  );
};

// ---------------------------------------------------------------------------
// SHOT 8 (4.53s = 136f): Domino Awakening — 2 -> 5 -> 12 sparks ignite!
// ---------------------------------------------------------------------------
const Shot8DominoAwakening: React.FC = () => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();

  const awakenedCount = Math.min(6, 1 + Math.floor(frame / 19));
  const counterVal = Math.round(interpolate(frame, [0, 125], [2, 24], { extrapolateRight: "clamp" }));

  return (
    <CameraRig zoom={interpolate(frame, [0, 136], [1.14, 1.02], { extrapolateRight: "clamp" })}>
      <svg width={1080} height={1920} viewBox="0 0 1080 1920">
        <FactoryBackdrop frame={frame} beltOffset={frame * 1.6} signText="MOVEMENT" signColor="#facc15" />

        {[150, 310, 470, 630, 790, 950].map((cx, i) => {
          const isAwake = i < awakenedCount;
          const justPopped = isAwake && frame - i * 19 < 20;
          const burst = justPopped ? (frame - i * 19) / 20 : 0;
          return (
            <g key={i}>
              <Stickman
                id={`s8-c-${i}`}
                {...(isAwake ? AWAKENED_WHITE : CROWD_GREY)}
                visorColor={isAwake ? undefined : "#ef4444"}
                pose={isAwake ? idleBreathing(frame + i * 11, fps, 1) : crowdShuffle(frame, fps, i * 0.2, 1)}
                x={cx}
                y={BELT_Y}
                scale={1.32}
              />
              {justPopped && <VisorShatterBurst cx={cx} cy={BELT_Y - 235} progress={burst} color="#fef08a" />}
            </g>
          );
        })}
      </svg>

      {/* Bold live Awakening Counter */}
      <AbsoluteFill style={{ alignItems: "center", paddingTop: 480, pointerEvents: "none" }}>
        <div
          style={{
            backgroundColor: "rgba(15, 23, 42, 0.90)",
            border: "3px solid #facc15",
            borderRadius: 16,
            padding: "12px 36px",
            color: "#fef08a",
            fontFamily: "Arial, sans-serif",
            fontWeight: 900,
            fontSize: 48,
            letterSpacing: 3,
          }}
        >
          {counterVal} AWAKE
        </div>
      </AbsoluteFill>
    </CameraRig>
  );
};

// ---------------------------------------------------------------------------
// SHOT 9 (4.67s = 140f): Ascending Above The Fog — Dynamic crane climb
// ---------------------------------------------------------------------------
const Shot9AscendingFog: React.FC = () => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();

  const rise = interpolate(frame, [0, 140], [0, 1], {
    extrapolateRight: "clamp",
    easing: Easing.bezier(0.22, 1, 0.36, 1),
  });

  return (
    <CameraRig zoom={interpolate(frame, [0, 140], [1.18, 1.04], { extrapolateRight: "clamp" })} y={rise * 60}>
      <svg width={1080} height={1920} viewBox="0 0 1080 1920">
        <DawnHorizonBackdrop frame={frame} progress={rise} />
        <GoldenStairTower startX={180} startY={1620} steps={9} stepW={92} stepH={82} />

        {/* Squad of 3 awakened heroes climbing together */}
        {[0, 1, 2].map((i) => {
          const stepProg = Math.min(7.5, rise * 5.2 + i * 0.9);
          const hx = 215 + stepProg * 92;
          const hy = 1545 - stepProg * 82;
          return (
            <Stickman
              key={i}
              id={`s9-h-${i}`}
              {...AWAKENED_WHITE}
              label={i === 2 ? "YOU" : ""}
              labelColor="#fef08a"
              pose={climbStair(frame, fps, 1, i * 0.3)}
              x={hx}
              y={hy}
              scale={1.34}
            />
          );
        })}
      </svg>
    </CameraRig>
  );
};

// ---------------------------------------------------------------------------
// SHOT 10 (5.93s = 178f): Bird's-Eye Horizon Payoff — Finale
// ---------------------------------------------------------------------------
const Shot10SunrisePayoff: React.FC = () => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();

  const raise = interpolate(frame, [0.4 * fps, 1.4 * fps], [0, 1], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
    easing: Easing.bezier(0.22, 1, 0.36, 1),
  });
  const heroPose = {
    ...idleBreathing(frame, fps, 1),
    expression: "happy" as const,
    handL: { x: -24 - raise * 24, y: -96 - raise * 88 },
    handR: { x: 24 + raise * 24, y: -96 - raise * 88 },
  };
  const zoom = interpolate(frame, [0, 178], [1.14, 1.0], { extrapolateRight: "clamp" });

  return (
    <CameraRig zoom={zoom}>
      <svg width={1080} height={1920} viewBox="0 0 1080 1920">
        <DawnHorizonBackdrop frame={frame} progress={1} />

        {/* Golden summit stone platform */}
        <rect x={260} y={1395} width={560} height={120} rx={12} fill="#1e293b" stroke="#090d16" strokeWidth={5} />
        <rect x={260} y={1395} width={560} height={12} fill="#facc15" />

        {/* Three glowing figures standing tall above the clouds */}
        <Stickman id="s10-l" {...AWAKENED_WHITE} pose={idleBreathing(frame + 12, fps, 1)} x={390} y={1395} scale={1.32} />
        <Stickman id="s10-r" {...AWAKENED_WHITE} pose={idleBreathing(frame + 24, fps, -1)} x={690} y={1395} scale={1.32} facing={-1} />
        <Stickman id="s10-c" {...AWAKENED_WHITE} label="STAND OUT" labelColor="#fef08a" pose={heroPose} x={540} y={1395} scale={1.52} />
      </svg>

      {frame > 0.7 * fps && (
        <AbsoluteFill style={{ alignItems: "center", paddingTop: 310, pointerEvents: "none" }}>
          <div
            style={{
              scale: `${spring({ frame: Math.max(0, frame - 0.7 * fps), fps, config: { damping: 14, stiffness: 120 } })}`,
              color: "#f8fafc",
              fontFamily: "Arial, sans-serif",
              fontWeight: 800,
              fontSize: 40,
              letterSpacing: 3,
              textShadow: "0 6px 20px rgba(0,0,0,0.85)",
            }}
          >
            BLENDING IN IS EASY.
          </div>
          {frame > 1.9 * fps && (
            <div
              style={{
                marginTop: 14,
                scale: `${spring({ frame: Math.max(0, frame - 1.9 * fps), fps, config: { damping: 12, stiffness: 130 } })}`,
                color: "#fef08a",
                fontFamily: "Arial, sans-serif",
                fontWeight: 900,
                fontSize: 52,
                letterSpacing: 2,
                textAlign: "center",
                maxWidth: 920,
                textShadow: "0 8px 28px rgba(0,0,0,0.92)",
              }}
            >
              STANDING OUT SAVES YOU.
            </div>
          )}
        </AbsoluteFill>
      )}
    </CameraRig>
  );
};

// ---------------------------------------------------------------------------
// Main 42s Fast-Paced Composition (1260 frames @ 30fps)
// ---------------------------------------------------------------------------
export const StandOutStory: React.FC = () => {
  const { fps } = useVideoConfig();

  return (
    <AbsoluteFill style={{ backgroundColor: "#05070c" }}>
      <Audio src={staticFile("music/dark_grind_drop.wav")} volume={0.62} />

      {/* Synced SFX across all 10 shots */}
      <Sequence from={Math.round(0.9 * fps)}>
        <Audio src={staticFile("sfx/robot_clamp.wav")} volume={0.85} />
      </Sequence>
      <Sequence from={Math.round(2.3 * fps)}>
        <Audio src={staticFile("sfx/robot_clamp.wav")} volume={0.8} />
      </Sequence>
      <Sequence from={Math.round(4.75 * fps)}>
        <Audio src={staticFile("sfx/electric_crack.wav")} volume={0.95} />
      </Sequence>
      <Sequence from={Math.round(7.8 * fps)}>
        <Audio src={staticFile("sfx/tension_riser.wav")} volume={0.8} />
      </Sequence>
      <Sequence from={Math.round(13.15 * fps)}>
        <Audio src={staticFile("sfx/visor_rip.wav")} volume={1.0} />
      </Sequence>
      <Sequence from={Math.round(13.3 * fps)}>
        <Audio src={staticFile("sfx/spark_ignite.wav")} volume={0.85} />
      </Sequence>
      <Sequence from={Math.round(16.2 * fps)}>
        <Audio src={staticFile("sfx/impact.wav")} volume={0.85} />
      </Sequence>
      <Sequence from={Math.round(19.6 * fps)}>
        <Audio src={staticFile("sfx/whoosh.wav")} volume={0.85} />
      </Sequence>
      <Sequence from={Math.round(21.4 * fps)}>
        <Audio src={staticFile("sfx/footstep.wav")} volume={0.85} />
      </Sequence>
      <Sequence from={Math.round(24.65 * fps)}>
        <Audio src={staticFile("sfx/visor_rip.wav")} volume={0.95} />
      </Sequence>
      <Sequence from={Math.round(24.8 * fps)}>
        <Audio src={staticFile("sfx/spark_ignite.wav")} volume={0.9} />
      </Sequence>
      <Sequence from={Math.round(27.9 * fps)}>
        <Audio src={staticFile("sfx/spark_ignite.wav")} volume={0.72} />
      </Sequence>
      <Sequence from={Math.round(29.2 * fps)}>
        <Audio src={staticFile("sfx/spark_ignite.wav")} volume={0.72} />
      </Sequence>
      <Sequence from={Math.round(31.8 * fps)}>
        <Audio src={staticFile("sfx/whoosh.wav")} volume={0.8} />
      </Sequence>
      <Sequence from={Math.round(36.3 * fps)}>
        <Audio src={staticFile("sfx/chime.wav")} volume={0.95} />
      </Sequence>
      <Sequence from={Math.round(36.5 * fps)}>
        <Audio src={staticFile("sfx/crowd_roar.wav")} volume={0.58} />
      </Sequence>

      <TransitionSeries>
        <TransitionSeries.Sequence durationInFrames={126}>
          <Shot1AssemblyLine />
        </TransitionSeries.Sequence>
        <TransitionSeries.Transition presentation={fade()} timing={linearTiming({ durationInFrames: 6 })} />
        <TransitionSeries.Sequence durationInFrames={110}>
          <Shot2VisorCrack />
        </TransitionSeries.Sequence>
        <TransitionSeries.Transition presentation={fade()} timing={linearTiming({ durationInFrames: 6 })} />
        <TransitionSeries.Sequence durationInFrames={124}>
          <Shot3CliffReveal />
        </TransitionSeries.Sequence>
        <TransitionSeries.Transition presentation={fade()} timing={linearTiming({ durationInFrames: 6 })} />
        <TransitionSeries.Sequence durationInFrames={124}>
          <Shot4RipItOff />
        </TransitionSeries.Sequence>
        <TransitionSeries.Transition presentation={fade()} timing={linearTiming({ durationInFrames: 6 })} />
        <TransitionSeries.Sequence durationInFrames={116}>
          <Shot5AgainstFlow />
        </TransitionSeries.Sequence>
        <TransitionSeries.Transition presentation={fade()} timing={linearTiming({ durationInFrames: 6 })} />
        <TransitionSeries.Sequence durationInFrames={130}>
          <Shot6GoldenDetour />
        </TransitionSeries.Sequence>
        <TransitionSeries.Transition presentation={fade()} timing={linearTiming({ durationInFrames: 6 })} />
        <TransitionSeries.Sequence durationInFrames={130}>
          <Shot7OneMoreHand />
        </TransitionSeries.Sequence>
        <TransitionSeries.Transition presentation={fade()} timing={linearTiming({ durationInFrames: 6 })} />
        <TransitionSeries.Sequence durationInFrames={136}>
          <Shot8DominoAwakening />
        </TransitionSeries.Sequence>
        <TransitionSeries.Transition presentation={fade()} timing={linearTiming({ durationInFrames: 6 })} />
        <TransitionSeries.Sequence durationInFrames={140}>
          <Shot9AscendingFog />
        </TransitionSeries.Sequence>
        <TransitionSeries.Transition presentation={fade()} timing={linearTiming({ durationInFrames: 6 })} />
        <TransitionSeries.Sequence durationInFrames={178}>
          <Shot10SunrisePayoff />
        </TransitionSeries.Sequence>
      </TransitionSeries>
    </AbsoluteFill>
  );
};
