"""FFmpeg still-image camera motion adapter (motion-comic mode)."""

from __future__ import annotations

from pathlib import Path

from studio.adapters.animation.base import AnimationAdapter
from studio.models.schemas import AnimationPlan, AnimationShot, Storyboard


class FFmpegMotionAdapter(AnimationAdapter):
    """Plans eased pan/zoom camera moves over layered still illustrations."""

    name = "still_motion"

    def build_plan(
        self,
        storyboard: Storyboard,
        episode_dir: Path,
        width: int,
        height: int,
        fps: int,
    ) -> AnimationPlan:
        shots = [
            AnimationShot(
                scene_id=s.scene_id,
                mode="still_motion",
                duration_sec=s.duration_sec,
                camera_movement=s.camera_movement,
                transition_in="fade",
                image_path=s.image_path,
                notes=f"{s.camera_angle} shot with {s.camera_movement} camera motion",
            )
            for s in storyboard.scenes
        ]
        return AnimationPlan(
            episode_id=storyboard.episode_id,
            mode="still_motion",
            honest_label="Still illustrations with FFmpeg camera movement and crossfades (NOT rigged/frame-by-frame animation).",
            fps=fps,
            width=width,
            height=height,
            shots=shots,
        )
