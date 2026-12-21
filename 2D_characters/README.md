# Portable Tholu Bommalata Video Pipeline

Self-contained copy of the active 9:16 Hindu mythology shadow-puppet video pipeline (`1080×1920 @ 30 fps`, H.264, 48 kHz AAC `-14 LUFS`, local GPU expressive Hindi TTS + Hinglish serif captions).

## Folder Layout
- `AGENTS.md` — Portable agent instructions (auto-loaded when opening `pipeline\` in Antigravity)
- `.agents\skills\tholu-bommalata-production\SKILL.md` — Auto-loaded production workflow skill
- `src\studio\` — Core Python package, puppet renderer (`shadow_puppet.py`), local GPU TTS (`indic_parler.py`), fallback `edge_hindi.py`, SFX generator, and local dashboard
- `config\studio.yaml` — Tool & render configuration
- `docs\` — Architecture, pipeline rules, visual style, character bible, ADRs, and `LICENSES.md`
- `memory\asset_registry.json` — Reusable puppet/stage catalog
- `projects\markandeya_kalantaka_demo\` — Representative 9-scene input example (`script.md` + `episode.json`)
- `run.ps1` — PowerShell 5.1 runner (`-CheckOnly`, `-ListStyles`, `-Episode`, `-Dashboard`, `-Python`)
- `SETUP_ANOTHER_DEVICE.txt` — Complete step-by-step setup guide for a new machine

## Choose Your Voiceover Backend (Required Before First Render)
Copy `.env.example` to `.env` (`Copy-Item .env.example .env`) and pick **one** option:

1. **Local GPU Emotional Hindi (`indic_parler` — Default):**
   - **Requires a free Hugging Face token (`HF_TOKEN`).**
   - Step 1: Accept terms at https://huggingface.co/ai4bharat/indic-parler-tts
   - Step 2: Create a free **Read** token at https://huggingface.co/settings/tokens
   - Step 3: Put `HF_TOKEN=hf_...` inside `pipeline\.env` (and optionally `HF_HOME=E:\hf_cache`).
2. **Free Online Hindi Neural Voices (`edge_hindi` — Zero Token / Zero GPU Needed):**
   - No `HF_TOKEN` or PyTorch GPU required (`hi-IN-MadhurNeural` / `hi-IN-SwaraNeural` with emotion EQ/rate/pitch).
   - Run with: `.\run.ps1 -VoiceBackend edge_hindi` (or set `STUDIO_TTS_BACKEND=edge_hindi` in `.env` or `"tts_backend": "edge_hindi"` in `episode.json`).
3. **Custom / Recorded Narration:** Swap `TTSAdapter` in `src\studio\adapters\tts\`.

## Quick Start
```powershell
# 1. Verify environment
.\run.ps1 -CheckOnly

# 2. Render the included example episode
.\run.ps1 -Episode projects\markandeya_kalantaka_demo\episode.json

# 3. Optional: launch the local progress dashboard (http://127.0.0.1:8765)
.\run.ps1 -Dashboard
```

## Defaults
- **TTS Backend:** `indic_parler` (`ai4bharat/indic-parler-tts`, `fp16` on CUDA, mid-sentence pauses trimmed `<= 0.22s`)
- **Screen-Change Pauses:** `pad_before = 0.14s`, `pad_after = 0.36s` (`0.45s` finale)
- **Target Video:** `1080×1920`, `30 fps`, H.264 `crf 18`, `yuv420p`, AAC `48 kHz` stereo, `-14 LUFS`

## Third-Party Licenses
See [docs/LICENSES.md](docs/LICENSES.md). Do not redistribute restricted model weights or `.env` secrets.
