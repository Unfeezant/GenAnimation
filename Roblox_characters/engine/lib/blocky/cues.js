// Shared action/effect/SFX anchors, in seconds from the start of a spoken line.
// Pure timing/validation: this module is also usable by the offline planner.
const own = (value, key) => Object.hasOwn(value, key)
const record = (value) => value != null && typeof value === 'object' && (Object.getPrototypeOf(value) === Object.prototype || Object.getPrototypeOf(value) === null)
const token = (word) => word.toLowerCase().replace(/[\u2018\u2019]/g, "'").replace(/[^a-z0-9']/g, '')

function object(value, label, fields) {
  if (!record(value)) throw new TypeError(`${label} must be an object`)
  for (const field of Reflect.ownKeys(value)) if (typeof field !== 'string' || (fields && !fields.includes(field))) throw new TypeError(`${label} has unknown field "${String(field)}"`)
}
function seconds(value, label, nonnegative = false) {
  if (!Number.isFinite(value) || (nonnegative && value < 0)) throw new TypeError(`${label} must be finite${nonnegative ? ' nonnegative' : ''} seconds`)
  return value
}
function name(value, label) {
  if (typeof value !== 'string' || !value.trim()) throw new TypeError(`${label} must be a nonempty string`)
}
const offset = (value) => own(value, 'offset') ? value.offset : 0

/** Validate cue definitions without word timings; returns the original map. Word existence is checked by resolveCues. */
export function validateCueDefinitions(definitions) {
  object(definitions, 'Cue definitions')
  for (const [cue, definition] of Object.entries(definitions)) {
    name(cue, 'Cue name')
    const label = `Cue "${cue}"`
    if (typeof definition === 'number') { seconds(definition, label, true); continue }
    object(definition, label, ['on', 'offset', 'nth'])
    if (!own(definition, 'on')) throw new TypeError(`${label} requires on`)
    if (typeof definition.on === 'number') seconds(definition.on, `${label}.on`, true)
    else if (typeof definition.on !== 'string' || /\s/.test(definition.on.trim()) || !/[a-z0-9]/.test(token(definition.on))) throw new TypeError(`${label}.on must be a single word or finite nonnegative seconds`)
    seconds(offset(definition), `${label}.offset`)
    if (own(definition, 'nth') && (!Number.isInteger(definition.nth) || definition.nth < 1)) throw new TypeError(`${label}.nth must be a positive integer`)
    if (typeof definition.on === 'number') seconds(definition.on + offset(definition), `${label} resolved time`, true)
  }
  return definitions
}

/** Resolve named cues to exact line seconds. Words match case/punctuation-normalized tokens; nth defaults to 1. */
export function resolveCues(definitions, { words = [] } = {}) {
  validateCueDefinitions(definitions)
  if (!Array.isArray(words)) throw new TypeError('Cue words must be an array')
  return Object.fromEntries(Object.entries(definitions).map(([cue, definition]) => {
    if (typeof definition === 'number') return [cue, definition]
    let at = definition.on
    if (typeof at === 'string') {
      const want = token(at), nth = definition.nth ?? 1
      let count = 0, match = null
      for (const word of words) {
        const text = word?.word ?? word?.text
        if (typeof text === 'string' && token(text) === want && ++count === nth) { match = word; break }
      }
      if (!match) throw new Error(`Cue "${cue}" word "${at}" occurrence ${nth} is missing from line words`)
      at = seconds(match.start, `Cue "${cue}" word.start`, true)
    }
    return [cue, seconds(at + offset(definition), `Cue "${cue}" resolved time`, true)]
  }))
}

/** Validate { cue: name, offset?: seconds } without a resolved map; returns the original reference. */
export function validateCueReference(reference) {
  object(reference, 'Cue reference', ['cue', 'offset'])
  if (!own(reference, 'cue')) throw new TypeError('Cue reference requires cue')
  name(reference.cue, 'Cue reference.cue')
  seconds(offset(reference), 'Cue reference.offset')
  return reference
}

/** Resolve a cue reference to line seconds. A negative offset is allowed only when the final time stays nonnegative. */
export function cueTime(reference, cues) {
  validateCueReference(reference)
  object(cues, 'Resolved cues')
  if (!own(cues, reference.cue)) throw new Error(`Unknown cue "${reference.cue}"`)
  const at = seconds(cues[reference.cue], `Cue "${reference.cue}"`, true)
  return seconds(at + offset(reference), `Cue "${reference.cue}" reference time`, true)
}
