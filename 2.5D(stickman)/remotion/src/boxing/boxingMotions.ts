import { Easing } from "remotion";
import { StickmanPose } from "../stickman/types";

const clamp01 = (v: number) => Math.max(0, Math.min(1, v));
const lerp = (a: number, b: number, t: number) => a + (b - a) * t;

/** Tight boxing high-guard stance with rhythmic foot bounce */
export function boxingGuard(frame: number, fps: number, facing: 1 | -1 = 1, tired = 0): StickmanPose {
  const b = Math.sin((frame / fps) * Math.PI * (tired > 0.5 ? 1.8 : 3.2));
  return {
    hip: { x: 0, y: -80 + b * 3 },
    torsoTilt: (12 + tired * 10) * facing,
    headTilt: (-4 + tired * 6) * facing,
    scaleX: 1 - b * 0.015,
    scaleY: 1 + b * 0.015,
    handL: { x: (24 - tired * 6) * facing, y: -136 + tired * 24 + b * 3 },
    handR: { x: (38 - tired * 8) * facing, y: -144 + tired * 28 - b * 3 },
    footL: { x: -26 * facing, y: 0 },
    footR: { x: 24 * facing, y: 0 },
    elbowBendL: 1 * facing,
    elbowBendR: 1 * facing,
    kneeBendL: -1 * facing,
    kneeBendR: -1 * facing,
    footAngleL: 0,
    footAngleR: 0,
    expression: tired > 0.5 ? "strain" : "determined",
    mouthOpen: tired > 0.5 ? 0.35 + Math.abs(b) * 0.2 : 0,
    tailAngle: (-12 + b * 6) * facing,
  };
}

/** Fast alternating jab-cross boxing combo with shoulder snap & anticipation */
export function jabCrossCombo(t: number, facing: 1 | -1 = 1, isLeft = false): StickmanPose {
  const u = clamp01(t);
  let reach = 26;
  let torso = 12;
  let sy = 1;

  if (u < 0.25) {
    const a = Easing.bezier(0.4, 0, 0.8, 1)(u / 0.25);
    reach = lerp(28, -14, a);
    torso = lerp(12, -10, a);
    sy = lerp(1, 0.92, a);
  } else if (u < 0.52) {
    const s = Easing.bezier(0.16, 1, 0.3, 1)((u - 0.25) / 0.27);
    reach = lerp(-14, 78, s);
    torso = lerp(-10, 28, s);
    sy = lerp(0.92, 1.06, s);
  } else {
    const r = Easing.bezier(0.22, 1, 0.36, 1)((u - 0.52) / 0.48);
    reach = lerp(78, 28, r);
    torso = lerp(28, 12, r);
  }

  return {
    hip: { x: 0, y: -79 },
    torsoTilt: torso * facing,
    headTilt: -torso * 0.3 * facing,
    scaleX: 1 / sy,
    scaleY: sy,
    handL: isLeft
      ? { x: reach * facing, y: -136 }
      : { x: 18 * facing, y: -134 },
    handR: isLeft
      ? { x: 24 * facing, y: -136 }
      : { x: reach * facing, y: -138 },
    footL: { x: -28 * facing, y: 0 },
    footR: { x: (u > 0.25 && u < 0.65 ? 36 : 24) * facing, y: 0 },
    elbowBendL: 1 * facing,
    elbowBendR: 1 * facing,
    kneeBendL: -1 * facing,
    kneeBendR: -1 * facing,
    footAngleL: 0,
    footAngleR: 0,
    expression: "strain",
    mouthOpen: u > 0.22 && u < 0.55 ? 0.45 : 0.05,
    tailAngle: -torso * 0.95 * facing,
  };
}

/** Athletic slip/duck underneath an incoming haymaker */
export function duckSlip(t: number, facing: 1 | -1 = 1): StickmanPose {
  const dip = Math.sin(clamp01(t) * Math.PI);
  const sy = 1 - dip * 0.2;
  return {
    hip: { x: 0, y: lerp(-80, -48, dip) },
    torsoTilt: lerp(12, 34, dip) * facing,
    headTilt: lerp(-4, -18, dip) * facing,
    scaleX: 1 / sy,
    scaleY: sy,
    handL: { x: 24 * facing, y: lerp(-136, -98, dip) },
    handR: { x: 34 * facing, y: lerp(-140, -104, dip) },
    footL: { x: -32 * facing, y: 0 },
    footR: { x: 30 * facing, y: 0 },
    elbowBendL: 1 * facing,
    elbowBendR: 1 * facing,
    kneeBendL: -1 * facing,
    kneeBendR: -1 * facing,
    footAngleL: 0,
    footAngleR: 0,
    expression: "determined",
    mouthOpen: 0,
    tailAngle: (dip * 28 - 10) * facing,
  };
}

/** Explosive uppercut / body-hook swing */
export function uppercutStrike(t: number, facing: 1 | -1 = 1): StickmanPose {
  const u = clamp01(t);
  let handRx = 34;
  let handRy = -130;
  let hipY = -80;
  let torso = 12;
  let sy = 1;

  if (u < 0.3) {
    const c = Easing.bezier(0.3, 0, 0.7, 1)(u / 0.3);
    hipY = lerp(-80, -56, c);
    handRx = lerp(34, 16, c);
    handRy = lerp(-130, -68, c);
    torso = lerp(12, 24, c);
    sy = lerp(1, 0.86, c);
  } else if (u < 0.6) {
    const s = Easing.bezier(0.16, 1, 0.3, 1)((u - 0.3) / 0.3);
    hipY = lerp(-56, -92, s);
    handRx = lerp(16, 62, s);
    handRy = lerp(-68, -172, s);
    torso = lerp(24, -10, s);
    sy = lerp(0.86, 1.14, s);
  } else {
    const r = Easing.bezier(0.22, 1, 0.36, 1)((u - 0.6) / 0.4);
    hipY = lerp(-92, -80, r);
    handRx = lerp(62, 34, r);
    handRy = lerp(-172, -138, r);
    torso = lerp(-10, 10, r);
  }

  return {
    hip: { x: 0, y: hipY },
    torsoTilt: torso * facing,
    headTilt: -torso * 0.25 * facing,
    scaleX: 1 / sy,
    scaleY: sy,
    handL: { x: -16 * facing, y: hipY - 38 },
    handR: { x: handRx * facing, y: handRy },
    footL: { x: -24 * facing, y: 0 },
    footR: { x: 26 * facing, y: 0 },
    elbowBendL: 1 * facing,
    elbowBendR: 1 * facing,
    kneeBendL: -1 * facing,
    kneeBendR: -1 * facing,
    footAngleL: 0,
    footAngleR: 0,
    expression: "strain",
    mouthOpen: u > 0.25 && u < 0.65 ? 0.65 : 0.1,
    tailAngle: (u > 0.3 && u < 0.6 ? 26 : -12) * facing,
  };
}

/** Rhythmic jump-rope bounce with subtle squash & stretch */
export function jumpRopeBounce(frame: number, fps: number, facing: 1 | -1 = 1): StickmanPose {
  const cyc = ((frame / fps) * 2.8) % 1;
  const arc = Math.sin(cyc * Math.PI);
  const air = cyc > 0.15 && cyc < 0.85 ? arc : 0;
  const sy = air > 0.2 ? 1.07 : 0.9;
  const footLift = air * 34;
  return {
    hip: { x: 0, y: -84 - footLift },
    torsoTilt: 6 * facing,
    headTilt: -2 * facing,
    scaleX: 1 / sy,
    scaleY: sy,
    handL: { x: -28 * facing, y: -96 - footLift + Math.cos(cyc * Math.PI * 2) * 8 },
    handR: { x: 32 * facing, y: -96 - footLift + Math.cos(cyc * Math.PI * 2) * 8 },
    footL: { x: -14 * facing, y: -footLift },
    footR: { x: 14 * facing, y: -footLift },
    elbowBendL: -1 * facing,
    elbowBendR: -1 * facing,
    kneeBendL: -1 * facing,
    kneeBendR: -1 * facing,
    footAngleL: air > 0.2 ? 18 : 0,
    footAngleR: air > 0.2 ? 18 : 0,
    expression: "determined",
    mouthOpen: 0,
    tailAngle: (air > 0.3 ? 18 : -16) * facing,
  };
}

/** Cocky VIP lounge slouch holding phone */
export function loungeSofa(frame: number, fps: number, facing: 1 | -1 = 1): StickmanPose {
  const bob = Math.sin((frame / fps) * Math.PI * 1.4) * 2;
  return {
    hip: { x: -12 * facing, y: -56 },
    torsoTilt: -20 * facing,
    headTilt: 14 * facing,
    scaleX: 1,
    scaleY: 1,
    handL: { x: 18 * facing, y: -94 + bob },
    handR: { x: 26 * facing, y: -98 + bob },
    footL: { x: 16 * facing, y: 0 },
    footR: { x: 34 * facing, y: -4 },
    elbowBendL: -1 * facing,
    elbowBendR: -1 * facing,
    kneeBendL: -1 * facing,
    kneeBendR: -1 * facing,
    footAngleL: 0,
    footAngleR: -12,
    expression: "happy",
    mouthOpen: 0,
    tailAngle: -6 * facing,
  };
}
