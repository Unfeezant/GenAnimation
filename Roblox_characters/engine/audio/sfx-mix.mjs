// Mixes the SFX plan (sfx-plan.mjs) onto the soundtrack, the owner's way:
//   - each sound's loudest moment lands exactly on its time, even when the file starts with a lead-in
//   - its level comes from its role, a fixed distance under the voice's peak: impact -1 dB, transition -7, soft -10,
//     kit -12, subtle -15 (plus the event's offset), so the narration always stays on top
//   - pitch changes keep the speed (rubberband when this ffmpeg has it; otherwise the sound plays unpitched)
//   - a limiter, then -14 LUFS (the loudness YouTube, TikTok and Reels play at)
import { spawnSync } from 'node:child_process'
import fs from 'node:fs'
import path from 'node:path'
import { ffmpegPath } from '../lib/ffmpeg.mjs'
import { audioFingerprint, audioFile, audioSources, ffmpegIdentity, decodedSamples, audioWavInfo, pendingAudioPath, openAudioCache } from './audio-cache.mjs'
const FF = await ffmpegPath().catch(() => 'ffmpeg')   // the computer's ffmpeg, else the bundled copy (node setup.mjs)

const ROLE_DB = { impact: -1, transition: -7, soft: -10, kit: -12, subtle: -15 }
const SR = 44100
function decode(file) {
  const r = spawnSync(FF, ['-v', 'error', '-i', file, '-ac', '1', '-ar', String(SR), '-f', 'f32le', '-'], { maxBuffer: 1 << 30 })
  return decodedSamples(r, file)
}
const db = (x) => 20 * Math.log10(x + 1e-9)
function peakOf(x) { let m = 0; for (const v of x) m = Math.max(m, Math.abs(v)); return m }
/** Where the sound is loudest (seconds): the strongest 256-sample window. */
function loudestAt(x) { const hop = 256; let best = 0, at = 0; for (let i = 0; i + hop <= x.length; i += hop) { let s = 0; for (let k = i; k < i + hop; k++) s += x[k] * x[k]; if (s > best) { best = s; at = i } } return at / SR }

/**
 * base: the soundtrack (voice + music) to mix onto. voiceFile: the narration, for the reference level (null = use the
 * base's own peak). plan: from planSfx(). Writes out to `outWav` and returns it.
 * options: { cache: false } bypasses reuse/storage; { fresh: true } rebuilds; cacheDir overrides the slot directory.
 */
export function mixSfx(base, voiceFile, plan, outWav, options = {}) {
  const files = [...new Set([base, ...(voiceFile ? [voiceFile] : []), ...plan.map((s) => s.file)].map((file) => path.resolve(file)))]
  const snapshot = () => Object.fromEntries(files.map((file) => [file, audioFile(file)])), inputAudio = snapshot(), tool = ffmpegIdentity(FF)
  const keyFor = (audio, ffmpeg) => audioFingerprint({ base: path.resolve(base), voice: voiceFile == null ? null : path.resolve(voiceFile), plan,
    audio, ffmpeg, sources: audioSources([new URL('./sfx-mix.mjs', import.meta.url), new URL('./sfx-plan.mjs', import.meta.url)]) })
  const key = keyFor(inputAudio, tool), expected = { sampleRate: SR, channels: 2 }, cache = openAudioCache('sfx', outWav, key, expected, options)
  if (cache.restore()) { console.log('sfx: verified cache -> ' + path.basename(outWav)); return outWav }
  // Keep the original peak and strongest-window computations, once per distinct audio content in this mix.
  const analyses = new Map(), analyze = (file) => {
    const id = inputAudio[path.resolve(file)].sha256
    if (!analyses.has(id)) { const x = decode(file); analyses.set(id, { peak: peakOf(x), at: loudestAt(x) }) }
    return analyses.get(id)
  }
  let ref = db(analyze(voiceFile ?? base).peak); if (!isFinite(ref) || ref < -60) ref = db(analyze(base).peak)   // no voiceover: level against the music
  const inputs = ['-i', base], filters = []
  plan.forEach((s, i) => {
    const x = analyze(s.file), gain = ref + ROLE_DB[s.role] + (s.offset ?? 0) - db(x.peak), delay = Math.round(Math.max(0, s.at - x.at) * 1000)
    const pitch = s.pitch && tool.filters.includes('rubberband') ? `rubberband=pitch=${(2 ** (s.pitch / 12)).toFixed(4)},` : ''
    inputs.push('-i', s.file)
    filters.push(`[${i + 1}:a]aformat=sample_rates=${SR}:channel_layouts=stereo,${pitch}volume=${gain.toFixed(1)}dB,adelay=${delay}|${delay}[s${i}]`)
  })
  const mix = `[0:a]aformat=sample_rates=${SR}:channel_layouts=stereo[b];` + (filters.length ? filters.join(';') + ';' : '') + `[b]${plan.map((_, i) => `[s${i}]`).join('')}amix=inputs=${plan.length + 1}:normalize=0:duration=first,alimiter=limit=0.89,loudnorm=I=-14:TP=-1.5:LRA=11[a]`
  const temp = pendingAudioPath(outWav)
  fs.mkdirSync(path.dirname(outWav), { recursive: true })
  try {
    const r = spawnSync(FF, ['-v', 'error', '-y', ...inputs, '-filter_complex', mix, '-map', '[a]', '-ar', String(SR), temp], { maxBuffer: 1 << 26 })
    if (r.status !== 0 || r.error || r.stderr?.length) throw new Error('sfx mix failed: ' + (r.stderr?.toString().slice(-300) ?? ''))
    const bytes = fs.readFileSync(temp); audioWavInfo(bytes, expected)
    tool.assertUnchanged()
    if (keyFor(snapshot(), tool) !== key) throw new Error('sfx inputs changed while mixing; retry with stable audio inputs')
    fs.renameSync(temp, outWav); cache.store(bytes)
  } finally { fs.rmSync(temp, { force: true }) }
  return outWav
}
