"""Local audio file adapter with gentle synthesized test tone fallback."""

from __future__ import annotations

import math
import struct
import wave
from pathlib import Path

from studio.adapters.tts.base import TTSAdapter


def _write_gentle_cue_wav(output_path: Path, duration_sec: float, sample_rate: int = 48000) -> Path:
    """Create a quiet, warm tanpura-inspired placeholder WAV for sync testing."""
    output_path.parent.mkdir(parents=True, exist_ok=True)
    total_samples = max(1, int(duration_sec * sample_rate))
    fade_samples = min(int(0.4 * sample_rate), total_samples // 4)
    # Soft Sa-Pa drone chord (130.81 Hz + 196.00 Hz) at very low volume
    freq1, freq2 = 130.81, 196.00
    base_amp = 0.045

    with wave.open(str(output_path), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sample_rate)
        frames = bytearray()
        for i in range(total_samples):
            env = 1.0
            if i < fade_samples:
                env = i / max(1, fade_samples)
            elif i > total_samples - fade_samples:
                env = (total_samples - i) / max(1, fade_samples)
            t = i / sample_rate
            sample = base_amp * env * (
                0.65 * math.sin(2.0 * math.pi * freq1 * t)
                + 0.35 * math.sin(2.0 * math.pi * freq2 * t)
            )
            pcm = int(max(-1.0, min(1.0, sample)) * 32767)
            frames += struct.pack("<h", pcm)
        wf.writeframes(frames)
    return output_path


class LocalFileTTSAdapter(TTSAdapter):
    """Prefers user-recorded local narration; falls back to quiet cue WAV for testing."""

    name = "local_file"

    def synthesize(self, text: str, output_path: Path, duration_sec: float, language: str = "hi") -> tuple[Path, str]:
        if output_path.is_file() and output_path.stat().st_size > 1024:
            return output_path, "local_file"
        # Check for alternate mp3/m4a recording alongside target wav
        for ext in (".mp3", ".m4a", ".flac"):
            alt = output_path.with_suffix(ext)
            if alt.is_file() and alt.stat().st_size > 1024:
                return alt, "local_file"
        _write_gentle_cue_wav(output_path, duration_sec=duration_sec)
        return output_path, "generated_tone"
