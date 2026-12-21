---
name: tholu-bommalata-production
description: End-to-end production workflow for creating 9:16 (~60s) Hindi Hindu-mythology Tholu Bommalata shadow-puppet videos with local Indic Parler-TTS emotions, Hinglish serif captions, and FFmpeg rendering.
---

# Tholu Bommalata Shadow-Puppet Video Production

Follow this exact sequence whenever creating a new episode or part inside `pipeline\`:

1. **Detailed Script First (`projects/<episode_id>/script.md` & `episode.json`):**
   - Write a 9–12 scene (~55–75s) cause-and-effect script explaining every *why* and *how* (motives, boon/curse conditions, why characters survive or fall).
   - Produce **one part at a time** for multi-part stories.
   - Cite provenance (`traditional_source`, `documented_interpretation`, or `creative_addition`).

2. **Unique Stages, Fresh Backgrounds & Puppet Continuity (`src/studio/adapters/animation/shadow_puppet.py`):**
   - **Never reuse the same scene twice** in an episode, and build fresh story-specific backgrounds whenever possible.
   - Build expressive puppets with facial profiles, tilak/bindi, jewelry, crowns, and both articulated arms.
   - Enforce prop & facing continuity (characters face their target, grip props they lift, never hold duplicate weapons or premature finale props).

3. **Expressive Local Hindi Audio & Pacing:**
   - Default to `"tts_backend": "indic_parler"` (`ai4bharat/indic-parler-tts` in `fp16` on CUDA) and set a scene-matched `emotion` (`hook_intense`, `awe`, `dread`, `rage`, `devotion`, `panic`, `sorrow`, `triumph`).
   - Mid-sentence pauses are automatically trimmed (`<= 0.22s` in `indic_parler.py`). Use `pad_before: 0.14` and `pad_after: 0.36` (`0.45` on the final scene) for clean screen-change breathing room.

4. **Render & Verify:**
   - Run `.\run.ps1 -Episode projects\<episode_id>\episode.json`.
   - Inspect `ffprobe` (`1080x1920`, `30 fps`, `h264`, `aac 48000 Hz`).
   - Extract 3–4 keyframes via `ffmpeg` and visually inspect them for layout, caption contrast, and continuity before delivering.
