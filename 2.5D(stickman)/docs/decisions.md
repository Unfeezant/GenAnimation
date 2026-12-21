# Architectural & Creative Decisions

- **Local-first execution:** All pipeline steps run locally (Remotion + bundled headless Chromium, Node.js, Python 3.12, FFmpeg/FFprobe) with no paid runtime APIs.
- **Adapter pattern:** `src/studio/adapters/styles/base.py` exposes `VideoStyleAdapter`, keeping the Remotion renderer pluggable behind `studio render-style`.
- **Portable relative paths:** `remotion_style.py` resolves `remotion/` relative to `cfg.repo_root`, and `config/studio.yaml` contains no machine-specific user paths.
- **Atomic job state:** `runtime_state.py` writes `active_job.json` via a temp file + `replace()` so the local web dashboard never reads partial JSON.
- **Stickman Visual Storytelling Standards (Default):**
  - **No Voiceover:** Purely visual storytelling with motivational music + beat-synced SFX.
  - **Articulated SVG Rig:** Use `remotion/src/stickman/Stickman.tsx` (2-bone analytical IK, spine/neck tilt, expressive faces, optional gloves/visors/aura/sweat/headband lag) instead of flat per-frame line segments.
  - **Classical Animation Principles:** Apply anticipation, volume-preserving squash & stretch, follow-through, easing, overlapping action, and secondary motion.
  - **Self-Explanatory Acting & Camera:** Every conflict, rejection, and breakthrough must read clearly from acting + choreographed camera movement (push-ins, whip pans, impact shakes, crane shots, macro zooms).
  - **Subtle Reflections & Rich Detail:** Keep floor reflections dim (`opacity: 0.18`), leave safe margins for labels/scoreboards, and design purposeful props with crisp hand/foot contact.
  - **Final Quality Test:** Always render the actual MP4 and inspect extracted keyframes before considering a video complete.

## Story Structure & Visual Craft Rules

- **Physical clarity over text:** A viewer watching on mute must understand *what* the obstacle is and *why* the character acts solely from posing, props, and cause-and-effect motion.
- **Big, grounded props:** Draw tools, handles, ropes, bars, and wearables oversized enough to read instantly on mobile screens, with character hands/feet firmly anchored to contact points.
- **World interaction:** Characters must visibly change their environment (swinging heavy bags on contact, shockwave rings, dust bursts, cracking visors, rising stairs, sparks, sweat drops).
- **Rich scene density & contrast:** Fill frames with purposeful layered backgrounds, atmospheric lighting/shafts, and parallax depth so the canvas never feels empty. Pair muted crowd/dark-grind palettes with high-contrast hero accents (gold, cyan, crimson, luminous white).
- **Fresh moral themes:** Vary stories (e.g., obsession vs. talent, breaking away from the crowd) instead of repeating generic "comfort vs. discipline" setups unless requested.
- **Kinetic pacing & shot variety:** Cut every `~3.5–5.5 s` (faster when adding extra training/arena beats) and mix wide establishing shots, split-screen comparisons, close-ups, macro symbol shots, and aerial/crane scale pullbacks. Flow scene-to-scene with motivated camera pushes, match cuts, or short `fade` transitions.
- **No heavy full-3D or TTS fallbacks:** Keep the look **2D/2.5D illustrated** with Remotion SVG (do not substitute flat per-frame line segments, full 3D Blender worlds, voiceover TTS, or remote unverified MP3 downloads).

## Visual & Tooling Regression Checklist (Verify on Rendered MP4)

- **Camera edge bars:** Never zoom below `1.0` without overscanned sky/floor rects (`x={-260} width={1640}`); clamp `zoom >= 1.04` during pans.
- **Duplicate static props on cuts:** Avoid `slide` transitions between shots that share a static pedestal/stage; use short `fade` (`6–10` frames).
- **Label overlap & padding:** Keep character X spacing wide, use `fontSize: 18` with `paintOrder="stroke"`, anchor crowd labels to a single clearly separated character (e.g., `i === 4`), and widen scoreboard/banner boxes so text has comfortable padding.
- **Prop/sign collisions:** Keep wall clocks and signs clear of swinging props, and clip overhead arms/pistons beneath gantry sign boxes.
- **Edge clipping & crane gaps:** Clamp knockback landing X positions and edge labels inside safe margins, and extend cloud seas/floors past the bottom edge (`y=2140`) for vertical pans.
- **Contact sync & grounding:** Drive bag swings, shockwaves, and dust bursts from the exact impact frame; anchor ropes, visors, gloves, and stair stringers directly to character/structure coordinates.
- **Upper sky & cloth length:** Populate upper skies (stars, moon/sun, light shafts) and keep headband tails tight and readable.
- **Remotion determinism:** Drive all motion with `useCurrentFrame()` + `interpolate()` / `spring()`; never use CSS transitions, CSS `@keyframes`, or Tailwind animations.
- **PowerShell + FFmpeg stderr:** When `$ErrorActionPreference = 'Stop'`, FFmpeg's banner on stderr can abort commands — pass `-loglevel error` (or use `$ErrorActionPreference = 'Continue'`) and check `$LASTEXITCODE`.
