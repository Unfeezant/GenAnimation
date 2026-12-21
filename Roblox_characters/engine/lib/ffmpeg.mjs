// Uses the single shared system ffmpeg on PATH across all GenAnimation pipelines (no duplicate ffmpeg-static copy).
import { spawnSync } from 'node:child_process'

let cached
export async function ffmpegPath() {
  if (cached) return cached
  if (spawnSync('ffmpeg', ['-version']).status === 0) return (cached = 'ffmpeg')
  throw new Error('NO_FFMPEG: shared system ffmpeg was not found on PATH. Install FFmpeg (winget install Gyan.FFmpeg).')
}
/** Run ffmpeg quietly; throws with its error text. */
export async function ffmpeg(...args) {
  const r = spawnSync(await ffmpegPath(), ['-v', 'error', '-y', ...args], { encoding: 'utf8' })
  if (r.status) throw new Error(`ffmpeg failed: ${(r.stderr || '').slice(0, 400)}`)
}
