// Advisory camera visibility sampling. No renderer, scene edits, camera correction, or FK_ISSUES writes.
// The bare `three` import uses the same browser import map as the engine.
import { Box3, InstancedMesh, Matrix4, Mesh, Raycaster, SkinnedMesh, Vector2, Vector3, WebGPUCoordinateSystem } from 'three'

const FACE = [[0, 4.5, 0], [-0.28, 4.5, 0], [0.28, 4.5, 0], [0, 4.72, 0], [0, 4.28, 0]]
const UPPER = [[-0.55, 3.6, 0], [0.55, 3.6, 0], [-0.55, 3, 0], [0.55, 3, 0]]
const shown = (object) => { for (let p = object; p; p = p.parent) if (p.visible === false) return false; return true }
const within = (object, root) => { for (let p = object; p; p = p.parent) if (p === root) return true; return false }
const nameOf = (object) => String(object?.userData?.name || object?.userData?.storyThing || object?.userData?.real || object?.name || object?.type || 'subject')
const background = (object) => object.userData.extra || object.userData.bgPerson || /^(npc|walker|someone)(?:\b|\d)/i.test(nameOf(object))
const finite = (value, fallback) => Number.isFinite(value) ? value : fallback
const vector = (value) => {
  const xyz = Array.isArray(value) ? value : [value?.x, value?.y, value?.z]
  return xyz.length === 3 && xyz.every(Number.isFinite) ? new Vector3(...xyz) : null
}

// Cache only in this invocation. Native getWorldPosition(), setFromObject(), and raycast() can otherwise
// update scene matrices or populate shared geometry bounds, even when the caller only wants a report.
function snapshot() {
  const worlds = new Map(), geometries = new Map(), probes = new Map()
  const world = (object) => {
    if (worlds.has(object)) return worlds.get(object)
    let matrix
    if (object.matrixWorldAutoUpdate === false) matrix = object.matrixWorld.clone()
    else {
      matrix = object.matrixAutoUpdate === false ? object.matrix.clone() : new Matrix4().compose(object.position, object.quaternion, object.scale)
      if (object.parent) matrix.premultiply(world(object.parent))
    }
    worlds.set(object, matrix)
    return matrix
  }
  const geometry = (source) => {
    if (!geometries.has(source)) {
      const view = Object.create(source)
      view.boundingBox = source.boundingBox?.clone() ?? null
      view.boundingSphere = source.boundingSphere?.clone() ?? null
      geometries.set(source, view)
    }
    return geometries.get(source)
  }
  const probe = (object) => {
    if (probes.has(object)) return probes.get(object)
    const view = Object.create(object)
    view.matrixWorld = world(object)
    view.geometry = geometry(object.geometry)
    view.boundingBox = null
    view.boundingSphere = null
    // Use native geometry queries, not a scene's potentially stateful custom raycast override.
    view._computeIntersections = Mesh.prototype._computeIntersections
    view.getVertexPosition = Mesh.prototype.getVertexPosition
    view.raycast = Mesh.prototype.raycast
    if (object.isInstancedMesh) {
      view.raycast = InstancedMesh.prototype.raycast
      view.computeBoundingSphere = InstancedMesh.prototype.computeBoundingSphere
      view.getMatrixAt = InstancedMesh.prototype.getMatrixAt
    } else if (object.isSkinnedMesh) {
      view.raycast = SkinnedMesh.prototype.raycast
      view.computeBoundingSphere = SkinnedMesh.prototype.computeBoundingSphere
      view.getVertexPosition = SkinnedMesh.prototype.getVertexPosition
      view.applyBoneTransform = SkinnedMesh.prototype.applyBoneTransform
      view.bindMatrixInverse = object.bindMode === 'attached' ? world(object).clone().invert() : object.bindMatrixInverse.clone()
      view.skeleton = Object.create(object.skeleton)
      view.skeleton.bones = object.skeleton.bones.map((bone) => Object.assign(Object.create(bone), { matrixWorld: world(bone) }))
    }
    probes.set(object, view)
    return view
  }
  const bounds = (object) => {
    const box = new Box3()
    object.traverse((child) => {
      if (!shown(child) || !child.isMesh || !child.geometry?.attributes?.position) return
      const view = probe(child), point = new Vector3(), instance = new Matrix4()
      // Sample the actual posed vertices for supplied hands/props, including native morphs and skinning.
      for (let n = 0; n < (child.isInstancedMesh ? child.count : 1); n++) {
        const matrix = world(child).clone()
        if (child.isInstancedMesh) { view.getMatrixAt(n, instance); matrix.multiply(instance) }
        for (let i = 0; i < child.geometry.attributes.position.count; i++) box.expandByPoint(view.getVertexPosition(i, point).applyMatrix4(matrix))
      }
    })
    return box
  }
  return { world, geometry, probe, bounds }
}

function opaque(material, threshold) {
  // Alpha textures/cutouts and transmission need pixel inspection; treating them as solid produces false walls.
  return material && material.visible !== false && material.colorWrite !== false && material.transparent !== true
    && (material.opacity ?? 1) >= threshold && !(material.transmission > 0)
    && !(material.alphaTest > 0) && !material.alphaHash && !material.alphaMap
}

function identity(object) {
  let owner = object
  for (let p = object; p; p = p.parent) {
    if (p.userData.castRoot || p.userData.storyThing || p.userData.real || p.userData.vehicle || p.userData.model) { owner = p; break }
    if (p.name) owner = p
  }
  return { id: object.uuid, ownerId: owner.uuid, name: nameOf(owner), mesh: object.name || object.type }
}

function samplesFor(subject, state) {
  const root = subject.root, samples = []
  const add = (point, object, region, label) => {
    const position = vector(point)
    if (position && object) position.applyMatrix4(state.world(object))
    samples.push({ position, object, region, label })
  }
  if (subject.points !== undefined) {
    for (const [i, sample] of subject.points.entries()) {
      const descriptor = Array.isArray(sample) || sample?.isVector3 ? { point: sample } : sample
      const object = descriptor?.object ?? root
      add(descriptor?.point, descriptor?.space === 'world' ? null : object, descriptor?.region ?? 'subject', descriptor?.label ?? `point-${i + 1}`)
      // A world-space point can still belong to a hidden object.
      samples[samples.length - 1].object = object
    }
    return samples
  }
  const partSamples = (part, region, offsets) => {
    if (!part?.geometry?.attributes?.position) return false
    const geometry = state.geometry(part.geometry)
    if (!geometry.boundingBox) geometry.computeBoundingBox()
    const box = geometry.boundingBox, center = box.getCenter(new Vector3()), size = box.getSize(new Vector3())
    for (const [i, offset] of offsets.entries()) add(center.clone().add(new Vector3(offset[0] * size.x, offset[1] * size.y, 0)), part, region, `${region}-${i + 1}`)
    return true
  }
  if (root?.userData.castRoot || subject.parts) {
    if (!partSamples(subject.parts?.head, 'face', [[0, 0], [-0.23, 0], [0.23, 0], [0, 0.18], [0, -0.18]]))
      FACE.forEach((point, i) => add(point, root, 'face', `face-${i + 1}`))
    if (!partSamples(subject.parts?.torso, 'upper-body', [[-0.27, 0.3], [0.27, 0.3], [-0.27, 0], [0.27, 0]]))
      UPPER.forEach((point, i) => add(point, root, 'upper-body', `upper-body-${i + 1}`))
  } else if (root) {
    const box = state.bounds(root)
    if (!box.isEmpty()) {
      const center = box.getCenter(new Vector3()), size = box.getSize(new Vector3())
      for (const [i, [x, y]] of [[0, 0], [-0.25, 0], [0.25, 0], [0, -0.25], [0, 0.25]].entries())
        add(center.clone().add(new Vector3(x * size.x, y * size.y, 0)), null, 'subject', `subject-${i + 1}`)
    }
  }
  return samples
}

/**
 * Inspect a posed scene without rendering or changing it. All output is JSON-serializable and advisory.
 *
 * checkVisibility({ scene = globalThis.FK_SCENE, camera = globalThis.FK_CAMERA, subjects,
 *   coverageThreshold = 0.6, minSamples = 3, opacityThreshold = 0.98, epsilon = 0.001, ignore = [] })
 *
 * Omit subjects to inspect shown non-background castRoot objects; [] deliberately checks none.
 * Explicit entries accept an Object3D, an exact object/actor name, or { root, name, parts, points,
 * ignore, coverageThreshold, minSamples }. An actor record { name, root, parts } uses its real head/
 * torso. Root-only cast uses Classic's stud-space head/upper-body landmarks, transformed with the root.
 * Other supplied roots use five interior bounds samples; prefer precise points for a prop/hand insert.
 *
 * points: [[x,y,z], ...] are root-local, or world-space with no root. A point may instead be
 * { point: [x,y,z], object, space: 'local'|'world', region, label }; object defaults to root.
 * Each region needs minSamples blocked rays AND blocked/in-frame >= coverageThreshold to warn.
 * Duplicate positions within a region count once. A sparse point list can explicitly lower minSamples.
 * Each point's object and the subject root are ignored as blockers; ignore adds other blocker roots.
 *
 * Returns { diagnosticOnly, issues, details, settings, stats }. Occlusion warnings identify subject,
 * region, coverage and blockers. Off-screen subjects get a separate info issue; hidden subjects/points
 * are skipped. Partial coverage remains in details. The caller decides what needs visual review.
 * Does not certify face direction, own hair/limbs, pixel alpha/shaders, captions, or motion between calls.
 */
export function checkVisibility(options = {}) {
  const scene = options.scene ?? globalThis.FK_SCENE, camera = options.camera ?? globalThis.FK_CAMERA
  const settings = {
    coverageThreshold: Math.max(0, Math.min(1, finite(options.coverageThreshold, 0.6))),
    minSamples: Math.max(1, Math.ceil(finite(options.minSamples, 3))),
    opacityThreshold: Math.max(0, Math.min(1, finite(options.opacityThreshold, 0.98))),
    epsilon: Math.max(0, finite(options.epsilon, 0.001)),
  }
  const result = { diagnosticOnly: true, issues: [], details: [], settings,
    stats: { subjects: 0, meshes: 0, rays: 0, skippedBackground: 0, skippedHidden: 0 } }
  if (!scene?.traverse || !(camera?.isPerspectiveCamera || camera?.isOrthographicCamera)) {
    result.issues.push({ code: 'unavailable', severity: 'info', message: 'Visibility sampling needs a scene and a perspective or orthographic camera.' })
    return result
  }
  const state = snapshot(), objects = [], roots = [], meshes = []
  const ignore = options.ignore ?? []
  scene.traverse((object) => {
    objects.push(object)
    if (object.userData.castRoot) {
      if (!shown(object)) result.stats.skippedHidden++
      else if (background(object)) result.stats.skippedBackground++
      else roots.push(object)
    }
    if (object.isMesh && object.geometry?.attributes?.position && shown(object)
      && object.layers.test(camera.layers) && !ignore.some((root) => within(object, root))
      && [].concat(object.material ?? []).some((material) => opaque(material, settings.opacityThreshold))) meshes.push(object)
  })
  result.stats.meshes = meshes.length
  const view = Object.create(camera)
  view.matrixWorld = state.world(camera)
  view.matrixWorldInverse = view.matrixWorld.clone().invert()
  view.projectionMatrix = camera.projectionMatrix.clone()
  view.projectionMatrixInverse = view.projectionMatrix.clone().invert()
  const raycaster = new Raycaster(), ndcNear = camera.coordinateSystem === WebGPUCoordinateSystem ? 0 : -1
  raycaster.camera = view
  const subjects = options.subjects === undefined ? roots : options.subjects
  for (const [index, entry] of subjects.entries()) {
    const source = typeof entry === 'string' ? { root: objects.find((object) => nameOf(object) === entry), name: entry } : entry
    const subject = source?.isObject3D ? { root: source } : source ?? {}
    const root = subject.root, name = String(subject.name || (root && nameOf(root)) || `subject-${index + 1}`)
    const detail = { id: root?.uuid ?? `subject-${index + 1}`, name, status: 'clear', samples: [], regions: [] }
    result.details.push(detail)
    if (root && !shown(root)) { detail.status = 'hidden'; continue }
    if (!root && subject.points === undefined) {
      detail.status = 'unresolved'
      result.issues.push({ code: 'unresolved-subject', severity: 'info', subject: name, subjectId: detail.id,
        message: `${name}: the requested subject could not be resolved to an object or sample points.` })
      continue
    }
    const samples = samplesFor(subject, state), ignored = [root, ...(subject.ignore ?? [])].filter(Boolean)
    const candidates = meshes.filter((mesh) => !ignored.some((object) => within(mesh, object)))
    const threshold = Math.max(0, Math.min(1, finite(subject.coverageThreshold, settings.coverageThreshold)))
    const minSamples = Math.max(1, Math.ceil(finite(subject.minSamples, settings.minSamples)))
    const regions = new Map(), seen = new Set()
    for (const sample of samples) {
      const point = sample.position
      const record = { label: sample.label, region: sample.region, point: point?.toArray() ?? null, status: 'invalid' }
      detail.samples.push(record)
      if (!point) continue
      if (sample.object && !shown(sample.object)) { record.status = 'hidden'; continue }
      const key = JSON.stringify([sample.region, ...point.toArray()])
      if (seen.has(key)) { record.status = 'duplicate'; continue }
      seen.add(key)
      const ndc = point.clone().project(view), depth = -point.clone().applyMatrix4(view.matrixWorldInverse).z
      record.ndc = ndc.toArray().map((n) => Number.isFinite(n) ? n : null)
      const inFrame = depth > 0 && [ndc.x, ndc.y, ndc.z].every(Number.isFinite)
        && Math.abs(ndc.x) <= 1 && Math.abs(ndc.y) <= 1 && ndc.z >= ndcNear && ndc.z <= 1
      let region = regions.get(sample.region)
      if (!region) { region = { region: sample.region, total: 0, inFrame: 0, blocked: 0, clear: 0, coverage: 0, reported: false }; regions.set(sample.region, region) }
      region.total++
      if (!inFrame) { record.status = 'out-of-frame'; continue }
      region.inFrame++
      raycaster.setFromCamera(new Vector2(ndc.x, ndc.y), view)
      const rayDistance = point.clone().sub(raycaster.ray.origin).dot(raycaster.ray.direction)
      const nearPoint = new Vector3(ndc.x, ndc.y, ndcNear).unproject(view)
      raycaster.near = Math.max(0, nearPoint.sub(raycaster.ray.origin).dot(raycaster.ray.direction))
      raycaster.far = rayDistance - settings.epsilon
      record.rayDistance = rayDistance
      let first = null, blocker = null
      if (raycaster.far >= raycaster.near) {
        result.stats.rays++
        for (const mesh of candidates) {
          if (sample.object && within(mesh, sample.object)) continue
          const hits = []
          state.probe(mesh).raycast(raycaster, hits)
          for (const hit of hits) {
            const materialIndex = hit.face?.materialIndex ?? 0
            const material = Array.isArray(mesh.material) ? mesh.material[materialIndex] : mesh.material
            if ((!first || hit.distance < first.distance) && opaque(material, settings.opacityThreshold)) { first = hit; blocker = mesh }
          }
        }
      }
      if (first) {
        record.status = 'blocked'
        record.blocker = { ...identity(blocker), distance: first.distance, point: first.point.toArray(), materialIndex: first.face?.materialIndex ?? 0 }
        if (first.instanceId !== undefined) record.blocker.instanceId = first.instanceId
        region.blocked++
      } else { record.status = 'clear'; region.clear++ }
    }
    detail.regions = [...regions.values()]
    const inFrame = detail.regions.reduce((n, region) => n + region.inFrame, 0)
    if (!inFrame) {
      detail.status = detail.samples.some((sample) => sample.status === 'out-of-frame') ? 'out-of-frame' : 'no-samples'
      if (detail.status === 'out-of-frame') result.issues.push({ code: 'out-of-frame', severity: 'info', subject: name, subjectId: detail.id,
        message: `${name}: no supplied face, upper-body or subject samples are inside the camera frustum.` })
    } else {
      result.stats.subjects++
      for (const region of detail.regions) {
        region.coverage = region.inFrame ? region.blocked / region.inFrame : 0
        region.reported = region.blocked >= minSamples && region.coverage >= threshold
        if (!region.reported) continue
        const blockers = new Map()
        for (const sample of detail.samples) if (sample.region === region.region && sample.blocker) {
          const { id, ownerId, name: blockerName, mesh } = sample.blocker
          const key = ownerId ?? id, found = blockers.get(key) ?? { id: key, name: blockerName, mesh, samples: 0 }
          found.samples++; blockers.set(key, found)
        }
        result.issues.push({ code: 'occluded', severity: 'warning', subject: name, subjectId: detail.id, region: region.region,
          blockedSamples: region.blocked, inFrameSamples: region.inFrame, coverage: region.coverage, blockers: [...blockers.values()],
          message: `${name}: opaque geometry blocks ${region.blocked}/${region.inFrame} in-frame ${region.region} samples; review whether the obstruction is intentional.` })
      }
      detail.status = detail.regions.some((region) => region.reported) ? 'occluded' : detail.regions.some((region) => region.blocked) ? 'partial' : 'clear'
    }
  }
  return result
}

export default checkVisibility
