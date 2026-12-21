import React from "react";
import { AbsoluteFill, useCurrentFrame } from "remotion";

export interface CameraRigProps {
  x?: number;
  y?: number;
  zoom?: number;
  rotateDeg?: number;
  shakeAmount?: number;
  children: React.ReactNode;
}

export const CameraRig: React.FC<CameraRigProps> = ({
  x = 0,
  y = 0,
  zoom = 1,
  rotateDeg = 0,
  shakeAmount = 0,
  children,
}) => {
  const frame = useCurrentFrame();
  const sx = shakeAmount > 0 ? Math.sin(frame * 2.7) * shakeAmount : 0;
  const sy = shakeAmount > 0 ? Math.cos(frame * 3.1) * shakeAmount * 0.75 : 0;

  return (
    <AbsoluteFill style={{ overflow: "hidden", backgroundColor: "#090d16" }}>
      <div
        style={{
          width: "100%",
          height: "100%",
          transformOrigin: "50% 55%",
          scale: `${zoom}`,
          translate: `${x + sx}px ${y + sy}px`,
          rotate: `${rotateDeg}deg`,
        }}
      >
        {children}
      </div>
    </AbsoluteFill>
  );
};

export interface ShockwaveProps {
  cx: number;
  cy: number;
  progress: number;
  color?: string;
  maxRadius?: number;
}

export const ShockwaveRing: React.FC<ShockwaveProps> = ({
  cx,
  cy,
  progress,
  color = "#fbbf24",
  maxRadius = 110,
}) => {
  if (progress <= 0 || progress >= 1) return null;
  const r = 10 + progress * maxRadius;
  const opacity = 1 - progress;
  return (
    <g opacity={opacity}>
      <ellipse
        cx={cx}
        cy={cy}
        rx={r}
        ry={r * 0.36}
        fill="none"
        stroke={color}
        strokeWidth={4 * (1 - progress * 0.6)}
      />
    </g>
  );
};

export interface DustBurstProps {
  cx: number;
  cy: number;
  progress: number;
  color?: string;
}

export const DustBurst: React.FC<DustBurstProps> = ({
  cx,
  cy,
  progress,
  color = "rgba(226, 232, 240, 0.75)",
}) => {
  if (progress <= 0 || progress >= 1) return null;
  const opacity = (1 - progress) * 0.85;
  const puffs = [-1.4, -0.7, 0, 0.7, 1.4];
  return (
    <g opacity={opacity}>
      {puffs.map((dir, i) => {
        const px = cx + dir * progress * 65;
        const py = cy - Math.abs(Math.sin(progress * Math.PI)) * (26 + (i % 2) * 14);
        const r = (10 + (i % 3) * 4) * (1 - progress * 0.45);
        return <circle key={i} cx={px} cy={py} r={r} fill={color} />;
      })}
    </g>
  );
};
