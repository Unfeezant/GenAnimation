"""Regenerate all procedural music & SFX WAV assets in remotion/public/ (48 kHz mono 16-bit PCM).

Requires: numpy (plus this package's stdlib modules).
Usage: python scripts/generate_audio_assets.py
"""

from __future__ import annotations

import math
import struct
import sys
import wave
from pathlib import Path

import numpy as np

PIPELINE_ROOT = Path(__file__).resolve().parents[1]
SRC_DIR = PIPELINE_ROOT / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from studio.modules.sfx import SAMPLE_RATE, add_sfx_event  # noqa: E402

PUBLIC_DIR = PIPELINE_ROOT / "remotion" / "public"
MUSIC_DIR = PUBLIC_DIR / "music"
SFX_DIR = PUBLIC_DIR / "sfx"


def _save_np_wav(path: Path, arr: np.ndarray) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    pcm = (np.tanh(arr * 0.95) * 32767.0).astype(np.int16)
    with wave.open(str(path), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(SAMPLE_RATE)
        wf.writeframes(pcm.tobytes())


def _save_base_sfx(name: str, path: Path, dur: float) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    buf = [0.0] * int(SAMPLE_RATE * dur)
    add_sfx_event(buf, name, 0.02, dur)
    raw = bytearray()
    for s in buf:
        raw.extend(struct.pack("<h", int(max(-1.0, min(1.0, math.tanh(s))) * 32767.0)))
    with wave.open(str(path), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(SAMPLE_RATE)
        wf.writeframes(bytes(raw))


def _save_music_track(path: Path, bpm: float, progression: list[float], dur: float = 60.0) -> None:
    t = np.linspace(0, dur, int(SAMPLE_RATE * dur), endpoint=False)
    beat = 60.0 / bpm
    bp = (t % beat) / beat
    kick = np.sin(2 * np.pi * (120 * np.exp(-14 * bp) + 42) * bp * beat) * np.exp(-9 * bp) * 0.45
    hp = (t % (beat * 0.5)) / (beat * 0.5)
    rng = np.random.default_rng(42)
    hat = rng.uniform(-1, 1, len(t)) * np.exp(-28 * hp) * 0.08
    bar_idx = (t / (beat * 4)).astype(int) % len(progression)
    f0 = np.array([progression[i] for i in bar_idx])
    bass = np.sin(2 * np.pi * f0 * t) * 0.25 * (0.4 + 0.6 * np.exp(-3.5 * bp))
    pad = (
        np.sin(2 * np.pi * (f0 * 2) * t)
        + 0.6 * np.sin(2 * np.pi * (f0 * 3) * t)
        + 0.4 * np.sin(2 * np.pi * (f0 * 4) * t)
    ) * 0.09
    arp = np.sin(2 * np.pi * (f0 * 6) * t) * np.exp(-10 * hp) * 0.07
    _save_np_wav(path, (kick + hat + bass + pad + arp) * 0.9)


def main() -> None:
    MUSIC_DIR.mkdir(parents=True, exist_ok=True)
    SFX_DIR.mkdir(parents=True, exist_ok=True)

    # Music beds
    _save_music_track(MUSIC_DIR / "motivational_rise.wav", 112.0, [55.0, 43.65, 65.41, 49.0])
    _save_music_track(MUSIC_DIR / "dark_grind_drop.wav", 120.0, [49.0, 43.65, 55.0, 65.41])

    # Core SFX (DemoDuel / shared)
    _save_base_sfx("earth_thud", SFX_DIR / "impact.wav", 0.6)
    _save_base_sfx("whoosh", SFX_DIR / "whoosh.wav", 0.5)
    _save_base_sfx("footstep", SFX_DIR / "footstep.wav", 0.25)
    _save_base_sfx("bell", SFX_DIR / "chime.wav", 1.4)

    # Boxing SFX
    rng = np.random.default_rng(7)
    dur = 1.6
    t = np.linspace(0, dur, int(SAMPLE_RATE * dur), endpoint=False)
    bell = (
        np.sin(2 * np.pi * 980 * t) * 0.45
        + np.sin(2 * np.pi * 1475 * t) * 0.32
        + np.sin(2 * np.pi * 2180 * t) * 0.22
        + np.sin(2 * np.pi * 3120 * t) * 0.12
    ) * np.exp(-3.1 * t) + np.sin(2 * np.pi * 490 * t) * 0.20 * np.exp(-2.2 * t)
    _save_np_wav(SFX_DIR / "boxing_bell.wav", bell)

    dur = 0.45
    t = np.linspace(0, dur, int(SAMPLE_RATE * dur), endpoint=False)
    punch = (
        np.sin(2 * np.pi * (140 * np.exp(-18 * t) + 38) * t) * np.exp(-11 * t) * 0.95
        + rng.uniform(-1, 1, len(t)) * np.exp(-36 * t) * 0.72
        + np.sin(2 * np.pi * 260 * t) * np.exp(-24 * t) * 0.40
    )
    _save_np_wav(SFX_DIR / "punch_heavy.wav", punch)

    dur = 0.4
    t = np.linspace(0, dur, int(SAMPLE_RATE * dur), endpoint=False)
    bag = (
        np.sin(2 * np.pi * (95 * np.exp(-12 * t) + 32) * t) * np.exp(-10 * t) * 0.85
        + rng.uniform(-1, 1, len(t)) * np.exp(-28 * t) * 0.42
    )
    _save_np_wav(SFX_DIR / "bag_thud.wav", bag)

    dur = 0.35
    t = np.linspace(0, dur, int(SAMPLE_RATE * dur), endpoint=False)
    env = np.sin(np.pi * t / dur) ** 1.5
    airy = np.convolve(rng.uniform(-1, 1, len(t)), np.ones(14) / 14.0, mode="same") * env * 1.4
    _save_np_wav(SFX_DIR / "rope_whoosh.wav", airy)

    dur = 4.0
    t = np.linspace(0, dur, int(SAMPLE_RATE * dur), endpoint=False)
    smooth_crowd = np.convolve(rng.uniform(-1, 1, len(t)), np.ones(32) / 32.0, mode="same")
    swell = np.clip(t / 1.2, 0, 1) * np.exp(-0.25 * np.maximum(0, t - 2.2))
    _save_np_wav(SFX_DIR / "crowd_roar.wav", smooth_crowd * swell * 1.35)

    dur = 1.2
    t = np.linspace(0, dur, int(SAMPLE_RATE * dur), endpoint=False)
    t2 = np.maximum(0, t - 0.28)
    hb = np.sin(2 * np.pi * (62 * np.exp(-14 * t) + 32) * t) * np.exp(-16 * t) * 0.85 + np.where(
        t >= 0.28,
        np.sin(2 * np.pi * (58 * np.exp(-14 * t2) + 30) * t2) * np.exp(-18 * t2) * 0.72,
        0.0,
    )
    _save_np_wav(SFX_DIR / "heartbeat.wav", hb)

    # Stand Out SFX
    rng = np.random.default_rng(21)
    dur = 0.45
    t = np.linspace(0, dur, int(SAMPLE_RATE * dur), endpoint=False)
    zap = np.sin(2 * np.pi * (1800 * np.exp(-12 * t) + 220) * t) * np.exp(-14 * t) * 0.7
    crackle = rng.uniform(-1, 1, len(t)) * np.exp(-26 * t) * (np.sin(2 * np.pi * 95 * t) > 0.2) * 0.9
    _save_np_wav(SFX_DIR / "electric_crack.wav", zap + crackle)

    dur = 0.65
    t = np.linspace(0, dur, int(SAMPLE_RATE * dur), endpoint=False)
    rip = rng.uniform(-1, 1, len(t)) * np.exp(-8 * t) * np.sin(np.pi * np.clip(t / 0.12, 0, 1)) * 0.85
    shatter = (
        np.sin(2 * np.pi * 2600 * t) * 0.25
        + np.sin(2 * np.pi * 3420 * t) * 0.2
        + np.sin(2 * np.pi * 4180 * t) * 0.15
    ) * np.exp(-9 * t)
    thump = np.sin(2 * np.pi * (135 * np.exp(-16 * t) + 40) * t) * np.exp(-12 * t) * 0.85
    _save_np_wav(SFX_DIR / "visor_rip.wav", rip + shatter + thump)

    dur = 0.9
    t = np.linspace(0, dur, int(SAMPLE_RATE * dur), endpoint=False)
    spark = (
        np.sin(2 * np.pi * 659.25 * t) * 0.32
        + np.sin(2 * np.pi * 987.77 * t) * 0.24
        + np.sin(2 * np.pi * 1318.5 * t) * 0.18
    ) * np.exp(-4.0 * t) + np.sin(2 * np.pi * (880 + 880 * t) * t) * np.exp(-5.0 * t) * 0.22
    _save_np_wav(SFX_DIR / "spark_ignite.wav", spark)

    dur = 0.35
    t = np.linspace(0, dur, int(SAMPLE_RATE * dur), endpoint=False)
    pneum = rng.uniform(-1, 1, len(t)) * np.exp(-18 * t) * 0.45
    clank = np.sin(2 * np.pi * (320 * np.exp(-20 * t) + 90) * t) * np.exp(-16 * t) * 0.75
    _save_np_wav(SFX_DIR / "robot_clamp.wav", pneum + clank)

    dur = 2.4
    t = np.linspace(0, dur, int(SAMPLE_RATE * dur), endpoint=False)
    u = t / dur
    riser = np.sin(2 * np.pi * (55 + 165 * (u**2)) * t) * (u**1.4) * 0.55
    air = np.convolve(rng.uniform(-1, 1, len(t)), np.ones(18) / 18.0, mode="same") * (u**1.8) * 0.8
    _save_np_wav(SFX_DIR / "tension_riser.wav", riser + air)

    print(f"Generated 2 music tracks and 15 SFX files under {PUBLIC_DIR}")


if __name__ == "__main__":
    main()
