# System Architecture

## Design Goals
1. **Local-first & zero extra subscriptions:** No runtime dependency on paid LLM APIs. Claude Code (Pro) and Antigravity are used interactively for writing and code edits.
2. **Provider-agnostic adapters:** Image generation, TTS/audio, and animation implement abstract Python interfaces (`src/studio/adapters/`).
3. **Minimal Claude token footprint:** Deterministic tasks (schema validation, storyboard formatting, asset tracking, subtitle building, FFmpeg rendering, OpenToonz scaffolding) execute in Python with compact CLI output.
4. **High YouTube quality:** Quality gates ensure approved assets, 1080p H.264 output, loudness-normalized audio, and Devanagari-safe subtitles.

## High-Level Data Flow
```text
Topic / Story Input (JSON)
  └─ Module A: story.py        ──▶ script.json + script.md (provenance-tagged)
  └─ Module B: storyboard.py   ──▶ storyboard.json + storyboard.md
  └─ Module C: assets.py       ──▶ assets/manifest.json + PNGs (via ImageAdapter)
  └─ Module D: animation.py    ──▶ animation/plan.json (still_motion or opentoonz)
  └─ Module E: audio.py        ──▶ audio/mix_plan.json + WAVs (via TTSAdapter/local)
  └─ Module F: renderer.py     ──▶ output/subtitles.ass + output/final_1080p.mp4 (FFmpeg)
                                   (optional manual polish in Kdenlive)
```

## Adapter Interfaces
| Domain | Base Class | Milestone 1 Adapter | Future Swappable Adapters |
|---|---|---|---|
| Image Gen | `ImageGeneratorAdapter` | `PlaceholderImageAdapter` (Pillow) | `ComfyUIAdapter` (local API on `127.0.0.1:8188`) |
| Audio/TTS | `TTSAdapter` | `LocalFileTTSAdapter` (user recordings / test tone) | Piper / Coqui / Indic TTS (local) |
| Animation | `AnimationAdapter` | `FFmpegMotionAdapter` (`still_motion`) | `OpenToonzAdapter` (project/scene scaffolding) |
| Video Styles | `VideoStyleAdapter` (`src/studio/adapters/styles/`) | `tholu_bommalata_shadow_puppet` | `stickman_motivation`, `kinetic_text`, future styles |

## Hardware Profile (Current Machine)
- **GPU:** NVIDIA RTX 4050 Laptop (6 GB VRAM) → ComfyUI defaults target low-VRAM SD 1.5 workflows (`--lowvram`, 512–768px base + upscale if desired).
- **RAM:** 16 GB → Run heavy GUI/AI tools sequentially (generate in ComfyUI → close → edit in Krita/OpenToonz → render in FFmpeg).
- **Storage:** Portable repo root; optional ComfyUI portable on `E:\ComfyUI_windows_portable`.
