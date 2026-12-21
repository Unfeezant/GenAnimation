# In This Town — Video Production Pipeline

A clean, self-contained local copy of the active 3D animated YouTube Shorts pipeline (**Three.js + Puppeteer + Chatterbox TTS + faster-whisper + FFmpeg**), organized for running episodes end-to-end without touching the locked root `engine/` folder.

> **Disclaimer:** Not affiliated with or endorsed by Roblox Corporation. This copy is intended for **local production**. Several bundled assets carry third-party redistribution limits — see **Third-Party Licenses & Notices** below before publishing or sharing this folder.

---

## Folder Structure

```text
pipeline/
├── AGENTS.md                     # Auto-loaded permanent production & quality rules
├── README.md                     # Setup, run flow, and license notes
├── SETUP_ANOTHER_DEVICE.txt      # Full new-device install guide, versions & lessons learned
├── .gitignore                    # Blocks generated outputs & raw third-party assets from git
├── run.ps1                       # One-command PowerShell runner (auto-detects .venv)
├── .agents/
│   └── skills/
│       ├── story-doctor/         # Auto-loaded story audit & 7-phase blueprint guide
│       ├── roblox-in-this-town/  # Auto-loaded craft defaults & measured pitfalls
│       └── roblox-shorts/        # Auto-loaded engine usage reference
├── docs/
│   ├── PIPELINE.md               # Architecture & audited license table
│   └── DIRECTING.md              # Engine camera, acting, and room rules
├── stories/
│   └── ep12_story_document.md    # Example story document paired with engine/story.json
├── scripts/
│   └── _voice_audition/
│       └── voice_warm_a.wav      # Voice seed prompt expected by engine/chatterbox_voice.py
└── engine/                       # Clean copy of the active renderer (no out/, voice/, stills/, node_modules/)
    ├── chatterbox_voice.py       # Local CUDA Chatterbox TTS + faster-whisper + -14 LUFS voiceover
    ├── mouth.mjs                 # Lip-sync envelope generator
    ├── plan-scene.mjs            # Story-to-scene planner
    ├── render.mjs                # World inspection, QC stills, and 1080×1920 @ 30fps MP4 renderer
    ├── story.json                # Active episode script & blocking
    ├── story.example.json        # Backup/reference story schema
    ├── package.json              # Node dependencies (three, puppeteer, ffmpeg-static, msedge-tts)
    ├── audio/                    # Soundtrack mixer, SFX kit, default bg.mp3 & LICENSE-claude-animated-shorts
    ├── faces/                    # Facial expression pack
    ├── fonts/                    # Montserrat, LilitaOne, PatrickHand (SIL OFL 1.1)
    ├── hair/                     # Hair meshes & index.json
    ├── kits/                     # CC0 KayKit & Styloo interior kits
    ├── lib/                      # Core Three.js blocky engine modules
    ├── models/                   # Cached .glb props/buildings + index.json (original filenames intact)
    ├── outfits/                  # Character outfits & catalog.json
    ├── scenes/                   # Compiled story.js + example scenes
    ├── styles/                   # Visual style presets
    ├── taste/                    # Directing/framing defaults
    ├── textures/                 # Surface PBR maps + LICENSE.txt
    └── vehicles/                 # car.glb (MIT) + Kenney Car Kit (CC0)
```

---

## Quick Start

1. **Install Node dependencies & rendering browser** (one-time inside `pipeline/engine/` — required after cloning since `node_modules/` is gitignored):
   ```powershell
   cd engine
   node setup.mjs         # installs node_modules from package-lock.json, verifies ffmpeg & Chrome, renders smoke-test still
   node fetch-models.mjs  # downloads any missing .glb models listed in models/index.json (132 total)
   cd ..
   ```

2. **Create Python `.venv`** (one-time, if not already present in `pipeline\.venv` or `..\.venv`):
   ```powershell
   python -m venv .venv
   .\.venv\Scripts\python.exe -m pip install torch==2.6.0 torchaudio==2.6.0 --index-url https://download.pytorch.org/whl/cu126
   .\.venv\Scripts\python.exe -m pip install -r requirements.txt
   ```
   *(CPU-only fallback: omit `--index-url ...` above. `run.ps1` auto-detects `pipeline\.venv`, `..\.venv`, or `python` on `PATH`, and uses system `ffmpeg`.)*

3. **Place your episode script** at `pipeline\engine\story.json` (with `"directed": true` and `"music": "score"` for built-in license-clean music).

4. **Run the pipeline stages in order** using `run.ps1`:
   ```powershell
   # 1. Local Chatterbox voiceover + faster-whisper timing
   .\run.ps1 -Step voice

   # 2. Lip-sync & scene plan
   .\run.ps1 -Step mouth
   .\run.ps1 -Step plan

   # 3. Verify room layouts & anchor coordinates before finalizing blocking
   .\run.ps1 -Step world

   # 4. Render QC keyframes and inspect engine\stills\sheet.jpg
   .\run.ps1 -Step stills -Timestamps "1 6 12 20 30 40 50 58"

   # 5. Render final vertical 1080×1920 @ 30fps MP4
   .\run.ps1 -Step video -Out "out\episode.mp4"
   ```

   Or run the non-QC stages sequentially:
   ```powershell
   .\run.ps1 -Step prep     # voice -> mouth -> plan -> world
   ```

---

## Audio & Quality Defaults

- **Voiceover:** Local Chatterbox TTS (CUDA) with SHA-1 text-hash caching and per-beat `torch.cuda.empty_cache()` so VRAM stays low.
- **Music:** Set `"music": "audio/bg.mp3"` to use a custom track, or `"music": "score"` in `story.json` to use the built-in synthesized score. **Replace `engine/audio/bg.mp3` with a licensed/CC0 track before monetized uploads.**
- **Output:** `1080×1920` (9:16), `30 fps`, H.264/AAC, `-14.0 LUFS`.
- **QC Gate:** Always inspect `engine\stills\sheet.jpg` before running `-Step video`.

---

## Third-Party Licenses & Notices

Original filenames and bundled license files (`LICENSE*`, `OFL*.txt`) are preserved intact. See `docs/PIPELINE.md` for the full audited breakdown:

- **Do not publicly redistribute raw files** from `engine/` (no root `LICENSE` in upstream `roblox-shorts-engine`), `engine/models/` (59 Shuriken Studio `.glb`s forbid raw redistribution; 72 Polyfork `.glb`s are CC BY 4.0), `engine/textures/` (includes Roblox terrain materials without a license file), `engine/outfits|hair|faces/`, `engine/audio/bg.mp3`, `engine/audio/sfx-kit/`, or `scripts/_voice_audition/`.
- **Permissive/CC0 assets included:** `engine/fonts/` (SIL OFL 1.1), `engine/kits/` (CC0 1.0 KayKit & Styloo), `engine/vehicles/car.glb` (MIT Sketchbook), `engine/vehicles/kenney/` (CC0 1.0), and `engine/audio/LICENSE-claude-animated-shorts` (MIT).
- `.gitignore` in this folder is pre-configured to exclude generated artifacts and restricted third-party assets.
