"""Local expressive Hindi neural TTS adapter using ai4bharat/indic-parler-tts.

Runs 100% locally on RTX 4050 (fp16 CUDA, ~3-4 GB VRAM) with zero API cost.
Generates genuinely emotional Hindi speech from natural-language emotion/speaker prompts.
"""

from __future__ import annotations

import os
from pathlib import Path
from typing import Any

from studio.adapters.tts.base import TTSAdapter
from studio.adapters.tts.edge_hindi import WordTiming, probe_duration_sec

MODEL_ID = "ai4bharat/indic-parler-tts"
_MODEL_CACHE: dict[str, Any] = {}

FEMALE_SPEAKERS = {"sita", "parvati", "lakshmi", "holika", "mohini"}

EMOTION_DESCRIPTIONS: dict[str, str] = {
    "neutral": "speaks crisply at a brisk, continuous pace without pauses, studio-clean audio.",
    "hook_intense": "speaks rapidly with dramatic urgency, punchy emphasis, and no pauses, studio-clean audio.",
    "rage": "speaks forcefully at a brisk pace with fierce anger and booming power, studio-clean audio.",
    "dread": "speaks steadily in a tense, dark, suspenseful tone without long pauses, studio-clean audio.",
    "panic": "speaks rapidly with fear, urgency, and high-pitched panic, studio-clean audio.",
    "devotion": "speaks smoothly with warm devotion, softness, and heartfelt reverence, studio-clean audio.",
    "awe": "speaks smoothly with deep awe, majestic wonder, and resonant grandeur, studio-clean audio.",
    "sorrow": "speaks softly at a steady pace with deep sorrow and emotional weight, studio-clean audio.",
    "triumph": "speaks briskly with bright, uplifting joy, pride, and victorious energy, studio-clean audio.",
}


def build_parler_description(speaker: str = "narrator", emotion: str = "neutral") -> str:
    """Build an Indic Parler-TTS natural-language speaker + emotion prompt."""
    spk = speaker.strip().lower()
    if spk in FEMALE_SPEAKERS:
        voice_name = "Divya"
        pitch = "expressive female"
    elif spk in {"prahlada", "kartikeya", "ganesha"}:
        voice_name = "Aman"
        pitch = "clear youthful male"
    elif spk in {"hiranyakashipu", "narasimha", "shiva", "durvasa", "vasuki", "brahma"}:
        voice_name = "Rohit"
        pitch = "deep commanding male"
    else:
        voice_name = "Rohit"
        pitch = "rich narrative male"

    emo_desc = EMOTION_DESCRIPTIONS.get(emotion, EMOTION_DESCRIPTIONS["neutral"])
    return f"{voice_name}, a {pitch} voice, {emo_desc} No background noise."


def _get_parler_model() -> tuple[Any, Any, Any, str, Any]:
    """Load ai4bharat/indic-parler-tts once and cache on CUDA (fp16) or CPU."""
    if "model" in _MODEL_CACHE:
        return (
            _MODEL_CACHE["model"],
            _MODEL_CACHE["tokenizer"],
            _MODEL_CACHE["desc_tokenizer"],
            _MODEL_CACHE["device"],
            _MODEL_CACHE["dtype"],
        )

    from studio.config import REPO_ROOT, _load_dotenv_file
    _load_dotenv_file(REPO_ROOT / ".env")
    hf_token = os.getenv("HF_TOKEN") or None

    if "HF_HOME" not in os.environ and Path("E:/").exists():
        hf_dir = Path("E:/hf_cache")
        hf_dir.mkdir(parents=True, exist_ok=True)
        os.environ["HF_HOME"] = str(hf_dir)

    import torch
    from parler_tts import ParlerTTSForConditionalGeneration
    from transformers import AutoTokenizer

    device = "cuda:0" if torch.cuda.is_available() else "cpu"
    dtype = torch.float16 if device.startswith("cuda") else torch.float32

    model = ParlerTTSForConditionalGeneration.from_pretrained(MODEL_ID, torch_dtype=dtype, token=hf_token).to(device)
    model.eval()
    tokenizer = AutoTokenizer.from_pretrained(MODEL_ID, token=hf_token)
    desc_tokenizer = AutoTokenizer.from_pretrained(model.config.text_encoder._name_or_path, token=hf_token)

    _MODEL_CACHE.update(
        {
            "model": model,
            "tokenizer": tokenizer,
            "desc_tokenizer": desc_tokenizer,
            "device": device,
            "dtype": dtype,
        }
    )
    return model, tokenizer, desc_tokenizer, device, dtype


def _trim_long_pauses(wav_path: Path, ffmpeg_bin: str = "ffmpeg") -> None:
    """Trim leading/trailing silence and shorten mid-sentence pauses >0.22s."""
    import shutil
    import subprocess

    ffmpeg = shutil.which(ffmpeg_bin) or ffmpeg_bin
    tmp_wav = wav_path.with_suffix(".trim.wav")
    af = (
        "silenceremove=start_periods=1:start_duration=0.02:start_threshold=-40dB:"
        "stop_periods=-1:stop_duration=0.22:stop_threshold=-38dB,"
        "areverse,silenceremove=start_periods=1:start_duration=0.02:start_threshold=-40dB,areverse"
    )
    res = subprocess.run(
        [ffmpeg, "-y", "-hide_banner", "-loglevel", "error", "-i", str(wav_path), "-af", af, str(tmp_wav)],
        capture_output=True,
        text=True,
    )
    if res.returncode == 0 and tmp_wav.is_file() and tmp_wav.stat().st_size > 1024:
        tmp_wav.replace(wav_path)
    elif tmp_wav.exists():
        tmp_wav.unlink()


def synthesize_hindi_parler(
    text: str,
    output_wav: Path,
    speaker: str = "narrator",
    emotion: str = "neutral",
    description: str | None = None,
    ffprobe_bin: str = "ffprobe",
) -> tuple[float, list[WordTiming]]:
    """Synthesize expressive Hindi speech locally using ai4bharat/indic-parler-tts."""
    import soundfile as sf
    import torch

    output_wav.parent.mkdir(parents=True, exist_ok=True)
    clean_text = text.replace("...", ",").replace("—", ",").strip()
    desc = description or build_parler_description(speaker=speaker, emotion=emotion)
    model, tokenizer, desc_tokenizer, device, _ = _get_parler_model()

    desc_inputs = desc_tokenizer(desc, return_tensors="pt").to(device)
    prompt_inputs = tokenizer(clean_text, return_tensors="pt").to(device)

    with torch.no_grad():
        generation = model.generate(
            input_ids=desc_inputs.input_ids,
            attention_mask=desc_inputs.attention_mask,
            prompt_input_ids=prompt_inputs.input_ids,
            prompt_attention_mask=prompt_inputs.attention_mask,
        )

    audio_arr = generation.cpu().float().numpy().squeeze()
    sr = int(model.config.sampling_rate)
    sf.write(str(output_wav), audio_arr, sr)
    _trim_long_pauses(output_wav)

    duration = probe_duration_sec(output_wav, ffprobe_bin=ffprobe_bin)
    words = [w for w in text.split() if w.strip()]
    timings: list[WordTiming] = []
    if words and duration > 0:
        step = duration / len(words)
        for i, w in enumerate(words):
            timings.append(WordTiming(text=w, start_sec=i * step, end_sec=(i + 1) * step))
    return duration, timings


class IndicParlerTTSAdapter(TTSAdapter):
    """Local, free, emotion-expressive Hindi TTS adapter via Indic Parler-TTS."""

    name = "indic_parler"

    def synthesize(
        self,
        text: str,
        output_path: Path,
        duration_sec: float,
        language: str = "hi",
    ) -> tuple[Path, str]:
        synthesize_hindi_parler(text=text, output_wav=output_path, speaker="narrator", emotion="neutral")
        return output_path, "generated_indic_parler"
