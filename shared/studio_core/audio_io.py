"""Shared PCM/WAV audio I/O helpers (48 kHz mono 16-bit)."""

from __future__ import annotations

import math
import struct
import wave
from pathlib import Path
from typing import Sequence

SAMPLE_RATE = 48000


def clamp16(x: float) -> int:
    return int(max(-1.0, min(1.0, x)) * 32767.0)


def write_mono_wav(
    path: Path,
    samples: Sequence[float],
    sample_rate: int = SAMPLE_RATE,
    soft_clip: bool = False,
) -> Path:
    """Write normalized float samples to a 16-bit mono WAV file."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(path), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sample_rate)
        raw = bytearray()
        for s in samples:
            val = math.tanh(s) if soft_clip else s
            raw.extend(struct.pack("<h", clamp16(val)))
        wf.writeframes(bytes(raw))
    return path


def read_mono_wav_floats(wav_path: Path) -> list[float]:
    """Read a 16-bit WAV file into normalized mono float samples."""
    with wave.open(str(wav_path), "rb") as wf:
        n_frames = wf.getnframes()
        n_ch = wf.getnchannels()
        sampwidth = wf.getsampwidth()
        raw = wf.readframes(n_frames)
    if sampwidth != 2:
        return []
    total_vals = len(raw) // 2
    vals = struct.unpack(f"<{total_vals}h", raw)
    if n_ch == 1:
        return [v / 32768.0 for v in vals]
    return [sum(vals[i : i + n_ch]) / (n_ch * 32768.0) for i in range(0, total_vals, n_ch)]
