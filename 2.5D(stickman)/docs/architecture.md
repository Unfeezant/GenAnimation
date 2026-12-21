# Active Pipeline Architecture

1. **Runner (`run.ps1`)**: PowerShell 5.1 orchestrator supporting `check`, `typecheck`, `audio`, `render`, `studio`, and `all`. Automatically resolves Python (`.venv` -> `..\.venv` -> `PATH`, or `-Python <path>`).
2. **Configuration (`src/studio/config.py`, `config/studio.yaml`)**: Loads YAML settings and optional `.env` overrides into `StudioConfig`. Uses relative paths rooted at `REPO_ROOT` (`pipeline\`).
3. **CLI & Style Registry (`src/studio/cli.py`, `src/studio/adapters/styles/`)**:
   - `base.py` registers the active `remotion_stickman` adapter (`RemotionStickmanAdapter`).
   - `remotion_style.py` reads `composition_id` from `projects/<episode>/episode.json` and runs `npx remotion render <composition_id> <output_mp4> --is-production=false` inside `remotion\`.
4. **Remotion Engine (`remotion/`)**:
   - `src/stickman/`: Reusable articulated SVG rig (`Stickman.tsx`), types (`types.ts`), classical motion library (`motions.ts`), and camera/VFX rig (`SceneRig.tsx`).
   - `src/boxing/`: Boxing arena/gym/VIP lounge assets & motions (`BoxingAssets.tsx`, `boxingMotions.ts`).
   - `src/standout/`: Dystopian factory, conveyor belt, robotic stamping arms, golden stair tower, dawn horizon, and crowd motions (`StandOutAssets.tsx`, `standOutMotions.ts`).
   - `src/compositions/`: `DemoDuel.tsx` (13s), `BoxingStory.tsx` (`ObsessionBeatsTalent`, 36s), `StandOutStory.tsx` (`StandOutFromCrowd`, 42s).
   - `public/music/` & `public/sfx/`: Locally synthesized 48 kHz mono 16-bit PCM WAV assets referenced via `staticFile(...)`.
5. **Procedural Audio Helper (`scripts/generate_audio_assets.py`, `src/studio/modules/sfx.py`)**: Regenerates all 2 music tracks and 15 SFX WAVs with `numpy` + Python stdlib.
6. **Runtime & Dashboard (`src/studio/runtime_state.py`, `src/studio/web/server.py`)**: Atomic progress tracking (`projects/_runtime/active_job.json`) served on `http://127.0.0.1:8765`.
