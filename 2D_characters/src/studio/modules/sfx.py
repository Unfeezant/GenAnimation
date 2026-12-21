"""Lightweight procedural sound effects generator for shadow-puppet theater (zero external assets)."""

from __future__ import annotations

import math
import random
from pathlib import Path

import studio.config  # noqa: F401 - ensures shared/ is on sys.path
from studio_core.audio_io import SAMPLE_RATE as SR, write_mono_wav as _write_wav


def write_temple_bell_wav(path: Path, duration_sec: float = 2.8) -> Path:
    """Warm harmonic temple bell (ghanti) chime."""
    n = int(duration_sec * SR)
    partials = [(660.0, 0.45, 1.4), (1320.0, 0.25, 2.2), (1985.0, 0.14, 3.0), (2640.0, 0.08, 3.8)]
    samples = []
    for i in range(n):
        t = i / SR
        attack = min(1.0, t / 0.012)
        val = sum(amp * math.sin(2 * math.pi * f * t) * math.exp(-decay * t) for f, amp, decay in partials)
        samples.append(0.38 * attack * val)
    return _write_wav(path, samples)


def write_ring_clink_wav(path: Path, duration_sec: float = 1.4) -> Path:
    """Delicate golden ring metallic clink & shimmer."""
    n = int(duration_sec * SR)
    partials = [(2480.0, 0.5, 4.5), (3710.0, 0.3, 6.0), (5210.0, 0.18, 7.5)]
    samples = []
    for i in range(n):
        t = i / SR
        attack = min(1.0, t / 0.005)
        val = sum(amp * math.sin(2 * math.pi * f * t) * math.exp(-decay * t) for f, amp, decay in partials)
        # Tiny second bounce at 0.19s
        if t > 0.19:
            tb = t - 0.19
            val += 0.45 * sum(amp * math.sin(2 * math.pi * f * tb) * math.exp(-decay * 1.2 * tb) for f, amp, decay in partials)
        samples.append(0.34 * attack * val)
    return _write_wav(path, samples)


def write_earth_crack_wav(path: Path, duration_sec: float = 2.0) -> Path:
    """Low dramatic earth fissure rumble with filtered noise crack."""
    rng = random.Random(7)
    n = int(duration_sec * SR)
    samples = []
    lp = 0.0
    for i in range(n):
        t = i / SR
        env = math.sin(min(1.0, t / 0.25) * math.pi / 2) * math.exp(-1.55 * t)
        noise = rng.uniform(-1.0, 1.0)
        lp = lp * 0.90 + noise * 0.10
        sub = 0.65 * math.sin(2 * math.pi * (58.0 - 14.0 * (t / duration_sec)) * t)
        samples.append(0.42 * env * (sub + 0.9 * lp))
    return _write_wav(path, samples)


def write_leap_whoosh_wav(path: Path, duration_sec: float = 1.6) -> Path:
    """Smooth descending wind whoosh as Hanuman leaps into Patala."""
    rng = random.Random(19)
    n = int(duration_sec * SR)
    samples = []
    lp1 = 0.0
    lp2 = 0.0
    for i in range(n):
        t = i / SR
        p = t / duration_sec
        env = math.sin(p * math.pi) ** 1.35
        alpha = 0.04 + 0.22 * math.sin(p * math.pi)
        noise = rng.uniform(-1.0, 1.0)
        lp1 = lp1 * (1.0 - alpha) + noise * alpha
        lp2 = lp2 * 0.85 + lp1 * 0.15
        samples.append(0.48 * env * lp2 * 2.2)
    return _write_wav(path, samples)


def write_cavern_shimmer_wav(path: Path, duration_sec: float = 2.8) -> Path:
    """Deep mystical resonant chord for Patala & Vasuki's entrance."""
    n = int(duration_sec * SR)
    freqs = [(82.41, 0.50), (123.47, 0.30), (164.81, 0.20), (246.94, 0.10)]
    samples = []
    for i in range(n):
        t = i / SR
        env = math.sin(min(1.0, t / 0.6) * math.pi / 2) * math.exp(-0.75 * t)
        val = sum(a * math.sin(2 * math.pi * f * t + math.sin(2 * math.pi * 1.5 * t) * 0.3) for f, a in freqs)
        samples.append(0.32 * env * val)
    return _write_wav(path, samples)


def write_hook_impact_wav(path: Path, duration_sec: float = 2.2) -> Path:
    """High-intensity cold-open scroll-stopper: sub-bass drop + dramatic brass/bell hit."""
    rng = random.Random(99)
    n = int(duration_sec * SR)
    samples = []
    lp = 0.0
    for i in range(n):
        t = i / SR
        attack = min(1.0, t / 0.01)
        # Dramatic sub-bass drop 115 Hz -> 36 Hz
        sub_f = 36.0 + 79.0 * math.exp(-4.2 * t)
        sub = 0.85 * math.sin(2 * math.pi * sub_f * t) * math.exp(-1.7 * t)
        # High metallic bell/gong transient burst
        gong = (
            0.35 * math.sin(2 * math.pi * 440.0 * t)
            + 0.24 * math.sin(2 * math.pi * 882.0 * t)
            + 0.16 * math.sin(2 * math.pi * 1325.0 * t)
        ) * math.exp(-2.6 * t)
        # Tight filtered impact noise hit
        noise = rng.uniform(-1.0, 1.0)
        lp = lp * 0.78 + noise * 0.22
        hit = 0.55 * lp * math.exp(-7.5 * t)
        samples.append(0.82 * attack * (sub + gong + hit))
    return _write_wav(path, samples)
