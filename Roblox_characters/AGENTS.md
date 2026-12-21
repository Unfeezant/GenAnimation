# In This Town — Permanent Production Rules

> **Active Pipeline:** See [docs/PIPELINE.md](docs/PIPELINE.md), [SETUP_ANOTHER_DEVICE.txt](SETUP_ANOTHER_DEVICE.txt), and [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md) first.
> - **ONE active 3D engine & renderer:** `engine/` (`khushhhh-ux/roblox-shorts-engine` — Three.js + PBR textures + outfits + pixel faces + built-in rooms/towns + `chatterbox_voice.py` + `render.mjs`).
> - **Reference craft rules:** `.agents/skills/roblox-in-this-town/` (`29Sandesh/roblox-in-this-town`) + `.agents/skills/story-doctor/`.
> - **Runner script:** `run.ps1` (auto-detects `.venv` in `pipeline\.venv`, `..\.venv`, or `python` on `PATH`).
> - **Fresh clone / missing `engine/node_modules/` (RUN FIRST before any render):**
>   1. `cd engine ; node setup.mjs` — installs `engine/node_modules/` from `package-lock.json` (`three`, `puppeteer`, `ffmpeg-static`, `msedge-tts`), verifies `ffmpeg`, downloads Puppeteer Chrome if missing, and renders a smoke-test still (`stills/t001.00.jpg`).
>   2. `node fetch-models.mjs` (inside `engine/`) — reads tracked `models/index.json` and downloads any missing Polyfork/Shuriken Studio `.glb` files (all 132 indexed models).
>   3. Python `.venv` (if missing): create `.venv` in `pipeline/` (or parent folder), install CUDA PyTorch (`pip install torch==2.6.0 torchaudio==2.6.0 --index-url https://download.pytorch.org/whl/cu126`), then `pip install -r requirements.txt`.
>   4. Keep `"music": "score"` for license-clean audio, and ensure `scripts/_voice_audition/voice_warm_a.wav` (plus local `outfits/`, `hair/`, `faces/` binaries) are present before running `-Step voice`/`-Step video`.

These rules are **mandatory** for every video, episode, and environment built in this workspace. Do not bypass or downgrade them for speed.

## 1. Rich, Detailed Surroundings (Example-Video Standard)

Match the visual richness and lived-in suburban detail of `example1.mp4` and `example2.mp4`:

- **No bare boxes, flat empty planes, or solid-color void skies.** Every exterior scene MUST include:
  - A **multi-stop layered sky dome** (sunset/twilight gradient with optional stars or bright daytime sky gradient) plus **puffy drifting clouds** and **distant rolling hills** closing the horizon.
  - **Detailed multi-part architecture** (houses with clapboard siding, white corner trim, stone foundations, multi-pane framed windows with mullions & warm glowing interiors at dusk/night, gabled roofs/dormers, brick chimneys, covered porches with white columns/railings/steps/porch sconces, paneled front doors with knobs, garage doors, and concrete driveways).
  - **Lived-in streetscape props**: curved-arm streetlamps with light pools, pointed white picket fences with rails and posts, layered flowering bushes, multi-cluster organic trees, mailboxes with red flags, parked vehicles, trash bins, fire hydrants, sidewalks with curbs, and story-specific props (bicycles, stands, balloons/bunting, etc.).
  - **Detailed hero vehicles/props**: striped awnings, mirrors, wipers, wheel arches, hubcaps, bumpers, roof accessories, interior counter props, and crisp non-mirrored signs/text.
- **Readable lighting everywhere:** even dark/sunset/night scenes must use balanced hemisphere + warm/cool fill lights so walls, faces, props, and details read clearly and blend smoothly.

## 2. Fluid, Human-Like, Natural Character Movement

Characters must keep the **authentic beveled Roblox R6 aesthetic**, while moving with **smooth, articulated, human-like motion** (never stiff cardboard rods or teleporting poses):

- **Articulated joints:** use upper/lower arm segments with **elbow pivots** and upper/lower leg segments with **knee pivots** (flush beveled seams so straight poses still look classic Roblox R6), plus **torso yaw twist (`torsoRotY`)**, **lateral hip weight shift (`hipX`)**, and **head anticipation/lag**.
- **Smooth pose blending:** never hard-cut directly from one static action pose to another. Cross-fade joint transforms smoothly using eased curves (`smoothstep`/bezier) and **blend** between states.
- **Principles of animation:** every key action must follow **anticipation → main action → overshoot/follow-through → settle**, with continuous breathing, blinks, and micro-motion layered on top.
- **Real-time physical accuracy:** every verb spoken by the narrator must be visibly performed in real time at exact word-synced timestamps (never running in place, never clipping through walls/stairs/props, grounded accurately to tread/floor height).

## 3. Character, Outfit & Premise Originality

- **Interconnected multi-part series** (e.g., *The Town That Watches You* Parts 1 & 2): keep identical characters, names, outfits, hair/hats, and recurring environments across every part.
- **Different standalone stories:** always introduce a **completely brand-new cast** (new names, skin tones, outfits, colors, hair/hats, and environment color palette).
- **No recycled plot mechanics/twists:** do NOT repeatedly reuse the same core gimmick across standalone stories (e.g., changing a clock forward one minute to defeat a monster, "don't look at X:XX", or repeating the same wave-of-light shatter ending). Give each story a distinct mystery mechanic, threat rule, and clever solution (e.g., salt vs. ice cream, mirrors/light vs. shadows, truth confessions vs. lying bus, sound/music, riddles, teamwork, objects).

## 4. Audio, Framing & QC Gate

- Use **natural, un-warped conversational voices** (avoid heavy pitch shifting that sounds metallic/robotic), vocal EQ + gentle compression, sidechain-ducked music/ambience, and **`-14 LUFS`** loudness.
- Always **type-check (`npx tsc --noEmit`)**, render QC PNG keyframes covering every major beat, and **visually inspect them** before rendering the full MP4.
- Keep all faces, props, actions, and text unobstructed inside the 9:16 (`1080×1920`, `30 fps`) vertical frame with **zero mirrored text**, **zero Z-fighting**, and **zero overlapping limbs/props**.

## 5. Story Craft & Script-First Gate

Every script MUST pass this bar **before** building sets, generating audio, or rendering:

- **Script-first approval:** pitch the tight, punchy **script alone** and get user approval before any production work.
- **Sharp 0–3s hook:** one concrete eerie/weird rule + an immediate visual anomaly readable with sound off.
- **Depth & real reason:** establish *why* the rule exists (grounded cause-and-effect, human stakes — no silly/low-stakes filler like cookies, pie, or goofy hats).
- **Plant & payoff:** plant 2–3 concrete visual clues early that directly drive the twist, climax, and final image.
- **Teen storytelling voice:** short punchy lines (4–9 words), natural contractions, rising dread, a new curiosity hook every 6–8 seconds, and zero storybook/Disney-moral phrasing.
- **Satisfying earned payoff:** a genuine reversal or emotional rescue that recontextualizes the opening — ideally with one memorable final image/kicker that rewards rewatching.

## 6. Universal Animation Director & Visual Storytelling Standard (ALL Future Stories)

Every new episode must be directed like a short film, NEVER a narrated slideshow:

- **Three complementary layers:**
  1. **Visual storytelling** — characters physically perform actions, interact with props/surroundings, and communicate emotion/intent clearly even with sound off.
  2. **Dialogue** — natural, tied strictly to the current physical action and listener reaction; reveals info, builds tension, or advances the plot (no unrelated exposition).
  3. **Narration** — supplies context, mystery, and transitions; never contradicts what's visible on screen and never merely repeats every visible movement.
- **Clarity checklist (always clear to viewers):** (1) where characters are, (2) what they're doing, (3) why they're doing it, (4) what changed, (5) what they try next. Never introduce an unexplained essential character/object/event.
- **5-part acting performance:** every key beat follows **preparation/anticipation → main action → reaction → follow-through → recovery/transition**. Never stand motionless during key dialogue.
- **Expressive facial system w/ intensities:** support smooth transitions across `neutral`, `happiness`, `excitement`, `curiosity`, `confusion`, `suspicion`, `fear`, `shock`, `sadness`, `anger`, `frustration`, `disgust`, `nervousness`, `relief`, `determination` (with eye direction toward the object/listener, blinks, brow/mouth/head orientation—avoid staring into the camera unless narratively required).
- **Dialogue & lip-sync:** specify speaker, exact line, emotional delivery, expression, body language, intended listener, listener reaction, start/end timing, and viseme/phoneme mouth animation.
- **Purposeful cinematic camera direction:** vary wide establishing, medium, close-up, extreme close-up, over-the-shoulder, POV, low/high angle, tracking, dolly, slow push-in, controlled handheld, and rack focus—keeping screen direction and spatial continuity unbroken.
- **Cinematic lighting as storytelling:** 3-point lighting (key, fill, rim), soft volumetric shafts, shadows, ambient occlusion, warm/cool temperature contrast matched to mood (mystery = cool blue pools; fear = deep shadows/backlighting; happiness = warm daylight; suspense = flickering/changing light; revelation = controlled focus shift). Always keep faces readable.
- **Environmental storytelling:** consistent layouts where background props contribute subtly (clocks stopping, doors opening, photos changing, objects shifting, lights flickering).
- **Two mandatory pre-production deliverables for EVERY new story** (follow **Phases 1–7** in [story-doctor](.agents/skills/story-doctor/SKILL.md) before writing 3D/animation/audio code):
  - **Deliverable A — Story Document (`stories/epXX_story_document.md`):** complete narration, dialogue, arc timing (`60–90s`), and character bible summary without technical instructions.
  - **Deliverable B — Animation Blueprint (`stories/epXX_animation_blueprint.json`):** structured, validated JSON covering `characterBible`, `environments`, timed `scenes` (`actionTimeline`, `expressionTransitions`, `dialogue`, `narration`, `camera`, `lighting`, `audio`, `continuity`), and reusable `productionAssetList`.

## 7. Locked `engine/` + Chatterbox Production Lessons (DO NOT Regress)

Proven on Ep 12 (`yawn_steal_job.mp4` — **~16m 44s** clean total, **8m 14s** render, **-14.0 LUFS**, zero blinking frames):

- **Exact execution order (always):**
  1. Write `engine/story.json` (`"directed": true`, define all custom gestures inline in `"gestures"` so the story is portable).
  2. Run `.\run.ps1 -Step voice` → `.\run.ps1 -Step mouth` → `.\run.ps1 -Step plan` (**runs `--strict` by default**; resolve every say-it-show-it, prop, verb, reaction, and shot-fit error before moving on — use `-AllowNotes` only while drafting).
  3. Inspect `engine/ledger.txt` (verify persistent positions, facing, and held prop ownership across consecutive lines) and run `node engine\render.mjs world` to verify real room coordinates before finalizing `blocking`.
  4. Use beat-level `cues` + continuous `act` (and `impacts`) for physical events that cross camera cuts so props and body motion stay synced to the exact spoken word.
  5. Run `node engine\render.mjs stills <timestamps> --fresh`, visually inspect `engine/stills/sheet.jpg`, fix issues in one pass, and re-verify affected timestamps.
  6. Run **one render at a time:** `.\run.ps1 -Pipeline roblox -Step video -Out "out/<name>.mp4"` (fails if `out/problems.txt` has any `READ`/`FRAME`/`CLIP` entries unless `-AllowNotes` is passed). Re-render flagged lines with `node render.mjs line <n>`, then check `ffprobe`, `ebur128`, and an extracted `4×2` contact sheet from the encoded MP4.
- **Verified built-in room/building names:**
  - Use `"building:fire station:garage"` for an indoor garage (NOT `"room:garage"`, which falls back to an outdoor placeholder with a blocking wall!).
  - Use `"building:school:library"` or `"room:hallway"` only after verifying with `render.mjs world` (`building:school` has `classroom`, `cafeteria`, `kitchen`, `library`, `gym`, `principal office`, `bathroom` — no `hallway`).
  - Always include `"lines": [...]` on every entry in `story.places` to prevent `PLACES` validation warnings.
- **Visual & staging traps to avoid:**
  - Avoid the built-in `"sign"` prop in outdoor wide shots if it renders as an oversized heart blocking faces (as seen in `town hall`).
  - Prefer `"camera": "front"` on key dialogue/reaction beats where `"left"`/`"right"` turns a character away from the lens.
  - Keep `hair` verified so bangs do not obscure eyes when key facial reactions carry the beat (`12254154663` gives clear eyes; check `stills/sheet.jpg` for any new hair).
  - Never put `talk` on voiceover beats — use `"talk": "<cast name>"` only on actual in-scene dialogue.
  - Keep Chatterbox TTS resumable & clean: `chatterbox_voice.py` hashes each line (`bXX_<sha1>`) and calls `torch.cuda.empty_cache()` after every beat so VRAM stays well below 6 GB (prevents `1.2 s/it` slowdown and prevents reusing stale audio from a prior episode).
- **Render speed expectation:**
  - **3–5 indoor rooms** (no traffic/crowd walkers) render at full `1080×1920 @ 30 fps` in **~8 min** (~16–17 min total with TTS + QC).
  - **6–8 places with outdoor cities/parks** (moving cars + ~20 crowd walkers + raycasts) take **~25–30+ min** — prefer revisiting 3–5 places or using `--draft` / `--res 720` for previews.

## 8. Third-Party Licenses & Redistribution Guardrails

Before publishing/monetizing videos or sharing this workspace externally, respect these verified license boundaries (full table in [docs/PIPELINE.md](docs/PIPELINE.md#third-party-licenses--risks)):

- **OK to use in videos, DO NOT redistribute raw files:** `Polyfork` GLBs (72 cached in `engine/models/`, CC BY 4.0 raw `.glb` files — commercial video OK, do not re-upload/share `.glb` packs) and `Shuriken Studio` GLBs (59 cached in `engine/models/`, free for videos, never redistribute raw files).
- **Verify/replace before monetized upload if unsure:**
  - `engine/audio/bg.mp3` — bundled track has **no license file or attribution metadata** embedded; swap with your own licensed/royalty-free track before commercial publishing.
  - `engine/textures/` (`rock`, `slate`, `ground`, `mud`, `leafygrass`, `glacier` + `_n`) — sourced from `github.com/MaximumADHD/Roblox-Materials` (no license file; Roblox terrain materials).
  - `engine/outfits/`, `engine/hair/`, `engine/faces/` — Roblox-style UGC/avatar assets; no separate redistribution license file bundled. Never claim affiliation with Roblox Corporation (trademark notice).
- **Keep bundled license files intact:** Never delete `LICENSE*` or `OFL*.txt` files inside `engine/` or `tools/_repos/`.
- **Avoid unlicensed/unapproved downloads:** Do not download additional external asset packs without user approval (per `roblox-shorts-engine` rules).
