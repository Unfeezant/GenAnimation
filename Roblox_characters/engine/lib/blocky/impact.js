// One authored contact time for picture effects and sound. Every sample is a
// function of age; rendering a seek never fires or accumulates a simulation.
import { T } from './core.js'
import { burstAt } from './burst.js'
import { cueTime } from './cues.js'

const object = (x) => x && typeof x === 'object' && !Array.isArray(x)
const vec3 = (x) => Array.isArray(x) && x.length === 3 && [0, 1, 2].every((i) => Object.hasOwn(x, i) && Number.isFinite(x[i]))
const color = (x) => typeof x === 'string' && /^#[0-9a-f]{6}$/i.test(x)
const kinds = ['sparkle', 'puff', 'debris', 'notes', 'feathers', 'confetti', 'poof', 'hearts', 'dizzy']
const sounds = ['whoosh', 'whoosh2', 'swoosh', 'click', 'tick', 'pop', 'ting', 'camera', 'snap', 'break', 'hit', 'drop']
function fields(x, allowed, label) {
  if (!object(x)) throw new Error(`${label} must be an object`)
  const unknown = Object.keys(x).find((k) => !allowed.includes(k))
  if (unknown) throw new Error(`${label}.${unknown} is not supported`)
}
function range(x, a, b, label) {
  if (!Number.isFinite(x) || x < a || x > b) throw new Error(`${label} must be ${a}..${b}`)
}

/** Validate data before a planner or a drawing frame mutates anything. */
export function validateImpact(event, cues) {
  fields(event, ['id', 'on', 'pos', 'burst', 'ring', 'trail', 'flash', 'shake', 'sound'], 'impact')
  if (typeof event.id !== 'string' || !/^[a-z0-9][a-z0-9_-]*$/i.test(event.id)) throw new Error('impact.id needs a distinct name (letters, numbers, _ or -)')
  const at = typeof event.on === 'number' ? event.on : cueTime(event.on, cues)
  range(at, 0, 86400, 'impact.on')
  if (!vec3(event.pos)) throw new Error('impact.pos must be three finite world coordinates')
  if (!['burst', 'ring', 'trail', 'flash', 'shake', 'sound'].some((k) => event[k] != null)) throw new Error('impact needs a picture effect or sound')
  if (event.burst != null) {
    fields(event.burst, ['kind', 'n', 'size', 'color', 'spread', 'life', 'seed', 'floor', 'g'], 'impact.burst')
    if (!kinds.includes(event.burst.kind)) throw new Error(`impact.burst.kind must be ${kinds.join(', ')}`)
    for (const [k, a, b] of [['n', 1, 40], ['size', 0.01, 12], ['spread', 0, 12], ['life', 0.01, 3], ['g', 0, 100]]) if (event.burst[k] != null) range(event.burst[k], a, b, `impact.burst.${k}`)
    if (event.burst.n != null && !Number.isInteger(event.burst.n)) throw new Error('impact.burst.n must be an integer')
    if (event.burst.seed != null && (!Number.isSafeInteger(event.burst.seed) || event.burst.seed < 1)) throw new Error('impact.burst.seed must be a positive integer')
    if (event.burst.floor != null && !Number.isFinite(event.burst.floor)) throw new Error('impact.burst.floor must be finite')
    if (event.burst.color != null && !color(event.burst.color)) throw new Error('impact.burst.color must be #rrggbb')
  }
  for (const k of ['ring', 'trail', 'flash', 'shake', 'sound']) if (event[k] != null) {
    const x = event[k]
    fields(x, { ring: ['size', 'dur', 'color'], trail: ['from', 'lead', 'width', 'color'], flash: ['dur', 'opacity', 'color'], shake: ['strength', 'dur'], sound: ['name', 'gain', 'pitch'] }[k], `impact.${k}`)
    if (x.color != null && !color(x.color)) throw new Error(`impact.${k}.color must be #rrggbb`)
    if (k === 'ring') { range(x.size ?? 4, 0.01, 24, 'impact.ring.size'); range(x.dur ?? 0.45, 0.01, 3, 'impact.ring.dur') }
    if (k === 'trail') { if (!vec3(x.from)) throw new Error('impact.trail.from must be three finite world coordinates'); range(x.lead ?? 0.12, 0.01, 1, 'impact.trail.lead'); range(x.width ?? 0.08, 0.01, 0.5, 'impact.trail.width') }
    if (k === 'flash') { range(x.dur ?? 0.1, 0.01, 0.2, 'impact.flash.dur'); range(x.opacity ?? 0.3, 0, 0.6, 'impact.flash.opacity') }
    if (k === 'shake') { range(x.strength ?? 0.15, 0, 0.8, 'impact.shake.strength'); range(x.dur ?? 0.2, 0.01, 1, 'impact.shake.dur') }
    if (k === 'sound') { if (!sounds.includes(x.name)) throw new Error(`impact.sound.name must be ${sounds.join(', ')}`); range(x.gain ?? 0, -36, 6, 'impact.sound.gain'); range(x.pitch ?? 0, -12, 12, 'impact.sound.pitch') }
  }
  return at
}

export function resetImpacts(scene) {
  for (const g of scene?.userData.impactPool?.values() ?? []) for (const o of Object.values(g)) o.visible = false
}

function mesh(scene, key, kind) {
  const pool = (scene.userData.impactPool ??= new Map()), item = pool.get(key) ?? {}
  if (!pool.has(key)) pool.set(key, item)
  if (!item[kind]) {
    const geometry = kind === 'ring' ? new T.RingGeometry(0.9, 1, 64) : new T.CylinderGeometry(1, 0.15, 1, 6)
    const m = new T.Mesh(geometry, new T.MeshBasicMaterial({ transparent: true, depthWrite: false, side: T.DoubleSide, toneMapped: false }))
    m.userData.carried = true; m.name = `impact:${key}:${kind}`; m.visible = false
    scene.add(m); item[kind] = m
  }
  return item[kind]
}

export function impactAt(scene, event, age, key) {
  if (event.burst && age >= 0) { const { kind, ...opts } = event.burst; burstAt(scene, kind, age, event.pos, opts) }
  if (event.ring && age >= 0 && age < (event.ring.dur ?? 0.45)) {
    const m = mesh(scene, key, 'ring'), k = age / (event.ring.dur ?? 0.45)
    m.visible = true; m.position.set(...event.pos); m.rotation.set(-Math.PI / 2, 0, 0)
    m.scale.setScalar((event.ring.size ?? 4) * (0.08 + 0.92 * (1 - (1 - k) ** 2)))
    m.material.color.set(event.ring.color ?? '#ffd38a'); m.material.opacity = (1 - k) ** 2
  }
  if (event.trail) {
    const { lead = 0.12, width = 0.08, from } = event.trail
    if (age >= -lead && age < 0) {
      const m = mesh(scene, key, 'trail'), u = (age + lead) / lead, a = new T.Vector3(...from), b = new T.Vector3(...event.pos)
      const end = a.clone().lerp(b, u), start = a.clone().lerp(b, Math.max(0, u - 0.6)), direction = end.clone().sub(start)
      m.visible = direction.length() > 1e-6; m.position.copy(start).lerp(end, 0.5)
      m.quaternion.setFromUnitVectors(new T.Vector3(0, 1, 0), direction.clone().normalize())
      m.scale.set(width, direction.length(), width); m.material.color.set(event.trail.color ?? '#ffe0a8'); m.material.opacity = Math.sin(u * Math.PI / 2)
    }
  }
}

/** Apply before captions, keeping text readable through a short contact flash. */
export function drawImpactFlashes(ctx, W, H, impacts) {
  for (const { event, age } of impacts ?? []) if (event.flash && age >= 0 && age < (event.flash.dur ?? 0.1)) {
    ctx.save(); ctx.globalAlpha = (event.flash.opacity ?? 0.3) * (1 - age / (event.flash.dur ?? 0.1))
    ctx.fillStyle = event.flash.color ?? '#ffffff'; ctx.fillRect(0, 0, W, H); ctx.restore()
  }
}
