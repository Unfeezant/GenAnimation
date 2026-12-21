// Reopen an unchanged, integrity-checked still review without starting Chromium.
import fs from 'node:fs'
import path from 'node:path'
import { createHash, randomUUID } from 'node:crypto'
import { cacheFingerprint } from './render-cache.mjs'
import { openReviewCache, parseReviewLines, reviewSourceFingerprint } from './review-cache.mjs'
import { resourcesAreCurrent } from './picture-reuse.mjs'

const VERSION = 2
const SESSION_FILE = '.review-session.json'
const hashFile = (file) => {
  try {
    const stat = fs.lstatSync(file)
    if (!stat.isFile() || stat.isSymbolicLink()) return null
    return createHash('sha256').update(fs.readFileSync(file)).digest('hex')
  } catch { return null }
}
const request = (root, argv, env) => {
  const value = (name) => { const i = argv.indexOf(name); return i < 0 ? null : argv[i + 1] }
  return {
    times: argv.find((a, i) => /^[\d.,]+$/.test(a) && !['--res', '--lines'].includes(argv[i - 1])) ?? null,
    res: value('--res'), full: argv.includes('--full'), lite: argv.includes('--lite'), draft: argv.includes('--draft'),
    strict: argv.includes('--strict'), all: argv.includes('--all'),
    subjects: value('--subjects'),
    gl: env.FK_GL ?? '', query: env.FK_Q ?? '',
    rememberedGL: hashFile(path.join(root, '.fk-gl')),
    platform: process.platform, arch: process.arch,
  }
}

export function saveReviewSession(root, { settings, sourceKey, beats, samples, argv, env = process.env, resources = null }) {
  const dir = path.join(root, 'stills')
  if (!fs.lstatSync(dir).isDirectory() || fs.lstatSync(dir).isSymbolicLink()) throw new Error('review directory must be local')
  const artifacts = Object.fromEntries(['manifest.json', 'sheet.jpg', 'board.html'].map((name) => [name, hashFile(path.join(dir, name))]))
  if (resources && !resourcesAreCurrent(root, resources)) throw new Error('review resources changed while drawing; retry the review')
  const data = { version: VERSION, request: request(root, argv, env), settings, sourceKey, beats, samples, artifacts, resources }
  // Record only after the sheet, diagnostics and manifest are complete.
  const file = path.join(dir, SESSION_FILE), temp = path.join(dir, `.session-${randomUUID()}.tmp`)
  if (fs.existsSync(file) && fs.lstatSync(file).isSymbolicLink()) throw new Error('review receipt cannot be a link')
  try { fs.writeFileSync(temp, JSON.stringify(data)); fs.renameSync(temp, file) } finally { fs.rmSync(temp, { force: true }) }
}

// Both the browser-free path and normal selected-line review need the original
// inventory. A cue loaded late in a prior review may not be fetched on page load.
export function currentReviewResources(root, sourceKey) {
  try {
    const dir = path.join(root, 'stills'), file = path.join(dir, SESSION_FILE)
    if (!fs.lstatSync(dir).isDirectory() || fs.lstatSync(dir).isSymbolicLink() || !hashFile(file)) return null
    const saved = JSON.parse(fs.readFileSync(file, 'utf8'))
    if (saved.version !== VERSION || saved.sourceKey !== sourceKey ||
      hashFile(path.join(dir, 'manifest.json')) !== saved.artifacts?.['manifest.json'] || !resourcesAreCurrent(root, saved.resources)) return null
    return { ...saved.resources }
  } catch { return null }
}

export function currentReviewSession(root, argv, env = process.env) {
  if (argv.includes('--fresh')) return null
  try {
    const dir = path.join(root, 'stills'), file = path.join(dir, SESSION_FILE)
    if (!fs.lstatSync(dir).isDirectory() || fs.lstatSync(dir).isSymbolicLink() || !hashFile(file)) return null
    const saved = JSON.parse(fs.readFileSync(file, 'utf8'))
    if (saved.version !== VERSION || cacheFingerprint(saved.request) !== cacheFingerprint(request(root, argv, env))) return null
    if (!resourcesAreCurrent(root, saved.resources)) return null
    if (reviewSourceFingerprint(root, saved.settings) !== saved.sourceKey) return null
    for (const name of ['manifest.json', 'sheet.jpg', 'board.html']) if (hashFile(path.join(dir, name)) !== saved.artifacts[name]) return null
    const review = openReviewCache({ dir, sourceKey: saved.sourceKey, samples: saved.samples, beats: saved.beats })
    const lineFlag = argv.indexOf('--lines'), selected = new Set(parseReviewLines(lineFlag < 0 ? null : argv[lineFlag + 1], saved.beats))
    const wanted = review.samples.filter((sample) => selected.has(sample.index))
    if (!wanted.length || wanted.some((sample) => !review.get(sample.name))) return null
    const manifest = review.snapshot()
    const recordedManifest = JSON.parse(fs.readFileSync(path.join(dir, 'manifest.json'), 'utf8'))
    const membership = (data) => ({ current: data.current.map((row) => row.name), pending: data.pending.map((row) => row.name) })
    if (cacheFingerprint(membership(manifest)) !== cacheFingerprint(membership(recordedManifest))) return null
    if (!manifest.current.length || !saved.artifacts['sheet.jpg']) return null
    return { manifest, selected: wanted.map((sample) => review.get(sample.name)), dir }
  } catch { return null } // Any uncertainty follows the normal draw-and-check path.
}
