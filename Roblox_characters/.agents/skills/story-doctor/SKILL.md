---
name: story-doctor
description: Audit, tighten, and rewrite "In This Town" 3D animated short scripts before production—eliminating plot holes, contradictory rules, vague dialogue, and flat standing scenes. Enforces real cause-and-effect stakes, plant-and-payoff clues, spoken-verb physical interactions with detailed props, and rich environment dressing checks. Use whenever drafting, fixing, critiquing, or upgrading a story script for a Roblox-style short.
---

# Story Doctor — Tight Scripts & Meaningful 3D Interactions

Use this checklist **before** building sets, generating TTS audio, or rendering any video.

## 1. Zero-Plot-Hole Logic Audit (Run Line by Line)

Check every line and transition for these 5 failure modes:

1. **Rule Consistency:** Does the core rule stay exact from Scene 1 to the twist? (e.g., never say *"the day they disappear"* in Scene 1 and *"the day before they disappear"* in Scene 4).
2. **Spatial Continuity:** Where is the protagonist physically at the end of Scene N vs the start of Scene N+1? (Never say *"when he gets home"* if the previous scene was already inside his bedroom—use *"runs downstairs"* or show the travel shot.)
3. **Human Motivation:** When a parent, friend, or townsperson acts strangely, does their action have a **grounded reason**? (e.g., why fold clothes instead of fleeing? Because *"Midnight's the deal"*—they're obligated to return him.)
4. **Plant → Payoff Lock:** Every weird clue planted early MUST directly explain the twist. Never drop a spooky-sounding line that doesn't connect to the visual evidence.
   - Example: Photos from 1998, 2006, 2015 showing the same boy **must** connect directly to the Librarian's reveal (*"You never turned eleven. We just lend you out."*).
5. **Audio–Visual Truth:** Never narrate something that contradicts what is currently visible on screen (e.g., don't say *"nobody is inside the library"* while showing Noah standing there—say *"By the last candle… nobody's left inside. Not even him"* and cut to black).

## 2. Meaningful Environment Interaction Checklist

Every scene MUST contain **at least 2 real physical interactions** between characters and props—zero standing-and-staring filler:

- **Use real articulated verbs:** `grab`, `flip`, `open`, `push`, `drop`, `point`, `slide`, `reach`, `recoil`, `lean`, `turn`, `carry`.
- **Animate the prop alongside the limb:**
  - Reaching for a flyer/calendar → **rotate/flip the paper geometry**.
  - Dropping a shirt → **release from hand height with gravity/bounce** while hands rise to face.
  - Entering a room → **descend visible stairs** or **push hinged double doors open** with both hands.
  - Reading newspapers → **turn/flip an angled page sheet** across the stack.
  - Examining photos → **slide hand/point across each frame** synced to narrator years.
  - Being grabbed → **attacker arm touches shoulder + victim torso flinches/recoils**.

## 3. High-Detail Environment Standard

Before approving any scene plan, confirm every location has **lived-in storytelling dressing**:

- **Exteriors:** Multi-stop sky dome, clouds, rolling hills, detailed clapboard houses (foundations, corner trim, mullions, lit dusk windows, chimneys, porches, sconces, railings), picket fences, flowering bushes, organic trees, streetlamps, mailboxes, parked cars, hydrants/bins/bicycles, fairy/string lights, stepping stones.
- **Interiors:** Striped/wainscot wallpaper, plank floors, layered rugs, **functional architectural links** (staircases, doors, windows w/ curtains & moon/sky), wall art/posters/clocks/corkboards, potted plants, practical lamps (banker lamp, candlestick, floor lamp, chandelier), subtle drifting dust motes, and balanced warm+cool fill lights so faces never clip half-black.

## 4. Voice & Pacing Bar

- **Teen storyteller voice:** Short punchy sentences (`4–9` words), natural contractions (`isn't`, `won't`, `didn't`), rising dread, zero Disney-moral filler.
- **Every dialogue line must earn its breath:** Characters speak only when it reveals motive, raises stakes, or snaps the twist shut.
- **One rewatchable Easter egg** planted in Scene 1 that hits differently after the ending.
- **Script-first gate:** Present the diagnostic audit + tightened script + interaction table to the user before touching production files when pitching a brand-new episode.

## 5. Universal Story-Development Workflow (Phases 1–7 — Mandatory for Every New Story)

For **every** brand-new episode, complete Phases 1–7 **before** writing 3D/Blender/Remotion/audio code:

1. **Story Development:** Intriguing title, unique central premise, unusual town rule/secret, relatable protagonist, clear objective/conflict, escalating discoveries, major revelation, unexpected earned twist/cliffhanger.
2. **Narrative Structure (`60–90s` target):** Timed breakdown across **Hook → Introduction → Mystery Establishment → Conflict → Escalation → Major Revelation → Final Twist**.
3. **Character Bible:** Name, age, physical appearance, hair, exact clothing & hex colors, proportions, personality, required facial expressions (from the 15-state intensity library), voice profile, required animation states.
4. **Scene-by-Scene Production Blueprint:** Scene number, title, duration, environment, characters present (start pos/facing/emotion/intensity/eye target), timed `actionTimeline` (anticipation → main action → reaction → follow-through → recovery), dialogue (delivery, lip-sync, listener & reaction), narration (relationship to visuals), camera (shot type, position, target, movement, FOV, focus target, transition), lighting (key/fill/rim/color temp/changes), props, SFX, music, ambience, and continuity carried forward.
5. **Exact Animation Spec:** Never write vague lines like *"looks scared."* Specify exact body, head, arm/hand, footwork, expression intensity shift, object interaction, timing, and start/end positions.
6. **Production Asset List:** Reusable character models/rigs, environments, furniture, hero props, textures, materials, animation clips, and audio assets.
7. **Dual Final Deliverables:**
   - **A. Story Document (`stories/epXX_story_document.md`)** — narration & dialogue only, zero technical instructions.
   - **B. Animation Blueprint (`stories/epXX_animation_blueprint.json`)** — complete validated structured JSON detailed enough that another agent can build the video without inventing missing story details.

## 6. Three-Layer Storytelling & 15-Expression Intensity System

- **Visual Storytelling + Dialogue + Narration** must complement—never contradict or redundantly repeat—each other.
- **15 reusable expression states (with mild/medium/extreme intensities & smooth transitions):** `neutral`, `happiness`, `excitement`, `curiosity`, `confusion`, `suspicion`, `fear`, `shock`, `sadness`, `anger`, `frustration`, `disgust`, `nervousness`, `relief`, `determination`.
- **10-point Scene QC Gate:** (1) Understandable? (2) Action matches narration? (3) Dialogue fits the exact moment? (4) Appropriate expression intensity? (5) Correct eye/look targets? (6) Believable body language? (7) Purposeful camera? (8) Mood-driven 3-point lighting? (9) Zero continuity errors? (10) Clean connection to next scene?
