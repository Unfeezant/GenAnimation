"""Pydantic v2 schemas for pipeline data."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field


class SceneSpec(BaseModel):
    scene_id: str
    title: str
    duration_sec: float = Field(gt=0)
    narration: str = ""
    visual_prompt: str = ""
    camera_motion: str = "slow_zoom_in"


class EpisodeScript(BaseModel):
    episode_id: str
    title: str
    language: str = "en"
    scenes: list[SceneSpec] = Field(default_factory=list)


class Storyboard(BaseModel):
    episode_id: str
    title: str
    total_duration_sec: float = Field(ge=0)
    scenes: list[SceneSpec] = Field(default_factory=list)


class AssetEntry(BaseModel):
    scene_id: str
    path: str
    source: Literal["placeholder", "comfyui", "manual"] = "placeholder"
    status: Literal["pending", "approved"] = "pending"


class AssetManifest(BaseModel):
    episode_id: str
    assets: list[AssetEntry] = Field(default_factory=list)


class AudioTrack(BaseModel):
    scene_id: str
    narration_path: str
    duration_sec: float = Field(gt=0)
    source: str = "local_file"


class AudioPlan(BaseModel):
    episode_id: str
    sample_rate: int = 48000
    tracks: list[AudioTrack] = Field(default_factory=list)


class AnimationPlan(BaseModel):
    episode_id: str
    mode: str
    fps: int = 30
    width: int = 1080
    height: int = 1920
    scene_count: int = 0
