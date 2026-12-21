"""Generate 100% LOCAL Chatterbox TTS (CUDA) + faster-whisper word timings
directly into roblox-shorts-engine's voice/ folder:
  - engine/voice/voice.mp3   (2-pass -14.0 LUFS, EQ + gentle compression)
  - engine/voice/timing.json (exact engine schema with word timestamps)
  - engine/voice/mouth.json  (30 fps RMS lip-sync envelope [open, wide, round])

Run with:
  c:\\Users\\asus\\InThisTown\\.venv\\Scripts\\python.exe c:\\Users\\asus\\InThisTown\\engine\\chatterbox_voice.py
"""
import hashlib
import json
import math
import re
import struct
import subprocess
import time
import wave
from pathlib import Path

import librosa
import numpy as np
import soundfile as sf
import torch
from chatterbox.tts import ChatterboxTTS
from faster_whisper import WhisperModel

ENGINE = Path(__file__).resolve().parent
ROOT = ENGINE.parent
STORY_PATH = ENGINE / "story.json"
VOICE_DIR = ENGINE / "voice"
TMP = VOICE_DIR / "_tmp_cb"
TMP.mkdir(parents=True, exist_ok=True)

SEED_WAV = ROOT / "scripts" / "_voice_audition" / "voice_warm_a.wav"
SR = 48000
FPS = 30
PAUSE_SEC = 0.16


def trim_silence(wav_in: Path, wav_out: Path):
    af = (
        "silenceremove=start_periods=1:start_duration=0.03:start_threshold=-44dB:"
        "detection=peak,areverse,"
        "silenceremove=start_periods=1:start_duration=0.05:start_threshold=-44dB:"
        "detection=peak,areverse"
    )
    subprocess.run(
        ["ffmpeg", "-y", "-v", "error", "-i", str(wav_in), "-af", af, "-ar", str(SR), "-ac", "1", str(wav_out)],
        check=True,
    )


def apply_voice_fx(wav_in: Path, wav_out: Path):
    # Clean bright conversational teen narrator EQ + gentle compression (no metallic pitch shifting!)
    af = (
        "atempo=1.02,"
        "highpass=f=85,equalizer=f=185:t=q:w=1.2:g=1.6,"
        "equalizer=f=3300:t=q:w=1.2:g=2.1,highshelf=f=7800:g=0.9,"
        "acompressor=threshold=-22dB:ratio=2.2:attack=12:release=160:makeup=2.2"
    )
    subprocess.run(
        ["ffmpeg", "-y", "-v", "error", "-i", str(wav_in), "-af", af, "-ar", str(SR), "-ac", "1", str(wav_out)],
        check=True,
    )


def get_wav_dur(p: Path) -> float:
    with wave.open(str(p), "rb") as w:
        return w.getnframes() / float(w.getframerate())


def _report_crt(state: str, tool: str, task: str, percent: float, active_nodes: list[str], done_nodes: list[str], detail: str = "", started_at: float | None = None) -> None:
    try:
        import sys as _sys
        mon_dir = ROOT.parent / "shared" / "monitor"
        if mon_dir.is_dir() and str(mon_dir) not in _sys.path:
            _sys.path.insert(0, str(mon_dir))
        from status import set_status
        set_status(flow="roblox", state=state, tool=tool, task=task, percent=percent, active_nodes=active_nodes, done_nodes=done_nodes, detail=detail, started_at=started_at)
    except Exception:
        pass


def main():
    t0 = time.time()
    story = json.loads(STORY_PATH.read_text(encoding="utf-8-sig"))
    beats = story.get("beats", [])
    if not beats:
        raise RuntimeError("No beats found in story.json")

    _report_crt("running", "Voice & Lip-Sync", f"Loading Chatterbox TTS ({len(beats)} beats)", 8.0, ["rb_voice", "venv"], ["runps1", "resolve"], "LOADING MODEL", t0)

    device = "cuda" if torch.cuda.is_available() else "cpu"
    print(f"Loading Chatterbox TTS on {device.upper()} for engine/story.json ({len(beats)} beats)...")
    tts = ChatterboxTTS.from_pretrained(device=device)

    prompt_path = str(SEED_WAV) if SEED_WAV.exists() else None
    if prompt_path:
        print(f"Using warm teen seed: {SEED_WAV.name}")

    lines_out = []
    line_wavs = []
    cursor = 0.0

    for i, beat in enumerate(beats):
        text = beat["line"].strip()
        h = hashlib.sha1(f"{text}|{SEED_WAV.name if prompt_path else 'none'}".encode("utf-8")).hexdigest()[:10]
        raw_wav = TMP / f"b{i:02d}_{h}_raw.wav"
        trim_wav = TMP / f"b{i:02d}_{h}_trim.wav"
        fx_wav = TMP / f"b{i:02d}_{h}_fx.wav"

        if fx_wav.exists() and fx_wav.stat().st_size > 1000:
            dur = get_wav_dur(fx_wav)
            start = round(cursor, 3)
            end = round(cursor + dur, 3)
            line_wavs.append((i, fx_wav, start, end, text))
            print(f"  [{i+1:02d}/{len(beats)}] {start:5.2f}s -> {end:5.2f}s ({dur:.2f}s) [cached] {text[:46]}")
            cursor = end + float(beat.get("pause", PAUSE_SEC))
            continue

        wav = tts.generate(
            text,
            audio_prompt_path=prompt_path,
            exaggeration=0.98,
            cfg_weight=0.27,
            temperature=0.80,
        )
        sf.write(str(raw_wav), wav.squeeze(0).cpu().numpy(), tts.sr)
        if device == "cuda":
            torch.cuda.empty_cache()
        trim_silence(raw_wav, trim_wav)
        apply_voice_fx(trim_wav, fx_wav)
        dur = get_wav_dur(fx_wav)
        start = round(cursor, 3)
        end = round(cursor + dur, 3)
        line_wavs.append((i, fx_wav, start, end, text))
        print(f"  [{i+1:02d}/{len(beats)}] {start:5.2f}s -> {end:5.2f}s ({dur:.2f}s)  {text[:52]}", flush=True)
        _report_crt("running", "Voice & Lip-Sync", f"Synthesized beat {i+1}/{len(beats)}", 10.0 + 18.0 * ((i + 1) / len(beats)), ["rb_voice", "venv"], ["runps1", "resolve"], f"BEAT {i+1}/{len(beats)}", t0)
        cursor = end + float(beat.get("pause", PAUSE_SEC))

    total_sec = round(cursor + 0.12, 3)

    # Concatenate into full mono WAV
    v_samples = [0.0] * int(math.ceil(total_sec * SR))
    for _, p, st, _, _ in line_wavs:
        with wave.open(str(p), "rb") as wf:
            raw = wf.readframes(wf.getnframes())
            vals = struct.unpack(f"<{len(raw)//2}h", raw)
            i0 = int(round(st * SR))
            for k, val in enumerate(vals):
                if i0 + k < len(v_samples):
                    v_samples[i0 + k] = val / 32768.0

    full_wav = TMP / "voice_full.wav"
    with wave.open(str(full_wav), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        wf.writeframes(
            struct.pack(f"<{len(v_samples)}h", *[int(max(-0.98, min(0.98, x)) * 32767) for x in v_samples])
        )

    # Word-level alignment with local faster-whisper
    print("Running local faster-whisper word alignment...")
    _report_crt("running", "Voice & Lip-Sync", "Aligning word timestamps (faster-whisper)", 30.0, ["rb_voice", "venv"], ["runps1", "resolve"], "ALIGNMENT", t0)
    wmodel = WhisperModel("small.en", device="cpu", compute_type="int8")

    for i, p, st, en, text in line_wavs:
        y, _ = librosa.load(str(p), sr=16000, mono=True)
        segs_w, _ = wmodel.transcribe(y, word_timestamps=True, language="en")
        raw_words = []
        for s in segs_w:
            if s.words:
                for w in s.words:
                    wt = w.word.strip()
                    if wt:
                        raw_words.append((wt, float(w.start), float(w.end)))
        # Keep exact script spelling for clean captions/word matching!
        tokens = re.findall(r"\S+", text)
        words = []
        if len(raw_words) == len(tokens):
            for tok, (_, ws, we) in zip(tokens, raw_words):
                words.append({"word": tok, "start": round(st + max(0.0, ws), 3), "end": round(st + min(en - st, we), 3)})
        elif raw_words:
            # Proportional anchor onto script tokens across actual spoken span
            t_start = raw_words[0][1]
            t_end = max(t_start + 0.1, raw_words[-1][2])
            step = (t_end - t_start) / max(1, len(tokens))
            for k, tok in enumerate(tokens):
                words.append({"word": tok, "start": round(st + t_start + k * step, 3), "end": round(st + t_start + (k + 1) * step, 3)})
        else:
            step = (en - st) / max(1, len(tokens))
            for k, tok in enumerate(tokens):
                words.append({"word": tok, "start": round(st + k * step, 3), "end": round(st + (k + 1) * step, 3)})

        lines_out.append({
            "index": i,
            "text": text,
            "provider": "chatterbox-local",
            "voice": "voice_warm_a",
            "model": "chatterbox-tts-cuda",
            "speed": 1.02,
            "postSpeed": 1,
            "processingVersion": 2,
            "timingSource": "faster-whisper-local",
            "start": st,
            "end": en,
            "words": words,
        })

    # 2-pass loudnorm to -14.0 LUFS -> engine/voice/voice.mp3
    p1 = subprocess.run(
        ["ffmpeg", "-y", "-i", str(full_wav), "-af", "loudnorm=I=-14:TP=-1.5:LRA=11:print_format=json", "-f", "null", "-"],
        capture_output=True, text=True, check=True,
    )
    m = re.search(r"\{[^{}]*input_i[^{}]*\}", p1.stderr, re.S)
    stats = json.loads(m.group(0))
    ln = (
        f"loudnorm=I=-14:TP=-1.5:LRA=11:"
        f"measured_I={stats['input_i']}:measured_TP={stats['input_tp']}:"
        f"measured_LRA={stats['input_lra']}:measured_thresh={stats['input_thresh']}:"
        f"offset={stats['target_offset']}:linear=true"
    )
    out_mp3 = VOICE_DIR / "voice.mp3"
    subprocess.run(
        ["ffmpeg", "-y", "-v", "error", "-i", str(full_wav), "-af", ln, "-ar", str(SR), "-ac", "1", "-b:a", "192k", str(out_mp3)],
        check=True,
    )

    # Save timing.json matching engine schema!
    timing_obj = {
        "provider": "chatterbox-local",
        "voice": "voice_warm_a",
        "model": "chatterbox-tts-cuda",
        "speed": 1.02,
        "postSpeed": 1,
        "processingVersion": 2,
        "duration": total_sec,
        "lines": lines_out,
    }
    (VOICE_DIR / "timing.json").write_text(json.dumps(timing_obj, indent=1), encoding="utf-8")

    # Compute mouth.json 30 fps RMS envelope [open, wide, round]
    arr = np.asarray(v_samples, dtype=np.float32)
    n_frames = int(math.ceil(total_sec * FPS))
    hop = SR // FPS
    frames = []
    for f in range(n_frames):
        seg = arr[f * hop : (f + 1) * hop]
        rms = float(np.sqrt(np.mean(seg * seg))) if len(seg) else 0.0
        amp = max(0.0, min(1.0, (rms - 0.015) / 0.14))
        if amp < 0.05:
            frames.append([0, 0, 0])
        else:
            frames.append([round(min(1.0, amp * 1.15), 2), round(amp * 0.32, 2), round(amp * 0.25, 2)])
    (VOICE_DIR / "mouth.json").write_text(json.dumps({"fps": FPS, "frames": frames}), encoding="utf-8")
    _report_crt("running", "Voice & Lip-Sync", f"Voiceover ready ({total_sec:.1f}s)", 34.0, ["rb_voice", "venv"], ["runps1", "resolve"], "VOICE READY", t0)
    print(f"\nDONE Chatterbox Voice! total={total_sec:.2f}s ({n_frames} frames), elapsed={time.time()-t0:.1f}s")


if __name__ == "__main__":
    main()
