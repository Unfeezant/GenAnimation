import { Easing, interpolate } from "remotion";
import { StickmanPose } from "./types";

const clamp01 = (v: number) => Math.max(0, Math.min(1, v));
const lerp = (a: number, b: number, t: number) => a + (b - a) * t;

export function blendPoses(a: StickmanPose, b: StickmanPose, t: number): StickmanPose {
  const u = Easing.bezier(0.42, 0, 0.58, 1)(clamp01(t));
  return {
    hip: { x: lerp(a.hip.x, b.hip.x, u), y: lerp(a.hip.y, b.hip.y, u) },
    torsoTilt: lerp(a.torsoTilt, b.torsoTilt, u),
    headTilt: lerp(a.headTilt, b.headTilt, u),
    scaleX: lerp(a.scaleX, b.scaleX, u),
    scaleY: lerp(a.scaleY, b.scaleY, u),
    handL: { x: lerp(a.handL.x, b.handL.x, u), y: lerp(a.handL.y, b.handL.y, u) },
    handR: { x: lerp(a.handR.x, b.handR.x, u), y: lerp(a.handR.y, b.handR.y, u) },
    footL: { x: lerp(a.footL.x, b.footL.x, u), y: lerp(a.footL.y, b.footL.y, u) },
    footR: { x: lerp(a.footR.x, b.footR.x, u), y: lerp(a.footR.y, b.footR.y, u) },
    elbowBendL: lerp(a.elbowBendL, b.elbowBendL, u),
    elbowBendR: lerp(a.elbowBendR, b.elbowBendR, u),
    kneeBendL: lerp(a.kneeBendL, b.kneeBendL, u),
    kneeBendR: lerp(a.kneeBendR, b.kneeBendR, u),
    footAngleL: lerp(a.footAngleL, b.footAngleL, u),
    footAngleR: lerp(a.footAngleR, b.footAngleR, u),
    expression: u > 0.5 ? b.expression : a.expression,
    mouthOpen: lerp(a.mouthOpen, b.mouthOpen, u),
    tailAngle: lerp(a.tailAngle, b.tailAngle, u),
  };
}

export function idleBreathing(frame: number, fps: number, facing: 1 | -1 = 1): StickmanPose {
  const t = (frame / fps) * Math.PI * 1.4;
  const breath = Math.sin(t);
  return {
    hip: { x: 0, y: -84 + breath * 1.5 },
    torsoTilt: (3 + breath * 1.2) * facing,
    headTilt: (-1 + Math.sin(t - 0.6) * 2.0) * facing, // overlapping lag
    scaleX: 1 - breath * 0.012,
    scaleY: 1 + breath * 0.012,
    handL: { x: -16 * facing, y: -88 + Math.sin(t - 0.4) * 2.5 },
    handR: { x: 20 * facing, y: -90 + Math.sin(t - 0.5) * 2.5 },
    footL: { x: -14, y: 0 },
    footR: { x: 16, y: 0 },
    elbowBendL: -1 * facing,
    elbowBendR: -1 * facing,
    kneeBendL: -1 * facing,
    kneeBendR: -1 * facing,
    footAngleL: 0,
    footAngleR: 0,
    expression: "determined",
    mouthOpen: 0,
    tailAngle: Math.sin(t - 1.0) * 5,
  };
}

export function walkCycle(frame: number, fps: number, facing: 1 | -1 = 1, speed = 1.35): StickmanPose {
  const ang = (frame / fps) * speed * Math.PI * 2;
  const bob = -Math.abs(Math.sin(ang)) * 6;
  const stride = 34;
  const armSwing = 26;
  return {
    hip: { x: 0, y: -84 + bob },
    torsoTilt: (10 + Math.sin(ang * 2) * 1.5) * facing,
    headTilt: (-3 + Math.sin(ang * 2 - 0.5) * 2.0) * facing, // follow-through
    scaleX: 1,
    scaleY: 1,
    handL: {
      x: (10 + Math.sin(ang + Math.PI - 0.35) * armSwing) * facing,
      y: -98 + Math.cos(ang + Math.PI) * 8 + bob,
    },
    handR: {
      x: (10 + Math.sin(ang - 0.35) * armSwing) * facing,
      y: -98 + Math.cos(ang) * 8 + bob,
    },
    footL: {
      x: Math.sin(ang) * stride * facing,
      y: Math.min(0, -Math.cos(ang) * 18),
    },
    footR: {
      x: Math.sin(ang + Math.PI) * stride * facing,
      y: Math.min(0, -Math.cos(ang + Math.PI) * 18),
    },
    elbowBendL: 1 * facing,
    elbowBendR: 1 * facing,
    kneeBendL: -1 * facing,
    kneeBendR: -1 * facing,
    footAngleL: Math.cos(ang) * 18,
    footAngleR: Math.cos(ang + Math.PI) * 18,
    expression: "determined",
    mouthOpen: 0,
    tailAngle: (-10 + Math.sin(ang - 0.8) * 8) * facing,
  };
}

export function runCycle(frame: number, fps: number, facing: 1 | -1 = 1, speed = 2.5): StickmanPose {
  const ang = (frame / fps) * speed * Math.PI * 2;
  const bob = -Math.abs(Math.sin(ang)) * 12;
  return {
    hip: { x: 0, y: -82 + bob },
    torsoTilt: (22 + Math.sin(ang * 2) * 2.5) * facing,
    headTilt: (-6 + Math.sin(ang * 2 - 0.6) * 3) * facing,
    scaleX: 0.96,
    scaleY: 1.04,
    handL: {
      x: (22 + Math.sin(ang + Math.PI - 0.3) * 36) * facing,
      y: -112 + Math.cos(ang + Math.PI) * 16 + bob,
    },
    handR: {
      x: (22 + Math.sin(ang - 0.3) * 36) * facing,
      y: -112 + Math.cos(ang) * 16 + bob,
    },
    footL: {
      x: Math.sin(ang) * 46 * facing,
      y: Math.min(0, -Math.cos(ang) * 28),
    },
    footR: {
      x: Math.sin(ang + Math.PI) * 46 * facing,
      y: Math.min(0, -Math.cos(ang + Math.PI) * 28),
    },
    elbowBendL: 1 * facing,
    elbowBendR: 1 * facing,
    kneeBendL: -1 * facing,
    kneeBendR: -1 * facing,
    footAngleL: Math.cos(ang) * 26,
    footAngleR: Math.cos(ang + Math.PI) * 26,
    expression: "strain",
    mouthOpen: 0.2,
    tailAngle: (-22 + Math.sin(ang - 0.9) * 12) * facing, // strong secondary lag
  };
}

/**
 * Full jump with Anticipation (0..0.2), Launch Stretch (0.2..0.35),
 * Airborne Tuck (0.35..0.75), and Landing Squash & Follow-Through (0.75..1.0).
 */
export function jumpArc(t: number, facing: 1 | -1 = 1, jumpHeight = 185): StickmanPose {
  const u = clamp01(t);
  let hipY = -84;
  let sx = 1;
  let sy = 1;
  let tilt = 8 * facing;
  let footY = 0;
  let handY = -98;
  let tail = 0;

  if (u < 0.2) {
    // Anticipation crouch
    const c = Easing.bezier(0.3, 0, 0.7, 1)(u / 0.2);
    hipY = lerp(-84, -56, c);
    sy = lerp(1, 0.84, c);
    sx = 1 / sy;
    tilt = lerp(6, 20, c) * facing;
    handY = lerp(-90, -56, c);
    tail = 12 * c * facing;
  } else if (u < 0.78) {
    // Airborne parabolic arc with launch stretch
    const a = (u - 0.2) / 0.58;
    const arc = Math.sin(a * Math.PI);
    const stretch = a < 0.25 ? 1.16 : lerp(1.16, 1.02, (a - 0.25) / 0.75);
    sy = stretch;
    sx = 1 / sy;
    hipY = -84 - arc * jumpHeight;
    footY = -arc * (jumpHeight - 24);
    tilt = lerp(22, -6, a) * facing;
    handY = hipY - 58;
    tail = (a < 0.5 ? 25 : -22) * facing; // ribbon trails vertical velocity
  } else {
    // Landing squash & recovery follow-through
    const l = (u - 0.78) / 0.22;
    const impact = Math.sin(l * Math.PI);
    sy = 1 - impact * 0.22;
    sx = 1 / sy;
    hipY = -84 + impact * 22;
    tilt = (8 + impact * 14) * facing;
    handY = hipY - 12;
    tail = 24 * impact * facing;
  }

  return {
    hip: { x: 0, y: hipY },
    torsoTilt: tilt,
    headTilt: -tilt * 0.25,
    scaleX: sx,
    scaleY: sy,
    handL: { x: -24 * facing, y: handY },
    handR: { x: 28 * facing, y: handY - 8 },
    footL: { x: -16 * facing, y: footY },
    footR: { x: 18 * facing, y: footY - (u > 0.2 && u < 0.78 ? 14 : 0) },
    elbowBendL: -1 * facing,
    elbowBendR: -1 * facing,
    kneeBendL: -1 * facing,
    kneeBendR: -1 * facing,
    footAngleL: u > 0.2 && u < 0.78 ? 22 : 0,
    footAngleR: u > 0.2 && u < 0.78 ? 28 : 0,
    expression: u > 0.2 && u < 0.78 ? "determined" : "strain",
    mouthOpen: u > 0.2 && u < 0.5 ? 0.25 : 0,
    tailAngle: tail,
  };
}

export function fallAndImpact(t: number, facing: 1 | -1 = 1): StickmanPose {
  const u = clamp01(t);
  const drop = interpolate(u, [0, 0.55, 0.72, 1], [0, 1, 0.92, 1], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });
  const impactSquash = u > 0.5 && u < 0.8 ? Math.sin(((u - 0.5) / 0.3) * Math.PI) * 0.26 : 0;
  const sy = 1 - impactSquash;
  return {
    hip: { x: lerp(-10, -24, drop) * facing, y: lerp(-86, -34, drop) },
    torsoTilt: lerp(-18, -68, drop) * facing,
    headTilt: lerp(12, -22, drop) * facing,
    scaleX: 1 / sy,
    scaleY: sy,
    handL: { x: lerp(-34, -56, drop) * facing, y: lerp(-128, -22, drop) },
    handR: { x: lerp(20, 12, drop) * facing, y: lerp(-132, -18, drop) },
    footL: { x: -16 * facing, y: lerp(-14, 0, drop) },
    footR: { x: lerp(18, 34, drop) * facing, y: lerp(-22, -4, drop) },
    elbowBendL: 1 * facing,
    elbowBendR: -1 * facing,
    kneeBendL: -1 * facing,
    kneeBendR: -1 * facing,
    footAngleL: 0,
    footAngleR: -25,
    expression: "shocked",
    mouthOpen: u < 0.75 ? 0.7 : 0.3,
    tailAngle: -20 * facing,
  };
}

export function pointGesture(t: number, facing: 1 | -1 = 1): StickmanPose {
  const u = Easing.bezier(0.22, 1, 0.36, 1)(clamp01(t));
  return {
    hip: { x: 0, y: -84 },
    torsoTilt: lerp(-6, 12, u) * facing,
    headTilt: -4 * facing,
    scaleX: 1,
    scaleY: 1,
    handL: { x: -18 * facing, y: -86 },
    handR: { x: lerp(16, 62, u) * facing, y: lerp(-88, -146, u) },
    footL: { x: -16, y: 0 },
    footR: { x: 18, y: 0 },
    elbowBendL: -1 * facing,
    elbowBendR: -1 * facing,
    kneeBendL: -1 * facing,
    kneeBendR: -1 * facing,
    footAngleL: 0,
    footAngleR: 0,
    expression: "talking",
    mouthOpen: 0.45,
    tailAngle: 4 * facing,
  };
}

export function talkGesture(frame: number, fps: number, facing: 1 | -1 = 1): StickmanPose {
  const t = (frame / fps) * Math.PI * 3.5;
  const mouth = (Math.sin(t * 2.2) + 1) * 0.35;
  return {
    hip: { x: 0, y: -84 + Math.sin(t) * 2 },
    torsoTilt: (4 + Math.sin(t * 0.8) * 4) * facing,
    headTilt: Math.sin(t * 1.4) * 6 * facing,
    scaleX: 1,
    scaleY: 1,
    handL: { x: (-18 + Math.cos(t) * 8) * facing, y: -96 + Math.sin(t) * 14 },
    handR: { x: (30 + Math.sin(t) * 12) * facing, y: -118 + Math.cos(t) * 16 },
    footL: { x: -16, y: 0 },
    footR: { x: 16, y: 0 },
    elbowBendL: -1 * facing,
    elbowBendR: -1 * facing,
    kneeBendL: -1 * facing,
    kneeBendR: -1 * facing,
    footAngleL: 0,
    footAngleR: 0,
    expression: "talking",
    mouthOpen: mouth,
    tailAngle: Math.sin(t) * 5,
  };
}

/**
 * Fight strike with Anticipation coil (0..0.32), Explosive Strike (0.32..0.55),
 * and Follow-through recovery (0.55..1.0).
 */
export function fightStrike(t: number, facing: 1 | -1 = 1): StickmanPose {
  const u = clamp01(t);
  let torso = 0;
  let handRx = 20;
  let handRy = -102;
  let sx = 1;
  let sy = 1;
  let footRx = 18;

  if (u < 0.32) {
    // Anticipation: coil torso & fist far back
    const a = Easing.bezier(0.4, 0, 0.8, 1)(u / 0.32);
    torso = lerp(4, -22, a) * facing;
    handRx = lerp(20, -28, a);
    handRy = lerp(-102, -124, a);
    sy = lerp(1, 0.9, a);
    sx = 1 / sy;
  } else if (u < 0.56) {
    // Explosive strike forward
    const s = Easing.bezier(0.16, 1, 0.3, 1)((u - 0.32) / 0.24);
    torso = lerp(-22, 28, s) * facing;
    handRx = lerp(-28, 72, s);
    handRy = lerp(-124, -128, s);
    footRx = lerp(18, 34, s);
    sy = lerp(0.9, 1.06, s);
    sx = 1 / sy;
  } else {
    // Follow-through settle
    const r = Easing.bezier(0.22, 1, 0.36, 1)((u - 0.56) / 0.44);
    torso = lerp(28, 12, r) * facing;
    handRx = lerp(72, 34, r);
    handRy = lerp(-128, -104, r);
    footRx = lerp(34, 22, r);
  }

  return {
    hip: { x: 0, y: -82 },
    torsoTilt: torso,
    headTilt: -torso * 0.35,
    scaleX: sx,
    scaleY: sy,
    handL: { x: -22 * facing, y: -112 },
    handR: { x: handRx * facing, y: handRy },
    footL: { x: -26 * facing, y: 0 },
    footR: { x: footRx * facing, y: 0 },
    elbowBendL: -1 * facing,
    elbowBendR: -1 * facing,
    kneeBendL: -1 * facing,
    kneeBendR: -1 * facing,
    footAngleL: 0,
    footAngleR: 0,
    expression: "strain",
    mouthOpen: u > 0.3 && u < 0.65 ? 0.5 : 0.1,
    tailAngle: -torso * 0.9,
  };
}
