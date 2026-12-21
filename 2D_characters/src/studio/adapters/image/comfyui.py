"""Local ComfyUI HTTP API adapter with low-VRAM SD 1.5 txt2img workflow."""

from __future__ import annotations

import hashlib
import io
import json
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any

from PIL import Image

from studio.adapters.image.base import ImageGeneratorAdapter
from studio.models.schemas import StoryboardScene

DEFAULT_CHECKPOINT = "DreamShaper_8_pruned.safetensors"

PALETTE_PROMPTS: dict[str, str] = {
    "golden_hour": "warm golden hour sunlight, saffron and amber glow, soft atmospheric rays",
    "midnight_cosmic": "deep indigo twilight sky, serene starry cosmos, soft moonlight halo",
    "forest_dusk": "lush emerald sacred forest grove, dappled sunbeams, peaceful misty depth",
    "temple_warm": "ancient carved sandstone Indian temple interior, warm oil lamp glow, dust motes",
}

NEGATIVE_PROMPT = (
    "text, watermark, signature, logo, modern clothing, sunglasses, blurry, lowres, "
    "deformed hands, extra fingers, extra limbs, distorted face, ugly, cartoon meme, "
    "3d plastic render, oversaturated neon, frame border"
)


def build_scene_prompt(scene: StoryboardScene, palette: str = "golden_hour") -> str:
    """Build a style-consistent prompt from storyboard scene metadata."""
    lighting = PALETTE_PROMPTS.get(palette, PALETTE_PROMPTS["golden_hour"])
    chars = ", ".join(scene.characters) if scene.characters else "no main characters, scenic establishing view"
    parts = [
        "illustrated Indian mythological storybook art, modern 2D animated cinema background",
        "clean warm dark-ink linework, painterly shading, rich depth",
        lighting,
        f"environment: {scene.environment}",
        f"subject: {chars}",
        scene.description,
        f"{scene.camera_angle} composition, 16:9 widescreen, keep bottom area uncluttered",
    ]
    return ", ".join(p.strip() for p in parts if p and p.strip())


def build_sd15_workflow(
    prompt: str,
    negative_prompt: str,
    checkpoint: str = DEFAULT_CHECKPOINT,
    width: int = 768,
    height: int = 432,
    steps: int = 24,
    cfg_scale: float = 7.0,
    seed: int = 42,
    filename_prefix: str = "studio_scene",
) -> dict[str, Any]:
    """Return a minimal ComfyUI API prompt graph compatible with SD 1.5."""
    return {
        "1": {
            "class_type": "CheckpointLoaderSimple",
            "inputs": {"ckpt_name": checkpoint},
        },
        "2": {
            "class_type": "CLIPTextEncode",
            "inputs": {"text": prompt, "clip": ["1", 1]},
        },
        "3": {
            "class_type": "CLIPTextEncode",
            "inputs": {"text": negative_prompt, "clip": ["1", 1]},
        },
        "4": {
            "class_type": "EmptyLatentImage",
            "inputs": {"width": width, "height": height, "batch_size": 1},
        },
        "5": {
            "class_type": "KSampler",
            "inputs": {
                "seed": seed,
                "steps": steps,
                "cfg": cfg_scale,
                "sampler_name": "dpmpp_2m",
                "scheduler": "karras",
                "denoise": 1.0,
                "model": ["1", 0],
                "positive": ["2", 0],
                "negative": ["3", 0],
                "latent_image": ["4", 0],
            },
        },
        "6": {
            "class_type": "VAEDecode",
            "inputs": {"samples": ["5", 0], "vae": ["1", 2]},
        },
        "7": {
            "class_type": "SaveImage",
            "inputs": {"filename_prefix": filename_prefix, "images": ["6", 0]},
        },
    }


def _scene_seed(scene_id: str) -> int:
    digest = hashlib.sha256(scene_id.encode("utf-8")).digest()
    return int.from_bytes(digest[:4], "big") % (2**31 - 1)


class ComfyUIAdapter(ImageGeneratorAdapter):
    """Client for a locally running ComfyUI server (RTX 4050 6 GB VRAM defaults)."""

    name = "comfyui"

    def __init__(
        self,
        base_url: str = "http://127.0.0.1:8188",
        checkpoint: str = DEFAULT_CHECKPOINT,
        gen_width: int = 768,
        gen_height: int = 432,
        steps: int = 24,
        cfg_scale: float = 7.0,
        request_timeout_sec: float = 10.0,
        poll_timeout_sec: float = 180.0,
    ) -> None:
        self.base_url = base_url.rstrip("/")
        self.checkpoint = checkpoint
        self.gen_width = gen_width
        self.gen_height = gen_height
        self.steps = steps
        self.cfg_scale = cfg_scale
        self.request_timeout_sec = request_timeout_sec
        self.poll_timeout_sec = poll_timeout_sec

    def check_health(self) -> dict[str, Any]:
        req = urllib.request.Request(f"{self.base_url}/system_stats", method="GET")
        with urllib.request.urlopen(req, timeout=self.request_timeout_sec) as resp:
            return json.loads(resp.read().decode("utf-8"))

    def queue_prompt(self, workflow: dict[str, Any]) -> dict[str, Any]:
        data = json.dumps({"prompt": workflow}).encode("utf-8")
        req = urllib.request.Request(
            f"{self.base_url}/prompt",
            data=data,
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=self.request_timeout_sec) as resp:
            return json.loads(resp.read().decode("utf-8"))

    def wait_for_image_info(self, prompt_id: str) -> dict[str, str]:
        deadline = time.monotonic() + self.poll_timeout_sec
        while time.monotonic() < deadline:
            req = urllib.request.Request(f"{self.base_url}/history/{prompt_id}", method="GET")
            with urllib.request.urlopen(req, timeout=self.request_timeout_sec) as resp:
                history = json.loads(resp.read().decode("utf-8"))
            entry = history.get(prompt_id)
            if entry:
                status = entry.get("status", {})
                if status.get("status_str") == "error":
                    raise RuntimeError(f"ComfyUI execution error for prompt {prompt_id}: {status}")
                outputs = entry.get("outputs", {})
                for node_out in outputs.values():
                    images = node_out.get("images") or []
                    if images:
                        img = images[0]
                        return {
                            "filename": str(img["filename"]),
                            "subfolder": str(img.get("subfolder", "")),
                            "type": str(img.get("type", "output")),
                        }
            time.sleep(1.0)
        raise TimeoutError(f"Timed out waiting for ComfyUI prompt {prompt_id} after {self.poll_timeout_sec:.0f}s")

    def download_image(self, image_info: dict[str, str]) -> bytes:
        params = urllib.parse.urlencode(image_info)
        req = urllib.request.Request(f"{self.base_url}/view?{params}", method="GET")
        with urllib.request.urlopen(req, timeout=self.request_timeout_sec) as resp:
            return resp.read()

    def generate_scene_image(
        self,
        scene: StoryboardScene,
        output_path: Path,
        width: int = 1920,
        height: int = 1080,
        palette: str = "golden_hour",
    ) -> Path:
        try:
            self.check_health()
        except (urllib.error.URLError, TimeoutError, OSError) as exc:
            raise RuntimeError(
                f"ComfyUI is not reachable at {self.base_url}. "
                "Start E:\\ComfyUI_windows_portable\\run_nvidia_gpu_lowvram.bat first."
            ) from exc

        prompt_text = build_scene_prompt(scene, palette=palette)
        workflow = build_sd15_workflow(
            prompt=prompt_text,
            negative_prompt=NEGATIVE_PROMPT,
            checkpoint=self.checkpoint,
            width=self.gen_width,
            height=self.gen_height,
            steps=self.steps,
            cfg_scale=self.cfg_scale,
            seed=_scene_seed(scene.scene_id),
            filename_prefix=f"studio_{scene.scene_id}",
        )
        queued = self.queue_prompt(workflow)
        prompt_id = queued.get("prompt_id")
        if not prompt_id:
            raise RuntimeError(f"ComfyUI did not return prompt_id: {queued}")

        img_info = self.wait_for_image_info(str(prompt_id))
        raw_bytes = self.download_image(img_info)

        output_path.parent.mkdir(parents=True, exist_ok=True)
        with Image.open(io.BytesIO(raw_bytes)) as img:
            rgb = img.convert("RGB")
            if rgb.size != (width, height):
                rgb = rgb.resize((width, height), Image.Resampling.LANCZOS)
            rgb.save(output_path, format="PNG")
        return output_path
