# Directing a v3.8 story (agent guide)

**Current scope — 2026-12-08:** Follow [the current direction](../production-handoff/CURRENT-DIRECTION.md). Original storytelling from the current brief is the default. The new Instagram references set animation and editing quality targets; earlier plot shapes, ironic reversals, repeated devices, town openings, callbacks and comment endings are optional creative choices. Study reference craft and keep stories original. Preserve supplied scripts, approved casting, visible contact/release/catch, acting, continuity and requested reviews.

Keep narration slightly slower and clearer, with breathing room for ideas and physical actions. Historical word rates, shot counts and place cadences are examples. The structured fields and existing engineering checks below still apply; this instruction update changes no code.

You direct; the engine builds and executes. Put `"directed": true` in story.json and the engine stops reading meaning out
of the words: what you see is only what the structured fields say. The engine still owns every physical rule
(collisions, seating, z-fighting, no popping, camera speed and angles, people never inside each other, the readability
gate) and tells you when the plan breaks one. You never measure or tune; you read its reports and change the plan.

## The loop (chunk by chunk, redo any part)
1. **Ask for the world.** `cast` (name, why, outfit, acting.style) and `places` (name, build, and optionally
   `"pieces": ["fridge", "stove", "sink", "counter"]` with `"only": true` for just those, no random extras).
2. **See what was built.** `node plan-scene.mjs story --force` then `node render.mjs world` writes `world.txt` /
   `world.json`: per place a top-down map (back wall at the top, camera side at the bottom), every piece id
   (`chair#2` = the second chair) and every mark with its [x, z]. Pieces you asked for that did not fit are listed as missing.
3. **Direct a chunk of lines** (`beats`): blocking, shots, faces, acts, things. Run `node plan-scene.mjs story --force`.
   What cannot be drawn is refused; everything else comes back as director's notes, all at once, with the fix for each.
4. **Read `ledger.txt`**: after every line, who is where (pose, mark, facing) and every thing (HELD by, on the table,
   GONE). Direct the next chunk from it. Nothing changes unless a shot says so.
5. **Check**: `node render.mjs stills` (or `stills <seconds>` for one shot). Any `ISSUE` / `CLIP` line names the line and
   what a viewer would not understand. Change that shot only; then `node render.mjs video`.

**Frame rate:** keep `"fps": 30` in story.json (the channel's look). 60 doubles the render time (a cheap laptop takes twice as long)
and plays heavy; use it only if the owner asks.

**Focused review:** follow `production-speed.md` in the shared skill for the two-hour active-work target. Test the hardest interaction early; fix actual failures together and review affected lines. Current still previews are cached instead of deleting the whole stills folder. Use `node render.mjs stills --lines 2,5-7` for the selected planned frames, or add explicit timestamps (for example `node render.mjs stills 13.2,14.1,15.0 --lines 5`) for before/contact/after checks. Use `--fresh` only for an intentional redraw. The board labels stale/missing rows pending; a partial board is not a complete visual review. Do one complete review after the focused fixes. Check `out/performance-last.json` for command stage times; these do not measure time spent authoring between runs. Keep encoded motion and mixed-audio review.

## Per line
```json
{ "line": "Dinner. Mom sat right next to him.", "place": "the kitchen",
  "blocking": { "dad": { "at": "dining:a", "pose": "sit" }, "mom": { "at": "dining:b", "pose": "sit", "facing": "dad" } },
  "shots": [ ... ] }
```
- **marks** (`at`): `center`, `[x, z]`, `<piece>` (in front of it), `<piece>:front|back|left|right`, tables
  `<table>:a|b|c|d` (a chair is brought, facing the table), `sofa|bed|bench:1|2|3`, `<piece>#n` for the n-th one.
- **pose**: `stand` | `sit` | `lie`. **facing**: a name, a piece, `"camera"`, or degrees in the place's own frame
  (`0` = toward the camera side, `180` = away from it: the back wall in a room, the building on a street that looks at the
  building, the road on a street that looks at the road; `90` / `-90` = along it). Prefer leaving it out: see smart facing.
- **Smart facing (leave `facing` out, or `"camera"`, and the engine decides):** in a shot where someone talks (`talk`),
  the talker and the one they talk to turn three-quarters to each other (faces still to the camera, like actors on a set);
  an act's `"look": "<name>"` does the same; two people together turn a little toward each other. After a walk, someone
  who stops at a door faces the door (going in, knocking) and anyone else keeps facing the way they walked. A facing you
  give always wins; give one only when you want something else.
- Blocking carries from line to line within a place (the ledger). A shot's own `blocking` moves people from that shot on.

## Per shot (every field is required unless marked optional)
```json
{ "on": "gone", "who": ["dad"], "subject": "dad", "camera": "right", "frame": "medium",
  "face": { "dad": "grin" },
  "act": { "dad": [{ "on": 0, "pose": "hold_up", "ease": "cut" }] },
  "has": [{ "thing": "bowl", "hold": true }, { "thing": "stew", "gone": true }],
  "move": { "mom": "leave" }, "sfx": "pop" }
```
- `on`: the word the cut lands on (0 for the line's start).
- `subject`: who the shot is about (their face is gated: toward the camera, big enough, nothing in front of it).
- `camera`: front | left | right | profile-left | profile-right | low | top | wide | two | over (with `"over": "<name>"`).
  `frame`: face | medium | wide.
- `face`: one emotion per person on screen (from their own face identity; big moments use the strongest faces).
- `act` (optional): poses, loops, look and ease per word (anim.js GESTURES/LOOPS).
- `has` (optional): things. `hold: true` in the hands, `at: "table"` on their table, `gone: true` removed for good,
  `owner: "<name>"` hands it over. **One held thing per person**: say what happens to the old one first.
  A thing the shot names must be in the picture (gated).
- `move` (optional): `{ "to": <mark>, "speed": "sneak|walk|hurry|run", "pose": "stand|sit", "facing": ..., "after": s }`
  walks them there in this shot on a path around the furniture (and sits when they arrive); or `leave`, `run off`,
  `faint`, `trip`, `hide`, `{ "approach": "<name>" }`. The ledger has them at the new mark from then on.
- `sfx` (optional): only the sounds you ask for.
- `does`: optional note for humans (directed mode doesn't read it; `see` is the sentence that matters).
- `has` entries take `"size": 0.6` to scale a held prop (a big gold star covering a face).
- Beats need no `style` or `scene`: the planner fills them in.

## Animation is open: invent what the story needs
Keys (`act`) take any built-in gesture/loop/sequence, raw joint angles, or something you define in story.json:
```json
"gestures":  { "chair_recoil": { "why": "recoils in the seat, shocked", "snap": true, "armL": [110, 45], "armR": [110, 45], "torso": [-14, 0, 0], "tilt": [-10, 0] } },
"loops":     { "tremble": { "ch": "torso", "axis": 2, "amp": 4, "hz": 9, "head": true, "why": "trembling with fear" } },
"sequences": { "sofa_flop": [ { "t": 0, "rise": 2.5, "pose": { "armL": [150, 30], "armR": [150, 30] } }, { "t": 0.3, "rise": 0, "ease": "snap" } ] }
```
- Whole body on any key or step: `rise` (studs up: jumps, floating), `drop` (crouch, kneel), `slide` [right, forward]
  (knocked back, a lunge), `tilt` [forward, side] degrees (falling, leaning), `spin` degrees.
- `reach`: `{ "armR": "<person | thing | piece>" }` aims the hand at it (a slap needs them close: put them within ~3 studs).
- `seq`: plays a sequence from the key's word (built-ins: jump, slap, knocked_back, sneak).
- New definitions are checked (limits: rise 0-14, drop 0-3, slide 12, tilt 95) and saved to the shared library
  `~/.roblox-shorts/library/anim.json`; every later story can use them by name. A name clash with a built-in is refused.
- In directed mode the engine adds no gestures of its own: people without keys hold their style's idle.

## Names you may use
`node lists.mjs` prints every name live from the engine: genres, place builds (`world:<kind>`, `building:<type>:<room>`,
`city:<type>`), room kinds, faces, acting styles, roles, personalities, gestures / loops / sequences (with the shared
library), sound effects, hairs, outfits. `node lists.mjs faces` prints one list. Check names there, not by guessing.

## Genre (story.json `"genre"`)

The supported engine profiles are `comedy`, `horror`, `heartfelt`, `action` (sports, races, fights),
`adventure` (space, fantasy, other worlds), and `heist` (`node lists.mjs genres`; `genre.mjs`). Choose the accurate
profile for the current story. These keys select timing and validation behavior; they leave narrative shapes open.
Horror and heartfelt hold shots and faces longer; action cuts faster; some profiles allow one venue.

The profiles also contain older `premise`, `beats` and `ending` advice. The current open narrative direction takes
priority over that creative prose. Existing code still falls back to the comedy profile when no valid genre is
selected; the legacy `kind: "own"` also maps to comedy. Use accurate metadata and report mismatches rather than
choosing a false genre to silence a note.

## Existing planner and validator limits

These are current implementation constraints, separate from optional story recipes:

- **Structure:** every beat needs a real `place` and nonempty `shots`; named performers must exist in `cast` and
  have a `why`. Missing positions, subjects, cameras or invalid structured values can be hard planning errors.
  Keep all supported fields and their meanings below.
- **Board fields:** in directed mode, `plan-scene.mjs` reports a missing or shorter-than-four-word `see`, missing
  `how`, unsupported picture types and pictures that fail to show the board. These are director's notes in normal
  mode and become errors under `--strict`. Write meaningful `see` and supported `how` for every line.
- **Premise:** `story.premise` records the central idea in `storyboard.txt` when present. The current planner has
  no dedicated missing-premise check. Keep this useful planning field without forcing a rule or reversal into it.
- **Device:** for directed stories of six or more beats, `plan-scene.mjs` notes a missing `story.device`, or a named
  device found in fewer than three lines. Identify a genuine recurring thing or gesture when the story uses one.
  This legacy engineering expectation becomes an error under `--strict`; its wording also recommends escalation
  and a final callback, but the occurrence check does not verify those. A story without such a device remains a
  valid creative choice. Report the mismatch rather than adding fictitious metadata or forced repeated beats.
- **Ending:** for six or more beats in comedy, action, adventure and heist profiles, the planner still notes a final
  line without a question mark or a leading `comment`, `like` or `follow`. `--strict` promotes that note to an error.
  The current direction leaves the ending open; report this legacy mismatch and preserve the chosen story ending.
- **Timing and framing:** the planner fits shots against actual voice timings, a resolved taste/profile shot
  interval and a cut gap (default 0.6 s). Later cuts also need at least 0.5 s before the line ends. `plan-check.mjs`
  checks duration-based shot counts, supported frames, framing mix and location establishment; its shot-count
  target is capped by a beat's `holds`. It expects the opening frame to be wide or medium, and a wide when arriving
  at a new place (a thing insert may precede it). These checks do not require a town or particular opening words.
- **Places and pace:** `plan-check.mjs`, `places-check.mjs` and `render.mjs` still validate real places, their
  coverage, differences and recent history, plus profile-dependent place counts, shot lengths and speech rate.
  Some profiles allow one venue; others expect multiple places according to duration. Planner and renderer checks
  differ, so inspect the actual reports. Recorded preferences such as a new place every 2–4 lines add no universal
  quota. A pace note's old WPM suggestion does not override the slower, clearer narration preference.

Normal mode reports many issues as notes; `--strict` promotes planner notes and the renderer's applicable findings
to refusals. The narrative exceptions above do not certify a shot or suppress any checks. Keep collision, frame,
seating, contact, continuity and readability checks active, fix physical/readability failures, and report unresolved
legacy narrative blockers. Do not alter metadata or disable checks merely to pass them. Review stills, moving
footage and final audio separately; a passing check alone does not establish production quality.

## Storyboard first (before any shot)
A viewer once said of these videos: "animation is good but I don't understand anything". The cure is to plan pictures
before words are cut into shots, the way the reference shorts do (11 measured: research/directing-*.md).

**Order of decisions** (each one before the next):
1. **Premise** (`"premise"`): record the current story's central idea, situation, goal or conflict. Plan visible
   evidence for its important moments with the available places, props, models and actions. Show a key event even
   when it happened elsewhere; use appropriate coverage rather than changing a supplied story to fit an old recipe.
2. **Device** (`"device"`: a short name that also appears in the shots, e.g. `"hand_up"`, `"trophy"`): when the story
   uses a recurring gesture, prop, sign or counter, identify it truthfully. Choose recurrence and callbacks for the
   story. See the known six-beat device-note limitation above when no recurring device fits.
3. **Beats**: plan the visible changes, decisions, interactions and consequences the current story needs, in spoken
   order. Choose a clear opening, development and ending; a reversal, three-step escalation, callback or CTA is optional.
4. **Places**: choose locations from the story and establish their geography. The old 2–4-place hub pattern is an
   example; check the actual profile and place-validation reports separately.
5. **The board**: for EVERY line write, before its shots:
   - `"see"`: one plain sentence of what a viewer with the sound OFF sees (who, doing what, with what, where).
   - `"how"`: the picture type(s) that show it:

| type | what the references do |
|---|---|
| `establish` | a wide or two-shot landing on the place word (signs can label the place) |
| `action` | the subject does the verb; the pose snaps on the stressed word |
| `cause` + `result` | show the cause and its result in separate shots; show physical contact, release and the receiver's catch when the action needs them, with a stable grip and clear ownership through the transfer |
| `reaction` | a separate close-up with a new face, held 0.8-1.5 s |
| `insert` | a close shot of a thing: the clock on a time jump, a window, the prop itself |
| `metaphor` | a one-shot visual gag that shows an idea (a CCTV camera on the snitch's head) |
| `sign` | words in the world: a held sign, a speech bubble, a counter ticking up |
| `whole` | "everyone / the whole class": the longest wide (1.5-2 s) |
| `empty` | alone: an emptied set, shot wider |
| `plant` / `payoff` | an object shown early returns later (a callback reuses the same camera) |
| `hold` | one long held picture for the line (dread, grief, the whole big play): one shot, `"holds": 1` |
| `scare` | after a held calm, a sudden cut to the threat or the scream face |
| `reveal` | the thing or person appears for the first time, framed whole (a wide or an insert) |
| `pov` | what someone sees, over their shoulder (camera `"over"`, `"over": "<who looks>"`) |
| `sightline` | who sees whom: both in one shot, one looking, one turned away (heists, hide and seek) |
| `chase` | someone runs after or away from someone (a move at `"run"` speed) |

```json
{ "line": "Mom gave him a medal. For crying.", "place": "the living room",
  "see": "Mom hangs a gold medal on Leo while he cries, then he stops and admires it",
  "how": ["cause", "result", "reaction"], "shots": [ ... ] }
```
6. **Cut for clear action and spoken cues** (the older sample measured 6 viral shorts, `research/directing-*.md`):
   - **One clear action per shot.** The recorded sample uses about 1 s or 3–5 spoken words per shot. Plan enough
     time for the current action, reaction and physical contact, then inspect the actual shot-fit report. "A Karen in a giant
     truck cut right in front of her and took the spot" is three shots: the truck from below, the truck swerving in from
     above, the truck parked in the spot.
   - **Whoever (or whatever) does the action is the subject of that shot.** Half the reference shots have no face: the
     truck, the blinker, the clock, the line of carts. "A red sports car zooms past": a shot of the car zooming
     (`"subject": "red car"`, `"who": []` or the kid tiny at the edge), THEN the kid's reaction close-up. Never a face shot
     with the action happening somewhere behind.
   - **Every new place opens on a map:** a wide (or camera `"top"`) where you can see where everyone and everything is,
     before any close shot.
   - **Time and stakes are objects you film:** a clock insert, a counter, a sign, the prop, each with its own shot.
   - **Act, then react:** the event shot, then a separate reaction close-up (new face), never both in one shot.
   - **Persistent state:** what was broken, dropped or squashed stays that way in every later shot.
   - **People in the way:** walking and running routes go round other people (never through a body), so "he weaves
     through the crowd" works; leave a gap between them for the route. A crowd blocking someone is filmed from that
     person's eye level (camera "front"/"low" on him, the wall of people filling the frame behind or in front), never only
     from high above where everyone is tiny.
   - **Camera "top" is a map, never an action.** Use it to show where a place's people and things are; any shot where
     someone runs, spins, dodges or does the verb is filmed at eye level (front / left / right, frame wide or medium).
   plan-scene prints `STORYBOARD` advice where a line has too few shots for its words, or names a thing doing something
   without giving it its own shot.
7. **Then the shots** film exactly the board. plan-scene writes `storyboard.txt` (every line, its picture and types) and
   notes where the shots don't contain what the board says.
8. **Sound-off review**: `node render.mjs stills` writes `stills/board.html`: every frame above its line and its `see`.
   Look at each frame alone: would someone who never read the script say that sentence? If not, re-direct that line.

## Read the notes and fix the actual issue

The planner refuses structural or unsupported directions and reports many storyboard, say-it-show-it, expression,
timing and prop findings as DIRECTOR'S NOTES in normal mode. The renderer reports applicable findings, including
frame problems, in its output and `out/problems.txt`; normal-mode completion is not a quality certificate.
`--strict` promotes planner notes and applicable render findings to refusals. Keep the checks active and review
their actual reports. Preserve the current narrative policy when reporting the known device/ending mismatches;
physical contact, collisions, seating, framing and readability still need correction and motion review.

## Say it, show it (the rule viewers judge us by)
A viewer who never read the script must understand every shot. What the voice says, the picture shows, in that line:
- Pick a premise whose every beat can be filmed with what exists (places, props, models, actions). An event that
  happens elsewhere (a race, a party, a test) is shown: a quick flashback shot where it happens, a thought bubble, or a
  sign. Never only told.
- Every thing a line names is on screen in that line (in a shot's `has`, or furniture someone is blocked at).
- Every visible action a line names is performed on screen (cried: a crying face; clapped: a clap; walked: a walk;
  gave: the hand-over; sat: someone seated; ate: eating).
- The planner notes a line that says but doesn't show, with what to add; `--strict` makes that note an error. `"unseen": ["word"]` on a line skips a word
  on purpose (an idiom, "gave it a speech", or a word a sign already shows).
- Frame the meaning: the subject big and facing us, the thing the line is about in the picture, nothing in front of them.

## Getting the models a scene needs
- Built-in props and the kit models resolve by name in `has`.
- Free models: `node sk.mjs search milk` / `node sk.mjs get <name>` (Shuriken, Roblox-style, ~1,300) and
  `node assets.mjs search chair` / `node assets.mjs get <slug>` (Polyfork, ~3,200). Downloaded into this story only.
  A Shuriken name used in `has` downloads by itself.
- Anything else from shapes: `"make": { "trophy": [ { "shape": "box|ball|stick|cone", "color": "#d4a017", "size": 1 } ] }`.
- Something animated or special (a portal, a clock, a phone screen): `custom/<name>.js` (see custom/clock.js).
- Never edit lib/ or the engine scripts; good models and components get promoted into the template later.
- A blocking mark inside furniture or a wall comes back as a note ("pick another mark"), never a silent move.

## Sound
- **Music is the owner's own track, `audio/bg.mp3`, in every story** (it is used even if story.json doesn't name it).
  Keep `"music": "audio/bg.mp3"`. Do not switch to the generated score (`"music": "score"`) unless the owner asks.
- **Sound effects: only the light per-shot sounds** (`"sfx": "<name>"` on a shot, from `node lists.mjs sfx`), used
  sparingly, the way the approved videos do. Do NOT add the synthesized line-level effects (`"sfx": [...]` on a line,
  `"hit"`): the owner finds them cringe.

### Shared contact cues and continuous action

For a physical event inside a shot, define a cue on the beat instead of placing
the sound on the camera cut. `cues` maps names to seconds from the line start, or
to `{ "on": "word", "nth": 1, "offset": 0 }` using the final recording's word
start. Repeated words require the intended `nth`. Missing words and invalid cue
references are errors. Synthetic timing used in diagnostics is not speech alignment.

Beat-level `act` uses the line clock and continues through that beat's cuts. Its
keys can use `"on": { "cue": "contact", "offset": -0.2 }`. Ordinary numeric and
word keys on a shot retain their existing timing. A shot's `act` replaces the
continuous act for that actor in that shot. These cues do not add numeric shot
cuts or a general motion-time pause.

`impacts` on the beat is a list of named events with `id`, `on`, and `pos` (three
world coordinates). Its optional parts share the same contact time:

- `burst`: `kind` and the existing particle size, color, spread, count, seed,
  life, gravity, and floor settings.
- `ring`: expanding pulse `size`, `dur`, and `color`.
- `trail`: a short approach streak from a fixed world `from`, with `lead`,
  `width`, and `color`. This is a straight streak, not a sampled weapon ribbon.
- `flash`: bounded `dur` (at most 0.2 seconds), `opacity` (at most 0.6), and
  `color`. The flash is drawn before captions.
- `shake`: `strength` and `dur`.
- `sound`: one existing local SFX `name`, optional `gain` in dB and `pitch`.

For example, a beat can define `"cues": { "contact": 2 }` and an impact
`{ "id": "bell-hit", "on": { "cue": "contact" }, "pos": [1,2,3],
"ring": { "size": 4 }, "sound": { "name": "hit", "gain": -4 } }`.
These are authored world positions: calibrate them against the actual contact.
The event remains active through cuts within its beat and reconstructs on a seek;
its tail does not automatically continue into the next beat. Intentional contact
sounds survive nearby incidental sounds, including the usual 0.18-second thinning.
This uses the existing local sound kit, not the synthesized line-level effects.

### Explicit hand grips

A held `has` entry may use `"grip": { "side": "R", "point": [0,0.2,0],
"rotation": [1.5708,0,0] }`. Side is physical `L` or `R`; point is prop-local
before scale and rotation; rotation is radians relative to the real hand socket.
The explicit grip keeps that hand and follows later pose corrections. Its `size`
is local prop scale rather than automatic hand-size fitting. The engine preserves
that calibration when later shots merely name the prop again. It does not shift
the prop away from the hand to clear a face: fix the pose, camera, or scale and
review visibility. Legacy automatic grips and `"grip": "as-built"` remain valid.

Use a planted authored stance for a simple contact test. Verify the actual
before/contact/recoil frames and encoded motion; these controls do not solve
general walking support, reachable IK, or automatic visible handoffs.

## Street places: which way the shot looks (the storyboard decides)
- For each building on a street, the engine reads every line set there (`see`, the line, its things): lines about the
  building (a door, the step, the porch, a window, knocking, going in or out, a `door` command) keep the building behind
  the people; lines about the street (traffic, cars, a bus, crossing, the kerb, a car moving in a shot, a chase) put the
  road behind them. A tie keeps the building. Write the `see` sentences honestly and the right side follows.
- To force it anyway: `"view": "road"` or `"view": "building"` on the place.
- **Crossing lines** (the `see` says cross, the curb, looking both ways / left / right, waiting to cross): leave `facing`
  out and the engine stands them facing the road, filmed side-on, so their face and the road in front of them read as one
  picture. Put them at the kerb (`[x, -1]` on a road-view place). Don't turn people around to get the road in: the view does it.

## One take (no cuts)
- **Automatic:** two or more lines in a row at one place that are one continuous action (someone moves, a story vehicle
  drives, picture type action / chase) with the same main person become one take by themselves (plan-scene prints
  ONE TAKE). `"take": false` on a line keeps it cut.
- Give consecutive lines the same `"take": "<name>"` and they are filmed as one unbroken shot: one camera stays on the
  take's main person (the first line's first subject) and follows the action live, wide, with no cuts and no resets;
  everything the shots say (moves, faces, acts, a car driving past) still happens on cue. Use it for a continuous action
  moment (a crossing, a chase, a near miss), short cuts for the rest.

## Props: built-in first
- Before you `make` a thing, check `node lists.mjs` (and the built-in props): a built-in prop (trash bag, trophy, clock...)
  is designed to read at a glance. Make your own only for what doesn't exist; a home-made common object often reads as
  something else (a white bag read as a snowman). What a character holds is kept in frame in medium and wide shots.

## Doors
- Doors swing by themselves: a door opens as someone walks up to it and shuts after they pass (you never script that).
- To open or shut one for the story, put `"door": { "front": "open", "on": "<word>" }` on the shot (`"close"` to shut it,
  a room name instead of `"front"` for an inside door, `"on"` optional = from the shot's start). It stays that way for the
  rest of the story at that place until another shot changes it. "The door opened": open it on that word and have the
  person walk out (`move`).

## Things that act (pets, creatures, balls, robots)
A thing in `has` can stand and move like a person:
- `"at": [x, z]` or `"at": "<piece>:<side>"` / `"center"`: it stands there on the floor (`"facing": "<name>" | "camera"`).
- `"from": <mark>, "to": <mark>, "speed": "sneak" | "walk" | "run" | "fly"`: it travels in that shot on the route
  planner (around furniture), hopping a little; a custom component gets `moving` and `heading` to animate its legs.
- A ball or any thrown thing: `"speed": "kick" | "throw"` flies straight from `from` to `to` on an arc (`"arc": 5` for
  a higher lob) and lands there; `"roll"` rolls it along the ground, turning as it goes. Name the thing in the shot
  where it moves; in later shots it stays where it landed. Build a ball from shapes (`"make"`) if the built-in one doesn't
  show. Film the whole flight in one wide (the camera keeps both ends in frame).
- A vehicle (a car, van, truck, bus, taxi... model) on a street place (`city:<type>`) always drives on the road: give
  `from`/`to` marks for where along the street it starts and stops; the engine puts it in the lane for its direction
  (right-hand, like the traffic), facing along the street, and that lane's traffic sits the shot out, so nothing drives
  through it. Vehicle speeds are vehicle speeds: `"drive"` (the default: town speed, 20 studs/s), `"fast"` (30), `"run"` (14: brisk), `"walk"` (8: pulling away, parking), `"sneak"` (5: creeping). It pulls away and brakes smoothly by itself. It only leaves the road for a real jump
  (`"arc": 1` or more). Don't use `"fly"` to make a car go straight: it already does.
- One track per vehicle per place: a story vehicle is one thing living in the street, not a prop per shot. Once it
  drives at a place it is in every shot there (listed or not): a drive that is followed by another drive at that place
  stops at its `to` and waits there, the next drive starts from where it really is (plan-scene notes a `from` that
  doesn't match, and a drive that would turn it round), and only its last drive there may drive on and leave. So
  draw the street once: keep one direction, give each drive the previous `to` as its `from`, and stand people where
  it is.
- Getting in and out: a vehicle's name is a mark for people. `"move": { "sam": { "to": "van" } }` walks him to its
  kerb-side door and he gets in (hidden inside from when he arrives; the ledger keeps him in it, so when the van drives
  off he is gone with it). A later move from there climbs out of the door (`"from": "van"` by the ledger, or blocking
  `"from": "van"`). The vehicle must be standing still at that moment (a stopped drive). It waits for whoever gets in.
- Staging a vehicle so it reads (the camera does the rest, from the whole drive): someone watching it leave stands
  BEHIND its start (it drives away from them: the camera looks past them at it); someone it comes to stands PAST its
  end; never stand the person a shot is about inside its drive (it passes right behind them and fills the picture).
  A chase: the vehicle starts a few studs ahead and stays within ~25 (the take keeps it in the picture). Film the person
  with the vehicle, not the vehicle alone. A vehicle that drives off for good needs a `to` 40+ studs away.
- plan-scene times all of it against the voice (the same math as the render) and prints a STORYBOARD note when a drive
  is still moving when someone gets in or out, a chase catches the vehicle or loses it, a person walks to a vehicle too
  slowly, or a vehicle passes right behind the person filmed. Fix those notes before the first render.
- `"hold": "hug"` (both arms, at the chest: hugging a pet), `"hold": "lift"` (over the head), `"hold": "up"` / `true`.
- `"size": 2` (twice as big), `"height": 12` (12 studs tall: a flag as tall as a tower) win over the size caps.
- `"grip": "as-built"` holds it the way it was made (a flashlight pointing ahead) instead of standing flat things up.
- Any thing can be a shot's subject (`"subject": "<thing>"`, `"who": []`).
- For a creature with a face, write a custom component (custom/*.js) with moods; see the battle-test pets.

## Hair
- The engine picks hair that fits who they are (gender, age, role, personality, family) and never one that covers the
  face (each hair in hair/index.json carries its measured `face` share; `coversFace` ones are skipped). A new hair: add
  its file and entry, then run the hair lineup (`scenes/hairs.js`) to measure it.
Outfits that come bald (41 of 102) get a real Roblox hair automatically (girls' and women's styles for girl / mom /
woman outfits or `"gender": "girl"`), never two the same in a video. `"hair": "<id or name>"` picks one (hair/index.json),
`"hair": "bald"` keeps them bald. plan-scene prints `hair: leo = White-Spiky-Hair`.

## Cast: faces that fit who they are
- Each cast member's face identity comes from their **role** (read from the outfit: kid, teen, parent, elder, worker,
  boss, tough, cute, costume, adventurer, star, casual) and an optional one-word **personality** you give them:
  kind, sweet, cheerful, silly, calm, smart, nerdy, sly, sneaky, scheming, grumpy, strict, stern, shy, nervous, cocky,
  smug, lazy, sleepy, bored, tough, mean, villain, brave. The story's seed picks inside that range; no two people share
  eyes. Villain eyes only for a tough or boss role or a sly / villain personality.
  `{ "name": "grandma", "outfit": "...", "role": "elder", "personality": "kind" }` (`role` overrides the outfit's).
- `"face": "<identity>"` pins a face: a recurring character (the narrator in every video) keeps it everywhere.
- plan-scene prints `faces: dad = brow (parent, sly) ...`: check it reads right before you direct.

## Faces stay alive (measured from the references)
- Recorded faces hold 0.4-1.5 s. Direct expressions on the cut or emotional word and give listeners their own reactions.
  The actual unchanged-face threshold follows `genre.mjs`: 2 s for comedy/action, 3 s for adventure/heist and 4.5 s
  for horror/heartfelt. Exceeding it creates a planner note, promoted under `--strict`. Review the expression and
  character's intent rather than changing faces merely to meet the recorded cadence.
- No blinks, no mouth flaps for narration: a narrator on screen during the voice-over keeps their mouth still unless the shot says `"talk"`. `"talk": "<name>"` on a shot makes that person's mouth follow the voice
  (their own quoted words: "honey, is that a spider?"); `"talk": ""` for nobody. Quotes in the line are not needed.

## Shots fit the voice, you decide them
The old examples cut about once a second. Actual shot-fit checks use the current voice timings and resolved
taste/profile interval, with a default 0.6 s cut gap and at least 0.5 s after a later cut before the line ends.
In directed mode, an unsuitable fit creates notes (refusals under `--strict`); the planner does not add, drop or
rewrite the shots. A deliberate one-shot line says `"holds": 1`. That supported field caps the shot-count target;
it does not suppress every duration, pace, framing or physical check. Give actions and clear narration time to read.

## Cameras that read
- Every shot pushes in slowly by itself (the references never hold a dead-still lens), never so far that a listed
  person or a named thing leaves the frame.
- Everything the shot names (people in `who`, things in `has`) is kept whole in the picture: the camera backs off and
  re-centres until it fits.
- A reach, a hand-over, a slap between two people reads from the side: `profile-left|right` (pick the side away from
  walls; a lens pushed out of a wall lands somewhere else and the readability gate will say who blocks whom).
- Everyone in `who` is kept in the picture: the camera backs off until they all fit.

## Time passing (make the jump felt)
- `"time": "morning" | "day" | "noon" | "evening" | "night"` on a line; it carries to later lines until one changes it.
  The engine sets the sky, the sun or moon, the windows, the rooms' lamps (warm and low at night) and the night grade.
- A clock insert on the time word: a shot about a thing (`"subject": "clock"`, `"who": []`) with
  `"has": [{ "thing": "clock", "at": "wall", "from": "8:00", "to": "12:30", "spin": 0.6 }]`. The hands sweep in that
  shot and the clock stays on the wall at the new time. Such an insert may open a new place; the wide comes right after.
- Any thing can be a shot's subject (a letter on the table, the empty bowl): the camera frames it square on.
- `"at": "wall"` hangs a thing on the room's back wall, clear of windows and doors.

## Re-rendering only what changed
- `node render.mjs line <n>`: line n alone as a short clip with its voice (540p, about 20 s), plus any frame problems.
  Use it after each fix to see the shot in motion before the full render.
- `node render.mjs video`: the video is drawn one piece per line. After an edit only the changed lines are re-checked
  and redrawn (about 50 s for a one-line fix); everything else is reused.
- Changes that touch every frame redraw everything: the engine (lib/), the cast, the places and their pieces, place
  blocking, or a new voice recording (later lines shift in time).
