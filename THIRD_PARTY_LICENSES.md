# GenAnimation — Unified Third-Party Licenses & Attribution Notices

> **Master license index** combining notices for all three pipelines in `GenAnimation/`:
> `2.5D(stickman)/`, `2D_characters/`, and `Roblox_characters/`, plus `shared/`.
> Updated **2026-12-21** after consolidating shared tools and removing duplicate `ffmpeg-static` and `msedge-tts` routes.
> This file is informational and does not constitute legal advice.

---

## Trademark Disclaimer

**Roblox** and **Roblox Studio** are trademarks of Roblox Corporation. This project and any videos generated with it are **not affiliated with, endorsed by, or sponsored by Roblox Corporation**.

---

## 1. Shared Tools & Runtimes (`GenAnimation/shared/`, `.venv/`, System PATH)

| Component | Path / Source | License | Notes |
|---|---|---|---|
| **Python runtime & core packages** (`PyYAML`, `pydantic`, `Pillow`, `numpy`) | `GenAnimation/.venv/` | BSD / MIT / HPND | Single shared Python 3.12 venv used by all 3 pipelines. |
| **`edge-tts`** (free neural TTS) | `shared/tts/edge_tts_cli.py` (via `.venv/`) | Open-source client; Microsoft service terms | Replaces duplicate Node `msedge-tts`. Used as the single Edge TTS route for `2D_characters` and `Roblox_characters`. |
| **FFmpeg & FFprobe** | System `PATH` (e.g., `ffmpeg 9.1-full_build-www.gyan.dev`) | LGPL / GPL | Single shared binary route for all 3 pipelines (`ffmpeg-static` removed). Comply with FFmpeg redistribution terms if distributing binaries. |
| **Node.js / npm / npx** | System `PATH` | MIT (upstream) | Shared runtime for `2.5D(stickman)/remotion/` and `Roblox_characters/engine/`. |
| **`shared/studio_core/`** & **`shared/resolve_tools.ps1`** | `shared/` | Local workspace code | Consolidated config, checker, logging, runtime state, and WAV I/O helpers. |

---

## 2. `2.5D(stickman)/` — Stickman Remotion Pipeline

| Component | Location | License | Notes |
|---|---|---|---|
| **Remotion Agent Skills** (`remotion-dev/antigravity-plugin`) | `.agents/skills/` | **MIT** | Preserved copy at `2.5D(stickman)/docs/remotion-plugin-LICENSE` (Copyright (c) 2026 Remotion). |
| **Remotion Framework** (`remotion`, `@remotion/cli`, `@remotion/media`, `@remotion/transitions`, `@remotion/eslint-config-flat` `4.0.550`) | `remotion/package.json` | **Remotion License** | Free for individuals and teams up to 3 people. Companies with 4+ people require a Remotion Company License for commercial production rendering. See `https://www.remotion.dev/docs/license/pricing`. |
| **Music & SFX** | `remotion/public/music/`, `remotion/public/sfx/` | Local procedural | 100% locally synthesized via Python/`numpy`; zero external audio clips bundled. |
| **Fonts** | System fallback stacks | System | No third-party `.ttf`/`.otf` files redistributed. |
| **Runtime JS deps** (`react`, `typescript`, `eslint`, `prettier`) | `remotion/package.json` | Upstream OSS licenses | Installed locally via `npm ci`. |

---

## 3. `2D_characters/` — Tholu Bommalata Mythology Pipeline

| Component | Location / Source | License / Terms | Notes |
|---|---|---|---|
| **`ai4bharat/indic-parler-tts`** | Hugging Face gated repo | Model card terms | Requires accepting terms at `https://huggingface.co/ai4bharat/indic-parler-tts` and personal `HF_TOKEN`. Do not redistribute weights. |
| **ML/Audio Python deps** (`torch`, `torchaudio`, `transformers`, `accelerate`, `parler-tts`, `soundfile`, `sentencepiece`, `protobuf`) | `.venv/` | BSD / Apache-2.0 / MIT | Installed via `pip` on the user's machine. |
| **Edge TTS fallback** (`hi-IN-MadhurNeural`, `hi-IN-SwaraNeural`) | Shared `edge-tts` | Microsoft service terms | Optional no-GPU/no-token fallback via `-VoiceBackend edge_hindi`. |
| **Typography** | Windows system serif fonts (`georgiab.ttf`, `timesbd.ttf`, etc.) | System | Used at runtime only; no proprietary fonts bundled. |
| **Music & SFX** | `src/studio/modules/sfx.py` | Local procedural | 100% locally synthesized temple/earth-crack SFX via `shared/studio_core/audio_io.py`. |

---

## 4. `Roblox_characters/` — 3D Shorts Pipeline

### 4a. Software, Skills & Dependencies

| Component | Version / Path | Author / Source | License | Notes |
|---|---|---|---|---|
| `roblox-in-this-town` skill | `.agents/skills/roblox-in-this-town/` | Copyright (c) 2026 contributors (`29Sandesh/roblox-in-this-town`) | **MIT** | Preserved at `Roblox_characters/.agents/skills/roblox-in-this-town/LICENSE`. |
| `LICENSE-claude-animated-shorts` | `engine/audio/LICENSE-claude-animated-shorts` | Copyright (c) 2026 Mr omi | **MIT** | Audio/SFX mixing scripts; license file preserved intact. |
| `three` | `^0.187.0` (`engine/package.json`) | three.js contributors | **MIT** | 3D renderer. |
| `puppeteer` | `^25.16.0` (`engine/package.json`) | Google / Puppeteer contributors | **Apache-2.0** | Headless Chrome rendering automation. |
| `chatterbox-tts` | `0.1.7` (`.venv/`) | Copyright (c) 2025 Resemble AI | **MIT** | Local voice synthesis library. |
| `faster-whisper` | `1.2.1` (`.venv/`) | Systran / faster-whisper contributors | **MIT** | Local word-level timestamp alignment. |
| `torch` / `torchaudio` | `2.6.0+cu126` (`.venv/`) | PyTorch contributors | **BSD-3-Clause** / **BSD-2-Clause** | CUDA deep-learning runtime. |
| `soundfile` / `librosa` / `numpy` | `0.14.0` / `0.11.0` / `1.26.4` | Respective contributors | **BSD-3-Clause** / **ISC** / **BSD-3-Clause** | Audio I/O & analysis (`numpy` bundles OpenBLAS, libquadmath). |
| `roblox-shorts-engine` (upstream code) | `engine/` (excluding local `chatterbox_voice.py` and `story*.json`) | `khushhhh-ux/roblox-shorts-engine` | **No root LICENSE file** | Keep local; do not publicly redistribute upstream source code without permission. |

### 4b. Permissive / CC0 Bundled Assets

| Asset | Path | Creator / Source | License | Preserved File |
|---|---|---|---|---|
| **Montserrat** (`Bold`, `SemiBold`) | `engine/fonts/Montserrat-*.ttf` | The Montserrat.Git Project Authors | **SIL OFL 1.1** | `Roblox_characters/engine/fonts/OFL.txt` |
| **Lilita One** (`Regular`) | `engine/fonts/LilitaOne-Regular.ttf` | Juan Montoreano (RFN: `Lilita`) | **SIL OFL 1.1** | `Roblox_characters/engine/fonts/OFL-LilitaOne.txt` |
| **Patrick Hand** (`Regular`) | `engine/fonts/PatrickHand-Regular.ttf` | Patrick Wagesreiter | **SIL OFL 1.1** | `Roblox_characters/engine/fonts/OFL-PatrickHand.txt` |
| **KayKit: Furniture Bits (1.0)** | `engine/kits/kaykit-furniture/` | Kay Lousberg | **CC0 1.0** | `Roblox_characters/engine/kits/kaykit-furniture/LICENSE.txt` |
| **KayKit: Restaurant Bits (1.0)** | `engine/kits/kaykit-restaurant/` | Kay Lousberg | **CC0 1.0** | `Roblox_characters/engine/kits/kaykit-restaurant/LICENSE.txt` |
| **Free Kitchen Asset Pack** | `engine/kits/styloo-kitchen/` | styloo (`styloo.itch.io/kitchen`) | **CC0 1.0** | `Roblox_characters/engine/kits/styloo-kitchen/LICENSE.txt` |
| **Car Kit (3.1)** | `engine/vehicles/kenney/` | Kenney (`www.kenney.nl`) | **CC0 1.0** | `Roblox_characters/engine/vehicles/kenney/License.txt` |
| **Sketchbook Car** (`car.glb`) | `engine/vehicles/car.glb` | Copyright (c) 2020 swift502 | **MIT** | `Roblox_characters/engine/vehicles/LICENSE.txt` |

### 4c. Cached 3D Models (Use in Videos OK — Do NOT Redistribute Raw `.glb` Files)

- **Polyfork (`72` `.glb` files, `13` kits)** — **CC BY 4.0** (free for rendered videos including commercial; credit/link/indicate changes if raw `.glb` files are ever shared).
- **Shuriken Studio (`60` `.glb` files, `14` kits)** — **Shuriken Free Model License** (`shuriken.studio`; free for personal and commercial rendered videos; **raw model files may NOT be redistributed**).

### 4d. Assets Without Verified Licenses (Keep Local / Verify Before Commercial Use)

| Asset | Path / Count | Status / Recommended Action |
|---|---|---|
| **Background music (`bg.mp3`)** | `engine/audio/bg.mp3` (1 file) | No license/metadata. Use `"music": "score"` (procedural) or replace before monetizing. |
| **Sound effects (`sfx-kit/`)** | `engine/audio/sfx-kit/` (11 `.wav` files) | No per-file provenance manifest. Verify or replace with CC0 / procedural SFX before commercial distribution. |
| **Voice cloning prompt (`voice_warm_a.wav`)** | `scripts/_voice_audition/voice_warm_a.wav` | Unverified provenance. Replace with your own recorded or authorized voice sample. |
| **Terrain textures (12 files)** | `engine/textures/` (`glacier`, `ground`, `leafygrass`, `mud`, `rock`, `slate` + `_n.jpg`) | Per `engine/textures/LICENSE.txt`: Roblox Modern terrain materials from `github.com/MaximumADHD/Roblox-Materials` (no license file). Keep local; do not redistribute. |
| **Outfits, Hair & Faces** | `engine/outfits/` (299), `engine/hair/` (29), `engine/faces/` (182) | No separate license files. Keep local; do not redistribute raw packs or claim Roblox affiliation. |
| **Chatterbox pretrained weights** | `~/.cache/huggingface/` | Review Resemble AI's Hugging Face model card before commercial redistribution. |

---

## 5. Preserved Upstream License Files (Do Not Delete)

Upstream legal files remain alongside their respective assets/code as required by MIT, SIL OFL 1.1, and CC0 terms:

- `2.5D(stickman)/docs/remotion-plugin-LICENSE`
- `Roblox_characters/.agents/skills/roblox-in-this-town/LICENSE`
- `Roblox_characters/engine/audio/LICENSE-claude-animated-shorts`
- `Roblox_characters/engine/fonts/OFL.txt`
- `Roblox_characters/engine/fonts/OFL-LilitaOne.txt`
- `Roblox_characters/engine/fonts/OFL-PatrickHand.txt`
- `Roblox_characters/engine/kits/kaykit-furniture/LICENSE.txt`
- `Roblox_characters/engine/kits/kaykit-restaurant/LICENSE.txt`
- `Roblox_characters/engine/kits/styloo-kitchen/LICENSE.txt`
- `Roblox_characters/engine/textures/LICENSE.txt`
- `Roblox_characters/engine/vehicles/LICENSE.txt`
- `Roblox_characters/engine/vehicles/kenney/License.txt`

---

## 6. Optional Video Description Credit Snippet (Roblox 3D)

```text
Not affiliated with or endorsed by Roblox Corporation.
3D models & props include assets from Polyfork (CC BY 4.0), Shuriken Studio, KayKit (CC0), Kenney (CC0), Styloo (CC0), and Sketchbook (MIT).
Fonts: Montserrat, Lilita One, and Patrick Hand (SIL Open Font License 1.1).
```
