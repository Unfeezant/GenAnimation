import React from "react";

export const ARENA_FLOOR_Y = 1430;

export const ChampionshipArena: React.FC<{
  scoreboardTop: string;
  scoreboardMain: string;
  scoreboardAccent?: string;
  flashSeed: number;
  parallaxX?: number;
  goldenFinale?: number;
}> = ({
  scoreboardTop,
  scoreboardMain,
  scoreboardAccent = "#f87171",
  flashSeed,
  parallaxX = 0,
  goldenFinale = 0,
}) => {
  // Deterministic crowd silhouette positions
  const crowdDots = Array.from({ length: 42 }, (_, i) => {
    const row = Math.floor(i / 14);
    const col = i % 14;
    return {
      x: -40 + col * 92 + (row % 2) * 38,
      y: 940 + row * 72 + ((i * 19) % 16),
      r: 22 + row * 4,
      flash: ((i * 13 + Math.floor(flashSeed / 4)) % 17) === 0,
    };
  });

  const ropeColors = ["#ef4444", "#f8fafc", "#3b82f6"];

  return (
    <g>
      <defs>
        <linearGradient id="arena-sky" x1="0" y1="0" x2="0" y2="1">
          <stop offset="0%" stopColor={goldenFinale > 0.3 ? "#1c1917" : "#060912"} />
          <stop offset="60%" stopColor={goldenFinale > 0.3 ? "#451a03" : "#0f172a"} />
          <stop offset="100%" stopColor={goldenFinale > 0.3 ? "#92400e" : "#1e293b"} />
        </linearGradient>
        <linearGradient id="mat-grad" x1="0" y1="0" x2="0" y2="1">
          <stop offset="0%" stopColor="#1e293b" />
          <stop offset="100%" stopColor="#090d16" />
        </linearGradient>
        <linearGradient id="spot-beam" x1="0" y1="0" x2="0" y2="1">
          <stop
            offset="0%"
            stopColor={goldenFinale > 0.2 ? "rgba(253, 224, 71, 0.32)" : "rgba(226, 232, 240, 0.22)"}
          />
          <stop offset="100%" stopColor="rgba(226, 232, 240, 0)" />
        </linearGradient>
      </defs>

      {/* Dark arena background */}
      <rect x={-260} y={-140} width={1640} height={ARENA_FLOOR_Y + 140} fill="url(#arena-sky)" />

      {/* Blurred stadium crowd rows (0.3x parallax) */}
      <g transform={`translate(${parallaxX * 0.3}, 0)`}>
        <rect x={-200} y={880} width={1520} height={320} fill="#0a0f1c" opacity={0.92} />
        {crowdDots.map((d, idx) => (
          <g key={idx}>
            <circle cx={d.x} cy={d.y} r={d.r} fill="#1e293b" opacity={0.65} />
            <ellipse cx={d.x} cy={d.y + 42} rx={d.r * 1.3} ry={34} fill="#111827" opacity={0.7} />
            {d.flash && (
              <g>
                <circle cx={d.x + 8} cy={d.y - 6} r={14} fill="rgba(255,255,255,0.28)" />
                <circle cx={d.x + 8} cy={d.y - 6} r={4.5} fill="#ffffff" />
              </g>
            )}
          </g>
        ))}
      </g>

      {/* Suspended lighting truss */}
      <rect x={-60} y={140} width={1200} height={26} fill="#1e293b" stroke="#0b0f17" strokeWidth={3} />
      {[180, 360, 540, 720, 900].map((lx, i) => (
        <g key={i}>
          <line x1={lx} y1={0} x2={lx} y2={140} stroke="#334155" strokeWidth={5} />
          <polygon
            points={`${lx - 18},166 ${lx + 18},166 ${lx + 170},${ARENA_FLOOR_Y} ${lx - 170},${ARENA_FLOOR_Y}`}
            fill="url(#spot-beam)"
            opacity={goldenFinale > 0.2 ? 0.85 : 0.45}
          />
          <rect x={lx - 22} y={160} width={44} height={14} rx={3} fill="#0f172a" stroke="#475569" strokeWidth={2} />
          <circle cx={lx} cy={174} r={10} fill={goldenFinale > 0.2 ? "#fde047" : "#f8fafc"} />
        </g>
      ))}

      {/* Giant glowing arena scoreboard */}
      <g transform="translate(540, 330)">
        <line x1={-170} y1={-170} x2={-170} y2={-64} stroke="#334155" strokeWidth={6} />
        <line x1={170} y1={-170} x2={170} y2={-64} stroke="#334155" strokeWidth={6} />
        <rect
          x={-268}
          y={-70}
          width={536}
          height={136}
          rx={16}
          fill="#090d16"
          stroke={scoreboardAccent}
          strokeWidth={5}
        />
        <rect x={-252} y={-55} width={504} height={106} rx={9} fill="#111827" />
        <text
          x={0}
          y={-18}
          textAnchor="middle"
          fill="#94a3b8"
          fontFamily="Arial, sans-serif"
          fontWeight={800}
          fontSize={25}
          letterSpacing={4}
        >
          {scoreboardTop}
        </text>
        <text
          x={0}
          y={33}
          textAnchor="middle"
          fill={scoreboardAccent}
          fontFamily="Arial, sans-serif"
          fontWeight={900}
          fontSize={41}
          letterSpacing={2.5}
        >
          {scoreboardMain}
        </text>
      </g>

      {/* Ring canvas apron & reflective mat */}
      <rect x={-260} y={ARENA_FLOOR_Y} width={1640} height={620} fill="url(#mat-grad)" />
      <rect x={-260} y={ARENA_FLOOR_Y} width={1640} height={10} fill="rgba(226,232,240,0.22)" />
      {/* Subtle ring apron stripes */}
      <rect x={-260} y={ARENA_FLOOR_Y + 230} width={1640} height={24} fill="#1e3a8a" opacity={0.45} />
      <rect x={-260} y={ARENA_FLOOR_Y + 260} width={1640} height={16} fill="#991b1b" opacity={0.45} />

      {/* Ring corner posts & padded turnbuckles */}
      <g>
        {/* Left Red Corner */}
        <rect x={54} y={ARENA_FLOOR_Y - 375} width={28} height={375} rx={4} fill="#475569" stroke="#0b0f17" strokeWidth={4} />
        {[1140, 1235, 1330].map((ry, i) => (
          <rect key={i} x={72} y={ry - 16} width={34} height={32} rx={8} fill="#ef4444" stroke="#0b0f17" strokeWidth={3} />
        ))}
        {/* Right Blue Corner */}
        <rect x={998} y={ARENA_FLOOR_Y - 375} width={28} height={375} rx={4} fill="#475569" stroke="#0b0f17" strokeWidth={4} />
        {[1140, 1235, 1330].map((ry, i) => (
          <rect key={i} x={974} y={ry - 16} width={34} height={32} rx={8} fill="#3b82f6" stroke="#0b0f17" strokeWidth={3} />
        ))}
        {/* Taut Ring Ropes */}
        {[1140, 1235, 1330].map((ry, i) => (
          <g key={i}>
            <line x1={104} y1={ry} x2={976} y2={ry} stroke="#0b0f17" strokeWidth={13} />
            <line x1={104} y1={ry} x2={976} y2={ry} stroke={ropeColors[i]} strokeWidth={7} />
            <line x1={104} y1={ry - 2} x2={976} y2={ry - 2} stroke="rgba(255,255,255,0.45)" strokeWidth={2} />
          </g>
        ))}
      </g>
    </g>
  );
};

export const HeavyBag: React.FC<{
  anchorX: number;
  anchorY: number;
  swingDeg: number;
  scale?: number;
}> = ({ anchorX, anchorY, swingDeg, scale = 1 }) => {
  return (
    <g transform={`translate(${anchorX}, ${anchorY}) rotate(${swingDeg}) scale(${scale})`}>
      {/* Steel swivel hook & dual chains */}
      <circle cx={0} cy={0} r={10} fill="#64748b" stroke="#0b0f17" strokeWidth={3} />
      <line x1={-6} y1={8} x2={-42} y2={150} stroke="#94a3b8" strokeWidth={5} strokeDasharray="10 6" />
      <line x1={6} y1={8} x2={42} y2={150} stroke="#94a3b8" strokeWidth={5} strokeDasharray="10 6" />
      <line x1={0} y1={8} x2={0} y2={150} stroke="#cbd5e1" strokeWidth={4} strokeDasharray="10 6" />

      <defs>
        <linearGradient id="bag-leather" x1="0" y1="0" x2="1" y2="0">
          <stop offset="0%" stopColor="#450a0a" />
          <stop offset="35%" stopColor="#991b1b" />
          <stop offset="55%" stopColor="#b91c1c" />
          <stop offset="100%" stopColor="#2a0808" />
        </linearGradient>
      </defs>

      {/* Main leather body */}
      <rect x={-56} y={145} width={112} height={295} rx={36} fill="url(#bag-leather)" stroke="#0b0f17" strokeWidth={5} />
      {/* Top & bottom reinforcement straps */}
      <rect x={-56} y={175} width={112} height={18} fill="#1f2937" stroke="#0b0f17" strokeWidth={3} />
      <rect x={-56} y={385} width={112} height={18} fill="#1f2937" stroke="#0b0f17" strokeWidth={3} />
      {/* Specular highlight */}
      <path d="M -26 205 L -26 370" stroke="rgba(255,255,255,0.24)" strokeWidth={8} strokeLinecap="round" />
      {/* Subtle tape band */}
      <rect x={-56} y={272} width={112} height={24} fill="#e2e8f0" opacity={0.85} stroke="#0b0f17" strokeWidth={2.5} />
    </g>
  );
};

export const BasementGymBackground: React.FC<{
  clockText: string;
  floorY: number;
  topY?: number;
  height?: number;
  frame?: number;
}> = ({ clockText, floorY, topY = 0, height = 1920, frame = 0 }) => {
  const rainOffset = (frame * 16) % 80;
  return (
    <g>
      <defs>
        <linearGradient id="gym-wall" x1="0" y1="0" x2="0" y2="1">
          <stop offset="0%" stopColor="#090d16" />
          <stop offset="100%" stopColor="#1e2433" />
        </linearGradient>
        <linearGradient id="moon-beam" x1="0" y1="0" x2="1" y2="1">
          <stop offset="0%" stopColor="rgba(147, 197, 253, 0.2)" />
          <stop offset="100%" stopColor="rgba(147, 197, 253, 0)" />
        </linearGradient>
      </defs>

      {/* Wall */}
      <rect x={-200} y={topY} width={1480} height={floorY - topY} fill="url(#gym-wall)" />

      {/* Subtle brick courses */}
      <g opacity={0.22} stroke="#090d16" strokeWidth={3}>
        {Array.from({ length: 12 }, (_, r) => {
          const by = topY + 120 + r * 64;
          if (by > floorY) return null;
          return <line key={r} x1={-100} y1={by} x2={1200} y2={by} />;
        })}
      </g>

      {/* Steel I-beam ceiling truss */}
      <rect x={-120} y={topY} width={1320} height={42} fill="#1f2937" stroke="#0b0f17" strokeWidth={4} />

      {/* Rainy basement window on left */}
      <g transform={`translate(115, ${Math.max(topY + 90, floorY - 510)})`}>
        <rect x={0} y={0} width={220} height={190} rx={8} fill="#0c1a30" stroke="#334155" strokeWidth={10} />
        <polygon points="0,0 220,190 520,560 40,560" fill="url(#moon-beam)" />
        {/* Moon */}
        <circle cx={155} cy={58} r={24} fill="#e2e8f0" opacity={0.85} />
        {/* Rain streaks inside window */}
        {[35, 80, 120, 165, 195].map((rx, i) => (
          <line
            key={i}
            x1={rx}
            y1={(rainOffset + i * 23) % 160}
            x2={rx - 14}
            y2={((rainOffset + i * 23) % 160) + 32}
            stroke="rgba(186,230,253,0.55)"
            strokeWidth={2.5}
          />
        ))}
        <line x1={110} y1={0} x2={110} y2={190} stroke="#334155" strokeWidth={7} />
        <line x1={0} y1={95} x2={220} y2={95} stroke="#334155" strokeWidth={7} />
      </g>

      {/* Glowing red digital wall clock — cleanly positioned away from the heavy bag */}
      <g transform={`translate(245, ${Math.max(topY + 125, floorY - 585)})`}>
        <rect x={-130} y={-44} width={260} height={88} rx={12} fill="#090d16" stroke="#475569" strokeWidth={4} />
        <text
          x={0}
          y={16}
          textAnchor="middle"
          fill="#f87171"
          fontFamily="monospace"
          fontWeight={900}
          fontSize={42}
          letterSpacing={2}
        >
          {clockText}
        </text>
      </g>

      {/* Dumbbell rack on far left */}
      <g transform={`translate(75, ${floorY})`}>
        <rect x={0} y={-95} width={160} height={14} rx={4} fill="#334155" stroke="#0b0f17" strokeWidth={3} />
        <rect x={12} y={-95} width={14} height={95} fill="#1e293b" stroke="#0b0f17" strokeWidth={3} />
        <rect x={134} y={-95} width={14} height={95} fill="#1e293b" stroke="#0b0f17" strokeWidth={3} />
        {[34, 80, 126].map((dx, i) => (
          <g key={i} transform={`translate(${dx}, -108)`}>
            <line x1={-16} y1={0} x2={16} y2={0} stroke="#cbd5e1" strokeWidth={5} />
            <rect x={-20} y={-12} width={10} height={24} rx={2} fill="#0f172a" stroke="#64748b" strokeWidth={1.5} />
            <rect x={10} y={-12} width={10} height={24} rx={2} fill="#0f172a" stroke="#64748b" strokeWidth={1.5} />
          </g>
        ))}
      </g>

      {/* Concrete glossy gym floor */}
      <rect x={-200} y={floorY} width={1480} height={height - floorY + 200} fill="#111827" />
      <line x1={-200} y1={floorY} x2={1280} y2={floorY} stroke="rgba(148,163,184,0.28)" strokeWidth={3} />
    </g>
  );
};

export const VIPLoungeBackground: React.FC<{ floorY: number; height?: number; frame?: number }> = ({
  floorY,
  height = 960,
  frame = 0,
}) => {
  const pulse = 0.78 + Math.sin(frame * 0.2) * 0.22;
  return (
    <g>
      <defs>
        <linearGradient id="vip-wall" x1="0" y1="0" x2="0" y2="1">
          <stop offset="0%" stopColor="#1e1036" />
          <stop offset="100%" stopColor="#3b0764" />
        </linearGradient>
        <radialGradient id="neon-halo" cx="50%" cy="50%" r="50%">
          <stop offset="0%" stopColor="rgba(250, 204, 21, 0.42)" />
          <stop offset="100%" stopColor="rgba(250, 204, 21, 0)" />
        </radialGradient>
      </defs>
      <rect x={-200} y={0} width={1480} height={floorY} fill="url(#vip-wall)" />

      {/* Neon CHAMPION sign */}
      <circle cx={540} cy={250} r={220} fill="url(#neon-halo)" opacity={pulse} />
      <rect x={320} y={190} width={440} height={96} rx={16} fill="#170a2b" stroke="#facc15" strokeWidth={5} opacity={pulse} />
      <text
        x={540}
        y={254}
        textAnchor="middle"
        fill="#fef08a"
        fontFamily="Arial, sans-serif"
        fontWeight={900}
        fontSize={46}
        letterSpacing={4}
      >
        CHAMPION
      </text>

      {/* Velvet sofa */}
      <g transform={`translate(390, ${floorY})`}>
        <rect x={-120} y={-145} width={280} height={110} rx={22} fill="#7e22ce" stroke="#0b0f17" strokeWidth={4} />
        <rect x={-135} y={-78} width={310} height={58} rx={18} fill="#9333ea" stroke="#0b0f17" strokeWidth={4} />
        <rect x={-120} y={-20} width={20} height={20} fill="#1f2937" />
        <rect x={140} y={-20} width={20} height={20} fill="#1f2937" />
      </g>

      {/* Trophy pedestal & side table with soda */}
      <g transform={`translate(820, ${floorY})`}>
        <rect x={-42} y={-110} width={84} height={110} fill="#1e293b" stroke="#0b0f17" strokeWidth={4} />
        <path d="M -28 -165 L 28 -165 L 18 -122 L -18 -122 Z" fill="#facc15" stroke="#0b0f17" strokeWidth={3} />
        <rect x={-14} y={-122} width={28} height={12} fill="#eab308" stroke="#0b0f17" strokeWidth={2.5} />
      </g>

      {/* Glossy tossed gold gloves on the floor */}
      <g transform={`translate(180, ${floorY - 14}) rotate(-22)`}>
        <ellipse cx={0} cy={0} rx={20} ry={15} fill="#eab308" stroke="#0b0f17" strokeWidth={3} opacity={0.78} />
        <ellipse cx={30} cy={12} rx={20} ry={15} fill="#ca8a04" stroke="#0b0f17" strokeWidth={3} opacity={0.78} />
      </g>

      {/* Glossy lounge floor */}
      <rect x={-200} y={floorY} width={1480} height={height - floorY + 200} fill="#150b24" />
      <line x1={-200} y1={floorY} x2={1280} y2={floorY} stroke="rgba(216,180,254,0.3)" strokeWidth={3} />
    </g>
  );
};

export const BoxingImpactBurst: React.FC<{
  cx: number;
  cy: number;
  progress: number;
  color?: string;
  scale?: number;
}> = ({ cx, cy, progress, color = "#fef08a", scale = 1 }) => {
  if (progress <= 0 || progress >= 1) return null;
  const opacity = 1 - progress;
  const rInner = (14 + progress * 48) * scale;
  const rOuter = (36 + progress * 125) * scale;
  const spikes = 10;

  return (
    <g transform={`translate(${cx}, ${cy})`} opacity={opacity}>
      <circle cx={0} cy={0} r={rInner * 1.1} fill={color} opacity={0.55} />
      {Array.from({ length: spikes }, (_, i) => {
        const ang = (i * Math.PI * 2) / spikes + progress * 0.25;
        return (
          <line
            key={i}
            x1={Math.cos(ang) * rInner * 0.6}
            y1={Math.sin(ang) * rInner * 0.6}
            x2={Math.cos(ang) * rOuter}
            y2={Math.sin(ang) * rOuter}
            stroke={i % 2 === 0 ? "#ffffff" : color}
            strokeWidth={(i % 2 === 0 ? 7 : 4) * (1 - progress * 0.5)}
            strokeLinecap="round"
          />
        );
      })}
      {/* Flying sweat droplets */}
      {[0.3, 0.9, -0.4, -1.1, 1.5].map((a, i) => (
        <circle
          key={`d${i}`}
          cx={Math.cos(a) * rOuter * 0.92}
          cy={Math.sin(a) * rOuter * 0.92 + progress * progress * 45}
          r={5 * (1 - progress * 0.4)}
          fill="#bae6fd"
        />
      ))}
    </g>
  );
};

export const GoldenConfetti: React.FC<{ frame: number; count?: number }> = ({
  frame,
  count = 32,
}) => {
  return (
    <g opacity={0.85}>
      {Array.from({ length: count }, (_, i) => {
        const baseX = (i * 137) % 1080;
        const speed = 4 + (i % 5) * 1.4;
        const y = ((frame * speed + i * 73) % 1980) - 40;
        const drift = Math.sin(frame * 0.06 + i) * 24;
        const rot = (frame * (2 + (i % 4)) + i * 31) % 360;
        const col = i % 3 === 0 ? "#fef08a" : i % 3 === 1 ? "#f59e0b" : "#f8fafc";
        return (
          <rect
            key={i}
            x={baseX + drift}
            y={y}
            width={10 + (i % 2) * 5}
            height={6}
            rx={1.5}
            fill={col}
            transform={`rotate(${rot}, ${baseX + drift}, ${y})`}
          />
        );
      })}
    </g>
  );
};
