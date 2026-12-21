"""Free Microsoft Neural Hindi TTS adapter via edge-tts (no API key required).

Uses natural Hindi voices:
- hi-IN-MadhurNeural (male — Narrator, Rama, Hanuman with subtle pitch/rate tuning)
- hi-IN-SwaraNeural (female — alternate voice / Vasuki mystical tone)

Also captures word-level timestamps so Hinglish captions highlight in sync with speech.
"""

from __future__ import annotations

import asyncio
import json
import shutil
import subprocess
from dataclasses import dataclass
from pathlib import Path

from studio.adapters.tts.base import TTSAdapter


@dataclass(slots=True)
class WordTiming:
    text: str
    start_sec: float
    end_sec: float


# Scene-matched vocal emotion presets: (rate_delta_pct, pitch_delta_hz, extra_eq, volume_mult)
EMOTION_PRESETS: dict[str, tuple[int, int, str, float]] = {
    "neutral": (0, 0, "", 1.55),
    "hook_intense": (6, -3, "lowshelf=g=3:f=130,aecho=0.8:0.75:40:0.16", 1.70),
    "rage": (8, -5, "treble=g=2.5:f=2800,lowshelf=g=3.5:f=125", 1.74),
    "dread": (-5, -4, "aecho=0.8:0.75:60:0.24", 1.50),
    "panic": (10, 5, "treble=g=3:f=3200", 1.68),
    "devotion": (-4, 2, "aecho=0.8:0.8:38:0.14", 1.52),
    "awe": (-4, -3, "aecho=0.8:0.8:55:0.22", 1.64),
    "sorrow": (-7, -2, "lowpass=f=4800", 1.45),
    "triumph": (3, 2, "treble=g=2:f=3000,aecho=0.8:0.78:45:0.18", 1.68),
}


def _parse_signed_int(val: str, suffix: str) -> int:
    cleaned = val.strip().removesuffix(suffix).strip()
    try:
        return int(cleaned)
    except ValueError:
        return 0


def apply_emotion_prosody(
    base_rate: str,
    base_pitch: str,
    base_eq: str,
    emotion: str = "neutral",
) -> tuple[str, str, str, float]:
    """Adjust rate, pitch, EQ, and gain for a scene's dramatic emotion."""
    r_d, p_d, extra_eq, vol = EMOTION_PRESETS.get(emotion, EMOTION_PRESETS["neutral"])
    if emotion == "neutral" or emotion not in EMOTION_PRESETS:
        return base_rate, base_pitch, base_eq, vol
    rate_val = max(-30, min(40, _parse_signed_int(base_rate, "%") + r_d))
    pitch_val = max(-25, min(25, _parse_signed_int(base_pitch, "Hz") + p_d))
    eq_parts = [p for p in (base_eq.strip(), extra_eq) if p]
    return f"{rate_val:+d}%", f"{pitch_val:+d}Hz", ",".join(eq_parts), vol


def probe_duration_sec(audio_path: Path, ffprobe_bin: str = "ffprobe") -> float:
    ffprobe = shutil.which(ffprobe_bin) or ffprobe_bin
    out = subprocess.check_output(
        [ffprobe, "-v", "error", "-show_entries", "format=duration", "-of", "json", str(audio_path)],
        text=True,
        timeout=15,
    )
    data = json.loads(out)
    return float(data["format"]["duration"])


async def _synthesize_async(
    text: str,
    output_mp3: Path,
    voice: str,
    rate: str,
    pitch: str,
) -> list[WordTiming]:
    import edge_tts

    output_mp3.parent.mkdir(parents=True, exist_ok=True)
    communicate = edge_tts.Communicate(text=text, voice=voice, rate=rate, pitch=pitch, boundary="WordBoundary")
    timings: list[WordTiming] = []
    with output_mp3.open("wb") as fh:
        async for chunk in communicate.stream():
            ctype = chunk.get("type")
            if ctype == "audio":
                fh.write(chunk["data"])
            elif ctype == "WordBoundary":
                start = float(chunk["offset"]) / 10_000_000.0
                dur = float(chunk["duration"]) / 10_000_000.0
                timings.append(WordTiming(text=str(chunk["text"]), start_sec=start, end_sec=start + dur))
    return timings


def synthesize_hindi_edge(
    text: str,
    output_mp3: Path,
    voice: str = "hi-IN-MadhurNeural",
    rate: str = "-18%",
    pitch: str = "+0Hz",
    ffprobe_bin: str = "ffprobe",
    retries: int = 3,
) -> tuple[float, list[WordTiming]]:
    """Synthesize natural Hindi speech via edge-tts with automatic retry on transient timeouts."""
    import time

    last_exc: Exception | None = None
    for attempt in range(1, retries + 1):
        try:
            timings = asyncio.run(_synthesize_async(text=text, output_mp3=output_mp3, voice=voice, rate=rate, pitch=pitch))
            if output_mp3.is_file() and output_mp3.stat().st_size >= 512:
                duration = probe_duration_sec(output_mp3, ffprobe_bin=ffprobe_bin)
                return duration, timings
            last_exc = RuntimeError(f"edge-tts produced empty audio file: {output_mp3}")
        except Exception as exc:
            last_exc = exc
        if attempt < retries:
            time.sleep(2.0 * attempt)
    raise RuntimeError(f"edge-tts failed after {retries} attempts for {output_mp3.name}: {last_exc}") from last_exc


class EdgeHindiTTSAdapter(TTSAdapter):
    """Natural neural Hindi TTS adapter (free, internet required only during synthesis)."""

    name = "edge_hindi"

    def __init__(self, voice: str = "hi-IN-MadhurNeural", rate: str = "-18%", pitch: str = "+0Hz") -> None:
        self.voice = voice
        self.rate = rate
        self.pitch = pitch

    def synthesize(self, text: str, output_path: Path, duration_sec: float, language: str = "hi") -> tuple[Path, str]:
        mp3_path = output_path.with_suffix(".mp3")
        synthesize_hindi_edge(text=text, output_mp3=mp3_path, voice=self.voice, rate=self.rate, pitch=self.pitch)
        return mp3_path, "tts"
