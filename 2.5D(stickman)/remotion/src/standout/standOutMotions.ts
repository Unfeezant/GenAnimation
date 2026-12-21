import { Easing } from "remotion";
import { StickmanPose } from "../stickman/types";

const clamp01 = (v: number) => Math.max(0, Math.min(1, v));
const lerp = (a: number, b: number, t: number) => a + (b - a) * t;

/** Stiff, robotic, uniform crowd march — arms barely swing, head slumped forward */
export function crowdShuffle(frame: number, fps: number, phaseOffset = 0, facing: 1 | -1 = 1): StickmanPose {
  const ang = ((frame / fps) * 1.15 + phaseOffset) * Math.PI * 2;
  const bob = -Math.abs(Math.sin(ang)) * 3;
  return {
    hip: { x: 0, y: -82 + bob },
    torsoTilt: 14 * facing,
    headTilt: 12 * facing,
    scaleX: 1,
    scaleY: 1,
    handL: { x: (14 + Math.sin(ang + Math.PI) * 10) * facing, y: -92 + bob },
    handR: { x: (16 + Math.sin(ang) * 10) * facing, y: -92 + bob },
    footL: { x: Math.sin(ang) * 26 * facing, y: Math.min(0, -Math.cos(ang) * 10) },
    footR: { x: Math.sin(ang + Math.PI) * 26 * facing, y: Math.min(0, -Math.cos(ang + Math.PI) * 10) },
    elbowBendL: 1 * facing,
    elbowBendR: 1 * facing,
    kneeBendL: -1 * facing,
    kneeBendR: -1 * facing,
    footAngleL: Math.cos(ang) * 10,
    footAngleR: Math.cos(ang + Math.PI) * 10,
    expression: "neutral",
    mouthOpen: 0,
    tailAngle: 0,
  };
}

/**
 * Dramatic 3-phase visor rip:
 * 0.00..0.34: Reach both hands up to the visor (anticipation)
 * 0.34..0.62: Pull hard with crouch/strain compression
 * 0.62..1.00: Explosive rip outward + rebound stretch & triumphant roar
 */
export function ripVisorOff(t: number, facing: 1 | -1 = 1): StickmanPose {
  const u = clamp01(t);
  let handLx = -16;
  let handLy = -92;
  let handRx = 18;
  let handRy = -94;
  let hipY = -82;
  let torso = 10;
  let headTilt = 8;
  let sy = 1;
  let expr: StickmanPose["expression"] = "strain";
  let mouth = 0.2;

  if (u < 0.34) {
    const a = Easing.bezier(0.3, 0, 0.7, 1)(u / 0.34);
    handLx = lerp(-14, 4, a);
    handLy = lerp(-90, -162, a);
    handRx = lerp(18, 22, a);
    handRy = lerp(-92, -162, a);
    torso = lerp(12, 6, a);
    headTilt = lerp(10, 4, a);
    expr = "strain";
    mouth = 0.15;
  } else if (u < 0.62) {
    const p = Easing.bezier(0.4, 0, 0.8, 1)((u - 0.34) / 0.28);
    const tremor = Math.sin(u * 90) * 2.5;
    hipY = lerp(-82, -68, p);
    handLx = 4 + tremor;
    handLy = lerp(-162, -148, p);
    handRx = 22 + lerp(0, 12, p) + tremor;
    handRy = lerp(-162, -148, p);
    torso = lerp(6, -12, p);
    headTilt = lerp(4, -6, p);
    sy = lerp(1, 0.9, p);
    expr = "strain";
    mouth = 0.45;
  } else {
    const r = Easing.bezier(0.16, 1, 0.3, 1)((u - 0.62) / 0.38);
    hipY = lerp(-68, -86, r);
    handLx = lerp(4, -44, r);
    handLy = lerp(-148, -128, r);
    handRx = lerp(34, 62, r);
    handRy = lerp(-148, -164, r);
    torso = lerp(-12, -2, r);
    headTilt = lerp(-6, -10, r);
    sy = r < 0.4 ? lerp(0.9, 1.12, r / 0.4) : lerp(1.12, 1.0, (r - 0.4) / 0.6);
    expr = "determined";
    mouth = r < 0.6 ? 0.55 : 0.1;
  }

  return {
    hip: { x: 0, y: hipY },
    torsoTilt: torso * facing,
    headTilt: headTilt * facing,
    scaleX: 1 / sy,
    scaleY: sy,
    handL: { x: handLx * facing, y: handLy },
    handR: { x: handRx * facing, y: handRy },
    footL: { x: -24 * facing, y: 0 },
    footR: { x: 24 * facing, y: 0 },
    elbowBendL: -1 * facing,
    elbowBendR: -1 * facing,
    kneeBendL: -1 * facing,
    kneeBendR: -1 * facing,
    footAngleL: 0,
    footAngleR: 0,
    expression: expr,
    mouthOpen: mouth,
    tailAngle: (-torso * 1.1 - 8) * facing,
  };
}

/** Heavy grounded brace pushing back against oncoming conformist crowd */
export function braceAgainstCrowd(frame: number, fps: number, facing: 1 | -1 = -1): StickmanPose {
  const pulse = Math.sin((frame / fps) * Math.PI * 5);
  return {
    hip: { x: 0, y: -74 + pulse * 1.5 },
    torsoTilt: (24 + pulse * 2) * facing,
    headTilt: -8 * facing,
    scaleX: 1.04,
    scaleY: 0.96,
    handL: { x: (44 + pulse * 2) * facing, y: -116 },
    handR: { x: (52 + pulse * 2) * facing, y: -124 },
    footL: { x: -42 * facing, y: 0 },
    footR: { x: 28 * facing, y: 0 },
    elbowBendL: -1 * facing,
    elbowBendR: -1 * facing,
    kneeBendL: -1 * facing,
    kneeBendR: -1 * facing,
    footAngleL: 0,
    footAngleR: 0,
    expression: "strain",
    mouthOpen: 0.25,
    tailAngle: (-22 + pulse * 6) * facing,
  };
}

/** Quick decisive reach-and-rip swipe to awaken another marcher */
export function awakenSwipe(t: number, facing: 1 | -1 = 1): StickmanPose {
  const u = clamp01(t);
  let handRx = 22;
  let handRy = -110;
  let torso = 8;
  let sy = 1;
  if (u < 0.35) {
    const a = Easing.bezier(0.3, 0, 0.7, 1)(u / 0.35);
    handRx = lerp(20, 62, a);
    handRy = lerp(-108, -152, a);
    torso = lerp(6, 22, a);
    sy = 0.95;
  } else {
    const r = Easing.bezier(0.16, 1, 0.3, 1)((u - 0.35) / 0.65);
    handRx = lerp(62, -10, r);
    handRy = lerp(-152, -138, r);
    torso = lerp(22, -4, r);
    sy = lerp(0.95, 1.04, r);
  }
  return {
    hip: { x: 0, y: -82 },
    torsoTilt: torso * facing,
    headTilt: -4 * facing,
    scaleX: 1 / sy,
    scaleY: sy,
    handL: { x: -16 * facing, y: -96 },
    handR: { x: handRx * facing, y: handRy },
    footL: { x: -24 * facing, y: 0 },
    footR: { x: 26 * facing, y: 0 },
    elbowBendL: -1 * facing,
    elbowBendR: -1 * facing,
    kneeBendL: -1 * facing,
    kneeBendR: -1 * facing,
    footAngleL: 0,
    footAngleR: 0,
    expression: "determined",
    mouthOpen: 0.15,
    tailAngle: (-torso * 0.9 - 6) * facing,
  };
}

/** Staggered shock reaction when pulled back and awakened */
export function awakenShock(t: number, facing: 1 | -1 = 1): StickmanPose {
  const u = clamp01(t);
  const recoil = Math.sin(u * Math.PI);
  return {
    hip: { x: -10 * recoil * facing, y: -84 + recoil * 6 },
    torsoTilt: lerp(14, -14, recoil) * facing,
    headTilt: lerp(12, -10, recoil) * facing,
    scaleX: 1 - recoil * 0.05,
    scaleY: 1 + recoil * 0.05,
    handL: { x: lerp(12, -32, recoil) * facing, y: lerp(-94, -136, recoil) },
    handR: { x: lerp(16, 36, recoil) * facing, y: lerp(-94, -148, recoil) },
    footL: { x: -22 * facing, y: 0 },
    footR: { x: 22 * facing, y: 0 },
    elbowBendL: -1 * facing,
    elbowBendR: -1 * facing,
    kneeBendL: -1 * facing,
    kneeBendR: -1 * facing,
    footAngleL: 0,
    footAngleR: 0,
    expression: u < 0.7 ? "shocked" : "happy",
    mouthOpen: u < 0.6 ? 0.6 : 0.1,
    tailAngle: -14 * recoil * facing,
  };
}

/** Determined alternating stair-climb stride */
export function climbStair(frame: number, fps: number, facing: 1 | -1 = 1, phaseOffset = 0): StickmanPose {
  const ang = ((frame / fps) * 2.1 + phaseOffset) * Math.PI * 2;
  const bob = -Math.abs(Math.sin(ang)) * 7;
  return {
    hip: { x: 0, y: -84 + bob },
    torsoTilt: 16 * facing,
    headTilt: -6 * facing,
    scaleX: 0.98,
    scaleY: 1.02,
    handL: { x: (16 + Math.sin(ang + Math.PI) * 24) * facing, y: -112 + bob },
    handR: { x: (16 + Math.sin(ang) * 24) * facing, y: -112 + bob },
    footL: { x: Math.sin(ang) * 28 * facing, y: Math.min(0, -Math.cos(ang) * 32) },
    footR: { x: Math.sin(ang + Math.PI) * 28 * facing, y: Math.min(0, -Math.cos(ang + Math.PI) * 32) },
    elbowBendL: 1 * facing,
    elbowBendR: 1 * facing,
    kneeBendL: -1 * facing,
    kneeBendR: -1 * facing,
    footAngleL: Math.cos(ang) * 22,
    footAngleR: Math.cos(ang + Math.PI) * 22,
    expression: "determined",
    mouthOpen: 0,
    tailAngle: (-18 + Math.sin(ang - 0.6) * 10) * facing,
  };
}
