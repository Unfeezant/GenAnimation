# Shared Agent Instructions (Portable Stickman Remotion Pipeline)

- **Scope:** This folder is a self-contained, portable video-generation pipeline for silent 2D/2.5D articulated stickman motivational videos rendered with **Remotion 4.0.550** (React + SVG) and orchestrated by the **Python 3.12** `studio` CLI.
- **Python:** Use `.venv\Scripts\python.exe` (falls back to `..\.venv\Scripts\python.exe` or `python` on `PATH` via `run.ps1`).
- **Entrypoint:** `.\run.ps1` or `.venv\Scripts\python.exe -m studio <command>` (`check`, `list-styles`, `render-style`, `dashboard`).
- **Config:** `config/studio.yaml` + optional `.env` overrides (never hardcode local secrets or absolute user paths in `src/`, `remotion/src/`, or docs).
- **Skills:** Official Remotion Agent Skills are bundled in `.agents/skills/` and auto-load for Remotion tasks.
- **Visual Direction:**
  - Silent visual storytelling (no voiceover — motivational music + synced SFX/beats only).
  - Bold black-outlined, gradient-shaded articulated SVG stickmen (`remotion/src/stickman/Stickman.tsx`) with 2-bone analytical IK, expressive faces, secondary motion, and subtle floor reflections.
  - Classical animation principles: anticipation, volume-preserving squash & stretch, follow-through, easing, overlapping action, and secondary motion.
  - Fast-paced multi-shot editing (~3.5–5.5s per beat) with parallax backgrounds, dynamic camera rig, impact bursts, and clean safe margins for labels.
- **Quality Gate:** Never claim success from compilation alone. After any composition change:
  1. Run `npx tsc --noEmit` in `remotion/`.
  2. Render the actual MP4 (`.\run.ps1 -Stage render -Episode <path>`).
  3. Extract keyframes with FFmpeg and visually inspect every scene for overlap, clipping, timing, and prop contact before finishing.
- **Style & Quality Guide:** Before creating a new story, read [docs/decisions.md](docs/decisions.md) (story rules, pacing, and regression checklist) and inspect the rendered previews in `examples/style_frames/` (`out_*.jpg`).
- **Docs:** See [README.md](README.md), [docs/architecture.md](docs/architecture.md), [docs/decisions.md](docs/decisions.md), [docs/LICENSES.md](docs/LICENSES.md), and [SETUP_ANOTHER_DEVICE.txt](SETUP_ANOTHER_DEVICE.txt).
