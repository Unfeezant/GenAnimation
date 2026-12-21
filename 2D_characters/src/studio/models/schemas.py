"""Pydantic v2 data schemas for scripts, storyboards, assets, animation, and audio."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field

ProvenanceType = Literal[
    "traditional_source",
    "documented_interpretation",
    "creative_addition",
]

ApprovalStatus = Literal["pending", "approved", "needs_regen"]

CameraMove = Literal["static", "zoom_in", "zoom_out", "pan_left", "pan_right"]

AnimationMode = Literal["still_motion", "opentoonz"]


class ProvenanceNote(BaseModel):
    category: ProvenanceType
    reference: str = ""


class DialogueLine(BaseModel):
    speaker: str
    text: str
    language: str = "hi"
    delivery: str = "neutral"


class ScriptScene(BaseModel):
    scene_id: str
    title: str
    description: str
    narration: str
    dialogues: list[DialogueLine] = Field(default_factory=list)
    characters: list[str] = Field(default_factory=list)
    environment: str
    props: list[str] = Field(default_factory=list)
    camera_angle: str = "wide"
    camera_movement: CameraMove = "zoom_in"
    actions: list[str] = Field(default_factory=list)
    duration_sec: float = Field(gt=0)
    provenance: ProvenanceNote
    visual_palette: str = "golden_hour"


class EpisodeScript(BaseModel):
    episode_id: str
    topic: str
    title: str
    language: str = "hi"
    target_duration_sec: float = Field(gt=0)
    style: str = "reverent mythological storybook"
    characters: list[str] = Field(default_factory=list)
    locations: list[str] = Field(default_factory=list)
    props: list[str] = Field(default_factory=list)
    scenes: list[ScriptScene] = Field(min_length=1)


class StoryboardScene(BaseModel):
    scene_id: str
    title: str
    description: str
    characters: list[str]
    environment: str
    camera_angle: str
    camera_movement: CameraMove
    actions: list[str]
    narration: str
    dialogues: list[DialogueLine]
    duration_sec: float
    provenance: ProvenanceNote
    required_assets: list[str]
    image_path: str
    audio_path: str


class Storyboard(BaseModel):
    episode_id: str
    title: str
    language: str
    total_duration_sec: float
    scenes: list[StoryboardScene]


class AssetEntry(BaseModel):
    asset_id: str
    scene_id: str
    kind: Literal["scene_composite", "background", "character", "prop"]
    path: str
    source: Literal["placeholder", "comfyui", "manual"]
    status: ApprovalStatus = "pending"
    prompt: str = ""
    reference_path: str = ""


class AssetManifest(BaseModel):
    episode_id: str
    assets: list[AssetEntry] = Field(default_factory=list)


class AnimationShot(BaseModel):
    scene_id: str
    mode: AnimationMode
    duration_sec: float
    camera_movement: CameraMove
    transition_in: str = "fade"
    image_path: str
    notes: str = ""


class AnimationPlan(BaseModel):
    episode_id: str
    mode: AnimationMode
    honest_label: str
    fps: int
    width: int
    height: int
    shots: list[AnimationShot]


class AudioTrack(BaseModel):
    scene_id: str
    narration_path: str
    duration_sec: float
    source: Literal["local_file", "generated_tone", "tts"]
    language: str = "hi"


class DialogueAudioTrack(BaseModel):
    scene_id: str
    index: int
    speaker: str
    text: str
    audio_path: str
    source: Literal["local_file", "tts", "pending"]
    language: str = "hi"
    delivery: str = "neutral"


class AudioMixPlan(BaseModel):
    episode_id: str
    sample_rate: int = 48000
    target_lufs: float = -14.0
    tracks: list[AudioTrack]
    dialogue_tracks: list[DialogueAudioTrack] = Field(default_factory=list)
    bgm_path: str | None = None
    bgm_volume: float = 0.12
