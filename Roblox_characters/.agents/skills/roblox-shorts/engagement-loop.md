# Optional engagement-loop example

**Current scope — 2026-12-08:** Follow [the current direction](production-handoff/CURRENT-DIRECTION.md). Original storytelling from the current brief is the default. The new Instagram references set animation and editing quality targets. This older series recipe is optional; select useful techniques while choosing the story's own opening, characters, structure and ending. A recurring family, rival, three proofs, roast, twist and comment call are all optional.

Keep narration slightly slower and clearer, with breathing room. Preserve supplied scripts, approved casting, visible contact/release/catch, acting, continuity and requested reviews. Study reference craft and write original stories. Actual engine fields and checks are documented in [the directing guide](template/DIRECTING.md#existing-planner-and-validator-limits); the recipe below does not remove them.

How the most-commented shorts in this look are built (studied shot by shot from three of them: 34 s / 36 cuts, 57 s / 51 cuts,
63 s / 65 cuts). Adapt individual devices when useful for a requested series; its story sequence and character identities remain reference material.

Numbers from the channel studied (one recurring hero, his family, a new premise each short): 2.9 M views / 1,200 comments
(44 s, 50 cuts), 4.4 M views / 3,900 comments (31 s, 30 cuts). The short with the most comments ends on an open question.

## One optional loop, in its recorded order

The counts, repeated beats and final comment call below describe this example rather than requirements for a series.

1. **The premise in the first 2 seconds, first person, with the main character on screen.** One sentence that is a rule or
   a claim: "Every time someone says my name, I get stronger." / "Everyone thinks I'm a superhero. I'm not. I'm just lucky."
2. **Tie it to the viewer or to the series at once.** "You keep commenting it. 50,000 times now." (the comments are the
   power) or "Last time, my sister turned a fake hero into a puppy." (a part 8 remembers part 7).
3. **Claim, then proof, about every second.** Each line is followed by its visible result, bigger each time: stretched in
   bed → the house is two floors taller; sat on the couch → it is in the basement. Never a line with nothing new to see.
4. **A rival or an attacker, and the rule of three.** The same beat three times, each bigger: she fires → the cause in a
   close insert (the shoelace) → the result lands on someone else (the robber freezes, his trousers don't) → the crowd
   shouts the wrong conclusion ("He dodged it!") → the hero's deadpan correction ("I didn't dodge it. My shoelace did.").
5. **The deadpan line.** One calm sentence to the loud person, starting with "Ma'am," / "Bro,": "Ma'am, it's a house, not a chair."
6. **The family gag that returns every episode.** Mom's slipper, the baby sister, the silent giant dad. It ends the fight.
7. **A possible ending:** a last twist on the hero (stuck in a tree with a cat), optionally followed by **a comment call that feeds the next part**:
   "Comment my name. Every comment makes me stronger than the fake." / "Comment what my baby sister should learn next."

## Three optional story shapes that use the loop

- **The rule that grows** ("every time X, I get Y"): proof, proof, a rival copies it, it backfires on the rival.
- **Everyone believes the wrong thing** ("everyone thinks my brother is a robot"): three "proofs" that are really something
  silly (he froze for ten minutes: he was thinking about lunch), the adult says "prove it", the biggest proof, then the
  family gag shows the truth ("Okay, robots don't do that").
- **The secret** ("I found my dad's secret room"): three rooms or three finds, each stranger (a room of his signs, a vault
  of bananas, one old photo), the question asked out loud, and an answer that opens a bigger one ("Long story.").

## Optional comment call

One word, tied to the story's open question, said by the hero in the last shot:
"Comment **robot** if you still think he's a robot." · "Comment **skinny** if you want to hear it." · "Comment my name."
A one-word comment is easy to type, the word is the episode's keyword, and the answer promises the next part.

## Optional recurring-cast pattern

One sampled cast uses the same hero every time (black outfit, one look), a silent giant dad who only talks with **hand-held signs** ("OKAY",
"YOU SAW NOTHING", "ME.", "LONG STORY."), a mom whose slipper ends every fight, a baby sister, a bully in a red cap, a
teacher. Each has one trait and one prop. Follow the brief's own relationships and casting requirements; keep approved recurring identities consistent.

A requested series may keep its places: put `"series": "<the series' name>"` in story.json and episodes may use the same school, street or house. Existing `places-check.mjs` history checks still apply to one-offs; report their actual findings rather than imposing this example's place cadence or inventing a series to bypass validation.

## On-screen craft and available fields

- **For a recurring lead, preserve their identity:** a saved character (`node character.mjs save`) can keep the approved design across episodes.
- **Every shot is one visible action from its line** (SKILL.md): knocks, yells, holds up, lifts, peeks, recoils, jumps.
- **When the story calls for a reacting crowd:** a wide can show people reacting together ("Everyone screamed"), with optional `chant bubbles`.
- **Game overlays** (`"has"` on the shot; they ship in `custom/`):
  `{ "thing": "chant bubbles", "text": "BRO!", "n": 5 }` (people saying one word),
  `{ "thing": "stat badge", "label": "STRENGTH", "value": "x8" }` (list it again with `x100` to make it jump),
  `{ "thing": "comment counter", "to": 50000 }` (the viewer's comments, counting up),
  `"question marks"` (over someone who doesn't get it), `{ "thing": "speech bubble", "text": "..." }` (a quote).
- **Signs, thoughts and meters are things on screen:** a sign in a hand with its words, a thought bubble with the thing in it (a sandwich), a battery meter over the "robot", a framed photo held up to compare.
- **The cause gets an insert:** a close shot of the small thing that did it (the shoelace, the glowing slipper, the name tag).
- **Recorded pace:** a cut about every second (57 s = about 50 shots), voice at 4-5 words a second, title's premise in the first shot. These are historical observations; choose slightly slower, clear delivery and let the current action register.

## Optional skeleton (recorded example: 45-60 s, about 20 lines)

premise · tie to the viewer or "last time" · proof 1 · proof 2 · the rival appears · the rival's move · beat 1 (cause insert,
result, crowd, deadpan) · beat 2 (bigger) · the deadpan line to the rival · beat 3 (biggest: the rival's own power backfires) ·
the family gag ends it · where the rival landed · the twist on the hero · the comment call.
