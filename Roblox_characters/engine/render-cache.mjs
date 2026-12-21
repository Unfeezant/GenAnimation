// Pure cache inputs: browser story settings also affect pictures when absent from the compiled director plan.
import { createHash } from 'node:crypto'

export const RENDER_CACHE_VERSION = 2
const LOCAL_OR_AUDIO = new Set(['beats', 'voice', 'music', 'musicVolume', 'sound', 'sfx', 'gestures', 'loops', 'sequences'])
const json = (value) => JSON.stringify(value, (_key, v) => v && typeof v === 'object' && !Array.isArray(v) ? Object.fromEntries(Object.keys(v).sort().map((k) => [k, v[k]])) : v)
export const cacheFingerprint = (value) => createHash('sha256').update(json(value)).digest('hex')

export function sharedVisualStory(story) {
  // Unknown global fields are retained too: custom overlays can read env.story. Beat fields stay per line.
  const settings = Object.fromEntries(Object.entries(story).filter(([k]) => !LOCAL_OR_AUDIO.has(k)))
  // cast.js also derives character identity from the first line when no explicit seed is supplied.
  return { settings, seedLine: story.seed == null ? String(story.beats?.[0]?.line ?? '') : null }
}

export function renderCacheSettings(story, { size, fps, query = '', quality = {} }) {
  if (!Array.isArray(size) || size.length !== 2 || size.some((v) => !Number.isFinite(v) || v <= 0)) throw new Error('render cache needs the actual window.SIZE')
  // Match engine.js, including FK_Q overrides and the engine's even drawing-buffer dimensions.
  const lite = Math.min(1, Math.max(0.3, Number(new URLSearchParams(query).get('lite')) || 1))
  return {
    version: RENDER_CACHE_VERSION, story: sharedVisualStory(story), query,
    output: { width: size[0], height: size[1], drawWidth: Math.round(size[0] * lite / 2) * 2, drawHeight: Math.round(size[1] * lite / 2) * 2, lite, fps },
    quality,
  }
}

function usedAnimations(plan, line) {
  const library = plan.anim ?? {}, used = {}
  for (const shot of line?.shots ?? []) for (const person of shot.people ?? []) for (const key of person.author ?? []) {
    for (const [kind, name] of [['gestures', key.pose], ['loops', key.loop], ['sequences', key.seq]]) if (typeof name === 'string' && library[kind]?.[name]) used[`${kind}:${name}`] = library[kind][name]
  }
  return used
}

function inheritedDoors(plan, index) {
  const line = plan.lines[index], commands = new Map()
  if (!line) return []
  // director.js replays all earlier commands at this place with f=1, regardless of their cue.
  // Keep the last target for each door, in replay order (different names may alias one door).
  // Current-line commands cannot erase this input: they may start later or still be easing.
  for (let i = 0; i < index; i++) {
    const previous = plan.lines[i]
    if (previous?.place !== line.place) continue
    for (const shot of previous.shots ?? []) for (const [name, value] of Object.entries(shot.door ?? {})) {
      if (name === 'on') continue
      const target = value === 'open' ? 1 : value === 'close' || value === 'shut' ? 0 : Math.max(0, Math.min(1, Number(value)))
      commands.delete(name)
      commands.set(name, target)
    }
  }
  return [...commands]
}

export function lineVisualFingerprint(story, plan, timing, index) {
  const line = plan.lines[index] ?? null
  return cacheFingerprint({ beat: story.beats?.[index] ?? null, line, timing, animation: usedAnimations(plan, line), doors: inheritedDoors(plan, index) })
}

export function pieceVisualFingerprint(shared, story, plan, timing, { start, end, margin = 0, startFrame, endFrame, fps }) {
  const lines = []
  if (startFrame !== undefined || endFrame !== undefined || fps !== undefined) {
    if (!Number.isSafeInteger(startFrame) || startFrame < 0 || !Number.isSafeInteger(endFrame) || endFrame < startFrame || !Number.isFinite(fps) || fps <= 0) throw new Error('picture piece needs nonnegative integer startFrame/endFrame and positive fps')
    // Match engine.js beatAt(n / fps) at exactly the emitted frames, including a first beat
    // that starts after zero and boundaries where multiplying seconds by fps rounds upward.
    const sampled = new Set()
    let index = 0
    for (let n = startFrame; n < endFrame && timing.length; n++) {
      const time = n / fps
      while (index + 1 < timing.length && time >= timing[index + 1].start) index++
      sampled.add(index)
    }
    for (const index of sampled) lines.push(lineVisualFingerprint(story, plan, timing[index], index))
    return cacheFingerprint({ shared, startFrame, endFrame, fps, lines }).slice(0, 12)
  }
  // Retain the seconds-based API for existing callers; frame ranges never use this margin.
  timing.forEach((line, index) => {
    const until = timing[index + 1]?.start ?? line.end + 1
    if (line.start < end + margin && until > start - margin) lines.push(lineVisualFingerprint(story, plan, line, index))
  })
  return cacheFingerprint({ shared, start, end, lines }).slice(0, 12)
}
