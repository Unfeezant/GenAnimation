"""Abstract base for animation backends."""

from __future__ import annotations

from abc import ABC, abstractmethod
from pathlib import Path

from studio.models.schemas import AnimationPlan, Storyboard


class AnimationAdapter(ABC):
    name: str = "base"

    @abstractmethod
    def build_plan(
        self,
        storyboard: Storyboard,
        episode_dir: Path,
        width: int,
        height: int,
        fps: int,
    ) -> AnimationPlan:
        """Prepare animation plan (and any project scaffold) for the episode."""
