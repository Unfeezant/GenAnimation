"""Shared configuration loader combining studio.yaml with optional .env overrides."""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import yaml


def _load_dotenv_file(dotenv_path: Path) -> None:
    """Minimal .env parser (no extra dependency); never overrides existing env."""
    if not dotenv_path.is_file():
        return
    for raw in dotenv_path.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        key = key.strip()
        value = value.strip().strip('"').strip("'")
        if key and key not in os.environ:
            os.environ[key] = value


@dataclass(slots=True)
class StudioConfig:
    repo_root: Path
    raw: dict[str, Any]
    projects_dir: Path
    ffmpeg: str
    ffprobe: str
    comfyui_url: str
    comfyui_launcher: str
    comfyui_models_dir: str
    comfyui_checkpoint: str
    comfyui_gen_width: int
    comfyui_gen_height: int
    comfyui_steps: int
    comfyui_cfg: float
    krita: str
    opentoonz: str
    audacity: str
    kdenlive: str
    width: int = 1920
    height: int = 1080
    fps: int = 30
    default_language: str = "en"
    image_adapter: str = "placeholder"
    tts_adapter: str = "local_file"
    animation_adapter: str = "still_motion"
    render: dict[str, Any] = field(default_factory=dict)

    def episode_dir(self, episode_id: str) -> Path:
        return self.projects_dir / episode_id


def load_config(
    config_path: Path | None = None,
    repo_root: Path | None = None,
    *,
    default_width: int = 1920,
    default_height: int = 1080,
    default_language: str = "en",
) -> StudioConfig:
    if repo_root is None:
        raise ValueError("repo_root must be provided when calling studio_core.config.load_config")
    root = repo_root
    _load_dotenv_file(root / ".env")
    cfg_file = config_path or (root / "config" / "studio.yaml")
    data: dict[str, Any] = {}
    if cfg_file.is_file():
        data = yaml.safe_load(cfg_file.read_text(encoding="utf-8")) or {}

    studio = data.get("studio", {})
    res = studio.get("resolution", {})
    tools = data.get("tools", {})
    adapters = data.get("adapters", {})
    render = data.get("render", {})

    projects_env = os.getenv("STUDIO_PROJECTS_DIR", "projects")
    projects_dir = Path(projects_env)
    if not projects_dir.is_absolute():
        projects_dir = root / projects_dir

    return StudioConfig(
        repo_root=root,
        raw=data,
        projects_dir=projects_dir,
        ffmpeg=os.getenv("TOOL_FFMPEG", tools.get("ffmpeg", "ffmpeg")),
        ffprobe=os.getenv("TOOL_FFPROBE", tools.get("ffprobe", "ffprobe")),
        comfyui_url=os.getenv("COMFYUI_URL", tools.get("comfyui_url", "http://127.0.0.1:8188")),
        comfyui_launcher=tools.get("comfyui_launcher", ""),
        comfyui_models_dir=tools.get("comfyui_models_dir", ""),
        comfyui_checkpoint=os.getenv("COMFYUI_CHECKPOINT", tools.get("comfyui_checkpoint", "DreamShaper_8_pruned.safetensors")),
        comfyui_gen_width=int(tools.get("comfyui_gen_width", 768)),
        comfyui_gen_height=int(tools.get("comfyui_gen_height", 432)),
        comfyui_steps=int(tools.get("comfyui_steps", 24)),
        comfyui_cfg=float(tools.get("comfyui_cfg", 7.0)),
        krita=os.getenv("TOOL_KRITA", tools.get("krita", "")),
        opentoonz=os.getenv("TOOL_OPENTOONZ", tools.get("opentoonz", "")),
        audacity=os.getenv("TOOL_AUDACITY", tools.get("audacity", "")),
        kdenlive=os.getenv("TOOL_KDENLIVE", tools.get("kdenlive", "")),
        width=int(res.get("width", default_width)),
        height=int(res.get("height", default_height)),
        fps=int(studio.get("default_fps", 30)),
        default_language=str(studio.get("default_language", default_language)),
        image_adapter=str(adapters.get("image", "placeholder")),
        tts_adapter=str(adapters.get("tts", "local_file")),
        animation_adapter=str(adapters.get("animation", "still_motion")),
        render=dict(render),
    )
