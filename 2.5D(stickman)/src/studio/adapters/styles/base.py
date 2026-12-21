"""Base interface and registry for pluggable video style adapters."""

from __future__ import annotations

from abc import ABC, abstractmethod
from pathlib import Path

from studio.config import StudioConfig


class VideoStyleAdapter(ABC):
    style_id: str = "base"
    display_name: str = "Base Style"
    description: str = ""

    @abstractmethod
    def render_from_json(
        self,
        episode_json: Path,
        output_mp4: Path,
        cfg: StudioConfig,
        progress_path: Path | None = None,
    ) -> Path:
        """Render an episode JSON file into a finished MP4 using this style."""


_REGISTRY: dict[str, type[VideoStyleAdapter]] = {}


def register_style(cls: type[VideoStyleAdapter]) -> type[VideoStyleAdapter]:
    _REGISTRY[cls.style_id] = cls
    return cls


def _load_builtin_styles() -> None:
    import studio.adapters.styles.remotion_style  # noqa: F401


def get_style_adapter(style_id: str) -> VideoStyleAdapter:
    _load_builtin_styles()
    if style_id not in _REGISTRY:
        available = ", ".join(sorted(_REGISTRY))
        raise ValueError(f"Unknown video style '{style_id}'. Available styles: {available}")
    return _REGISTRY[style_id]()


def list_styles() -> list[dict[str, str]]:
    _load_builtin_styles()
    return [
        {
            "style_id": cls.style_id,
            "display_name": cls.display_name,
            "description": cls.description,
        }
        for cls in _REGISTRY.values()
    ]
