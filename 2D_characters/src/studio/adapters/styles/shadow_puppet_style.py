"""Default Tholu Bommalata shadow-puppet style adapter (100% backwards-compatible)."""

from __future__ import annotations

from pathlib import Path

from studio.adapters.animation.shadow_puppet import (
    load_acted_scenes_from_json,
    render_shadow_puppet_demo,
)
from studio.adapters.styles.base import VideoStyleAdapter, register_style
from studio.config import StudioConfig


@register_style
class ShadowPuppetStyleAdapter(VideoStyleAdapter):
    style_id = "tholu_bommalata_shadow_puppet"
    display_name = "Tholu Bommalata Shadow Puppet"
    description = "Traditional Indian cut-out shadow-puppet theater (9:16, ~60s/part, very detailed cause-and-effect scripts, non-repeating scenes, Hinglish serif captions, Hindi neural voices)."

    def render_from_json(
        self,
        episode_json: Path,
        output_mp4: Path,
        cfg: StudioConfig,
        progress_path: Path | None = None,
    ) -> Path:
        scenes = load_acted_scenes_from_json(episode_json)
        return render_shadow_puppet_demo(
            output_mp4=output_mp4,
            fps=cfg.fps,
            width=1080,
            height=1920,
            ffmpeg_bin=cfg.ffmpeg,
            scenes=scenes,
            progress_path=progress_path,
        )
