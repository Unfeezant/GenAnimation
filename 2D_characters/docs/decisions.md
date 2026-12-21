# Architectural Decisions (ADRs)

## ADR-001: Python 3.12 via Explicit `.venv`
- **Date:** 2026-12-19
- **Decision:** Always run studio tooling through `.venv\Scripts\python.exe` created with `py -3.12`.
- **Reason:** System default `python` resolves to 3.14.3, whereas Python 3.12.10 has mature ecosystem compatibility.

## ADR-002: Zero Paid Claude API Dependency
- **Date:** 2026-12-19
- **Decision:** Production code never calls the Anthropic paid API. Story writing and code edits happen interactively via Claude Pro / Antigravity; deterministic pipeline tasks run locally in Python.
- **Reason:** Avoid recurring API costs and honor user's budget constraint.

## ADR-003: Minimal Token Footprint + High Video Quality
- **Date:** 2026-12-19
- **Decision:** Keep `CLAUDE.md` and `STATE.md` compact; emit concise CLI summaries; run FFmpeg at YouTube-ready 1080p H.264 (`crf 19`, `yuv420p`) and 48 kHz AAC (`loudnorm -14 LUFS`).
- **Reason:** Maximize finished video quality while preserving Claude Pro usage limits.

## ADR-004: Honest Two-Tier Animation Strategy
- **Date:** 2026-12-19
- **Decision:** Default Milestone 1 mode is `still_motion` (layered stills + eased FFmpeg camera motion + crossfades). `opentoonz` mode scaffolds project folders for true 2D rigging/animation later.
- **Reason:** Deliver a working end-to-end video quickly without overclaiming that pan/zoom stills are full animation.

## ADR-005: ComfyUI CUDA 12.6 on `E:\` with DreamShaper 8 (Low-VRAM SD 1.5)
- **Date:** 2026-12-19
- **Decision:** Switched ComfyUI portable `v0.49.0` to the **CUDA 12.6** build (`torch 2.14.1+cu126`) at `E:\ComfyUI_windows_portable` with `DreamShaper_8_pruned.safetensors` (`1.99 GB`) and `--lowvram` launcher (`run_nvidia_gpu_lowvram.bat`). Generates at `768×432` and Lanczos-upscales to `1920×1080`.
- **Reason:** Default ComfyUI portable bundled CUDA 13.0 which crashed on NVIDIA driver `573.05` (max CUDA 12.8). CUDA 12.6 + SD 1.5 runs reliably and fast on RTX 4050 (6 GB VRAM).

## ADR-006: Skip OmniRoute for Now
- **Date:** 2026-12-19
- **Decision:** Do not install OmniRoute globally right now.
- **Reason:** OmniRoute requires bringing your own third-party API keys/OAuth accounts and adds RAM overhead on a 16 GB system.

## ADR-007: Pivot to 9:16 Tholu Bommalata Shadow-Puppet Theater + Hinglish Captions
- **Date:** 2026-12-19
- **Decision:** After reviewing user reference `Example.mp4`, locked the studio's primary format to **9:16 vertical (`1080×1920 @ 30 fps`)**, art style to **traditional Indian shadow-puppet theater (*Tholu Bommalata*)** with articulated cut-out puppets (pin-joint hinges, control rods, backlit glow), and captions to **bilingual Hinglish** (English/Latin alphabets, centered serif small-caps, word-by-word mint-cyan `#8BE0C4` highlight).
- **Reason:** Delivers genuine, smooth 2D character animation, 100% character consistency across episodes, distinctive cultural authenticity, and zero AI video VRAM overhead on RTX 4050 (6 GB). ComfyUI remains optional for background textures/motifs.
