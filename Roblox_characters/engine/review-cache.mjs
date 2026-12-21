// Still-review bookkeeping only. The renderer still owns checks, sample selection and drawing.
import fs from 'node:fs'
import path from 'node:path'
import { createHash, randomUUID } from 'node:crypto'
import { cacheFingerprint } from './render-cache.mjs'

export const REVIEW_CACHE_VERSION = 1
export const REVIEW_CACHE_FILE = 'manifest.json'

// Inspect only these local source/asset trees, root code files and the named data files below.
// Never walk the project root recursively, node_modules, .env files, outputs or narration audio.
const SOURCE_DIRS = ['lib', 'scenes', 'styles', 'custom', 'characters', 'assets', 'models', 'textures', 'fonts', 'hair', 'faces', 'outfits', 'vehicles', 'kits', 'taste']
const ROOT_DATA = new Set(['story.json', 'shuriken.json', 'package.json', 'package-lock.json'])
const excluded = (name) => /^(?:node_modules|\.git)$/i.test(name) || /^\.env/i.test(name)
const sha = (bytes) => createHash('sha256').update(bytes).digest('hex')
const stat = (file) => { try { return fs.lstatSync(file) } catch (e) { if (e.code === 'ENOENT') return null; throw e } }
const safeName = (name) => typeof name === 'string' && /^[a-z0-9][a-z0-9._-]*\.jpg$/i.test(name)
const copy = (entry) => ({ ...entry, ...(entry.issues ? { issues: entry.issues.slice() } : {}) })

/** Return sorted, deduplicated ZERO-based indexes. null means no --lines flag; undefined is a missing value. */
export function parseReviewLines(value, beats) {
  if (!Array.isArray(beats)) throw new Error('--lines needs the actual BEATS array')
  if (value === null) return beats.map((_, i) => i)
  const fail = () => { throw new Error(`--lines must contain 1-based line numbers or ascending ranges within 1-${beats.length}, e.g. 2,5-7`) }
  if (typeof value !== 'string' || !value.trim()) return fail()
  const chosen = new Set()
  for (const token of value.split(',')) {
    const match = /^\s*(0*[1-9]\d*)(?:\s*-\s*(0*[1-9]\d*))?\s*$/.exec(token)
    if (!match) return fail()
    const a = Number(match[1]), b = Number(match[2] ?? match[1])
    if (!Number.isSafeInteger(a) || !Number.isSafeInteger(b) || a > b || b > beats.length) return fail()
    for (let n = a; n <= b; n++) chosen.add(n - 1)
  }
  return [...chosen].sort((a, b) => a - b)
}

/**
 * Full-project invalidation is deliberate: upstream props, poses, doors and takes persist downstream.
 * settings must include the effective renderCacheSettings (SIZE/FPS/query/quality), review/check mode,
 * and any extra inspected dependency/check-state fingerprints used by the caller. No browser is opened.
 * Hash contents rather than mtimes; additions/deletions and same-size asset replacements invalidate too.
 * Links/junctions in inspected trees are refused rather than silently trusting uninspected targets.
 */
export function reviewSourceFingerprint(root, settings = {}, { storyOverride } = {}) {
  root = path.resolve(root)
  const rs = stat(root)
  if (!rs?.isDirectory() || rs.isSymbolicLink()) throw new Error('review source root must be an inspected directory, not a link')
  const files = []
  const visit = (base, relative, logical = relative, directory = false) => {
    const file = path.join(base, relative), s = stat(file)
    if (!s) return
    if (s.isSymbolicLink()) {
      const target = fs.realpathSync(file), parts = path.resolve(target).split(path.sep).filter(Boolean)
      const lib = parts.lastIndexOf('asset-library')
      const logicalName = logical.replace(/\\/g, '/')
      if (base !== root || logicalName !== 'kits/kenney' || lib < 0 || parts.slice(lib + 1).join(path.sep).toLowerCase() !== 'kenney') throw new Error(`review cache cannot fingerprint an uninspected link: ${logicalName}`)
      visit(target, '.', logicalName, true)
      return
    }
    if (s.isDirectory()) {
      for (const name of fs.readdirSync(file).sort()) if (!excluded(name)) visit(base, path.join(relative, name), path.join(logical, name), false)
    } else if (s.isFile() && !directory) {
      // Stream large local models/textures through one small buffer, without reading their entire bytes into memory.
      const h = createHash('sha256')
      if (logical.replace(/\\/g, '/') === 'story.json' && storyOverride !== undefined) h.update(storyOverride)
      else {
        const fd = fs.openSync(file, 'r'), buf = Buffer.allocUnsafe(64 * 1024)
        try { let n; while ((n = fs.readSync(fd, buf, 0, buf.length, null))) h.update(buf.subarray(0, n)) } finally { fs.closeSync(fd) }
      }
      files.push([logical.replace(/\\/g, '/'), h.digest('hex')])
    } else throw new Error(`review cache expected a regular source file or directory: ${logical}`)
  }
  for (const name of fs.readdirSync(root).sort()) if (!excluded(name) && (/\.(?:[cm]?js|html|css)$/i.test(name) || ROOT_DATA.has(name))) visit(root, name)
  for (const name of SOURCE_DIRS) visit(root, name, name, true)
  const voice = stat(path.join(root, 'voice'))
  if (voice && (!voice.isDirectory() || voice.isSymbolicLink())) throw new Error('review cache cannot fingerprint an uninspected link or non-directory: voice')
  for (const name of ['voice/timing.json', 'voice/mouth.json']) visit(root, name)
  files.sort(([a], [b]) => a < b ? -1 : a > b ? 1 : 0)
  return cacheFingerprint({ version: REVIEW_CACHE_VERSION, settings, files })
}

function normalizeSamples(samples, beats) {
  if (!Array.isArray(samples) || !Array.isArray(beats) || !beats.length) throw new Error('review cache needs samples and nonempty BEATS')
  if (beats.some((b, i) => !Number.isFinite(b.start) || b.start < 0 || !Number.isFinite(b.dur) || b.dur <= 0 || (i && b.start <= beats[i - 1].start))) throw new Error('review cache needs valid BEATS starts/durations')
  const names = new Set(), end = beats.at(-1).start + beats.at(-1).dur
  return samples.map((s) => {
    if (!s || !safeName(s.name) || names.has(s.name.toLowerCase())) throw new Error('review samples need unique plain .jpg filenames (no paths)')
    names.add(s.name.toLowerCase())
    if (!Number.isFinite(s.t) || s.t < 0 || s.t >= end) throw new Error(`review sample ${s.name} must be within the video`)
    let index = 0
    for (let i = 1; i < beats.length && beats[i].start <= s.t; i++) index = i
    if (s.index !== undefined && (!Number.isInteger(s.index) || s.index !== index)) throw new Error(`review sample ${s.name} has the wrong zero-based BEATS index`)
    return Object.freeze({ t: s.t, name: s.name, index })
  })
}

function inspectJpeg(file) {
  const s = stat(file)
  if (!s) return { reason: 'missing-image' }
  if (!s.isFile() || s.isSymbolicLink()) return { reason: 'invalid-image' }
  const image = fs.readFileSync(file)
  if (!jpegEnvelope(image)) return { reason: 'invalid-image' }
  return { imageHash: sha(image), bytes: image.length }
}

// Drawing/decoding remains the renderer's job. These markers reject incomplete writes; the content hash
// detects changes to a previously recorded renderer JPEG, including changes that leave its size intact.
const jpegEnvelope = (image) => image.length > 4 && image[0] === 0xff && image[1] === 0xd8 && image.at(-2) === 0xff && image.at(-1) === 0xd9

function checkedDirectory(dir, create = false) {
  const s = stat(dir)
  if (s && (!s.isDirectory() || s.isSymbolicLink())) throw new Error('review cache directory must be a directory, not a link')
  if (!s && create) fs.mkdirSync(dir, { recursive: true })
}

function atomicWrite(dir, name, bytes) {
  checkedDirectory(dir, true)
  const file = path.join(dir, name), s = stat(file)
  if (s && (!s.isFile() || s.isSymbolicLink())) throw new Error(`review cache will not replace a non-regular file: ${name}`)
  const temp = path.join(dir, `.review-${process.pid}-${randomUUID()}.tmp`)
  try { fs.writeFileSync(temp, bytes, { flag: 'wx' }); fs.renameSync(temp, file) } finally { fs.rmSync(temp, { force: true }) }
}

/**
 * Supply ALL expected samples before filtering by --lines, so unselected stale rows become pending.
 * get(name) returns verified metadata + persisted issues, or null when drawing is required.
 * store(name, jpegBuffer, issues) atomically replaces only that sample, never the stills directory.
 * snapshot()/save() expose current and pending separately; build sheets/boards ONLY from current,
 * in manifest order, never from a directory glob. obsolete filenames remain on disk for prior reviews.
 * --fresh passes fresh:true; all expected rows start pending until actually redrawn.
 * This cache never certifies geometry, readability, motion or audio and never writes out/.check.json.
 */
export function openReviewCache({ dir, sourceKey, samples, beats, fresh = false }) {
  if (typeof sourceKey !== 'string' || !sourceKey) throw new Error('review cache needs a sourceKey')
  dir = path.resolve(dir)
  checkedDirectory(dir)
  const expected = Object.freeze(normalizeSamples(samples, beats)), byName = new Map(expected.map((s) => [s.name, s]))
  const keys = new Map(expected.map((s) => [s.name, cacheFingerprint({ sourceKey, sample: s })]))
  let previous = null
  const mf = path.join(dir, REVIEW_CACHE_FILE), ms = stat(mf)
  if (ms && (!ms.isFile() || ms.isSymbolicLink())) throw new Error('review manifest must be a regular file, not a link')
  if (ms) try { const value = JSON.parse(fs.readFileSync(mf, 'utf8')); if (value?.version === REVIEW_CACHE_VERSION && typeof value.sourceKey === 'string' && Array.isArray(value.current) && Array.isArray(value.pending) && Array.isArray(value.obsolete ?? [])) previous = value } catch (e) { if (!(e instanceof SyntaxError)) throw e }
  const current = new Map(), pending = new Map()
  const previousRows = new Map()
  for (const row of previous?.current ?? []) if (row && safeName(row.name)) previousRows.set(row.name, row)
  for (const row of previous?.pending ?? []) if (row && safeName(row.name) && row.prior?.name === row.name && !previousRows.has(row.name)) previousRows.set(row.name, row.prior)
  const obsolete = [...new Set([...(previous?.obsolete ?? []).filter(safeName), ...(previous?.current ?? []).map((s) => s?.name), ...(previous?.pending ?? []).map((s) => s?.name)].filter((name) => safeName(name) && !byName.has(name)))]
  const requireSample = (name) => { const sample = byName.get(name); if (!sample) throw new Error(`unknown review sample: ${name}`); return sample }
  const markPending = (name, reason, prior = previousRows.get(name)) => {
    current.delete(name)
    pending.set(name, { ...requireSample(name), key: keys.get(name), reason, ...(prior ? { prior: copy(prior) } : {}) })
    return null
  }
  const verify = (name, entry) => {
    const image = inspectJpeg(path.join(dir, name))
    if (image.reason) return markPending(name, image.reason, entry)
    if (image.imageHash !== entry.imageHash || image.bytes !== entry.bytes) return markPending(name, 'image-changed', entry)
    return copy(entry)
  }
  for (const sample of expected) {
    const { name } = sample, row = previousRows.get(name)
    if (fresh) markPending(name, 'fresh')
    else if (!previous) markPending(name, 'missing-manifest')
    else if (previous.sourceKey !== sourceKey && row?.key !== keys.get(name)) markPending(name, 'source-changed')
    else if (!row) markPending(name, 'not-rendered')
    else if (row.key !== keys.get(name) || row.t !== sample.t || row.index !== sample.index) markPending(name, 'sample-changed')
    else if (!/^[a-f0-9]{64}$/.test(row.imageHash) || !Number.isSafeInteger(row.bytes) || !Array.isArray(row.issues) || row.issues.some((x) => typeof x !== 'string')) markPending(name, 'invalid-record')
    else { const entry = { ...sample, key: keys.get(name), imageHash: row.imageHash, bytes: row.bytes, issues: row.issues.slice() }; if (verify(name, entry)) current.set(name, entry) }
  }
  const snapshot = () => {
    checkedDirectory(dir)
    for (const [name, row] of current) verify(name, row)
    return { version: REVIEW_CACHE_VERSION, sourceKey, current: expected.filter((s) => current.has(s.name)).map((s) => copy(current.get(s.name))), pending: expected.filter((s) => pending.has(s.name)).map((s) => copy(pending.get(s.name))), obsolete: obsolete.slice() }
  }
  return {
    samples: expected,
    get(name) { requireSample(name); checkedDirectory(dir); return current.has(name) ? verify(name, current.get(name)) : null },
    store(name, image, issues = []) {
      const sample = requireSample(name)
      if (!(image instanceof Uint8Array) || !jpegEnvelope(image)) throw new Error(`review sample ${name} needs a complete JPEG buffer`)
      if (!Array.isArray(issues) || issues.some((x) => typeof x !== 'string')) throw new Error('review issues must be an array of strings')
      const bytes = Buffer.from(image)
      atomicWrite(dir, name, bytes)
      const entry = { ...sample, key: keys.get(name), imageHash: sha(bytes), bytes: bytes.length, issues: issues.slice() }
      current.set(name, entry); pending.delete(name)
      return copy(entry)
    },
    snapshot,
    save() { const manifest = snapshot(); atomicWrite(dir, REVIEW_CACHE_FILE, JSON.stringify(manifest, null, 2) + '\n'); return manifest },
  }
}
