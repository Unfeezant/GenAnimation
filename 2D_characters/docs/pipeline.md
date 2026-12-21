# Production Pipeline (Modules A–F)

## Provenance Rules (Module A)
Every script segment must tag its source category:
- `traditional_source` — Directly attested in primary texts (e.g., Valmiki Ramayana, Mahabharata, Puranas). Cite text/section when known.
- `documented_interpretation` — Recognized scholarly, regional, or traditional commentary/retelling.
- `creative_addition` — Cinematic framing, dialogue bridging, or visual dramatization added for YouTube storytelling.

## Module Breakdown
- **Module A — Story Development (`story.py`):** Validates `script.json` (topic, duration target, language, style, characters, locations, props, scenes with narration/dialogue/provenance).
- **Module B — Storyboard (`storyboard.py`):** Converts validated script into structured `storyboard.json` and human-readable `storyboard.md` with scene ID, description, characters, environment, camera angle/movement, actions, dialogue, duration, and required asset paths.
- **Module C — Asset Generation (`assets.py`):** Organizes assets by `projects/<episode>/assets/{characters,backgrounds,props,scenes}/`. Tracks approval state (`pending`, `approved`, `needs_regen`) and supports reusing approved character references from `assets/shared_refs/`.
- **Module D — Animation (`animation.py`):**
  - `still_motion` (default): Plans eased FFmpeg camera movements (slow zoom-in, zoom-out, pan left/right, static hold) and crossfade transitions. **Honestly labeled as motion-comic/composited stills, not rigged character animation.**
  - `opentoonz`: Scaffolds an OpenToonz project directory (`scenes/`, `drawings/`, `extras/`) with a timing sheet for manual rigging, lip-sync, and frame-by-frame work.
- **Module E — Audio (`audio.py`):** Manages Hindi/English narration, character dialogue, BGM, and SFX tracks. Syncs audio durations to scene timings. Local recordings (cleaned in Audacity) are primary; TTS adapter interface is ready for future local TTS.
- **Module F — Rendering (`renderer.py`):** Composes 1080p MP4 via FFmpeg with:
  - Video: `1920x1080`, `30 fps`, H.264 (`libx264`, `-crf 19`, `-preset medium`, `-pix_fmt yuv420p`, `-movflags +faststart`).
  - Audio: `48000 Hz`, AAC `192k`, `loudnorm=I=-14:TP=-1.5:LRA=11` (YouTube target).
  - Transitions: smooth crossfade / fade-in / fade-out.
  - Subtitles: ASS subtitles with Devanagari-safe font fallback (`Nirmala UI` / `Noto Sans Devanagari`), subtle outline/shadow, bottom safe margin.
  - Quality gate: warns or blocks production export if placeholder/unapproved assets remain (bypassed only via `--allow-placeholders` for pipeline tests).
  - Optional final polish: import rendered scenes or final MP4 into **Kdenlive**.

## Scene Pacing Rule (Creative Direction)
- **Never artificially limit an episode to a fixed small number of scenes.** Break every script into as many distinct shots/scenes as needed to capture every emotion, location change, action, and reaction.
- **Max ~5 seconds per same setting/stage** for 9:16 Reels/Shorts — cut to a fresh backdrop, angle, or character beat so the screen never feels stagnant.
- **Cinematic Storytelling Depth (No Bullet-Point Rushing):** Build rich, emotionally engaging arcs (setup → feeling/reaction → dialogue exchange → stakes → reveal → cliffhanger). Target **~60–80s (12–16 snappy scenes)** per part while keeping each individual visual cut **max ~5s**.
- **Cold-Open Hook Formula (Required for Reels/Shorts):** Open every episode by repeating its **ending climax/twist line & dramatic stage** right at `0.0s`, paired with a high-intensity `hook_impact` sound hit (sub-bass drop + metallic gong/impact) to grab attention immediately.
- **Continuous Background Sound Bed:** Maintain a seamless tanpura/ambient cosmic bed underneath the entire episode.
- **Reuse character rigs, NOT unrelated scenes:** Maintain consistency by reusing character puppets across stories, but always place them inside a **story-appropriate stage backdrop** (never drop another story's entire scene/characters into a new episode).
- **Verified default Hindi speech pace:** `+11%` to `+13%` rate in `edge-tts` (`hi-IN-MadhurNeural`), with tight `0.22s` lead-in / `0.35s` tail pauses.

## Token Efficiency Rule
All formatting, validation, FFmpeg command construction, and error summarizing run in Python. Keep CLI output short and structured so coding agents never consume large raw logs.

## Quality & Storytelling Rules (Mandatory for All Mythology Episodes)
1. **Detailed Script First, Then Animate:** Always finalize the full cause-and-effect script (`script.md` + `episode.json`) before animating/rendering.
2. **One Part at a Time:** For multi-part series, write, render, and verify **one part at a time**.
3. **~1 Minute Per Part & Full Mythological Detail:** Target **~55–75 seconds** per part across **9–12 flowing scenes** (max ~5s per setting). Explain every *why* and *how* explicitly (motives, exact boon/curse conditions, why a character survives or dies).
4. **Never Reuse the Same Scene Twice & Build Fresh Backgrounds:** Reuse characters across stories when needed, **never** reuse the same stage/scene twice in an episode, and **always build fresh, story-specific background scenes whenever possible** instead of recycling generic backdrops.
5. **Minute Character Detailing & Strict Continuity:**
   - Give every puppet expressive facial profiles (nose, eye, bindi/tilak, earrings, hair/braid, crown), rich costume detailing, and both articulated arms.
   - Enforce world/prop continuity: characters face their target, physically grip props they lift/break, never hold duplicate weapons, and never hold climax props (e.g., Varmala) prematurely.
6. **Audio, Captions & Scene-Matched Vocal Emotion:**
   - **Never use flat/monotone narration.** Every narration and dialogue scene must specify a scene-appropriate `emotion` (`hook_intense`, `awe`, `dread`, `rage`, `devotion`, `panic`, `sorrow`, `triumph`), defaulting to local GPU **`indic_parler`** (`ai4bharat/indic-parler-tts`) so delivery genuinely matches the dramatic mood.
   - **Pacing & Screen-Change Breathing Room:** Keep mid-sentence pauses tight (`<= 0.22s` via `silenceremove` so the narrator never stalls mid-line), but leave a slightly longer pause on every screen/scene change (`pad_before: 0.14s`, `pad_after: 0.35s–0.45s`) so each cut lands cleanly before the next voice begins.
   - Use gender-appropriate Hindi neural voices (`hi-IN-SwaraNeural` / `hi-IN-MadhurNeural`), cold-open `hook_impact`, constant ambient tanpura, scene-synced SFX, Hinglish serif captions, `1080×1920 @ 30 fps`, H.264 `crf 18`, AAC `48 kHz` `-14 LUFS`.
7. **Mandatory Verification:** Extract and visually inspect keyframes, verify `ffprobe` metrics, and run `.venv\Scripts\python.exe -m pytest -q` after every change.
