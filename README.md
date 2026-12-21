<div align="center">

# GenAnimation

**A free Antigravity skill & unified local video-generation pipeline.**<br/>
Turn one idea into polished animated videos on **your own GPU** — using **barely any tokens**.

![GenAnimation Styles — Stickman, Shadow Art, 3D Shorts, and Your Own Style](docs/assets/styles_grid.jpg)

</div>

---

## Why GenAnimation?

- **Free & open — no paywall traps:** Runs directly on your machine using your own GPU and barely any tokens inside Antigravity.
- **3 built-in styles + unlimited custom styles:** Start with `2.5D` stickman, `2D` shadow art, or `3D` shorts — or **teach Antigravity any new style you imagine**.
- **One shared toolbox, zero bloat:** All pipelines share a single launcher, audio/TTS route, and toolset while keeping outputs completely separate.
- **Built-in live monitor website:** Dark-charcoal retro CRT dashboard (**no API key required**) showing every step light up in real time.
- **No manual tool hunting:** Antigravity reads [`AGENTS.md`](AGENTS.md) and automatically checks & installs missing prerequisites for you.

---

## Quick Start (Zero Manual Setup)

Just open or point **Antigravity** at this repo and say:

> Use `https://github.com/Unfeezant/GenAnimation` to set up everything and make a video for me.

Antigravity reads [`AGENTS.md`](AGENTS.md) and automatically:
1. Checks and installs any missing tools (`Python 3.12`, `FFmpeg / FFprobe`, `Node.js LTS`) via `winget`.
2. Creates the shared `.venv` and installs required packages (no manual downloads needed).
3. Launches the **live dark monitor** in your browser (`http://127.0.0.1:8787`, no API key required).
4. Asks for your **video idea** and **style** (`2.5d`, `2d`, `roblox`, or a brand-new custom style).

### Manual CLI Launcher

If you prefer running pipelines directly:

```powershell
# 2.5D Stickman
.\run.ps1 -Pipeline 2.5d -Step all

# 2D Shadow Art
.\run.ps1 -Pipeline 2d -Step all

# 3D Shorts
.\run.ps1 -Pipeline roblox -Step all
```

---

## Example Videos

Every video below was rendered with the final pipeline and lives in [`examples/`](examples/):

| Example | Style | File |
| --- | --- | --- |
| **Full System Showcase** *(made by Antigravity itself)* | Overview (`1920×1080`, `62s`) | [`examples/showcase.mp4`](examples/showcase.mp4) |
| **2.5D Stickman Animation** | `2.5D(stickman)/` | [`examples/stickman_25d_example.mp4`](examples/stickman_25d_example.mp4) |
| **2D Shadow-Puppet Mythology** | `2D_characters/` | [`examples/shadow_art_2d_example.mp4`](examples/shadow_art_2d_example.mp4) |
| **3D Roblox-Style Short** | `Roblox_characters/` | [`examples/roblox_3d_example.mp4`](examples/roblox_3d_example.mp4) |

---

## How It Works: One Toolbox, Separate Outputs

![Unified Shared Toolbox Feeding Three Separate Styles](docs/assets/flow_diagram.jpg)

Instead of duplicating FFmpeg, TTS, and helper scripts across folders, every style calls the same shared routes in `shared/` and writes clean, independent MP4s.

---

## Live Monitor Website (No API Key Required)

GenAnimation includes a zero-dependency local web dashboard in [`shared/monitor/`](shared/monitor/) that tracks every tool running live with progress percentages and flow state.

![GenAnimation Dark Retro CRT Live Pipeline Monitor](docs/assets/live_monitor.png)

Launch it anytime:

```powershell
.\.venv\Scripts\python.exe shared\monitor\server.py --port 8787 --open
```

Then open **`http://127.0.0.1:8787`**. Running any pipeline via `run.ps1` opens it automatically and streams live progress to `shared/monitor/active_job.json`.

---

## Roadmap: Going 100% Local

![Roadmap — Next Up: 100% Local on Your Device Without Antigravity](docs/assets/local_roadmap.jpg)

- [x] Unified shared toolbox with zero duplicate routes
- [x] Automatic Antigravity setup instructions in [`AGENTS.md`](AGENTS.md)
- [x] Built-in local dark CRT monitor website (no API key required)
- [x] Extensible workflow to teach Antigravity custom video styles
- [ ] **Fully standalone local app** — remove Antigravity completely so everything runs 100% locally on your own device (zero cloud, zero API keys, zero tokens)

---

## Repository Layout

```text
GenAnimation/
├── 2.5D(stickman)/       # 2.5D stickman animation pipeline
├── 2D_characters/        # 2D shadow-puppet storytelling pipeline
├── Roblox_characters/    # 3D Roblox-style shorts pipeline
├── shared/               # Shared tools, audio helpers, TTS & live monitor website
│   └── monitor/          # Local dark-charcoal CRT progress monitor (no API key)
├── examples/             # Curated example renders + full showcase video
├── docs/                 # README screenshots & third-party license notices
│   ├── assets/           # Screenshots embedded in this README
│   └── THIRD_PARTY_LICENSES.md
├── AGENTS.md             # Automatic setup, monitor & continuity rules for Antigravity
└── run.ps1               # Unified single launcher for all three pipelines
```

---

## Credits & Licenses

- **Powered by [Remotion](https://github.com/remotion-dev/remotion)** — used for programmatic video rendering, timelines, and transitions in the `2.5D(stickman)/` pipeline. *(Remotion is free for individuals and teams up to 3; see the Remotion License details in the link below.)*
- Third-party licenses, upstream attributions, and trademark disclaimers are stored in [`docs/THIRD_PARTY_LICENSES.md`](docs/THIRD_PARTY_LICENSES.md) to keep the repository root clean.

*Note: Roblox and Roblox Studio are trademarks of Roblox Corporation. This project is not affiliated with, endorsed by, or sponsored by Roblox Corporation.*
