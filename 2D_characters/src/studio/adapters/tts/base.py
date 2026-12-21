"""Abstract base for audio/narration generation backends."""

from __future__ import annotations

from abc import ABC, abstractmethod
from pathlib import Path


class TTSAdapter(ABC):
    name: str = "base"

    @abstractmethod
    def synthesize(self, text: str, output_path: Path, duration_sec: float, language: str = "hi") -> tuple[Path, str]:
        """Return (audio_path, source_label)."""
