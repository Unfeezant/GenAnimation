# AGENTS.md — Portable Pipeline Instructions for Coding Agents

Applies to Google Antigravity, Claude Code, and any coding agent opened inside `pipeline\`.

## Shared Documentation (Portable Relative Links)
- [docs/architecture.md](docs/architecture.md) — Module boundaries and adapter interfaces
- [docs/pipeline.md](docs/pipeline.md) — Modules A–F production workflow, vocal emotion, pacing, and quality rules
- [docs/visual_style.md](docs/visual_style.md) — Visual style, palette, framing, and typography
- [docs/character_bible.md](docs/character_bible.md) — Character consistency specs
- [docs/decisions.md](docs/decisions.md) — Architectural Decision Records (ADRs)
- [docs/LICENSES.md](docs/LICENSES.md) — Third-party library, model, and font licenses
- [SETUP_ANOTHER_DEVICE.txt](SETUP_ANOTHER_DEVICE.txt) — Complete new-device setup guide (exact Python 3.12 / CUDA / FFmpeg / `HF_TOKEN` steps)
- [run.ps1](run.ps1) — Portable PowerShell 5.1 runner (`-CheckOnly`, `-VoiceBackend indic_parler|edge_hindi`, `-Episode`, `-Dashboard`)

## First-Time Setup When Opened on a New Device
If `.venv` or dependencies are not installed yet, follow [SETUP_ANOTHER_DEVICE.txt](SETUP_ANOTHER_DEVICE.txt) (or ask the user whether they want **Option A: local GPU `indic_parler` with `HF_TOKEN`**, or **Option B: zero-token `edge_hindi`**) and verify with `.\run.ps1 -CheckOnly`.

## Hard Constraints
1. **Python 3.12** via `.venv\Scripts\python.exe` (or `..\.venv\Scripts\python.exe`).
2. **Low-cost, local-first:** No paid runtime APIs. Local GPU `indic_parler` (`ai4bharat/indic-parler-tts`) is the default TTS backend (`edge_hindi` available as fallback).
3. **Hardware aware:** Windows 11, 6 GB+ VRAM GPU (tested on RTX 4050 Laptop 6141 MiB), 16 GB RAM. Run `indic_parler` in `fp16` on CUDA.
4. **Quality & Storytelling Rules:**
   - Finalize detailed cause-and-effect `script.md` + `episode.json` **before** animating.
   - Produce **one part at a time**, targeting **~55–75s** across **9–12 unique, non-repeating scenes**.
   - Craft fresh, story-specific background scenes whenever possible; never reuse the same scene twice.
   - Every scene must specify a dramatic `emotion` (`hook_intense`, `awe`, `dread`, `rage`, `devotion`, `panic`, `sorrow`, `triumph`).
   - Keep mid-sentence pauses tight (`<= 0.22s`), and leave a slightly longer pause on screen changes (`pad_before: 0.14s`, `pad_after: 0.35s–0.45s`).
   - Export `1080×1920 @ 30 fps`, H.264 `crf 18`, `yuv420p`, 48 kHz stereo AAC, `-14 LUFS` loudness normalization.
5. **Safety:** Never commit `.env` or tokens. Never overwrite existing assets without checking. Always verify rendered keyframes + `ffprobe` before finishing.
