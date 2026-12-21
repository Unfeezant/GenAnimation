import React from "react";

export const BELT_Y = 1440;

/** Dystopian automated factory hall with sweeping crimson beams, conveyor belt, and skyline */
export const FactoryBackdrop: React.FC<{
  frame: number;
  beltOffset: number;
  signText?: string;
  signColor?: string;
  parallaxX?: number;
  showCliff?: boolean;
  cliffX?: number;
}> = ({
  frame,
  beltOffset,
  signText = "FIT IN",
  signColor = "#ef4444",
  parallaxX = 0,
  showCliff = false,
  cliffX = 820,
}) => {
  const beamSwing = Math.sin(frame * 0.05) * 90;
  const rollerStep = 96;
  const beltEndX = showCliff ? cliffX : 1320;
  const rollerCount = Math.ceil((beltEndX + 260) / rollerStep);
  const pulse = 0.72 + Math.sin(frame * 0.25) * 0.28;

  return (
    <g>
      <defs>
        <linearGradient id="fac-sky" x1="0" y1="0" x2="0" y2="1">
          <stop offset="0%" stopColor="#05070c" />
          <stop offset="60%" stopColor="#0e131f" />
          <stop offset="100%" stopColor="#1b2232" />
        </linearGradient>
        <linearGradient id="red-beam" x1="0" y1="0" x2="0" y2="1">
          <stop offset="0%" stopColor="rgba(239, 68, 68, 0.30)" />
          <stop offset="100%" stopColor="rgba(239, 68, 68, 0)" />
        </linearGradient>
        <linearGradient id="belt-grad" x1="0" y1="0" x2="0" y2="1">
          <stop offset="0%" stopColor="#1f2937" />
          <stop offset="100%" stopColor="#090d16" />
        </linearGradient>
      </defs>

      {/* Dark sky / industrial hall */}
      <rect x={-260} y={-160} width={1640} height={BELT_Y + 160} fill="url(#fac-sky)" />

      {/* Fog-draped dark metropolis skyline (0.2x parallax) */}
      <g transform={`translate(${parallaxX * 0.2}, 0)`} opacity={0.58}>
        {[
          { x: -100, w: 130, h: 520 },
          { x: 55, w: 110, h: 660 },
          { x: 195, w: 165, h: 480 },
          { x: 390, w: 120, h: 740 },
          { x: 540, w: 190, h: 590 },
          { x: 760, w: 135, h: 690 },
          { x: 930, w: 180, h: 510 },
        ].map((b, i) => (
          <g key={i}>
            <rect x={b.x} y={BELT_Y - b.h} width={b.w} height={b.h} fill="#0c101a" stroke="#1e293b" strokeWidth={2} />
            {/* Tiny distant red warning beacon on tallest towers */}
            {b.h > 600 && (
              <circle cx={b.x + b.w * 0.5} cy={BELT_Y - b.h - 14} r={5} fill="#ef4444" opacity={pulse} />
            )}
          </g>
        ))}
      </g>

      {/* Steel overhead gantry truss */}
      <rect x={-160} y={130} width={1400} height={34} fill="#1f2937" stroke="#090d16" strokeWidth={4} />
      {[-60, 120, 300, 480, 660, 840, 1020].map((gx, i) => (
        <line key={i} x1={gx} y1={130} x2={gx + 80} y2={164} stroke="#334155" strokeWidth={4} />
      ))}

      {/* Sweeping volumetric crimson spotlights */}
      {[260, 540, 820].map((lx, i) => (
        <g key={i}>
          <polygon
            points={`${lx - 18},164 ${lx + 18},164 ${lx + 190 + beamSwing * (i % 2 === 0 ? 1 : -1)},${BELT_Y} ${lx - 190 + beamSwing * (i % 2 === 0 ? 1 : -1)},${BELT_Y}`}
            fill="url(#red-beam)"
          />
          <rect x={lx - 24} y={156} width={48} height={14} rx={3} fill="#0f172a" stroke="#475569" strokeWidth={2} />
          <circle cx={lx} cy={170} r={9} fill="#ef4444" opacity={pulse} />
        </g>
      ))}

      {/* Giant neon industrial directive sign */}
      <g transform="translate(540, 360)">
        <line x1={-165} y1={-196} x2={-165} y2={-64} stroke="#334155" strokeWidth={7} />
        <line x1={165} y1={-196} x2={165} y2={-64} stroke="#334155" strokeWidth={7} />
        <rect x={-260} y={-68} width={520} height={132} rx={14} fill="#090d16" stroke={signColor} strokeWidth={5} opacity={0.96} />
        <rect x={-246} y={-54} width={492} height={104} rx={8} fill="#111827" />
        <text
          x={0}
          y={18}
          textAnchor="middle"
          fill={signColor}
          fontFamily="Arial, sans-serif"
          fontWeight={900}
          fontSize={52}
          letterSpacing={6}
          opacity={pulse}
        >
          {signText}
        </text>
      </g>

      {/* Moving Conveyor Belt deck */}
      <rect x={-260} y={BELT_Y} width={beltEndX + 260} height={74} fill="url(#belt-grad)" stroke="#090d16" strokeWidth={4} />
      <rect x={-260} y={BELT_Y} width={beltEndX + 260} height={10} fill="#334155" />
      {/* Scrolling chevron tread marks */}
      <g>
        {Array.from({ length: rollerCount + 2 }, (_, i) => {
          const rx = -260 + ((i * rollerStep + (beltOffset % rollerStep)) % (beltEndX + 360));
          if (rx > beltEndX - 18) return null;
          return (
            <g key={i}>
              <circle cx={rx} cy={BELT_Y + 40} r={20} fill="#0f172a" stroke="#475569" strokeWidth={4} />
              <circle cx={rx} cy={BELT_Y + 40} r={5} fill="#94a3b8" />
              {/* Direction arrow on belt edge */}
              <polygon points={`${rx - 8},${BELT_Y + 2} ${rx + 8},${BELT_Y + 2} ${rx + 14},${BELT_Y + 6} ${rx + 8},${BELT_Y + 10} ${rx - 8},${BELT_Y + 10}`} fill="#ef4444" opacity={0.65} />
            </g>
          );
        })}
      </g>

      {/* Concrete pier underneath belt (or foggy abyss on right) */}
      <rect x={-260} y={BELT_Y + 74} width={beltEndX + 260} height={540} fill="#0a0e17" />
      {showCliff && (
        <g>
          {/* Flashing edge warning hazard stripe */}
          <rect x={cliffX - 16} y={BELT_Y} width={16} height={74} fill="#ef4444" opacity={pulse} />
          {/* Dark misty abyss on right */}
          <rect x={cliffX} y={BELT_Y} width={600} height={650} fill="#03050a" />
          <line x1={cliffX} y1={BELT_Y} x2={cliffX} y2={BELT_Y + 650} stroke="#475569" strokeWidth={5} />
          {cliffX <= 800 && (
            <text
              x={cliffX + 125}
              y={BELT_Y - 120}
              textAnchor="middle"
              fill="#f87171"
              fontFamily="Arial, sans-serif"
              fontWeight={900}
              fontSize={30}
              letterSpacing={3}
              opacity={pulse}
            >
              DROP →
            </text>
          )}
        </g>
      )}
    </g>
  );
};

/** Overhead hydraulic robotic arm stamping red visors onto heads */
export const RoboticVisorArm: React.FC<{
  x: number;
  extendProgress: number;
  glowing?: boolean;
}> = ({ x, extendProgress, glowing = true }) => {
  const dropY = 164 + extendProgress * 920;
  return (
    <g>
      {/* Hydraulic piston rail */}
      <rect x={x - 16} y={164} width={32} height={dropY - 164} fill="#334155" stroke="#090d16" strokeWidth={3} />
      <rect x={x - 6} y={164} width={12} height={dropY - 164} fill="#64748b" />
      {/* Clamp housing */}
      <rect x={x - 38} y={dropY - 22} width={76} height={36} rx={6} fill="#1f2937" stroke="#090d16" strokeWidth={3} />
      {/* Left/right mechanical prongs */}
      <path d={`M ${x - 28} ${dropY + 14} L ${x - 34} ${dropY + 46} L ${x - 18} ${dropY + 46}`} fill="none" stroke="#94a3b8" strokeWidth={6} strokeLinejoin="round" />
      <path d={`M ${x + 28} ${dropY + 14} L ${x + 34} ${dropY + 46} L ${x + 18} ${dropY + 46}`} fill="none" stroke="#94a3b8" strokeWidth={6} strokeLinejoin="round" />
      {glowing && (
        <ellipse cx={x} cy={dropY + 44} rx={24} ry={8} fill="#ef4444" opacity={0.85} />
      )}
    </g>
  );
};

/** Shattering red visor shard explosion VFX */
export const VisorShatterBurst: React.FC<{
  cx: number;
  cy: number;
  progress: number;
  color?: string;
}> = ({ cx, cy, progress, color = "#ef4444" }) => {
  if (progress <= 0 || progress >= 1) return null;
  const opacity = 1 - progress;
  const shards = Array.from({ length: 10 }, (_, i) => {
    const ang = (i * Math.PI * 2) / 10 + 0.2;
    const dist = 16 + progress * (135 + (i % 3) * 35);
    const sx = cx + Math.cos(ang) * dist;
    const sy = cy + Math.sin(ang) * dist + progress * progress * 85;
    const rot = progress * (i % 2 === 0 ? 320 : -260);
    return { sx, sy, rot, size: 12 + (i % 3) * 5 };
  });

  return (
    <g opacity={opacity}>
      <circle cx={cx} cy={cy} r={22 + progress * 95} fill="none" stroke="#ffffff" strokeWidth={5 * opacity} />
      {shards.map((s, i) => (
        <polygon
          key={i}
          points={`0,${-s.size} ${s.size * 0.7},${s.size * 0.6} ${-s.size * 0.8},${s.size * 0.4}`}
          transform={`translate(${s.sx}, ${s.sy}) rotate(${s.rot})`}
          fill={i % 3 === 0 ? "#fecaca" : color}
          stroke="#090d16"
          strokeWidth={1.5}
        />
      ))}
    </g>
  );
};

/** Glowing golden steel girder staircase rising above the factory */
export const GoldenStairTower: React.FC<{
  startX: number;
  startY: number;
  steps?: number;
  stepW?: number;
  stepH?: number;
}> = ({ startX, startY, steps = 8, stepW = 92, stepH = 68 }) => {
  return (
    <g>
      <defs>
        <linearGradient id="gold-step" x1="0" y1="0" x2="0" y2="1">
          <stop offset="0%" stopColor="#fde047" />
          <stop offset="100%" stopColor="#b45309" />
        </linearGradient>
      </defs>
      {/* Structural diagonal stringer beam underneath the steps */}
      <line
        x1={startX + 12}
        y1={startY}
        x2={startX + steps * stepW - 8}
        y2={startY - steps * stepH + 14}
        stroke="#334155"
        strokeWidth={18}
        strokeLinecap="round"
      />
      {/* Vertical steel support columns tucked neatly underneath each step */}
      {Array.from({ length: steps }, (_, i) => {
        const x = startX + i * stepW;
        const y = startY - (i + 1) * stepH;
        const colX = x + stepW * 0.5;
        return (
          <g key={i}>
            {i % 2 === 1 && (
              <line
                x1={colX}
                y1={y + 20}
                x2={colX}
                y2={startY + 40}
                stroke="#1f2937"
                strokeWidth={10}
              />
            )}
            <rect x={x} y={y} width={stepW + 6} height={24} rx={4} fill="url(#gold-step)" stroke="#090d16" strokeWidth={3} />
            <line x1={x + 6} y1={y + 4} x2={x + stepW} y2={y + 4} stroke="rgba(255,255,255,0.65)" strokeWidth={3} />
            {/* Short handrail post on every other step */}
            {i % 2 === 0 && (
              <line x1={colX} y1={y} x2={colX} y2={y - 96} stroke="#94a3b8" strokeWidth={4} />
            )}
          </g>
        );
      })}
      {/* Handrail glow */}
      <line
        x1={startX + 10}
        y1={startY - 102}
        x2={startX + steps * stepW}
        y2={startY - steps * stepH - 102}
        stroke="#fef08a"
        strokeWidth={5}
        opacity={0.82}
        strokeLinecap="round"
      />
    </g>
  );
};

/** Radiant sunrise above dark cloud deck for the finale */
export const DawnHorizonBackdrop: React.FC<{ frame: number; progress?: number }> = ({
  frame,
  progress = 1,
}) => {
  return (
    <g>
      <defs>
        <linearGradient id="dawn-sky" x1="0" y1="0" x2="0" y2="1">
          <stop offset="0%" stopColor={progress > 0.4 ? "#1e3a8a" : "#0b1120"} />
          <stop offset="55%" stopColor={progress > 0.4 ? "#d97706" : "#1e293b"} />
          <stop offset="100%" stopColor={progress > 0.4 ? "#fde047" : "#475569"} />
        </linearGradient>
        <radialGradient id="sun-glow" cx="50%" cy="50%" r="50%">
          <stop offset="0%" stopColor="#fef9c3" stopOpacity={0.95} />
          <stop offset="35%" stopColor="#facc15" stopOpacity={0.55} />
          <stop offset="100%" stopColor="#f59e0b" stopOpacity={0} />
        </radialGradient>
      </defs>

      <rect x={-260} y={-160} width={1640} height={2240} fill="url(#dawn-sky)" />

      {/* Sunbeams & glowing sun disc */}
      <circle cx={540} cy={680} r={460} fill="url(#sun-glow)" opacity={0.5 + progress * 0.5} />
      <circle cx={540} cy={680} r={115} fill="#fef9c3" />

      {/* Rolling cloud sea extending seamlessly to the bottom edge */}
      <g>
        <rect x={-260} y={1500} width={1640} height={640} fill="#141c2b" />
        {[40, 260, 500, 740, 980].map((cx, i) => (
          <ellipse
            key={i}
            cx={cx + Math.sin(frame * 0.02 + i) * 18}
            cy={1485 + (i % 2) * 30}
            rx={245}
            ry={92}
            fill={i % 2 === 0 ? "#1e293b" : "#334155"}
          />
        ))}
        {[120, 420, 700, 980].map((cx, i) => (
          <ellipse
            key={`f${i}`}
            cx={cx - Math.sin(frame * 0.015 + i) * 14}
            cy={1580 + (i % 2) * 24}
            rx={260}
            ry={88}
            fill="#0f172a"
            opacity={0.92}
          />
        ))}
      </g>

      {/* Floating golden light motes */}
      <g opacity={0.75}>
        {Array.from({ length: 24 }, (_, i) => {
          const mx = (i * 157 + frame * (0.6 + (i % 3) * 0.4)) % 1160 - 40;
          const my = 200 + ((i * 97) % 1200) - Math.sin(frame * 0.05 + i) * 18;
          return <circle key={i} cx={mx} cy={my} r={3 + (i % 3) * 1.5} fill="#fef9c3" />;
        })}
      </g>
    </g>
  );
};
