"""Module B: Convert validated EpisodeScript into JSON + Markdown storyboard."""

from __future__ import annotations

import json
from pathlib import Path

from studio.models.schemas import EpisodeScript, Storyboard, StoryboardScene


def build_storyboard(script: EpisodeScript, episode_dir: Path) -> Storyboard:
    scenes: list[StoryboardScene] = []
    for s in script.scenes:
        img_rel = f"assets/scenes/{s.scene_id}.png"
        audio_rel = f"audio/narration/{s.scene_id}.wav"
        required = [f"bg:{s.environment}"] + [f"char:{c}" for c in s.characters] + [f"prop:{p}" for p in s.props]
        scenes.append(
            StoryboardScene(
                scene_id=s.scene_id,
                title=s.title,
                description=s.description,
                characters=s.characters,
                environment=s.environment,
                camera_angle=s.camera_angle,
                camera_movement=s.camera_movement,
                actions=s.actions,
                narration=s.narration,
                dialogues=s.dialogues,
                duration_sec=s.duration_sec,
                provenance=s.provenance,
                required_assets=required,
                image_path=img_rel,
                audio_path=audio_rel,
            )
        )

    total = sum(s.duration_sec for s in scenes)
    return Storyboard(
        episode_id=script.episode_id,
        title=script.title,
        language=script.language,
        total_duration_sec=total,
        scenes=scenes,
    )


def save_storyboard(sb: Storyboard, episode_dir: Path) -> tuple[Path, Path]:
    episode_dir.mkdir(parents=True, exist_ok=True)
    json_path = episode_dir / "storyboard.json"
    md_path = episode_dir / "storyboard.md"
    json_path.write_text(sb.model_dump_json(indent=2), encoding="utf-8")

    lines = [
        f"# Storyboard — {sb.title}",
        "",
        f"- **Episode:** `{sb.episode_id}` | **Language:** `{sb.language}` | **Total Duration:** {sb.total_duration_sec:.1f}s",
        "",
    ]
    for s in sb.scenes:
        lines.extend([
            f"## {s.scene_id}: {s.title} ({s.duration_sec:.1f}s)",
            f"- **Camera:** {s.camera_angle} / `{s.camera_movement}`",
            f"- **Environment:** {s.environment}",
            f"- **Characters:** {', '.join(s.characters) or 'None'}",
            f"- **Actions:** {'; '.join(s.actions) or 'Static hold'}",
            f"- **Source:** `{s.provenance.category}` ({s.provenance.reference or 'n/a'})",
            f"- **Assets:** {', '.join(s.required_assets)}",
            f"- **Image:** `{s.image_path}` | **Audio:** `{s.audio_path}`",
            f"- **Narration:** {s.narration}",
            "",
        ])
    md_path.write_text("\n".join(lines), encoding="utf-8")
    return json_path, md_path


def load_storyboard(episode_dir: Path) -> Storyboard:
    data = json.loads((episode_dir / "storyboard.json").read_text(encoding="utf-8"))
    return Storyboard.model_validate(data)
