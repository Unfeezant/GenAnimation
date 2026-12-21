# Stickman Animation Studio — Portable Remotion Pipeline

A clean, self-contained copy of the active **Remotion SVG articulated stickman** video-generation pipeline (`1080×1920`, `30 fps`, silent visual storytelling with procedural music & synced SFX).

## Folder Layout

```text
pipeline\
├── AGENTS.md                        # Portable workspace instructions (auto-loaded in new chats)
├── README.md                        # This file
├── SETUP_ANOTHER_DEVICE.txt         # Complete machine-to-machine recreation guide
├── .gitignore                       # Ignores node_modules, .venv, outputs, caches, .env & local refs
├── .env.example                     # Optional env override template (copy to .env)
├── pyproject.toml                   # Python 3.12 studio CLI package metadata
├── run.ps1                          # PowerShell 5.1 runner (all/check/audio/typecheck/render/studio)
├── .agents\skills\                  # Relevant official Remotion Agent Skills (MIT)
├── config\studio.yaml               # Portable defaults (1080x1920, 30fps, H.264/AAC)
├── docs\
│   ├── architecture.md              # Pipeline architecture overview
│   ├── decisions.md                 # Visual rules, pacing standards & regression checklist
│   ├── LICENSES.md                  # License & attribution summary
│   └── remotion-plugin-LICENSE      # Preserved MIT license from remotion-dev/antigravity-plugin
├── examples\
│   └── style_frames\                # Rendered Remotion output previews (out_*.jpg)
├── projects\
│   ├── remotion_demo\episode.json          # DemoDuel input config (13.0s)
│   ├── obsession_beats_talent\episode.json # ObsessionBeatsTalent input config (36.0s)
│   └── stand_out_crowd\episode.json        # Default StandOutFromCrowd input config (42.0s)
├── scripts\
│   └── generate_audio_assets.py     # Regenerates all 2 music tracks & 15 SFX WAVs via numpy
├── src\studio\                      # Minimal Python CLI wrapper, config, checker, SFX & dashboard
└── remotion\
    ├── package.json / package-lock.json
    ├── remotion.config.ts / tsconfig.json / eslint.config.mjs
    ├── public\music\                # 2 procedural 48 kHz WAV music tracks
    ├── public\sfx\                  # 15 procedural 48 kHz WAV sound effects
    └── src\
        ├── Root.tsx                 # Registered compositions (DemoDuel, ObsessionBeatsTalent, StandOutFromCrowd)
        ├── stickman\                # Reusable articulated SVG rig, 2-bone IK, motions & CameraRig
        ├── boxing\                  # Boxing environments, props & motions
        ├── standout\                # Dystopian factory, robotic arms, stair tower & crowd motions
        └── compositions\            # Story compositions (DemoDuel, BoxingStory, StandOutStory)
```

## Quick Start (PowerShell 5.1)

1. Install dependencies once inside `pipeline\`:
   ```powershell
   py -3.12 -m venv .venv
   .\.venv\Scripts\python.exe -m pip install -e . numpy
   Set-Location remotion
   npm ci
   Set-Location ..
   ```
2. Run the full pipeline (check → type-check → render):
   ```powershell
   .\run.ps1 -Stage all
   ```
3. Useful individual commands:
   ```powershell
   .\run.ps1 -Stage check
   .\run.ps1 -Stage typecheck
   .\run.ps1 -Stage audio        # Optional: regenerate music & SFX WAVs
   .\run.ps1 -Stage render -Episode projects\stand_out_crowd\episode.json
   .\run.ps1 -Stage studio       # Launch interactive Remotion Studio preview
   ```
   Pass `-Python <path>` to override automatic `.venv` detection (`pipeline\.venv` → `..\.venv` → `python` on `PATH`).

## Defaults

- **Resolution / FPS:** `1080×1920` (9:16 vertical), `30 fps`
- **Registered Compositions (`remotion\src\Root.tsx`):**
  - `DemoDuel` — 390 frames (13.0s)
  - `ObsessionBeatsTalent` — 1080 frames (36.0s)
  - `StandOutFromCrowd` — 1260 frames (42.0s) — default example in `projects\stand_out_crowd\episode.json`
- **Default Output:** `projects\<episode_folder>\output\<episode_folder>.mp4` (override with `-Output <path>`)
- **Codec Settings:** Defined in `config\studio.yaml` (`libx264`, CRF `19`, `yuv420p`, `aac` `192k`, `48000 Hz`)

## Third-Party Licenses & Notices

- **Remotion Agent Skills (`.agents\skills\`):** MIT License — preserved intact at `docs\remotion-plugin-LICENSE` (from `remotion-dev/antigravity-plugin`).
- **Remotion (`remotion\package.json`):** Free for individuals and teams of up to 3 people. Organizations with 4+ people require a Remotion Company License (`https://www.remotion.dev/docs/license/pricing`).
- **Audio Assets (`remotion\public\music\`, `remotion\public\sfx\`):** 100% locally synthesized via Python/`numpy`; no third-party copyrighted audio is included.
- **Style Guide & Previews:** Read [docs/decisions.md](docs/decisions.md) and inspect `examples\style_frames\`.
- Full summary: [docs/LICENSES.md](docs/LICENSES.md).
