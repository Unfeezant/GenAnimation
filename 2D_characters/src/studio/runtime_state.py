"""Runtime state: shared core helpers + 2D mythology glossary and stories scanner."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from studio.config import StudioConfig
from studio_core.runtime_state import (
    detect_running_tools,
    progress_file,
    read_active_job,
    update_job_progress,
)


def load_glossary(cfg: StudioConfig) -> dict[str, Any]:
    reg_path = cfg.repo_root / "memory" / "asset_registry.json"
    if not reg_path.is_file():
        return {"characters": {}, "stages": {}, "sfx": {}, "narrator_voice": {}}
    return json.loads(reg_path.read_text(encoding="utf-8"))


def scan_stories(cfg: StudioConfig) -> list[dict[str, Any]]:
    """Scan projects/ (including style subfolders) for all episodes and rendered outputs."""
    stories: list[dict[str, Any]] = []
    if not cfg.projects_dir.is_dir():
        return stories

    candidate_dirs: list[Path] = []
    for entry in sorted(cfg.projects_dir.iterdir()):
        if not entry.is_dir() or entry.name.startswith("_"):
            continue
        if (entry / "episode.json").is_file() or (entry / "script.json").is_file():
            candidate_dirs.append(entry)
        else:
            for sub in sorted(entry.iterdir()):
                if sub.is_dir() and not sub.name.startswith("_"):
                    if (sub / "episode.json").is_file() or (sub / "script.json").is_file():
                        candidate_dirs.append(sub)

    for ep_dir in candidate_dirs:
        ep_json = ep_dir / "episode.json"
        sc_json = ep_dir / "script.json"

        info: dict[str, Any] = {
            "episode_id": ep_dir.name,
            "title": ep_dir.name,
            "series": "",
            "part": None,
            "total_parts": None,
            "style": "",
            "scene_count": 0,
            "source_note": "",
            "outputs": [],
            "status": "draft",
        }

        if ep_json.is_file():
            data = json.loads(ep_json.read_text(encoding="utf-8"))
            info.update({
                "title": data.get("title", ep_dir.name),
                "series": data.get("series", ""),
                "part": data.get("part"),
                "total_parts": data.get("total_parts"),
                "style": data.get("style", "tholu_bommalata_shadow_puppet"),
                "scene_count": len(data.get("scenes", [])),
                "source_note": data.get("source_note", ""),
            })
        elif sc_json.is_file():
            data = json.loads(sc_json.read_text(encoding="utf-8"))
            info.update({
                "title": data.get("title", ep_dir.name),
                "series": data.get("topic", ""),
                "style": data.get("style", ""),
                "scene_count": len(data.get("scenes", [])),
            })

        out_dir = ep_dir / "output"
        if out_dir.is_dir():
            for mp4 in sorted(out_dir.glob("*.mp4")):
                size_mb = round(mp4.stat().st_size / (1024 * 1024), 2)
                info["outputs"].append({
                    "filename": mp4.name,
                    "path": str(mp4),
                    "size_mb": size_mb,
                })
        if info["outputs"]:
            info["status"] = "rendered"
        stories.append(info)
    return stories


__all__ = [
    "detect_running_tools",
    "load_glossary",
    "progress_file",
    "read_active_job",
    "scan_stories",
    "update_job_progress",
]
