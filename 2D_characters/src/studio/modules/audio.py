"""Module E: Audio preparation & mix plan (narration + dialogue, local files first)."""

from __future__ import annotations

import re
from pathlib import Path

from studio.adapters.tts.base import TTSAdapter
from studio.models.schemas import AudioMixPlan, AudioTrack, DialogueAudioTrack, Storyboard


def _slugify(value: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "_", value.strip().lower()).strip("_")
    return slug or "speaker"


def _find_existing_audio(target_wav: Path) -> Path | None:
    for ext in (".wav", ".mp3", ".m4a", ".flac"):
        candidate = target_wav.with_suffix(ext)
        if candidate.is_file() and candidate.stat().st_size > 1024:
            return candidate
    return None


def prepare_audio(
    storyboard: Storyboard,
    episode_dir: Path,
    adapter: TTSAdapter,
    sample_rate: int = 48000,
    target_lufs: float = -14.0,
) -> AudioMixPlan:
    for sub in ("narration", "dialogue", "bgm", "sfx"):
        (episode_dir / "audio" / sub).mkdir(parents=True, exist_ok=True)

    tracks: list[AudioTrack] = []
    dialogue_tracks: list[DialogueAudioTrack] = []

    for scene in storyboard.scenes:
        target = episode_dir / scene.audio_path
        actual_path, source_label = adapter.synthesize(
            text=scene.narration,
            output_path=target,
            duration_sec=scene.duration_sec,
            language=storyboard.language,
        )
        rel_path = actual_path.relative_to(episode_dir).as_posix()
        tracks.append(
            AudioTrack(
                scene_id=scene.scene_id,
                narration_path=rel_path,
                duration_sec=scene.duration_sec,
                source=source_label,  # type: ignore[arg-type]
                language=storyboard.language,
            )
        )

        for idx, line in enumerate(scene.dialogues, start=1):
            expected_wav = episode_dir / "audio" / "dialogue" / f"{scene.scene_id}_{idx:02d}_{_slugify(line.speaker)}.wav"
            found = _find_existing_audio(expected_wav)
            chosen = found or expected_wav
            dialogue_tracks.append(
                DialogueAudioTrack(
                    scene_id=scene.scene_id,
                    index=idx,
                    speaker=line.speaker,
                    text=line.text,
                    audio_path=chosen.relative_to(episode_dir).as_posix(),
                    source="local_file" if found else "pending",
                    language=line.language,
                    delivery=line.delivery,
                )
            )

    plan = AudioMixPlan(
        episode_id=storyboard.episode_id,
        sample_rate=sample_rate,
        target_lufs=target_lufs,
        tracks=tracks,
        dialogue_tracks=dialogue_tracks,
    )
    (episode_dir / "audio" / "mix_plan.json").write_text(plan.model_dump_json(indent=2), encoding="utf-8")
    return plan
