// Wall-clock stages for a render command. Keep a small receipt, never environment values or speech text.
import fs from 'node:fs'
import path from 'node:path'

export function renderTiming(root, command) {
  const startedAt = new Date().toISOString(), start = performance.now(), stages = [], counts = {}
  let current = null, saved = false
  const endStage = () => {
    if (!current) return
    const seconds = +((performance.now() - current.start) / 1000).toFixed(3)
    stages.push({ name: current.name, seconds })
    console.log(`[time] ${current.name}: ${seconds.toFixed(1)}s`)
    current = null
  }
  return {
    stage(name) { endStage(); current = { name, start: performance.now() }; console.log(`[stage] ${name}`) },
    count(name, value) { counts[name] = value },
    finish(exitCode = 0) {
      if (saved) return
      saved = true; endStage()
      const record = { command, startedAt, endedAt: new Date().toISOString(), exitCode, totalSeconds: +((performance.now() - start) / 1000).toFixed(3), stages, counts }
      console.log(`[time] total ${command}: ${record.totalSeconds.toFixed(1)}s`)
      try {
        const dir = path.join(root, 'out'), file = path.join(dir, 'performance.jsonl')
        fs.mkdirSync(dir, { recursive: true })
        fs.writeFileSync(path.join(dir, 'performance-last.json'), JSON.stringify(record, null, 2) + '\n')
        // Bounded summaries only; no duplicate frame logs or media.
        const previous = fs.existsSync(file) && fs.statSync(file).size < 1024 * 1024 ? fs.readFileSync(file, 'utf8').trim().split('\n').filter(Boolean).slice(-99) : []
        fs.writeFileSync(file, [...previous, JSON.stringify(record)].join('\n') + '\n')
      } catch (e) { console.log(`timing receipt could not be saved: ${e.message}`) }
    },
  }
}
