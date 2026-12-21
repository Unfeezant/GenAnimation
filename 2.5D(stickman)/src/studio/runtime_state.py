"""Runtime state: shared core helpers + 2.5D project history scanner."""

from __future__ import annotations

from typing import Any

from studio.config import StudioConfig
from studio_core.runtime_state import (
    detect_running_tools,
    progress_file,
    read_active_job,
    update_job_progress,
)


def scan_projects(cfg: StudioConfig) -> list[dict[str, Any]]:
    """Scan projects directory for episode folders and rendered outputs."""
    if not cfg.projects_dir.is_dir():
        return []
    items: list[dict[str, Any]] = []
    for child in sorted(cfg.projects_dir.iterdir()):
        if not child.is_dir() or child.name.startswith("_"):
            continue
        outputs = sorted((child / "output").glob("*.mp4")) if (child / "output").is_dir() else []
        items.append({
            "episode_id": child.name,
            "has_script": (child / "script.json").is_file(),
            "has_storyboard": (child / "storyboard.json").is_file(),
            "outputs": [p.name for p in outputs],
        })
    return items


__all__ = [
    "detect_running_tools",
    "progress_file",
    "read_active_job",
    "scan_projects",
    "update_job_progress",
]
