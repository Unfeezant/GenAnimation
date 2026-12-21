// One-command model fetcher for a fresh clone.
// Reads engine/models/index.json and downloads any missing .glb files directly
// from Polyfork (pf.mjs) or Shuriken Studio (sk.mjs) onto this computer.
//
// Usage (inside pipeline/engine/):
//   node fetch-models.mjs
//
// Keeps raw third-party .glb files out of Git while reproducing the exact same
// 132 models with zero visual difference.
import fs from 'node:fs'
import path from 'node:path'
import { spawnSync } from 'node:child_process'
import { fileURLToPath } from 'node:url'

const ROOT = path.dirname(fileURLToPath(import.meta.url))
const MODELS_DIR = path.join(ROOT, 'models')
const INDEX_PATH = path.join(MODELS_DIR, 'index.json')

if (!fs.existsSync(INDEX_PATH)) {
  console.error('Missing models/index.json — cannot determine which models to fetch.')
  process.exit(1)
}

const idx = JSON.parse(fs.readFileSync(INDEX_PATH, 'utf8').replace(/^\uFEFF/, ''))
const pfMissing = []
const skMissing = []

for (const [id, meta] of Object.entries(idx)) {
  const glb = path.join(MODELS_DIR, `${id}.glb`)
  if (fs.existsSync(glb)) continue
  if (meta?.source === 'shuriken.studio' || id.startsWith('sk-')) {
    skMissing.push(id.replace(/^sk-/, ''))
  } else {
    pfMissing.push(id)
  }
}

console.log(`Models indexed: ${Object.keys(idx).length} | Missing: ${pfMissing.length} Polyfork, ${skMissing.length} Shuriken Studio`)

function runBatch(script, items, label, chunkSize = 10) {
  for (let i = 0; i < items.length; i += chunkSize) {
    const chunk = items.slice(i, i + chunkSize)
    console.log(`\n[${label}] Fetching ${i + 1}-${i + chunk.length} of ${items.length}...`)
    const r = spawnSync(process.execPath, [path.join(ROOT, script), 'get', ...chunk], {
      cwd: ROOT,
      stdio: 'inherit',
    })
    if (r.status !== 0) {
      console.error(`[${label}] Failed on batch starting at ${i + 1} (exit ${r.status}). Re-run to resume.`)
      process.exit(r.status || 1)
    }
  }
}

if (pfMissing.length) runBatch('pf.mjs', pfMissing, 'Polyfork')
if (skMissing.length) runBatch('sk.mjs', skMissing, 'Shuriken')

console.log('\nDone — all indexed models are present locally.')
