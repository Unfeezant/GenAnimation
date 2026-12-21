"""Module C: Episode/scene asset organization, generation, and approval manifest."""

from __future__ import annotations

from pathlib import Path

from studio.adapters.image.base import ImageGeneratorAdapter
from studio.models.schemas import AssetEntry, AssetManifest, EpisodeScript, Storyboard


def generate_assets(
    script: EpisodeScript,
    storyboard: Storyboard,
    episode_dir: Path,
    adapter: ImageGeneratorAdapter,
    width: int,
    height: int,
    overwrite: bool = False,
) -> AssetManifest:
    for sub in ("characters", "backgrounds", "props", "scenes"):
        (episode_dir / "assets" / sub).mkdir(parents=True, exist_ok=True)

    palette_by_scene = {s.scene_id: s.visual_palette for s in script.scenes}
    entries: list[AssetEntry] = []

    for scene in storyboard.scenes:
        out_path = episode_dir / scene.image_path
        if overwrite or not out_path.is_file():
            adapter.generate_scene_image(
                scene=scene,
                output_path=out_path,
                width=width,
                height=height,
                palette=palette_by_scene.get(scene.scene_id, "golden_hour"),
            )
            source = "placeholder" if adapter.name == "placeholder" else "comfyui"
            status = "pending"
        else:
            source = "manual"
            status = "approved"

        entries.append(
            AssetEntry(
                asset_id=f"{scene.scene_id}_composite",
                scene_id=scene.scene_id,
                kind="scene_composite",
                path=scene.image_path,
                source=source,
                status=status,
                prompt=f"{scene.environment}. {scene.description}",
            )
        )

    manifest = AssetManifest(episode_id=storyboard.episode_id, assets=entries)
    manifest_path = episode_dir / "assets" / "manifest.json"
    manifest_path.write_text(manifest.model_dump_json(indent=2), encoding="utf-8")
    return manifest
