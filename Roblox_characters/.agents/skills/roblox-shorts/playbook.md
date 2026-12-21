# The playbook (how the most-viewed shorts in this look are directed)

**Current scope — 2026-12-08:** Follow [the current direction](production-handoff/CURRENT-DIRECTION.md). Original storytelling from the current brief is the default. The new Instagram references set animation and editing quality targets. The older comedy, town and series patterns here are optional craft examples; choose a story's opening, structure and ending freely. Preserve supplied scripts, approved casting, contact, acting, continuity and requested reviews.

Measured shot by shot on the 15 most-viewed shorts of the biggest channel in this look (16–42 million views each).
Read this for directing craft before planning shots (SKILL.md step 5). Recorded rates, gag counts, place changes and endings describe those examples. Keep narration slightly slower and clearer, with breathing room, rather than matching their word rates. Study the techniques and write original stories, jokes and lines.

Actual field, timing, framing and place/history validation remain separate from these creative examples. See [the existing engine limits](template/DIRECTING.md#existing-planner-and-validator-limits); keep physical and readability checks active and report narrative-policy mismatches.

## 1. The three things every shot needs
1. **Something is happening.** A person does the thing the words say (walks off, points, grabs, falls, hides, hands
   something over), or a thing appears, breaks, flies or changes. "Someone stands and talks" is not a shot.
2. **One clear picture.** One main person or thing, big enough to read on a phone, the face toward the camera.
3. **A reason for this framing** (section 3). If you can't say why this shot is a close-up, it isn't one.

## 2. Pace: recorded examples and current delivery

- The old comedy sample cuts about once a second: one clause (about 4 words) per shot, or 2–3 shots in a 3-second line. Plan cuts around the current story's visible action and spoken cues.
- Recorded payoff holds run 1.2–2.7 s. Let important actions, emotions, signs and reveals hold long enough to read.
- A list of three ("First… Then… Next…") can give each item its own shot. Lists and progressively tighter framing are optional.
- The old comedy sample adds a gag every 2–3 seconds. Earlier corpus observations span 3.8–5 words a second, including the former 240–270 words-a-minute starting range. These are historical observations; audition the current voice for a slightly slower, clear delivery.
- Give ideas and actions breathing room, including a deliberate pause over 0.15 s when useful. The tower and nested-town references do not establish a universal pause limit; read `reference-quality.md` for their evidence and review limits.
- Pace-check thresholds are validation limits, not script starting targets. Audition speed changes within the selected provider's supported range and read the effective speed; a clamped request adds no extra acceleration.

## 3. The line decides the face, the pose and the framing
| The line | Face | Pose | Framing |
|---|---|---|---|
| Setup, plotting, "watch this" | `smirk` or `cool` | arms crossed, or a hand behind the head | medium |
| The narrator's comeback ("I said, 'Bro…'") | `cool`, `smirk` or `neutral` (deadpan) | ONE arm straight out at the target | medium; on the punch word cut to an insert that proves the joke |
| Someone sees the impossible | `oh` or `stare` | still, or arms flung up in a V | their own reaction shot, 0.5–1 s |
| Shock, the big reveal | `shock` or `scream` | arms flung up and out | close-up (`face`) |
| Anger, a threat | `angry`, `mad` or `teeth` | an arm thrust at the camera, walking at the lens | low angle, closer as the anger climbs |
| A crowd panics | everyone `scream` | hands on head | wide |
| A lie, caught, scared | `sweat` or `worried` | stiff | close |
| Defeat ("went silent", "the smile dropped") | `sad` or `frown` | arms down | close-up, slow push |
| Love, sweet | `love` or `cute` | hands together | hearts rising (`d.burst('sparkle')`) |
| A win, joy | `happy` or `grin` | arms up | medium |
| Being cool, a flex | `cool` | arms crossed | low angle |

- **One face per line**, changed on the cut or on the word that causes it. Almost never `neutral`.
- **One gesture per line**, on the stressed word (an arm out, a point, a raise), then hold it. No constant waving.
- Poses are big and snap in: arms at 90–150°, reached in 0.2 s, then held.

## 4. Optional comedy role patterns

These acting patterns describe the sampled comedy. Choose each performer's behavior from the current character and beat; preserve their approved design and physical continuity.

- **The power character** (a silent dad, the strong one): barely moves. A stare, a still body, one snap action. The
  world reacts around them. Film them from a low angle.
- **The one who is wrong** (bully, braggart): climbs a ladder, one step per appearance: `frown` → `teeth` → `shout` →
  `scream` → `sweat` → `cry`. The camera gets closer each step.
- **The narrator / hero**: wins calm. Smug or deadpan, almost never yells.
- **Bystanders**: frozen with wide eyes (`oh`). A scared crowd shares one face. They get 0.5–1 s reaction shots.
- **The listener** a line hits gets their own reaction shot right after it.

## 5. Places

- The sampled comedy changes place every 2–4 lines (the kitchen, the bus stop, the principal's office, the roof). Choose locations and changes that serve the current story, then check the actual engine profile's place limits. Establish the geography of a new location.
- Dress places with relevant props and appropriate background life. The recorded 2–6 posed extras are an example, not a cast requirement.
- Returning to the first place can make a loop when the story benefits from it.
- Make different locations distinguishable while preserving the identity of a location revisited later.

## 6. Things carry the story
- "X happened to an object" → an insert shot of the object alone, 0.6–1.5 s (`d.allowEmpty()`).
- The punch word of a comeback → a literal insert that proves it (`d.insert('clock' | 'phone' | 'note' | 'sign')`).
- A silent character "speaks" with a held sign. Phone calls, test papers and name tags are cards.
- Every thing a line names is in the picture when it is named.

## 7. Effects come from the words, only when the words call for them
| Words | Effect |
|---|---|
| something appears or transforms | `d.appear` / `d.vanish` (a cloud, then it is there) |
| hit, slap, crash, "Boom!" | `d.knock` + `d.shake` (dust and debris come by themselves) |
| jumped, fell, flew | `d.jump` / `d.fall` (a real arc, dust on landing) |
| ran, chased, walked off | `d.walkTo` / `d.walk` (the body really goes there) |
| music, singing | `d.burst('notes')` |
| magic, love, a compliment | `d.burst('sparkle')` |
| a party, a win | `d.burst('confetti')` |
| drove, braked | `d.drive` |
No effect on a line that doesn't have an event.

## 8. Optional family-comedy recipe

Use individual devices when they fit the brief; the counts, roast, sound lines and ending here are optional.

1. **Premise in the first second**: the title, restated. "My brother can't feel pain."
2. **Two or three quick proofs**: [ordinary action] → [the object suffers instead].
3. **Three to six encounters that escalate** (by scale, by authority, or by count): setup → the premise hits → a
   reaction → the narrator's one-line roast.
4. **Sound lines** on impacts, one word each: "Crack!" "Boom!"
5. **A possible twist**: the premise used one last time, or the strongest one loses to something ordinary. Use it as the ending when that serves the story.
The recorded examples have about half their words in quoted speech and sentences of 3–10 words.

## 9. Before you call a shot plan done, check it against this
- Does every shot answer "what is happening?" with a verb that can be seen?
- Does each location change serve the story and make its geography clear?
- Does the framing show the intended action or emotion and meet the engine's readability checks?
- When a list is used, is each important item clear?
- Do important actions, reactions and the chosen ending have enough time and visual evidence to read?
- Could someone follow the story with the sound off?

## 10. Optional long-video and series example

Measured on a 70-second "In this town" story (59 shots, a 7-place mystery that ends on "Part 2"). Its counts, timing and series cards are optional examples:
- **The pace never sags in the middle:** about 10 cuts every 10 seconds from the first second to about 50 s.
- **A new place about every 10 seconds** (street, track, wedding hall, laundromat, alley, tunnel, back to the track).
- **The ending slows down on purpose:** the last 15–20 s have fewer, longer shots, and the reveal is held 5–10 s.
- **Optional series hook:** a title card for the first 2–3 s (`d.title('THE FINISH LINE', 'PART 1')`) and an end card in the
  last 1.5 s (`d.end('PART 2', "FOLLOW SO YOU DON'T MISS IT")`). Put `"title"`, `"part"` and `"next"` in story.json and
  the scene generator adds them.
- **Cards carry facts:** a name tag when someone is introduced (`d.tag(c, 'MRS. PIKE', 'since 1994')`, or `"tag":
  "MRS. PIKE | since 1994"` on the cast entry), glowing labels for times and counts (`d.label('EVERY NIGHT AT',
  '11:58')`, `d.label('PILES', '212')`), and an insert of the thing that proves the story (a plaque, a number).
- **Lit night is fine for a mystery:** streetlights, warm windows, a sunset. Never a flat dark picture.

## 11. Characters that look real

- Follow the current brief's casting and supplied sheets. Preserve each approved hairstyle, outfit, palette, accessories, proportions and face identity. The sampled channel's pale skin, solid-colour clothes and accessories are observations, not directions to copy its cast or redesign the user's cast. Existing presets (`kid`, `grandma`, `teacher`, `bully`, `janitor`...) and `wear` remain available when appropriate.
- The mysterious lead gets one strange detail everyone notices (pale skin, no shadow, a red cap) and keeps it in every shot.
- Crowds: 10–20 extras in a line or on a street (`someone(seed)`), frozen in poses, for "everyone in town" lines.

## 12. The OG channel's method (measured on 4 of its videos, 0.9–3.3 million views)

Historical examples: the recurring family, premise pattern, lists, roast, question ending and timing below are optional. Keep the current narration and casting instructions.

**Script**
- Line 1 is the whole premise, said like a fact: "Everyone knows my dad, the biggest man in the world." / "A Karen moved in behind our house."
- A cast that comes back every video, each with one fixed habit: the giant silent dad who only holds up signs, the mom
  with the slipper everyone fears, the deadpan narrator kid ("I said, 'Ma'am, it's a house, not a chair.'").
- The sign IS the joke: the line says "Dad held up a sign." and the next shot is the sign ("WHO EATS 5?", "OKAY", "THE END").
- Lists of three that escalate, one shot each: "Behind his ear, under his chin, in his shoe. Nothing." "His sandwich. Then
  his tray. Then the whole lunch tank."
- An authority (teacher, Karen, gangster) pushes, the narrator answers in one calm line, the consequence goes absurd and
  physical (Dad carries the house to the beach; Dad goes to school and sits on the floor).
- The ending pays off the premise once more, then a "Comment …" question (yes/no, "part two", "robot").
- Sentences of 2–8 words, about 4 words a second, no line longer than one breath.

**Scene planning**
- The story travels: a new place every 5–8 s (yard → doorstep → road → beach → living room → bathroom → night).
- Conversations are shot over the listener's shoulder (`ots`), reactions get their own 0.5 s shot.
- Props and signs carry the facts on screen: a whiteboard sum, a calculator, a clock, a thought bubble, a battery icon.
- Rooms are full: classmates at desks, people in the hall, extras frozen in reactions.

**Camera** (all four videos measured with feature tracking)
- One cut every 0.8–1.0 s, and it stays there: the 5-minute video averages 0.9–1.2 s in every 30 s, longest shot 2.7 s.
- Nearly every shot moves: zoom in ~4–6 % (about 1 in 10 punches in 15 %+, 1 in 10 pulls out), a small pan whose
  direction flips between shots, roll of 2–9° on about a third of shots. Smooth, never shaky. The engine does this by itself.

**Look**: bright clean daylight, white furniture, lilac / white / blue walls, checker or tiled floors, sharp everywhere.

## 12. The OG channel (measured on four of its videos, 1-3 million views each)

Historical examples: use the craft that helps the current story. Its family, structure, place cadence, twist, cliffhanger and comment ending are optional.

**Camera (the engine does this by itself, keep it):** almost every shot creeps in 3-10 % and eases out, about one in ten
punches in hard on the payoff, one in ten pulls out; a third of the shots sit on a slight Dutch tilt; pans are small and
flip direction. `d.noDrift()` only for a deliberate locked shot.
**Angles:** every conversation gets over-the-shoulder shots (`"frame": "ots"`, `who: [speaker, listener]`), the power
character a low angle, papers and screens a top-down or an insert, reactions a close-up.
**Scene planning:** the story travels, a new place every 5-8 s (the line says where: the hallway, the classroom, the
corner, the cafeteria). Every place is full: extras, the props the line names, a sign that names the place.
**Script shape:**
- Line 1 restates the title as the premise ("My brother can't feel pain, so now everyone thinks he's a robot.").
- Recurring characters with fixed traits (the silent giant who only answers with held signs, the tiny mum everyone fears,
  the brother who eats anything). For a requested recurring cast, preserve its established traits and approved designs.
- Literal absurd logic: take a question or a rule literally and push it to the extreme, one step per line.
- Dialogue: "I said, 'Ma'am, ...'" / "She said, '...'" / "Dad held up a sign. [the sign's words]".
- Lists of three that escalate; one-word sound lines.
- A twist that flips the premise, then a comment line that asks something ("Comment ... if ...", "Does he deserve this?").
**Recorded long videos (3-5 min):** 26-34 shots in every 30 s, none over 2.7 s. Optional shape: a 10-second hook
(who the hero is + a mystery) → a frame story in the present → a flashback where the hero is the opposite of now → meets
the goal, fails once → stakes rise → a montage with counts (day 1, day 10, day 100) → return and win with a callback →
a new obstacle that escalates by days or places → the ending back in the present → a cliffhanger and "Comment part two".
Callbacks (the same sign, the same prop) tie it together.
