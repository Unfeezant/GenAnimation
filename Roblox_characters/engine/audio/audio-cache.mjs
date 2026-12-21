// Two replaceable, content-verified WAV slots per output directory. No per-key history or stat-only shortcuts.
import fs from 'node:fs'
import path from 'node:path'
import { createHash } from 'node:crypto'
import { spawnSync } from 'node:child_process'
import { fileURLToPath } from 'node:url'

const hash = (bytes) => createHash('sha256').update(bytes).digest('hex')
export const audioFingerprint = (value) => hash(JSON.stringify(value, (_, v) => v && typeof v === 'object' && !Array.isArray(v)
  ? Object.fromEntries(Object.keys(v).sort().map((k) => [k, v[k]])) : v))

/** Always hash the bytes, including same-size replacements with a preserved mtime. */
export function audioFile(file, optional = false) {
  let fd
  try {
    fd = fs.openSync(file, 'r')
    const h = createHash('sha256'), chunk = Buffer.allocUnsafe(1 << 20)
    let bytes = 0, n
    while ((n = fs.readSync(fd, chunk, 0, chunk.length, null))) { h.update(chunk.subarray(0, n)); bytes += n }
    return { bytes, sha256: h.digest('hex') }
  } catch (e) { if (optional && e.code === 'ENOENT') return null; throw e }
  finally { if (fd !== undefined) fs.closeSync(fd) }
}

/** Follow local source imports, so DSP helpers and future local dependencies participate too. */
export function audioSources(entries) {
  const files = new Map()
  const visit = (entry) => {
    const file = fs.realpathSync(entry instanceof URL ? fileURLToPath(entry) : entry)
    if (files.has(file)) return
    const bytes = fs.readFileSync(file), source = bytes.toString('utf8')
    files.set(file, { bytes: bytes.length, sha256: hash(bytes) })
    for (const m of source.matchAll(/(?:\bfrom\s*|\bimport\s*(?:\(\s*)?)["'](\.[^"']+)["']/g)) visit(path.resolve(path.dirname(file), m[1]))
  }
  entries.forEach(visit)
  return Object.fromEntries([...files].sort(([a], [b]) => a.localeCompare(b)))
}

/** Fingerprint the executable itself and its actual build/filter capabilities, not just its command name. */
export function ffmpegIdentity(command) {
  const extensions = process.platform === 'win32' ? ['', ...(process.env.PATHEXT ?? '.EXE;.CMD;.BAT').split(';')] : ['']
  const candidates = path.isAbsolute(command) || /[\\/]/.test(command) ? [path.resolve(command)]
    : (process.env.PATH ?? '').split(path.delimiter).flatMap((dir) => extensions.map((ext) => path.join(dir.replace(/^"|"$/g, ''), command + ext)))
  const binary = candidates.find((file) => { try { return fs.statSync(file).isFile() } catch { return false } })
  if (!binary) throw new Error('could not locate the FFmpeg executable for audio verification')
  const stamp = () => { const s = fs.statSync(binary, { bigint: true }); return [s.dev, s.ino, s.size, s.mtimeNs, s.ctimeNs].join(':') }
  const before = stamp(), assertUnchanged = () => { if (stamp() !== before) throw new Error('FFmpeg changed while mixing; retry with a stable executable') }
  const probe = (args) => {
    const r = spawnSync(command, args, { encoding: 'utf8', maxBuffer: 1 << 24 })
    if (r.status !== 0 || r.error) throw new Error('could not verify FFmpeg audio capabilities')
    return r
  }
  const binaryHash = audioFile(binary), version = probe(['-version']), filters = probe(['-hide_banner', '-filters'])
  assertUnchanged()
  // Each invocation hashes the full binary. Only the in-flight guard uses metadata (including ctime),
  // avoiding a second 200+ MiB hash and capability probes at the end of the same synchronous mix.
  return { binary: binaryHash, version: version.stdout + version.stderr, filters: filters.stdout,
    runtime: { node: process.version, v8: process.versions.v8, platform: process.platform, arch: process.arch }, assertUnchanged }
}

/** A successful process with partial/error output is not a successful requested voice/music decode. */
export function decodedSamples(result, file, channels = 1) {
  if (result.status !== 0 || result.error || result.stderr?.length || !result.stdout?.length || result.stdout.length % (4 * channels)) throw new Error(`could not decode ${path.basename(file)}`)
  const raw = new Float32Array(result.stdout.buffer, result.stdout.byteOffset, result.stdout.length / 4)
  if (!raw.every(Number.isFinite)) throw new Error(`could not decode ${path.basename(file)}: non-finite samples`)
  return raw
}

/** Validate RIFF lengths, PCM/float format, sample count, and finite float samples without another decode. */
export function audioWavInfo(bytes, expected = {}) {
  const invalid = () => { throw new Error('invalid or incomplete audio WAV') }
  if (bytes.length < 44 || bytes.toString('ascii', 0, 4) !== 'RIFF' || bytes.toString('ascii', 8, 12) !== 'WAVE' || bytes.readUInt32LE(4) + 8 !== bytes.length) invalid()
  let fmt, data
  for (let at = 12; at < bytes.length;) {
    if (at + 8 > bytes.length) invalid()
    const name = bytes.toString('ascii', at, at + 4), size = bytes.readUInt32LE(at + 4), start = at + 8
    if (start + size + (size & 1) > bytes.length) invalid()
    if (name === 'fmt ') { if (size < 16) invalid(); fmt = { start, size } }
    if (name === 'data') { if (data) invalid(); data = { start, size } }
    at = start + size + (size & 1)
  }
  if (!fmt || !data?.size) invalid()
  const f = fmt.start, channels = bytes.readUInt16LE(f + 2), sampleRate = bytes.readUInt32LE(f + 4), align = bytes.readUInt16LE(f + 12), bits = bytes.readUInt16LE(f + 14)
  let format = bytes.readUInt16LE(f)
  if (format === 0xfffe) { if (fmt.size < 40) invalid(); format = bytes.readUInt16LE(f + 24) }
  if (![1, 3].includes(format) || !channels || !sampleRate || ![8, 16, 24, 32, 64].includes(bits) || align !== channels * bits / 8 || bytes.readUInt32LE(f + 8) !== sampleRate * align || data.size % align) invalid()
  if (format === 3) {
    if (![32, 64].includes(bits)) invalid()
    for (let i = data.start; i < data.start + data.size; i += bits / 8) if (!Number.isFinite(bits === 32 ? bytes.readFloatLE(i) : bytes.readDoubleLE(i))) invalid()
  }
  const info = { channels, sampleRate, format, bits, frames: data.size / align }
  for (const [k, v] of Object.entries(expected)) if (info[k] !== v) invalid()
  return info
}

export const pendingAudioPath = (output) => output + '.audio-tmp.wav'
export function writeAudioOutput(output, bytes, expected) {
  audioWavInfo(bytes, expected)
  fs.mkdirSync(path.dirname(output), { recursive: true })
  const temp = pendingAudioPath(output)
  try { fs.writeFileSync(temp, bytes); fs.renameSync(temp, output) }
  finally { fs.rmSync(temp, { force: true }) }
}

/** options: cache:false bypasses reads/writes; fresh:true rebuilds; cacheDir overrides out/.audio-cache. */
export function openAudioCache(stage, output, key, expected, options = {}) {
  if (!['soundtrack', 'sfx'].includes(stage)) throw new Error('unknown audio cache stage')
  const dir = options.cacheDir ?? path.join(path.dirname(output), '.audio-cache'), file = path.join(dir, stage + '.wav'), manifest = path.join(dir, stage + '.json')
  return {
    restore() {
      if (options.cache === false || options.fresh) return false
      let bytes
      try {
        const row = JSON.parse(fs.readFileSync(manifest, 'utf8'))
        if (row.version !== 1 || row.key !== key) return false
        bytes = fs.readFileSync(file)
        if (row.bytes !== bytes.length || row.sha256 !== hash(bytes) || audioFingerprint(row.wav) !== audioFingerprint(audioWavInfo(bytes, expected))) return false
      } catch { return false }
      // Read and verify before replacing the destination; never copy an unchecked or concurrently changed file.
      writeAudioOutput(output, bytes, expected)
      return true
    },
    store(producedBytes) {
      if (options.cache === false) return false
      const bytes = producedBytes ?? fs.readFileSync(output), wav = audioWavInfo(bytes, expected)
      const row = { version: 1, key, bytes: bytes.length, sha256: hash(bytes), wav }
      // The manifest commits last. Interrupted/concurrent writes can cause a miss, never a false hit.
      // Fixed pending names also bound leftovers from interrupted writes to two files per slot.
      try {
        fs.mkdirSync(dir, { recursive: true })
        fs.writeFileSync(file + '.pending', bytes)
        fs.writeFileSync(manifest + '.pending', JSON.stringify(row))
        fs.renameSync(file + '.pending', file)
        fs.renameSync(manifest + '.pending', manifest)
        return true
      } catch { return false }
      finally { for (const temp of [file + '.pending', manifest + '.pending']) { try { fs.rmSync(temp, { force: true }) } catch {} } }
    },
  }
}
