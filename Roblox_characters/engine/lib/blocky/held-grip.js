import { T } from './core.js'
import { attachToGrip } from './hand-grips.js'

const REST = new WeakMap()
const triple = (value) => Array.isArray(value) && value.length === 3 && [0, 1, 2].every((i) => Number.isFinite(value[i]))

/** Undefined and the legacy 'as-built' string retain automatic placement. Object grips select a physical hand. */
export function resolveHeldGrip(value) {
  if (value === undefined || value === 'as-built') return null
  if (!value || typeof value !== 'object' || Array.isArray(value)) throw new TypeError('grip: expected { side: L|R, point?, rotation? } or "as-built"')
  if (Object.keys(value).some((key) => !['side', 'point', 'rotation'].includes(key))) throw new TypeError('grip: only side, point and rotation are supported')
  if (value.side !== 'L' && value.side !== 'R') throw new TypeError('grip: side must be L or R')
  if (value.point !== undefined && !triple(value.point)) throw new TypeError('grip: point must contain three finite prop-local coordinates')
  if (value.rotation !== undefined && !triple(value.rotation)) throw new TypeError('grip: rotation must contain three finite radians')
  return { side: value.side, point: [...(value.point ?? [0, 0, 0])], ...(value.rotation === undefined ? {} : { rotation: [...value.rotation] }) }
}

/** Capture once, immediately after building a prop, before any automatic fitting or animation changes its root. */
export function rememberGripTransform(prop) {
  if (!REST.has(prop)) REST.set(prop, { position: prop.position.clone(), quaternion: prop.quaternion.clone(), order: prop.rotation.order, scale: prop.scale.clone(), bounds: calibrationBounds(prop) })
  return prop
}

/** A plan places released props absolutely. Restore their build transform instead of retaining the last sought pose. */
export function resetGripTransform(prop, parent) {
  const rest = REST.get(prop)
  if (!rest) throw new Error('grip: remember the build transform before resetting a prop')
  if (prop.parent !== parent) parent.add(prop)
  prop.position.copy(rest.position); prop.rotation.order = rest.order; prop.quaternion.copy(rest.quaternion); prop.scale.copy(rest.scale)
  prop.userData.heldNow = false; prop.userData.heldBy = null
  for (const key of ['fit', 'fitHeld', 'upright', 'heldH', 'heldMinY', 'anchorY', 'restSize', 'spin', 'path']) delete prop.userData[key]
  return prop
}

// Keep the build geometry's local bounds, before a custom update changes its descendants.
function calibrationBounds(prop) {
  const parts = []
  const visit = (object, transform) => {
    if (object.geometry) {
      if (!object.geometry.boundingBox) object.geometry.computeBoundingBox()
      parts.push({ box: object.geometry.boundingBox.clone(), transform: transform.clone() })
    }
    for (const child of object.children) {
      const local = child.matrixAutoUpdate ? new T.Matrix4().compose(child.position, child.quaternion, child.scale) : child.matrix
      visit(child, transform.clone().multiply(local))
    }
  }
  visit(prop, new T.Matrix4())
  return parts
}

// Measure in socket coordinates, independent of the owner, heading, animation history or previous attachment.
function localBounds(rest, scale, quaternion) {
  const bounds = new T.Box3(), matrix = new T.Matrix4().compose(new T.Vector3(), quaternion, scale)
  for (const part of rest.bounds) bounds.union(part.box.clone().applyMatrix4(matrix.clone().multiply(part.transform)))
  return bounds
}

/** Explicit placement: size multiplies the calibrated local scale; height, when supplied, sets socket-local height.
 * Native parenting follows the selected hand through all later smoothing, collision correction and root turns.
 */
export function holdAtGrip(character, prop, { grip, size, height } = {}) {
  const selected = resolveHeldGrip(grip)
  if (!selected) throw new TypeError('grip: holdAtGrip requires an explicit grip object')
  for (const [key, value] of Object.entries({ size, height })) if (value !== undefined && (!Number.isFinite(value) || value <= 0)) throw new TypeError(`grip: ${key} must be a positive finite number`)
  const socket = character?.grips?.[selected.side]
  if (!socket?.isObject3D) throw new Error(`grip: character must provide the ${selected.side} hand socket`)
  if (!prop?.isObject3D || prop === socket || prop === character.root) throw new TypeError('grip: expected a separate prop Object3D')
  if (!prop.matrixAutoUpdate || !prop.matrixWorldAutoUpdate) throw new TypeError('grip: prop must use automatic local and world transforms')
  for (let parent = socket; parent; parent = parent.parent) if (parent === prop) throw new Error('grip: prop cannot be an ancestor of the hand')
  rememberGripTransform(prop)
  const rest = REST.get(prop), scale = rest.scale.clone().multiplyScalar(size ?? 1)
  const quaternion = selected.rotation ? new T.Quaternion().setFromEuler(new T.Euler(...selected.rotation, rest.order)) : rest.quaternion
  if (height !== undefined) {
    const h = localBounds(rest, scale, quaternion).getSize(new T.Vector3()).y
    if (!Number.isFinite(h) || h <= 0) throw new TypeError('grip: height requires a prop with nonzero geometry height')
    scale.multiplyScalar(height / h)
  }
  prop.rotation.order = rest.order; prop.quaternion.copy(quaternion); prop.scale.copy(scale)
  attachToGrip(character, prop, selected)
  prop.userData.heldNow = true; prop.userData.heldBy = character.name
  return prop
}
