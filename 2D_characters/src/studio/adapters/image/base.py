"""Abstract base for image generation backends."""

from __future__ import annotations

from abc import ABC, abstractmethod
from pathlib import Path

from studio.models.schemas import StoryboardScene


class ImageGeneratorAdapter(ABC):
    name: str = "base"

    @abstractmethod
    def generate_scene_image(
        self,
        scene: StoryboardScene,
        output_path: Path,
        width: int,
        height: int,
        palette: str = "golden_hour",
    ) -> Path:
        """Create or fetch an image for a scene and save it to output_path."""
