// Verified audio-only revisions. Picture packets are stream-copied, never re-encoded.
import fs from 'node:fs'
import path from 'node:path'
import { createHash, randomUUID } from 'node:crypto'
import { spawnSync } from 'node:child_process'
import { reviewSourceFingerprint } from './review-cache.mjs'
import { cacheFingerprint } from './render-cache.mjs'

const VERSION = 1
const AUDIO_FIELDS = new Set(['music', 'musicVolume', 'sound', 'sfx'])
const hashFile = (file) => {
  if (!fs.existsSync(file)) return null
  const h = createHash('sha256'), fd = fs.openSync(file, 'r'), buf = Buffer.allocUnsafe(64 * 1024)
  try { let n; while ((n = fs.readSync(fd, buf, 0, buf.length, null))) h.update(buf.subarray(0, n)) } finally { fs.closeSync(fd) }
  return h.digest('hex')
}
const readJSON = (file) => JSON.parse(fs.readFileSync(file, 'utf8').replace(/^\uFEFF/, ''))
export function readDirectorPlan(root, relative) {
  try {
    const source = fs.readFileSync(path.join(root, relative), 'utf8')
    const match = /^\s*(?:\/\/[^\n]*\n\s*)*import\s*\{\s*director\s*\}\s*from\s*['"]\.\.\/lib\/blocky\/index\.js['"]\s*;?\s*export\s+default\s+director\s*\(([\s\S]*)\)\s*;?\s*$/.exec(source)
    const plan = match ? JSON.parse(match[1]) : null
    return Array.isArray(plan?.lines) ? plan : null
  } catch { return null }
}
function verifyResources(root, resources = {}, incrementalScene = null) {
  for (const [relative, expected] of Object.entries(resources)) {
    if (relative.replace(/\\/g, '/') === 'story.json') continue // normalized story controls are checked separately
    if (relative === incrementalScene && readDirectorPlan(root, relative)) continue // caller's shared/per-line keys validate the pure generated plan
    const file = path.resolve(root, relative), inside = path.relative(root, file)
    if (inside === '..' || inside.startsWith('..' + path.sep) || path.isAbsolute(inside) || !/^[a-f\d]{64}$/.test(expected) || hashFile(file) !== expected) throw new Error(`a picture resource changed: ${relative}`)
  }
}

export function resourcesAreCurrent(root, resources, incrementalScene = null) {
  try {
    if (!resources || !Object.keys(resources).length) return false
    verifyResources(root, resources, incrementalScene)
    return true
  } catch { return false }
}

export function reusablePicturePiece(root, file, incrementalScene = null) {
  try {
    const record = readJSON(`${file}.resources.json`)
    if (record.version !== VERSION || record.pictureHash !== hashFile(file) || record.eventsHash !== hashFile(file.replace(/\.mp4$/, '.json')) || !record.resources || !Object.keys(record.resources).length) return null
    verifyResources(root, record.resources, incrementalScene)
    return Object.fromEntries(Object.entries(record.resources).filter(([name]) => name !== incrementalScene))
  } catch { return null }
}

export function savePicturePiece(root, file, resources) {
  verifyResources(root, resources)
  writeJSON(`${file}.resources.json`, { version: VERSION, pictureHash: hashFile(file), eventsHash: hashFile(file.replace(/\.mp4$/, '.json')), resources })
}

export function pictureSourceKey(root, story) {
  // The complete source/asset inventory is inspected by the same conservative policy as still reviews.
  // Replace only the top-level, documented audio controls in its story input. All beat edits, speech,
  // timing, mouths, models, custom code, materials and camera code remain picture dependencies.
  const normalized = JSON.stringify(Object.fromEntries(Object.entries(story).filter(([key]) => !AUDIO_FIELDS.has(key))))
  // Substitute only the story's audio controls in a read-only inventory. Never rewrite the source.
  const visual = reviewSourceFingerprint(root, { mode: 'audio-revision', version: VERSION }, { storyOverride: normalized })
  return { visual, normalized, voiceHash: hashFile(path.join(root, 'voice/voice.mp3')) }
}

export function videoPacketHash(ffmpeg, file) {
  const result = spawnSync(ffmpeg, ['-v', 'error', '-i', file, '-map', '0:v:0', '-c:v', 'copy', '-f', 'hash', '-hash', 'sha256', '-'], { encoding: 'utf8', maxBuffer: 1024 * 1024 })
  if (result.status !== 0 || !/^SHA256=[a-f\d]{64}\s*$/i.test(result.stdout ?? '')) throw new Error('could not verify encoded picture packets')
  return result.stdout.trim()
}

export function videoTimelineHash(ffmpeg, file) {
  const result = spawnSync(ffmpeg, ['-v', 'error', '-i', file, '-map', '0:v:0', '-c:v', 'copy', '-f', 'framehash', '-hash', 'sha256', '-'], { encoding: 'utf8', maxBuffer: 32 * 1024 * 1024 })
  if (result.status !== 0 || !/^#media_type 0: video$/m.test(result.stdout ?? '') || !/^0,\s*-?\d+,/m.test(result.stdout ?? '')) throw new Error('could not verify picture timing and stream metadata')
  return createHash('sha256').update(result.stdout).digest('hex')
}

function writeJSON(file, data) {
  fs.mkdirSync(path.dirname(file), { recursive: true })
  const temp = `${file}.${randomUUID()}.tmp`
  try { fs.writeFileSync(temp, JSON.stringify(data)); fs.renameSync(temp, file) } finally { fs.rmSync(temp, { force: true }) }
}

const receiptFile = (file) => `${file}.picture.json`

export function savePictureReceipt(root, { file, story, duration, fps, size, events, ffmpeg, sourceKey, resources = {} }) {
  verifyResources(root, resources)
  const current = pictureSourceKey(root, readJSON(path.join(root, 'story.json')))
  if (sourceKey && cacheFingerprint(current) !== cacheFingerprint(sourceKey)) throw new Error('picture inputs changed during rendering; a new normal export is required')
  const source = sourceKey ?? current
  const record = { version: VERSION, file: path.relative(root, file), fileHash: hashFile(file), videoHash: videoPacketHash(ffmpeg, file), timelineHash: videoTimelineHash(ffmpeg, file), source, duration, fps, size, events, resources }
  writeJSON(receiptFile(file), record)
  return record
}

export function loadPictureReceipt(root, file, story) {
  const record = readJSON(receiptFile(file)), current = pictureSourceKey(root, story)
  if (record.version !== VERSION || record.fileHash !== hashFile(file) || record.file !== path.relative(root, file)) throw new Error('the picture receipt does not match this video')
  if (record.source.normalized !== current.normalized || record.source.voiceHash !== current.voiceHash) throw new Error('picture or narration changed; run the normal video command')
  // The normalized inventory key is checked below; old receipts without it are not reusable.
  if (!record.source.visual || record.source.visual !== current.visual) throw new Error('picture source or assets changed; run the normal video command')
  verifyResources(root, record.resources)
  if (!Number.isFinite(record.duration) || record.duration <= 0 || !Array.isArray(record.events)) throw new Error('incomplete picture receipt')
  return record
}

export function remuxVerifiedPicture(root, { source, output, audio, story, ffmpeg }) {
  const record = loadPictureReceipt(root, source, story)
  const sourceKey = pictureSourceKey(root, story)
  if (path.resolve(source) === path.resolve(output) || fs.existsSync(output)) throw new Error('audio revision needs a new output filename')
  if (videoPacketHash(ffmpeg, source) !== record.videoHash) throw new Error('source picture verification failed')
  const candidate = output.replace(/\.mp4$/i, '') + `.${randomUUID()}.part.mp4`
  fs.mkdirSync(path.dirname(output), { recursive: true })
  try {
    const mux = spawnSync(ffmpeg, ['-v', 'error', '-y', '-i', source, '-i', audio, '-map', '0:v:0', '-map', '1:a:0', '-c:v', 'copy', '-c:a', 'aac', '-b:a', '192k', '-af', 'apad', '-t', String(record.duration), '-movflags', '+faststart', candidate], { encoding: 'utf8', maxBuffer: 1024 * 1024 })
    if (mux.status !== 0) throw new Error(`audio mux failed: ${(mux.stderr ?? '').slice(-200)}`)
    if (videoPacketHash(ffmpeg, candidate) !== record.videoHash) throw new Error('audio revision changed picture packets')
    if (!record.timelineHash || videoTimelineHash(ffmpeg, candidate) !== record.timelineHash) throw new Error('audio revision changed picture timing or stream metadata')
    const verify = spawnSync(ffmpeg, ['-v', 'error', '-xerror', '-i', candidate, '-map', '0:v:0', '-map', '0:a:0', '-f', 'null', '-'], { encoding: 'utf8', maxBuffer: 1024 * 1024 })
    if (verify.status !== 0) throw new Error('audio revision failed full picture/audio decoding')
    if (cacheFingerprint(sourceKey) !== cacheFingerprint(pictureSourceKey(root, readJSON(path.join(root, 'story.json'))))) throw new Error('picture inputs changed during the audio revision')
    verifyResources(root, record.resources)
    fs.renameSync(candidate, output)
    savePictureReceipt(root, { ...record, file: output, story, ffmpeg, sourceKey })
    return output
  } finally { fs.rmSync(candidate, { force: true }) }
}
