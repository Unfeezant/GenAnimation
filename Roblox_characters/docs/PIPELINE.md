# Definitive "In This Town" Production Pipeline

> **One engine. One workflow. Zero tool confusion.**

We integrated both requested GitHub repos without mixing incompatible runtimes:

| Component | Source Repo | Role in This Workspace | Status |
|---|---|---|---|
| **Active 3D Engine & Renderer** | [`khushhhh-ux/roblox-shorts-engine`](https://github.com/khushhhh-ux/roblox-shorts-engine) | **All scene building, characters (102 Roblox outfits, 54 pixel faces), 29 built-in rooms/towns, PBR textures + normal maps, lip-sync, captions, music/SFX mix, stills QC & MP4 rendering** — lives in [`engine/`](file:///c:/Users/asus/InThisTown/engine) | **ACTIVE (Primary)** |
| **Directing & Craft Knowledge** | [`29Sandesh/roblox-in-this-town`](https://github.com/29Sandesh/roblox-in-this-town) | Viral pacing, story rules, framing, camera math, lighting & troubleshooting reference rules — lives in [`.agents/skills/roblox-in-this-town/`](file:///c:/Users/asus/InThisTown/.agents/skills/roblox-in-this-town) *(no Roblox Studio MCP required unless Roblox Studio is opened & connected)* | **REFERENCE ONLY** |
| **Script & Logic Audit** | Local skill | Plot-hole check, plant→payoff lock, physical verbs — [`.agents/skills/story-doctor/`](file:///c:/Users/asus/InThisTown/.agents/skills/story-doctor) | **ACTIVE (Pre-production)** |
| **Legacy Remotion Studio** | Prior setup (Ep 01–11) | Preserves all already-rendered videos (`remotion/out/*.mp4`). Do **not** mix Remotion code into new `engine/` builds. | **ARCHIVED / KEEP INTACT** |

---

## Why This Split?
- `29Sandesh/roblox-in-this-town` is a **knowledge skill + Roblox Studio MCP workflow** (no standalone code renderer). Roblox Studio is **not** connected on this machine.
- `khushhhh-ux/roblox-shorts-engine` is a **complete self-contained Three.js engine** (`engine/`) with real Roblox outfits/faces, PBR normal-mapped materials, 29 pre-built rooms/towns, `msedge-tts` exact word-boundary voiceover, built-in `render.mjs` stills + board QC + MP4 encoding, and `audio/bg.mp3` + SFX mixing — **zero Roblox Studio or Blender needed**.

---

## The Exact 6-Step Flow for Every New Video

Work inside **`c:\Users\asus\InThisTown\engine\`** (or a clean working folder using `engine/`):

1. **Script & Story Audit (`story-doctor` + `roblox-in-this-town` craft rules)**
   - Sharp 0–3s hook, clear visual rule, planted clues → earned payoff, short teen lines.
   - User approves the script before production.

2. **Voice & Exact Word Timings (100% Local Latest Pipeline!)**
   - **Primary (default — offline, CUDA, expressive teen voice, `-14.0 LUFS`):**
     ```powershell
     c:\Users\asus\InThisTown\.venv\Scripts\python.exe engine\chatterbox_voice.py
     node engine\mouth.mjs
     ```
     Uses **Chatterbox TTS (CUDA)** (`voice_warm_a.wav`), EQ + gentle compression, 2-pass `-14.0 LUFS` loudnorm, local **`faster-whisper`** word alignment, and the engine's dual-band **`mouth.mjs`** formant lip-sync (`voice/voice.mp3`, `voice/timing.json`, `voice/mouth.json`).
   - Optional fallback: `node voice.mjs make --provider free` (`msedge-tts`) or Fish Audio / ElevenLabs in `engine/.env`.

3. **Directed `story.json` (`"directed": true`)**
   - Cast picks from `node lists.mjs outfits` (`102`) & `node lists.mjs faces` (`54`).
   - Places from `node lists.mjs builds` & `node lists.mjs rooms` (`29` built-in rooms + city/suburb/park/school/town hall).
   - Structured `beats` → `shots` anchored to spoken words (`on: "<word>"`).
   - Keep `talk` ONLY on actual on-screen dialogue (omit during voiceover).

4. **Plan & World Verification (`plan-scene.mjs`)**
   - `node plan-scene.mjs story --force`
   - `node render.mjs world` → inspect `world.txt` / `ledger.txt` for marks, props & collisions.
   - Fix any `DIRECTOR'S NOTES` / `SAY-IT-SHOW-IT` / blocking issues before rendering.

5. **Stills QC (`render.mjs stills`)**
   - `node render.mjs stills` → visually inspect `stills/sheet.jpg` (and `stills/board.html`) for faces toward camera, clear framing, zero clipping/obstruction.
   - Re-check only changed lines with `node render.mjs stills --lines 2,5`.

6. **Final Render & Verification (`render.mjs video`)**
   - Run **one render at a time**: `node render.mjs video`
   - Outputs `out/video.mp4` (`1080×1920`, `30 fps`, H.264, captions + music + SFX).
   - Verify with `ffprobe` + spot-check final frames.

---

## Reference Repo Clones
Kept untouched for reference at:
- `tools/_repos/roblox-in-this-town/` (includes demo concept video `docs/demo/in-this-town-60s.mp4`)
- `tools/_repos/roblox-shorts-engine/` (includes `reusable/` bundles, `face-packs/`, `production-handoff/`)

---

## Third-Party Licenses & Risks

> Audited directly from files on disk (`engine/`, `tools/_repos/`, and `.venv/`).

### 1. Code, Packages & Tools
| Product / Package | License | Notes |
|---|---|---|
| `29Sandesh/roblox-in-this-town` | **MIT** | Includes Roblox trademark disclaimer (not affiliated). |
| `three` (`0.187.0`) | **MIT** | Safe for commercial use; keep notice. |
| `msedge-tts` (`2.1.1`) | **MIT** | Package is MIT; Microsoft Edge online TTS service has its own service terms (we default to local Chatterbox TTS instead). |
| `puppeteer` (`25.19.0`) | **Apache-2.0** | Safe for commercial use; keep notice. |
| `ffmpeg-static` (`5.3.0`) | **GPL-3.0-or-later** | Fine for running locally to render MP4s; GPL applies if redistributing the binary itself. |
| `chatterbox-tts` (`0.1.7`, Resemble AI) | **MIT** | Local CUDA voice synthesis. |
| `faster-whisper` (`1.2.1`) | **MIT** | Local word alignment. |
| `torch` (`2.6.0+cu126`) / `soundfile` (`0.14.0`) | **BSD-3-Clause** | Safe for commercial use. |
| `librosa` (`0.11.0`) | **ISC** | Safe for commercial use. |
| `swift502/Sketchbook` (`engine/vehicles/car.glb`) | **MIT** | Copyright (c) 2020 swift502. |
| `audio/LICENSE-claude-animated-shorts` | **MIT** | Copyright (c) 2026 Mr omi (code/SFX scripts). |

### 2. Bundled Fonts, Models & Textures (Clear Licenses)
| Asset | Source / Count | License | Rule |
|---|---|---|---|
| Fonts (`Montserrat`, `LilitaOne`, `PatrickHand`) | `engine/fonts/` | **SIL OFL 1.1** | Free to use in videos & embed; keep `OFL*.txt`. |
| KayKit Furniture Bits & Restaurant Bits | `engine/kits/kaykit-*` | **CC0 1.0** | Free personal & commercial; credit optional (Kay Lousberg). |
| Kenney Car Kit (3.1) | `engine/vehicles/kenney/` | **CC0 1.0** | Free personal & commercial; credit optional (Kenney). |
| Kenney City Kits (Suburban, Commercial, Roads, Building) | Referenced in docs (`kenney-assets.md`) | **CC0 1.0** | Not bundled in repo (machine junction only in author's setup). |
| Styloo Kitchen Pack | `engine/kits/styloo-kitchen/` | **CC0 1.0** | Free personal & commercial. |
| Polyfork GLB models (`engine/models/`) | **72 cached models** across 13 kits (`open-plan`, `hospital-kit`, `school`, `office`, etc.) | **CC BY 4.0** (`.glb` files) | Free in commercial videos without attribution; **do NOT share/re-upload the `.glb` files without credit**. |
| Shuriken Studio GLB models (`engine/models/`) | **59 cached models** (`sk-*.glb`) | **Shuriken Free Model License** | Free in personal/commercial videos, no credit needed; **never share/upload raw model files**. |

### 3. Items to Verify / Swap Before Commercial Publishing
| Asset | Location | Finding / Risk |
|---|---|---|
| **Background music `bg.mp3`** | `engine/audio/bg.mp3` (`149.7s`) | **No license file & no embedded artist/copyright metadata.** As `roblox-reels/SKILL.md` also warns, swap in a music track you explicitly have rights to before monetizing. |
| **Terrain normal/color textures** | `engine/textures/` (`rock`, `slate`, `ground`, `mud`, `leafygrass`, `glacier` + `_n`) | From `github.com/MaximumADHD/Roblox-Materials` — **no license file**; originally Roblox terrain materials. |
| **Roblox-style outfits, hairs, & faces** | `engine/outfits/`, `engine/hair/`, `engine/faces/` | Bundled without separate third-party license files; avoid redistributing asset packs or claiming Roblox affiliation. |
| **`sfx-kit/*.wav`** | `engine/audio/sfx-kit/` | Bundled alongside `LICENSE-claude-animated-shorts` (MIT) with no separate provenance manifest. |
| **Chatterbox model weights / voice prompt** | HuggingFace cache & `scripts/_voice_audition/` | Check Resemble AI Chatterbox model card / HF terms if distributing commercially, and only clone voices you have rights to use. |
