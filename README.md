# GenAnimation

A free **Antigravity skill** and unified local video-generation pipeline that turns a single idea into polished animated videos on **your own GPU** — using **barely any tokens**.

- **3 built-in styles** (`2.5D` stickman, `2D` shadow art, `3D` shorts) powered by one shared toolbox with separate, clean outputs
- **Trainable for any style** — teach Antigravity new visual rules, examples, and layouts to build your own styles
- **Built-in live monitor website** (dark charcoal retro CRT dashboard, **no API key required**)
- **Roadmap:** planning to remove Antigravity completely so the whole pipeline runs **100% locally on your own device**

---

## Example Videos

Every clip below was generated directly with the final pipeline and lives in [`examples/`](examples/):

| Example | Style | File |
| --- | --- | --- |
| Full System Showcase *(made by Antigravity itself)* | Overview (`1920×1080`, `62s`) | [`examples/showcase.mp4`](examples/showcase.mp4) |
| 2.5D Stickman Animation | `2.5D(stickman)/` | [`examples/stickman_25d_example.mp4`](examples/stickman_25d_example.mp4) |
| 2D Shadow-Puppet Mythology | `2D_characters/` | [`examples/shadow_art_2d_example.mp4`](examples/shadow_art_2d_example.mp4) |
| 3D Roblox-Style Short | `Roblox_characters/` | [`examples/roblox_3d_example.mp4`](examples/roblox_3d_example.mp4) |

---

## Live Monitor Website (No API Key Required)

GenAnimation includes a zero-dependency local web dashboard in [`shared/monitor/`](shared/monitor/) that shows every pipeline tool lighting up in real time with progress percentages and flow state.

Start it anytime:

```powershell
.\.venv\Scripts\python.exe shared\monitor\server.py --port 8787 --open
```

Then open **`http://127.0.0.1:8787`**. Running any pipeline step through `run.ps1` automatically launches the monitor and streams live progress to `shared/monitor/active_job.json`.

---

## Repository Layout

```text
GenAnimation/
├── 2.5D(stickman)/       # 2.5D stickman animation pipeline
├── 2D_characters/        # 2D shadow-puppet storytelling pipeline
├── Roblox_characters/    # 3D Roblox-style shorts pipeline
├── shared/               # Shared tools, audio helpers, TTS & live monitor website
│   └── monitor/          # Local dark-charcoal CRT progress monitor (no API key)
├── examples/             # Curated example renders + showcase video
├── docs/                 # Documentation & third-party license notices
│   └── THIRD_PARTY_LICENSES.md
├── AGENTS.md             # Antigravity workflow rules
└── run.ps1               # Unified single launcher for all three pipelines
```

---

## Quick Start

1. Make sure **Python 3.12**, **FFmpeg / FFprobe**, and **Node.js LTS** are installed.
2. Run a pipeline using the single root launcher:

```powershell
# 2.5D Stickman
.\run.ps1 -Pipeline 2.5d -Step all

# 2D Shadow Art
.\run.ps1 -Pipeline 2d -Step all

# 3D Shorts
.\run.ps1 -Pipeline roblox -Step all
```

3. For agent-driven runs inside Antigravity, see [`AGENTS.md`](AGENTS.md) — just share your idea and pick a style (or teach it a brand-new style).

---

## Roadmap

- [x] Unified shared toolbox with zero duplicate routes
- [x] Built-in local live monitor website (no API key required)
- [x] Extensible workflow for training Antigravity on custom video styles
- [ ] **Fully standalone local app** — remove Antigravity completely so everything runs 100% locally on your own device

---

## Licenses & Attribution

Third-party licenses, upstream attributions, and trademark disclaimers have been organized in [`docs/THIRD_PARTY_LICENSES.md`](docs/THIRD_PARTY_LICENSES.md) to keep the repository root clean.

*Note: Roblox and Roblox Studio are trademarks of Roblox Corporation. This project is not affiliated with, endorsed by, or sponsored by Roblox Corporation.*
