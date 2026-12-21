"""Single shared Edge TTS CLI for all GenAnimation pipelines.

Replaces duplicate Node `msedge-tts` so every pipeline routes free neural TTS
through one Python `edge-tts` entry point.
"""

from __future__ import annotations

import argparse
import asyncio
import json
from pathlib import Path


async def _synthesize(text: str, voice: str, rate: str, out_path: Path, words_out: Path | None) -> None:
    try:
        import edge_tts
    except ImportError as exc:
        raise SystemExit(
            "Missing Python package 'edge-tts'. Install into GenAnimation\\.venv: python -m pip install edge-tts"
        ) from exc

    kwargs: dict[str, str] = {}
    if rate:
        kwargs["rate"] = rate

    communicate = edge_tts.Communicate(text, voice, **kwargs)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    word_bounds: list[list[object]] = []

    with out_path.open("wb") as audio_file:
        async for chunk in communicate.stream():
            ctype = chunk.get("type")
            if ctype == "audio":
                audio_file.write(chunk["data"])
            elif ctype == "WordBoundary":
                start_sec = chunk["offset"] / 1e7
                end_sec = (chunk["offset"] + chunk["duration"]) / 1e7
                word_bounds.append([chunk["text"], start_sec, end_sec])

    if words_out is not None:
        words_out.parent.mkdir(parents=True, exist_ok=True)
        words_out.write_text(json.dumps(word_bounds), encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser(description="Shared Edge TTS synthesizer")
    parser.add_argument("--text", required=True, help="Text to synthesize")
    parser.add_argument("--voice", required=True, help="Edge voice name (e.g. en-US-AndrewNeural)")
    parser.add_argument("--rate", default="", help="Optional prosody rate (e.g. +5%, -10%)")
    parser.add_argument("--out", required=True, help="Output audio file path (.mp3)")
    parser.add_argument("--words-out", default="", help="Optional JSON output path for word boundaries")
    args = parser.parse_args()

    asyncio.run(
        _synthesize(
            text=args.text,
            voice=args.voice,
            rate=args.rate,
            out_path=Path(args.out),
            words_out=Path(args.words_out) if args.words_out else None,
        )
    )


if __name__ == "__main__":
    main()
