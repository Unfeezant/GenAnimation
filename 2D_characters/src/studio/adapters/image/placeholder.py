"""Placeholder image adapter using Pillow for Milestone 1 pipeline verification."""

from __future__ import annotations

import textwrap
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from studio.adapters.image.base import ImageGeneratorAdapter
from studio.models.schemas import StoryboardScene

PALETTES: dict[str, tuple[tuple[int, int, int], tuple[int, int, int], tuple[int, int, int]]] = {
    "golden_hour": ((46, 26, 22), (168, 92, 34), (242, 198, 109)),
    "midnight_cosmic": ((14, 18, 42), (38, 52, 102), (186, 206, 255)),
    "forest_dusk": ((18, 38, 30), (47, 93, 70), (218, 196, 138)),
    "temple_warm": ((52, 36, 28), (140, 115, 91), (255, 236, 196)),
}


def _load_font(size: int, bold: bool = False) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    candidates = [
        r"C:\Windows\Fonts\NirmalaB.ttf" if bold else r"C:\Windows\Fonts\Nirmala.ttf",
        r"C:\Windows\Fonts\seguisb.ttf" if bold else r"C:\Windows\Fonts\segoeui.ttf",
        r"C:\Windows\Fonts\arialbd.ttf" if bold else r"C:\Windows\Fonts\arial.ttf",
    ]
    for path in candidates:
        if Path(path).is_file():
            try:
                return ImageFont.truetype(path, size=size)
            except OSError:
                continue
    return ImageFont.load_default()


class PlaceholderImageAdapter(ImageGeneratorAdapter):
    """Generates clean, high-contrast 16:9 placeholder storyboards for testing."""

    name = "placeholder"

    def generate_scene_image(
        self,
        scene: StoryboardScene,
        output_path: Path,
        width: int = 1920,
        height: int = 1080,
        palette: str = "golden_hour",
    ) -> Path:
        output_path.parent.mkdir(parents=True, exist_ok=True)
        top, mid, accent = PALETTES.get(palette, PALETTES["golden_hour"])

        img = Image.new("RGB", (width, height), top)
        draw = ImageDraw.Draw(img)

        # Vertical gradient background
        for y in range(height):
            t = y / max(1, height - 1)
            r = int(top[0] + (mid[0] - top[0]) * t)
            g = int(top[1] + (mid[1] - top[1]) * t)
            b = int(top[2] + (mid[2] - top[2]) * t)
            draw.line([(0, y), (width, y)], fill=(r, g, b))

        # Subtle decorative solar halo & frame
        cx, cy = width // 2, int(height * 0.40)
        for radius, alpha_mix in [(320, 0.14), (220, 0.20), (140, 0.28)]:
            color = tuple(int(mid[i] + (accent[i] - mid[i]) * alpha_mix) for i in range(3))
            draw.ellipse([cx - radius, cy - radius, cx + radius, cy + radius], outline=color, width=4)

        # Inner border + subtitle safe zone guide
        draw.rectangle([48, 48, width - 48, height - 48], outline=accent, width=3)
        safe_y = int(height * 0.85)
        draw.line([(80, safe_y), (width - 80, safe_y)], fill=(accent[0], accent[1], accent[2]), width=1)

        font_tag = _load_font(28, bold=True)
        font_title = _load_font(56, bold=True)
        font_body = _load_font(32, bold=False)
        font_small = _load_font(24, bold=False)

        # Header metadata
        draw.text((84, 76), f"{scene.scene_id.upper()}  |  PLACEHOLDER ARTWORK", fill=accent, font=font_tag)
        badge = f"{scene.provenance.category.replace('_', ' ').upper()}"
        draw.text((width - 520, 76), badge, fill=(255, 244, 220), font=font_small)

        # Title & description
        draw.text((84, 210), scene.title, fill=(255, 244, 220), font=font_title)
        wrapped = textwrap.wrap(scene.description, width=68)
        y = 300
        for line in wrapped[:5]:
            draw.text((84, y), line, fill=(242, 232, 212), font=font_body)
            y += 46

        # Scene metadata block
        meta = [
            f"Environment: {scene.environment}",
            f"Characters: {', '.join(scene.characters) if scene.characters else 'None'}",
            f"Camera: {scene.camera_angle}  /  Move: {scene.camera_movement}  /  Duration: {scene.duration_sec:.1f}s",
        ]
        my = int(height * 0.66)
        for line in meta:
            draw.text((84, my), line, fill=accent, font=font_small)
            my += 40

        img.save(output_path, format="PNG")
        return output_path
