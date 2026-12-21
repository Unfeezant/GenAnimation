export type FacialExpression =
  | "neutral"
  | "determined"
  | "shocked"
  | "strain"
  | "happy"
  | "talking";

export interface Vec2 {
  x: number;
  y: number;
}

export interface StickmanPose {
  /** Root hip offset in local character space (feet rest near y = 0) */
  hip: Vec2;
  /** Torso tilt in degrees (positive = leaning right) */
  torsoTilt: number;
  /** Head tilt in degrees */
  headTilt: number;
  /** Volume-preserving squash/stretch factors */
  scaleX: number;
  scaleY: number;
  /** Limb target positions relative to character origin (0, 0 = ground under hips) */
  handL: Vec2;
  handR: Vec2;
  footL: Vec2;
  footR: Vec2;
  /** Joint bend directions (+1 or -1) */
  elbowBendL: number;
  elbowBendR: number;
  kneeBendL: number;
  kneeBendR: number;
  /** Foot angles in degrees */
  footAngleL: number;
  footAngleR: number;
  /** Facial expression */
  expression: FacialExpression;
  /** Mouth openness 0..1 (for talking / strain / shock) */
  mouthOpen: number;
  /** Headband / scarf tail lag angle in degrees */
  tailAngle: number;
}

export interface StickmanStyleProps {
  id: string;
  color: string;
  highlightColor?: string;
  shadowColor?: string;
  outlineColor?: string;
  headbandColor?: string;
  visorColor?: string;
  visorCrack?: number;
  auraColor?: string;
  gloveColor?: string;
  gloveHighlight?: string;
  gloveShadow?: string;
  wrapColor?: string;
  sweatIntensity?: number;
  label?: string;
  labelColor?: string;
  facing?: 1 | -1;
  scale?: number;
}
