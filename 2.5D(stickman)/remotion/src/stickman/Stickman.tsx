import React from "react";
import { StickmanPose, StickmanStyleProps, Vec2 } from "./types";

const clamp = (v: number, lo: number, hi: number) => Math.max(lo, Math.min(hi, v));

/** Analytical 2-bone IK solver in SVG space */
export function solveIK2D(
  root: Vec2,
  target: Vec2,
  len1: number,
  len2: number,
  bendDir: number,
): { joint: Vec2; end: Vec2 } {
  const dx = target.x - root.x;
  const dy = target.y - root.y;
  const rawDist = Math.hypot(dx, dy);
  const maxReach = Math.max(1, len1 + len2 - 0.5);
  const minReach = Math.abs(len1 - len2) + 0.5;
  const dist = rawDist < 0.001 ? 1 : rawDist;
  const clamped = Math.max(minReach, Math.min(maxReach, dist));

  const ux = rawDist < 0.001 ? 1 : dx / dist;
  const uy = rawDist < 0.001 ? 0 : dy / dist;
  const end = {
    x: root.x + ux * clamped,
    y: root.y + uy * clamped,
  };

  const cosA = clamp(
    (len1 * len1 + clamped * clamped - len2 * len2) / (2 * len1 * clamped),
    -1,
    1,
  );
  const baseAngle = Math.atan2(end.y - root.y, end.x - root.x);
  const jointAngle = baseAngle + bendDir * Math.acos(cosA);
  return {
    joint: {
      x: root.x + len1 * Math.cos(jointAngle),
      y: root.y + len1 * Math.sin(jointAngle),
    },
    end,
  };
}

interface CapsuleProps {
  p1: Vec2;
  p2: Vec2;
  radius: number;
  gradId: string;
  outlineColor: string;
  alpha?: number;
  withOutline?: boolean;
}

const ShadedCapsule: React.FC<CapsuleProps> = ({
  p1,
  p2,
  radius,
  gradId,
  outlineColor,
  alpha = 1,
  withOutline = true,
}) => {
  const dx = p2.x - p1.x;
  const dy = p2.y - p1.y;
  const len = Math.max(0.01, Math.hypot(dx, dy));
  const nx = (-dy / len) * radius * 0.25;
  const ny = (dx / len) * radius * 0.25;

  return (
    <g opacity={alpha}>
      {withOutline && (
        <line
          x1={p1.x}
          y1={p1.y}
          x2={p2.x}
          y2={p2.y}
          stroke={outlineColor}
          strokeWidth={radius * 2 + 5}
          strokeLinecap="round"
        />
      )}
      <line
        x1={p1.x}
        y1={p1.y}
        x2={p2.x}
        y2={p2.y}
        stroke={`url(#${gradId})`}
        strokeWidth={radius * 2}
        strokeLinecap="round"
      />
      {withOutline && (
        <line
          x1={p1.x + nx}
          y1={p1.y + ny}
          x2={p2.x + nx}
          y2={p2.y + ny}
          stroke="rgba(255,255,255,0.42)"
          strokeWidth={Math.max(1.5, radius * 0.65)}
          strokeLinecap="round"
        />
      )}
    </g>
  );
};

export interface StickmanProps extends StickmanStyleProps {
  pose: StickmanPose;
  x: number;
  y: number;
  isReflection?: boolean;
  blink?: boolean;
}

const BoxingGlove: React.FC<{
  elbow: Vec2;
  wrist: Vec2;
  color: string;
  highlight: string;
  shadow: string;
  wrapColor: string;
  outlineColor: string;
  gradId: string;
  scaleFactor?: number;
  isReflection?: boolean;
}> = ({
  elbow,
  wrist,
  color,
  highlight,
  shadow,
  wrapColor,
  outlineColor,
  gradId,
  scaleFactor = 1,
  isReflection = false,
}) => {
  const angle = (Math.atan2(wrist.y - elbow.y, wrist.x - elbow.x) * 180) / Math.PI;
  return (
    <g transform={`translate(${wrist.x}, ${wrist.y}) rotate(${angle}) scale(${scaleFactor})`}>
      <defs>
        <radialGradient id={gradId} cx="35%" cy="30%" r="72%">
          <stop offset="0%" stopColor={highlight} />
          <stop offset="55%" stopColor={color} />
          <stop offset="100%" stopColor={shadow} />
        </radialGradient>
      </defs>
      {/* Wrist wrap cuff */}
      <rect
        x={-6}
        y={-8.5}
        width={11}
        height={17}
        rx={3}
        fill={wrapColor}
        stroke={isReflection ? "none" : outlineColor}
        strokeWidth={2.2}
      />
      {/* Main padded glove body */}
      <ellipse
        cx={10}
        cy={0}
        rx={13.5}
        ry={11.5}
        fill={`url(#${gradId})`}
        stroke={isReflection ? "none" : outlineColor}
        strokeWidth={2.6}
      />
      {/* Thumb lobe */}
      <ellipse
        cx={8}
        cy={9.5}
        rx={6.5}
        ry={4.8}
        fill={color}
        stroke={isReflection ? "none" : outlineColor}
        strokeWidth={2.2}
      />
      {/* Glossy specular sheen */}
      {!isReflection && (
        <path
          d="M 4 -5.5 Q 11 -8.5 17 -4"
          fill="none"
          stroke="rgba(255,255,255,0.55)"
          strokeWidth={2.6}
          strokeLinecap="round"
        />
      )}
    </g>
  );
};

export const Stickman: React.FC<StickmanProps> = ({
  id,
  pose,
  x,
  y,
  color,
  highlightColor = "#ffffff",
  shadowColor = "#94a3b8",
  outlineColor = "#0b0f17",
  headbandColor,
  visorColor,
  visorCrack = 0,
  auraColor,
  gloveColor,
  gloveHighlight = "#fca5a5",
  gloveShadow = "#7f1d1d",
  wrapColor = "#f1f5f9",
  sweatIntensity = 0,
  label,
  labelColor = "#f8fafc",
  facing = 1,
  scale = 1,
  isReflection = false,
  blink = false,
}) => {
  const gradFront = `stick-front-${id}`;
  const gradBack = `stick-back-${id}`;
  const gradHead = `stick-head-${id}`;

  const rad = (pose.torsoTilt * Math.PI) / 180;
  const torsoLen = 62;
  const hip = pose.hip;
  const chest: Vec2 = {
    x: hip.x + Math.sin(rad) * torsoLen,
    y: hip.y - Math.cos(rad) * torsoLen,
  };
  const neck: Vec2 = {
    x: chest.x + Math.sin(rad * 1.1) * 14,
    y: chest.y - Math.cos(rad * 1.1) * 14,
  };
  const headRad = ((pose.torsoTilt + pose.headTilt) * Math.PI) / 180;
  const headCenter: Vec2 = {
    x: neck.x + Math.sin(headRad) * 20,
    y: neck.y - Math.cos(headRad) * 20,
  };

  const upperArm = 31;
  const forearm = 29;
  const thigh = 44;
  const shin = 44;
  const limbR = 7;

  const armL = solveIK2D(chest, pose.handL, upperArm, forearm, pose.elbowBendL);
  const armR = solveIK2D(chest, pose.handR, upperArm, forearm, pose.elbowBendR);
  const legL = solveIK2D(hip, pose.footL, thigh, shin, pose.kneeBendL);
  const legR = solveIK2D(hip, pose.footR, thigh, shin, pose.kneeBendR);

  const footVec = (angleDeg: number): Vec2 => {
    const a = (angleDeg * Math.PI) / 180;
    return { x: Math.cos(a) * 16 * facing, y: Math.sin(a) * 16 };
  };
  const fL = footVec(pose.footAngleL);
  const fR = footVec(pose.footAngleR);

  const headR = 20;
  const eyeOffsetX = 6 * facing;
  const eyeY = -3;

  const renderFace = () => {
    if (isReflection) return null;
    const eyeH = blink ? 0.8 : pose.expression === "shocked" ? 4.2 : 3.2;
    const browTilt =
      pose.expression === "determined" || pose.expression === "strain"
        ? 4 * facing
        : pose.expression === "shocked"
          ? -3 * facing
          : 0;

    return (
      <g transform={`translate(${headCenter.x}, ${headCenter.y}) rotate(${pose.torsoTilt + pose.headTilt})`}>
        {/* Expressive eyebrows */}
        <line
          x1={eyeOffsetX - 6}
          y1={eyeY - 7 - browTilt * 0.4}
          x2={eyeOffsetX + 2}
          y2={eyeY - 7 + browTilt * 0.4}
          stroke={outlineColor}
          strokeWidth={2.4}
          strokeLinecap="round"
        />
        <line
          x1={eyeOffsetX + 4}
          y1={eyeY - 7 + browTilt * 0.4}
          x2={eyeOffsetX + 11}
          y2={eyeY - 7 - browTilt * 0.2}
          stroke={outlineColor}
          strokeWidth={2.4}
          strokeLinecap="round"
        />
        {/* Eyes */}
        <ellipse cx={eyeOffsetX - 1} cy={eyeY} rx={2.5} ry={eyeH} fill={outlineColor} />
        <ellipse cx={eyeOffsetX + 7} cy={eyeY} rx={2.5} ry={eyeH} fill={outlineColor} />

        {/* Mouth */}
        {pose.expression === "talking" || pose.expression === "shocked" || pose.mouthOpen > 0.1 ? (
          <ellipse
            cx={eyeOffsetX + 3}
            cy={7}
            rx={3.5 + pose.mouthOpen * 2}
            ry={1.5 + pose.mouthOpen * 4.5}
            fill={outlineColor}
          />
        ) : pose.expression === "happy" ? (
          <path
            d={`M ${eyeOffsetX - 2} 6 Q ${eyeOffsetX + 3} 12 ${eyeOffsetX + 9} 6`}
            fill="none"
            stroke={outlineColor}
            strokeWidth={2.4}
            strokeLinecap="round"
          />
        ) : (
          <line
            x1={eyeOffsetX - 1}
            y1={7}
            x2={eyeOffsetX + 7}
            y2={pose.expression === "determined" ? 6 : 7}
            stroke={outlineColor}
            strokeWidth={2.4}
            strokeLinecap="round"
          />
        )}
      </g>
    );
  };

  return (
    <g
      transform={`translate(${x}, ${y}) scale(${scale}, ${isReflection ? -scale * 0.48 : scale})`}
      opacity={isReflection ? 0.18 : 1}
    >
      <defs>
        <linearGradient id={gradFront} x1="0%" y1="0%" x2="100%" y2="100%">
          <stop offset="0%" stopColor={highlightColor} />
          <stop offset="55%" stopColor={color} />
          <stop offset="100%" stopColor={shadowColor} />
        </linearGradient>
        <linearGradient id={gradBack} x1="0%" y1="0%" x2="100%" y2="100%">
          <stop offset="0%" stopColor={color} />
          <stop offset="100%" stopColor={shadowColor} />
        </linearGradient>
        <radialGradient id={gradHead} cx="35%" cy="30%" r="70%">
          <stop offset="0%" stopColor={highlightColor} />
          <stop offset="60%" stopColor={color} />
          <stop offset="100%" stopColor={shadowColor} />
        </radialGradient>
        {auraColor && !isReflection && (
          <radialGradient id={`aura-${id}`} cx="50%" cy="50%" r="50%">
            <stop offset="0%" stopColor={auraColor} stopOpacity={0.55} />
            <stop offset="60%" stopColor={auraColor} stopOpacity={0.18} />
            <stop offset="100%" stopColor={auraColor} stopOpacity={0} />
          </radialGradient>
        )}
      </defs>

      {/* Volume-preserving squash & stretch around ground contact (0, 0) */}
      <g transform={`scale(${pose.scaleX}, ${pose.scaleY})`}>
        {auraColor && !isReflection && (
          <ellipse cx={chest.x} cy={chest.y + 12} rx={68} ry={116} fill={`url(#aura-${id})`} />
        )}
        {/* Back limbs */}
        <ShadedCapsule p1={hip} p2={legL.joint} radius={limbR} gradId={gradBack} outlineColor={outlineColor} withOutline={!isReflection} />
        <ShadedCapsule p1={legL.joint} p2={legL.end} radius={limbR * 0.9} gradId={gradBack} outlineColor={outlineColor} withOutline={!isReflection} />
        <ShadedCapsule p1={legL.end} p2={{ x: legL.end.x + fL.x, y: legL.end.y + fL.y }} radius={limbR * 0.85} gradId={gradBack} outlineColor={outlineColor} withOutline={!isReflection} />
        <ShadedCapsule p1={chest} p2={armL.joint} radius={limbR * 0.9} gradId={gradBack} outlineColor={outlineColor} withOutline={!isReflection} />
        <ShadedCapsule p1={armL.joint} p2={armL.end} radius={limbR * 0.85} gradId={gradBack} outlineColor={outlineColor} withOutline={!isReflection} />
        {gloveColor && (
          <BoxingGlove
            elbow={armL.joint}
            wrist={armL.end}
            color={gloveColor}
            highlight={gloveHighlight}
            shadow={gloveShadow}
            wrapColor={wrapColor}
            outlineColor={outlineColor}
            gradId={`glove-l-${id}`}
            scaleFactor={0.94}
            isReflection={isReflection}
          />
        )}

        {/* Torso & Neck */}
        <ShadedCapsule p1={hip} p2={chest} radius={limbR * 1.2} gradId={gradFront} outlineColor={outlineColor} withOutline={!isReflection} />
        <ShadedCapsule p1={chest} p2={neck} radius={limbR * 0.85} gradId={gradFront} outlineColor={outlineColor} withOutline={!isReflection} />

        {/* Front limbs */}
        <ShadedCapsule p1={hip} p2={legR.joint} radius={limbR} gradId={gradFront} outlineColor={outlineColor} withOutline={!isReflection} />
        <ShadedCapsule p1={legR.joint} p2={legR.end} radius={limbR * 0.9} gradId={gradFront} outlineColor={outlineColor} withOutline={!isReflection} />
        <ShadedCapsule p1={legR.end} p2={{ x: legR.end.x + fR.x, y: legR.end.y + fR.y }} radius={limbR * 0.85} gradId={gradFront} outlineColor={outlineColor} withOutline={!isReflection} />
        <ShadedCapsule p1={chest} p2={armR.joint} radius={limbR * 0.9} gradId={gradFront} outlineColor={outlineColor} withOutline={!isReflection} />
        <ShadedCapsule p1={armR.joint} p2={armR.end} radius={limbR * 0.85} gradId={gradFront} outlineColor={outlineColor} withOutline={!isReflection} />
        {gloveColor && (
          <BoxingGlove
            elbow={armR.joint}
            wrist={armR.end}
            color={gloveColor}
            highlight={gloveHighlight}
            shadow={gloveShadow}
            wrapColor={wrapColor}
            outlineColor={outlineColor}
            gradId={`glove-r-${id}`}
            isReflection={isReflection}
          />
        )}

        {/* Headband trailing ribbon (secondary motion) */}
        {headbandColor && !isReflection && (
          <g transform={`translate(${headCenter.x}, ${headCenter.y}) rotate(${pose.tailAngle})`}>
            <path
              d={`M ${-headR * 0.85 * facing} -4 Q ${(-headR - 14) * facing} ${-2 + Math.sin(pose.tailAngle * 0.2) * 4} ${(-headR - 28) * facing} 5`}
              fill="none"
              stroke={headbandColor}
              strokeWidth={5}
              strokeLinecap="round"
            />
          </g>
        )}

        {/* Head */}
        <circle
          cx={headCenter.x}
          cy={headCenter.y}
          r={headR}
          fill={`url(#${gradHead})`}
          stroke={isReflection ? "none" : outlineColor}
          strokeWidth={3}
        />

        {headbandColor && !isReflection && (
          <rect
            x={headCenter.x - headR * 0.95}
            y={headCenter.y - headR * 0.45}
            width={headR * 1.9}
            height={7}
            rx={3}
            fill={headbandColor}
            stroke={outlineColor}
            strokeWidth={1.5}
          />
        )}

        {renderFace()}

        {/* Glowing blindfold / conformity visor */}
        {visorColor && !isReflection && (
          <g transform={`translate(${headCenter.x}, ${headCenter.y}) rotate(${pose.torsoTilt + pose.headTilt})`}>
            <rect
              x={-headR * 0.96}
              y={-9}
              width={headR * 1.92}
              height={13}
              rx={5}
              fill={visorColor}
              stroke={outlineColor}
              strokeWidth={2.2}
            />
            {/* Inner bright strip */}
            <rect
              x={-headR * 0.65 + 4 * facing}
              y={-5.5}
              width={headR * 1.15}
              height={4.5}
              rx={2}
              fill="#fecaca"
              opacity={visorCrack > 0.3 ? 0.55 : 0.92}
            />
            {/* Crack fracture lines when visor is breaking */}
            {visorCrack > 0.05 && (
              <g stroke="#ffffff" strokeWidth={2.2} fill="none" strokeLinecap="round">
                <path d={`M ${2 * facing} -9 L ${-2 * facing} -2 L ${5 * facing} 4`} opacity={Math.min(1, visorCrack * 1.4)} />
                {visorCrack > 0.4 && (
                  <path d={`M ${-2 * facing} -2 L ${-10 * facing} 3 M ${5 * facing} -8 L ${11 * facing} 1`} opacity={Math.min(1, (visorCrack - 0.3) * 1.6)} />
                )}
              </g>
            )}
          </g>
        )}

        {/* Sweat droplets around head during intense effort */}
        {sweatIntensity > 0 && !isReflection && (
          <g opacity={sweatIntensity}>
            <path
              d={`M ${headCenter.x - 16 * facing} ${headCenter.y - 6} q -4 7 0 11 q 4 -4 0 -11`}
              fill="#7dd3fc"
              stroke={outlineColor}
              strokeWidth={1.2}
            />
            <path
              d={`M ${headCenter.x - 24 * facing} ${headCenter.y + 4} q -3 6 0 9 q 3 -3 0 -9`}
              fill="#bae6fd"
              stroke={outlineColor}
              strokeWidth={1}
            />
          </g>
        )}
      </g>

      {/* Character uppercase label */}
      {label && !isReflection && (
        <text
          x={headCenter.x}
          y={headCenter.y - 44}
          textAnchor="middle"
          fill={labelColor}
          stroke={outlineColor}
          strokeWidth={4.5}
          paintOrder="stroke"
          fontFamily="Arial, sans-serif"
          fontWeight={800}
          fontSize={18}
          letterSpacing={1.2}
        >
          {label}
        </text>
      )}
    </g>
  );
};
