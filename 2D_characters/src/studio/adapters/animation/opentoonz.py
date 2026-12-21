"""OpenToonz project scaffolding adapter for future 2D rigged/frame-by-frame animation."""

from __future__ import annotations

from pathlib import Path

from studio.adapters.animation.base import AnimationAdapter
from studio.models.schemas import AnimationPlan, AnimationShot, Storyboard


class OpenToonzAdapter(AnimationAdapter):
    """Creates an OpenToonz-compatible folder layout and scene timing sheet."""

    name = "opentoonz"

    def build_plan(
        self,
        storyboard: Storyboard,
        episode_dir: Path,
        width: int,
        height: int,
        fps: int,
    ) -> AnimationPlan:
        ot_root = episode_dir / "animation" / "opentoonz_project"
        for sub in ("scenes", "drawings", "extras", "inputs", "outputs", "palettes"):
            (ot_root / sub).mkdir(parents=True, exist_ok=True)

        # Write human-readable timing guide for manual OpenToonz work
        guide_lines = [
            f"# OpenToonz Timing Guide — {storyboard.title}",
            f"Resolution: {width}x{height} @ {fps} fps",
            "",
            "| Scene | Frames | Duration (s) | Camera | Characters |",
            "|---|---:|---:|---|---|",
        ]
        shots: list[AnimationShot] = []
        for s in storyboard.scenes:
            frames = int(round(s.duration_sec * fps))
            chars = ", ".join(s.characters) if s.characters else "-"
            guide_lines.append(f"| {s.scene_id} | {frames} | {s.duration_sec:.1f} | {s.camera_movement} | {chars} |")
            shots.append(
                AnimationShot(
                    scene_id=s.scene_id,
                    mode="opentoonz",
                    duration_sec=s.duration_sec,
                    camera_movement=s.camera_movement,
                    transition_in="fade",
                    image_path=s.image_path,
                    notes=f"Import background and character layers into {ot_root / 'extras'} ({frames} frames).",
                )
            )
        (ot_root / "TIMING_GUIDE.md").write_text("\n".join(guide_lines) + "\n", encoding="utf-8")

        return AnimationPlan(
            episode_id=storyboard.episode_id,
            mode="opentoonz",
            honest_label="OpenToonz project scaffold ready for manual 2D layer placement, rigging, lip-sync, and frame-by-frame animation.",
            fps=fps,
            width=width,
            height=height,
            shots=shots,
        )
