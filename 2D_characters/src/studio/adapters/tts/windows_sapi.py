"""Free built-in Windows SAPI speech synthesizer adapter (zero downloads/APIs)."""

from __future__ import annotations

import subprocess
import wave
from pathlib import Path

from studio.adapters.tts.base import TTSAdapter


def wav_duration_sec(wav_path: Path) -> float:
    with wave.open(str(wav_path), "rb") as wf:
        frames = wf.getnframes()
        rate = wf.getframerate()
        return frames / max(1, rate)


def synthesize_windows_sapi(
    text: str,
    output_wav: Path,
    voice_name: str = "Microsoft David Desktop",
    rate: int = 0,
    volume: int = 100,
) -> float:
    """Synthesize spoken audio locally via Windows System.Speech and return duration in seconds."""
    output_wav.parent.mkdir(parents=True, exist_ok=True)
    safe_text = text.replace("'", "''")
    safe_voice = voice_name.replace("'", "''")
    safe_out = str(output_wav.resolve()).replace("'", "''")
    ps_script = (
        "Add-Type -AssemblyName System.Speech; "
        "$s = New-Object System.Speech.Synthesis.SpeechSynthesizer; "
        f"try {{ $s.SelectVoice('{safe_voice}') }} catch {{ }}; "
        f"$s.Rate = {int(rate)}; "
        f"$s.Volume = {int(volume)}; "
        f"$s.SetOutputToWaveFile('{safe_out}'); "
        f"$s.Speak('{safe_text}'); "
        "$s.Dispose()"
    )
    res = subprocess.run(
        ["powershell", "-NoProfile", "-Command", ps_script],
        capture_output=True,
        text=True,
        timeout=60,
    )
    if res.returncode != 0 or not output_wav.is_file():
        raise RuntimeError(f"Windows SAPI TTS failed: {res.stderr.strip()[-300:]}")
    return wav_duration_sec(output_wav)


class WindowsSAPITTSAdapter(TTSAdapter):
    """Uses built-in Windows desktop voices (no internet, no API keys)."""

    name = "windows_sapi"

    def __init__(self, voice_name: str = "Microsoft David Desktop", rate: int = -1) -> None:
        self.voice_name = voice_name
        self.rate = rate

    def synthesize(self, text: str, output_path: Path, duration_sec: float, language: str = "hinglish") -> tuple[Path, str]:
        synthesize_windows_sapi(text=text, output_wav=output_path, voice_name=self.voice_name, rate=self.rate)
        return output_path, "tts"
