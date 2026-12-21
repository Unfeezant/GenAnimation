"""Module D: Animation planning (still_motion or OpenToonz scaffold)."""

from __future__ import annotations

from pathlib import Path

from studio.adapters.animation.base import AnimationAdapter
from studio.models.schemas import AnimationPlan, Storyboard


def plan_animation(
    storyboard: Storyboard,
    episode_dir: Path,
    adapter: AnimationAdapter,
    width: int,
    height: int,
    fps: int,
) -> AnimationPlan:
    plan = adapter.build_plan(
        storyboard=storyboard,
        episode_dir=episode_dir,
        width=width,
        height=height,
        fps=fps,
    )
    anim_dir = episode_dir / "animation"
    anim_dir.mkdir(parents=True, exist_ok=True)
    (anim_dir / "plan.json").write_text(plan.model_dump_json(indent=2), encoding="utf-8")
    return plan
