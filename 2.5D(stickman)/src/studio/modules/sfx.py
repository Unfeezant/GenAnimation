"""Motivational pulsing synth music & synced SFX generator (no voiceover)."""

from __future__ import annotations

import math
import random
import subprocess
from pathlib import Path
from typing import Iterable

import studio.config  # noqa: F401 - ensures shared/ is on sys.path
from studio_core.audio_io import SAMPLE_RATE, read_mono_wav_floats as _read_mono_wav_floats, write_mono_wav


def _add_tone(
    buf: list[float],
    start_sec: float,
    dur_sec: float,
    freq_start: float,
    freq_end: float,
    amp: float,
    decay: float = 4.0,
) -> None:
    s0 = max(0, int(start_sec * SAMPLE_RATE))
    n = max(1, int(dur_sec * SAMPLE_RATE))
    phase = 0.0
    for i in range(n):
        idx = s0 + i
        if idx >= len(buf):
            break
        t = i / SAMPLE_RATE
        u = i / n
        freq = freq_start + (freq_end - freq_start) * u
        phase += 2.0 * math.pi * freq / SAMPLE_RATE
        env = math.exp(-decay * u) * min(1.0, t / 0.008)
        buf[idx] += math.sin(phase) * amp * env


def _add_noise_burst(
    buf: list[float],
    start_sec: float,
    dur_sec: float,
    amp: float,
    decay: float = 6.0,
    seed: int = 42,
) -> None:
    rng = random.Random(seed)
    s0 = max(0, int(start_sec * SAMPLE_RATE))
    n = max(1, int(dur_sec * SAMPLE_RATE))
    lp = 0.0
    for i in range(n):
        idx = s0 + i
        if idx >= len(buf):
            break
        u = i / n
        lp = lp * 0.75 + rng.uniform(-1.0, 1.0) * 0.25
        env = math.exp(-decay * u) * min(1.0, i / (0.004 * SAMPLE_RATE))
        buf[idx] += lp * amp * env


def add_sfx_event(buf: list[float], sfx_name: str, start_sec: float, duration_sec: float = 1.0) -> None:
    name = (sfx_name or "").lower()
    if name in {"earth_thud", "crash", "impact"}:
        _add_tone(buf, start_sec, 0.5, 110.0, 34.0, 0.75, decay=5.0)
        _add_noise_burst(buf, start_sec, 0.28, 0.40, decay=7.0, seed=101)
    elif name in {"shatter", "barrier_break"}:
        _add_tone(buf, start_sec, 0.55, 150.0, 38.0, 0.70, decay=4.5)
        _add_noise_burst(buf, start_sec, 0.45, 0.55, decay=5.5, seed=202)
        _add_tone(buf, start_sec + 0.04, 0.6, 520.0, 780.0, 0.22, decay=4.0)
    elif name in {"whoosh", "leap"}:
        _add_noise_burst(buf, start_sec, 0.34, 0.38, decay=4.5, seed=303)
        _add_tone(buf, start_sec, 0.28, 220.0, 460.0, 0.14, decay=4.0)
    elif name in {"thunder", "storm"}:
        _add_noise_burst(buf, start_sec, min(1.8, duration_sec), 0.55, decay=2.8, seed=404)
        _add_tone(buf, start_sec, 0.9, 105.0, 36.0, 0.45, decay=3.2)
    elif name in {"footstep", "climb"}:
        _add_tone(buf, start_sec, 0.09, 130.0, 55.0, 0.25, decay=10.0)
        _add_noise_burst(buf, start_sec, 0.06, 0.16, decay=12.0, seed=505)
    elif name in {"bell", "triumph"}:
        for mult, amp in ((1.0, 0.42), (1.5, 0.26), (2.01, 0.18)):
            _add_tone(buf, start_sec, 1.8, 523.25 * mult, 523.25 * mult, amp, decay=2.6)


def synthesize_narration_wav(
    text: str,
    output_wav: Path,
    rate: int = 0,
    voice_hint: str = "Microsoft David Desktop",
) -> Path | None:
    """Synthesize spoken narration to a 48kHz mono WAV using Windows System.Speech."""
    clean = (text or "").strip()
    if not clean:
        return None
    output_wav.parent.mkdir(parents=True, exist_ok=True)
    safe_text = clean.replace("'", "''")
    safe_path = str(output_wav).replace("'", "''")
    ps_script = (
        "Add-Type -AssemblyName System.Speech; "
        "$s = New-Object System.Speech.Synthesis.SpeechSynthesizer; "
        f"try {{ $s.SelectVoice('{voice_hint}') }} catch {{}}; "
        f"$s.Rate = {int(rate)}; "
        "$fmt = New-Object System.Speech.AudioFormat.SpeechAudioFormatInfo("
        f"{SAMPLE_RATE}, [System.Speech.AudioFormat.AudioBitsPerSample]::Sixteen, "
        "[System.Speech.AudioFormat.AudioChannel]::Mono); "
        f"$s.SetOutputToWaveFile('{safe_path}', $fmt); "
        f"$s.Speak('{safe_text}'); "
        "$s.SetOutputToNull(); $s.Dispose()"
    )
    try:
        res = subprocess.run(
            ["powershell", "-NoProfile", "-NonInteractive", "-Command", ps_script],
            capture_output=True,
            text=True,
            timeout=30,
        )
        if res.returncode == 0 and output_wav.is_file() and output_wav.stat().st_size > 44:
            return output_wav
    except Exception:
        pass
    return None


def render_motivational_audio(
    output_wav: Path,
    total_duration_sec: float,
    events: Iterable[tuple[float, str, float]],
    bpm: float = 108.0,
    narration_tracks: Iterable[tuple[float, Path]] = (),
) -> Path:
    """Render emotional pulsing synth music + timed SFX + optional ducked narration to a 48kHz mono WAV."""
    total_samples = max(1, int(math.ceil(total_duration_sec * SAMPLE_RATE)))
    buf = [0.0] * total_samples

    beat_sec = 60.0 / bpm
    # Uplifting minor-to-major motivational progression: Am -> F -> C -> G
    progression = [55.0, 43.65, 65.41, 49.0]
    for i in range(total_samples):
        t = i / SAMPLE_RATE
        bar_idx = int(t / (beat_sec * 4)) % len(progression)
        f0 = progression[bar_idx]
        beat_phase = (t % beat_sec) / beat_sec
        pulse = math.exp(-3.0 * beat_phase)
        bass = math.sin(2.0 * math.pi * f0 * t) * 0.18 * (0.45 + 0.55 * pulse)
        fifth = math.sin(2.0 * math.pi * (f0 * 3.0) * t) * 0.07 * (0.6 + 0.4 * pulse)
        pad = math.sin(2.0 * math.pi * (f0 * 4.0) * t) * 0.05
        fade_in = min(1.0, t / 0.8)
        fade_out = min(1.0, max(0.0, (total_duration_sec - t) / 1.2))
        buf[i] += (bass + fifth + pad) * fade_in * fade_out

    for start_sec, sfx_name, dur_sec in events:
        add_sfx_event(buf, sfx_name, start_sec, dur_sec)

    # Mix spoken narration with gentle music ducking
    for start_sec, wav_path in narration_tracks:
        if not wav_path or not Path(wav_path).is_file():
            continue
        voice = _read_mono_wav_floats(Path(wav_path))
        if not voice:
            continue
        s0 = max(0, int(start_sec * SAMPLE_RATE))
        pad_n = int(0.15 * SAMPLE_RATE)
        duck_start = max(0, s0 - pad_n)
        duck_end = min(total_samples, s0 + len(voice) + pad_n)
        for idx in range(duck_start, duck_end):
            buf[idx] *= 0.45
        for i, vs in enumerate(voice):
            idx = s0 + i
            if idx >= total_samples:
                break
            buf[idx] += vs * 0.92

    return write_mono_wav(output_wav, buf, sample_rate=SAMPLE_RATE, soft_clip=True)
