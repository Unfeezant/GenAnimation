"""Articulated Tholu Bommalata (Indian shadow-puppet theater) 9:16 multi-scene renderer.

Features:
- 4 distinct theatrical scenes:
  1. Ayodhya Darbar (temple arch court, Hanuman & Rama speaking)
  2. The Ring Falls (ring slips off, emerald floor crack opens, Hanuman reacts)
  3. Leap into Patala (underground cavern stalactites, Hanuman leaps into the crack)
  4. Patala & Vasuki (coiled giant serpents, glowing gems, 7-hooded Naga king)
- Dialogue-synced character acting (active speaker glow, head nods, arm gestures, tail wave, leap arc)
- Free built-in Windows SAPI spoken narration & distinct character voices + tanpura drone + SFX
- Bilingual Hinglish captions (English alphabets) synced word-by-word to the real voice duration
"""

from __future__ import annotations

import json
import math
import random
import shutil
import struct
import subprocess
import time
import wave
from dataclasses import asdict, dataclass
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

from studio.adapters.tts.edge_hindi import WordTiming, apply_emotion_prosody, synthesize_hindi_edge
from studio.adapters.tts.indic_parler import synthesize_hindi_parler
from studio.runtime_state import update_job_progress
from studio.modules.sfx import (
    write_cavern_shimmer_wav,
    write_earth_crack_wav,
    write_hook_impact_wav,
    write_leap_whoosh_wav,
    write_ring_clink_wav,
    write_temple_bell_wav,
)

# Palette anchors (matches specs/visual_style.md)
BG_DARK = (18, 13, 8)
BG_PATALA = (10, 26, 26)
INK = (26, 16, 10)
GOLD = (216, 165, 58)
GOLD_BRIGHT = (242, 202, 102)
GOLD_DIM = (128, 90, 32)
OCHRE = (186, 132, 42)
VERMILION = (169, 55, 34)
VERMILION_BRIGHT = (205, 76, 44)
JADE = (90, 143, 107)
JADE_BRIGHT = (124, 186, 138)
JADE_DEEP = (40, 88, 68)
NAGA_GREEN = (74, 134, 96)
NAGA_CREAM = (224, 214, 174)
CREAM = (255, 244, 220)
MINT = (139, 224, 196)
FLAME_ORANGE = (242, 124, 34)
FLAME_CORE = (255, 236, 162)


@dataclass(slots=True)
class ActedScene:
    scene_id: str
    stage: str  # darbar | crack_fall | patala_leap | patala_vasuki
    speaker: str  # narrator | rama | hanuman | vasuki
    caption: str
    spoken_text: str
    voice_name: str
    voice_rate: str = "+2%"
    voice_pitch: str = "+0Hz"
    voice_eq: str = "highpass=f=80,lowshelf=g=2:f=140"
    pad_before: float = 0.14
    pad_after: float = 0.36
    sfx: str = ""  # Optional cue: bell | ring_crack | whoosh | cavern
    emotion: str = "neutral"  # neutral | hook_intense | rage | dread | panic | devotion | awe | sorrow | triumph
    tts_backend: str = "indic_parler"  # indic_parler (default) | edge_hindi


def load_acted_scenes_from_json(episode_json: Path) -> list[ActedScene]:
    """Load validated ActedScene list from an episode JSON file."""
    data = json.loads(episode_json.read_text(encoding="utf-8"))
    raw_scenes = data.get("scenes", [])
    if not raw_scenes:
        raise ValueError(f"No scenes found in {episode_json}")
    return [ActedScene(**item) for item in raw_scenes]


def save_acted_scenes_to_json(scenes: list[ActedScene], episode_json: Path, title: str = "") -> Path:
    episode_json.parent.mkdir(parents=True, exist_ok=True)
    payload = {
        "episode_id": episode_json.parent.name,
        "title": title or episode_json.parent.name,
        "aspect_ratio": "9:16",
        "style": "tholu_bommalata_shadow_puppet",
        "scenes": [asdict(s) for s in scenes],
    }
    episode_json.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    return episode_json


DEFAULT_ACTED_SCENES: list[ActedScene] = [
    ActedScene(
        scene_id="s1_darbar",
        stage="darbar",
        speaker="narrator",
        caption="EK BAAR AYODHYA MEIN, SHRI RAM KI ANGOOTHI GIR GAYI.",
        spoken_text="कहते हैं, एक बार अयोध्या के दरबार में, श्री राम की अंगूठी उनके हाथ से फिसल कर गिर गई।",
        voice_name="hi-IN-MadhurNeural",
        voice_rate="+2%",
        voice_pitch="-2Hz",
        voice_eq="highpass=f=75,lowshelf=g=2.5:f=150,acompressor=threshold=-18dB:ratio=2.5:attack=10:release=120",
        pad_before=0.40,
        pad_after=0.65,
    ),
    ActedScene(
        scene_id="s2_rama",
        stage="crack_fall",
        speaker="rama",
        caption="RAMA: MERI ANGOOTHI DHARTI KE ANDAR CHALI GAYI, HANUMAN!",
        spoken_text="हनुमान, मेरी अंगूठी इस धरती की दरार के अंदर चली गई है!",
        voice_name="hi-IN-MadhurNeural",
        voice_rate="+4%",
        voice_pitch="+5Hz",
        voice_eq="highpass=f=90,treble=g=2:f=3200,acompressor=threshold=-18dB:ratio=2.2:attack=8:release=100",
        pad_before=0.40,
        pad_after=0.65,
    ),
    ActedScene(
        scene_id="s3_leap",
        stage="patala_leap",
        speaker="hanuman",
        caption="HANUMAN: PRABHU, MAIN ABHI PATALA LOK SE LE AATA HOON!",
        spoken_text="हे प्रभु! आप चिंता न करें, मैं अभी पाताल लोक जाकर आपकी अंगूठी ले आता हूँ।",
        voice_name="hi-IN-MadhurNeural",
        voice_rate="+3%",
        voice_pitch="-9Hz",
        voice_eq="highpass=f=70,lowshelf=g=3.5:f=130,acompressor=threshold=-18dB:ratio=2.5:attack=10:release=120",
        pad_before=0.40,
        pad_after=0.65,
    ),
    ActedScene(
        scene_id="s4_vasuki",
        stage="patala_vasuki",
        speaker="vasuki",
        caption="VASUKI: SWAGAT HAI HANUMAN... DEKHO YAHAN KITNI ANGOOTHIYAN HAIN!",
        spoken_text="स्वागत है हनुमान! देखो, इस पाताल लोक में ऐसी कितनी सारी अंगूठियाँ रखी हैं।",
        voice_name="hi-IN-MadhurNeural",  # Male voice for Naga king Vasuki
        voice_rate="+0%",
        voice_pitch="-16Hz",
        voice_eq="highpass=f=65,lowshelf=g=4.5:f=120,aecho=0.8:0.75:55:0.22,acompressor=threshold=-18dB:ratio=2.5:attack=12:release=140",
        pad_before=0.40,
        pad_after=0.75,
    ),
]


def _load_serif_font(size: int, bold: bool = False) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    candidates = [
        r"C:\Windows\Fonts\georgiab.ttf" if bold else r"C:\Windows\Fonts\georgia.ttf",
        r"C:\Windows\Fonts\timesbd.ttf" if bold else r"C:\Windows\Fonts\times.ttf",
        r"C:\Windows\Fonts\arialbd.ttf" if bold else r"C:\Windows\Fonts\arial.ttf",
    ]
    for path in candidates:
        if Path(path).is_file():
            try:
                return ImageFont.truetype(path, size=size)
            except OSError:
                continue
    return ImageFont.load_default()


def _make_radial_glow(size: int, color: tuple[int, int, int], max_alpha: int = 135) -> Image.Image:
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    cx = cy = size // 2
    max_r = size // 2
    steps = 26
    for i in range(steps, 0, -1):
        t = i / steps
        r = int(max_r * t)
        a = int(max_alpha * ((1.0 - t) ** 1.7))
        if a > 0:
            draw.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(color[0], color[1], color[2], a))
    return img.filter(ImageFilter.GaussianBlur(radius=max(2, size // 32)))


def _draw_capsule(
    layer: Image.Image,
    p0: tuple[float, float],
    p1: tuple[float, float],
    thickness: float,
    fill: tuple[int, int, int, int],
    outline: tuple[int, int, int, int] = (*INK, 255),
    outline_w: int = 4,
    rivets: bool = True,
) -> None:
    draw = ImageDraw.Draw(layer)
    x0, y0 = p0
    x1, y1 = p1
    dx, dy = x1 - x0, y1 - y0
    length = math.hypot(dx, dy)
    if length < 1e-3:
        return
    nx, ny = -dy / length * (thickness / 2.0), dx / length * (thickness / 2.0)
    poly = [(x0 + nx, y0 + ny), (x1 + nx, y1 + ny), (x1 - nx, y1 - ny), (x0 - nx, y0 - ny)]
    r = thickness / 2.0
    draw.ellipse([x0 - r - outline_w / 2, y0 - r - outline_w / 2, x0 + r + outline_w / 2, y0 + r + outline_w / 2], fill=outline)
    draw.ellipse([x1 - r - outline_w / 2, y1 - r - outline_w / 2, x1 + r + outline_w / 2, y1 + r + outline_w / 2], fill=outline)
    draw.polygon(poly, fill=fill, outline=outline)
    draw.line([(x0 + nx, y0 + ny), (x1 + nx, y1 + ny)], fill=outline, width=outline_w)
    draw.line([(x0 - nx, y0 - ny), (x1 - nx, y1 - ny)], fill=outline, width=outline_w)
    draw.ellipse([x0 - r + 2, y0 - r + 2, x0 + r - 2, y0 + r - 2], fill=fill)
    draw.ellipse([x1 - r + 2, y1 - r + 2, x1 + r - 2, y1 + r - 2], fill=fill)
    if rivets:
        rr = max(4, int(thickness * 0.14))
        for px, py in (p0, p1):
            draw.ellipse([px - rr, py - rr, px + rr, py + rr], fill=(*GOLD_BRIGHT, 255), outline=outline, width=2)


def _draw_sun_medallion(draw: ImageDraw.ImageDraw, cx: float, cy: float, radius: float, rot: float = 0.0) -> None:
    for i in range(12):
        ang = rot + (2 * math.pi * i / 12)
        pts = [
            (cx + math.cos(ang - 0.16) * radius * 0.85, cy + math.sin(ang - 0.16) * radius * 0.85),
            (cx + math.cos(ang) * radius * 1.42, cy + math.sin(ang) * radius * 1.42),
            (cx + math.cos(ang + 0.16) * radius * 0.85, cy + math.sin(ang + 0.16) * radius * 0.85),
        ]
        draw.polygon(pts, fill=(*GOLD_BRIGHT, 255), outline=(*INK, 255))
    draw.ellipse([cx - radius, cy - radius, cx + radius, cy + radius], fill=(*OCHRE, 255), outline=(*INK, 255), width=4)
    inner = radius * 0.66
    draw.ellipse([cx - inner, cy - inner, cx + inner, cy + inner], fill=(*VERMILION, 255), outline=(*GOLD_BRIGHT, 255), width=3)
    dot_r = radius * 0.22
    draw.ellipse([cx - dot_r, cy - dot_r, cx + dot_r, cy + dot_r], fill=(*GOLD_BRIGHT, 255), outline=(*INK, 255), width=2)


def _draw_crown(draw: ImageDraw.ImageDraw, cx: float, top_y: float, scale: float = 1.0) -> None:
    plume = [
        (cx - 26 * scale, top_y + 18 * scale),
        (cx - 56 * scale, top_y - 16 * scale),
        (cx - 44 * scale, top_y + 2 * scale),
        (cx - 60 * scale, top_y - 4 * scale),
        (cx - 24 * scale, top_y + 34 * scale),
    ]
    draw.polygon(plume, fill=(*VERMILION_BRIGHT, 255), outline=(*INK, 255))
    for w, h, oy in [(76, 26, 36), (56, 22, 12), (36, 20, -10)]:
        x0 = cx - (w * scale) / 2
        y0 = top_y + oy * scale
        draw.rounded_rectangle([x0, y0, x0 + w * scale, y0 + h * scale], radius=int(6 * scale), fill=(*GOLD_BRIGHT, 255), outline=(*INK, 255), width=3)
        draw.ellipse([cx - 5 * scale, y0 + h * scale / 2 - 5 * scale, cx + 5 * scale, y0 + h * scale / 2 + 5 * scale], fill=(*VERMILION, 255))
    draw.polygon([(cx - 10 * scale, top_y - 10 * scale), (cx, top_y - 38 * scale), (cx + 10 * scale, top_y - 10 * scale)], fill=(*GOLD_BRIGHT, 255), outline=(*INK, 255))


def _draw_lamp(layer: Image.Image, x: float, floor_y: float, t: float, phase: float, glow_sprite: Image.Image) -> None:
    draw = ImageDraw.Draw(layer)
    draw.rectangle([x - 10, floor_y - 250, x + 10, floor_y], fill=(*GOLD_DIM, 255), outline=(*INK, 255), width=3)
    for ry in (floor_y - 250, floor_y - 190, floor_y - 70):
        draw.rounded_rectangle([x - 32, ry - 10, x + 32, ry + 10], radius=6, fill=(*GOLD, 255), outline=(*INK, 255), width=3)
    draw.polygon([(x - 56, floor_y - 262), (x + 56, floor_y - 262), (x + 34, floor_y - 238), (x - 34, floor_y - 238)], fill=(*GOLD, 255), outline=(*INK, 255))
    draw.polygon([(x - 46, floor_y), (x + 46, floor_y), (x + 24, floor_y - 24), (x - 24, floor_y - 24)], fill=(*GOLD, 255), outline=(*INK, 255))

    flicker = math.sin(t * 9.5 + phase) * 5 + math.sin(t * 17.0 + phase * 1.7) * 3
    fy = floor_y - 262
    layer.alpha_composite(glow_sprite, (int(x - glow_sprite.width // 2), int(fy - 45 - glow_sprite.height // 2)))
    draw.polygon([(x - 16, fy - 2), (x - 12 + flicker * 0.4, fy - 42), (x + flicker, fy - 86 - abs(flicker) * 0.8), (x + 14 + flicker * 0.4, fy - 40), (x + 16, fy - 2)], fill=(*FLAME_ORANGE, 245), outline=(*INK, 255))
    draw.polygon([(x - 8, fy - 2), (x + flicker * 0.6, fy - 52), (x + 8, fy - 2)], fill=(*FLAME_CORE, 255))


def _draw_hanging_star(draw: ImageDraw.ImageDraw, ax: float, top_y: float, length: float, r: float, sway: float) -> None:
    ex = ax + math.sin(sway) * length * 0.08
    ey = top_y + length
    draw.line([(ax, top_y), (ex, ey)], fill=(86, 66, 40, 210), width=2)
    pts = [
        (ex + math.cos(-math.pi / 2 + i * math.pi / 5 + sway * 0.25) * (r if i % 2 == 0 else r * 0.45),
         ey + math.sin(-math.pi / 2 + i * math.pi / 5 + sway * 0.25) * (r if i % 2 == 0 else r * 0.45))
        for i in range(10)
    ]
    draw.polygon(pts, fill=(*GOLD_BRIGHT, 255), outline=(*INK, 255))


def _draw_hanging_moon(draw: ImageDraw.ImageDraw, ax: float, top_y: float, length: float, sway: float, bg_col: tuple[int, int, int]) -> None:
    ex = ax + math.sin(sway) * 12
    ey = top_y + length
    draw.line([(ax, top_y), (ex, ey)], fill=(86, 66, 40, 210), width=2)
    r = 30
    draw.ellipse([ex - r, ey - r, ex + r, ey + r], fill=(*CREAM, 255), outline=(*INK, 255), width=3)
    draw.ellipse([ex - r + 16, ey - r - 5, ex + r + 16, ey + r - 5], fill=(*bg_col, 255))


def _build_ocean_bg(width: int, height: int) -> Image.Image:
    """High-contrast Kshira Sagara (Cosmic Ocean of Milk) with bright layered waves & rim light."""
    img = Image.new("RGBA", (width, height), (20, 30, 56, 255))
    draw = ImageDraw.Draw(img)
    for y in range(height):
        t = y / height
        r = int(18 + 28 * math.sin(t * math.pi))
        g = int(28 + 58 * math.sin(t * math.pi) ** 1.2)
        b = int(56 + 78 * math.sin(t * math.pi) ** 1.15)
        draw.line([(0, y), (width, y)], fill=(r, g, b, 255))
    # Brighter, crisply outlined layered wave crests
    for wy, amp, col, rim in [
        (1420, 26, (44, 72, 112, 255), (146, 198, 232, 255)),
        (1505, 32, (66, 102, 146, 255), (196, 224, 244, 255)),
        (1595, 34, (226, 218, 192, 245), (255, 248, 226, 255)),
        (1700, 28, (32, 52, 82, 255), (120, 168, 206, 255)),
    ]:
        crest = [(x, wy + math.sin(x * 0.012 + wy) * amp) for x in range(0, width + 40, 40)]
        poly = [*crest, (width, height), (0, height)]
        draw.polygon(poly, fill=col, outline=(*INK, 255))
        draw.line(crest, fill=rim, width=4)
    img.alpha_composite(_make_radial_glow(820, (164, 212, 246), max_alpha=115), (width // 2 - 410, 590))
    return img


def _build_mandara_bg(width: int, height: int) -> Image.Image:
    """Upgraded Mount Mandara with multi-tiered crags, gold highlights, scaled Vasuki & foam."""
    img = _build_ocean_bg(width, height)
    draw = ImageDraw.Draw(img)
    cx = width // 2
    # Bright sunlit craggy peak silhouette
    back_mtn = [
        (cx - 370, 1525), (cx - 285, 1310), (cx - 220, 1210), (cx - 150, 1015),
        (cx - 86, 845), (cx - 38, 735), (cx, 650), (cx + 44, 745), (cx + 102, 855),
        (cx + 168, 1045), (cx + 235, 1220), (cx + 298, 1335), (cx + 370, 1525),
    ]
    draw.polygon(back_mtn, fill=(58, 42, 28, 255), outline=(*GOLD_BRIGHT, 255))
    # Lit rocky facet & shadowed facet for strong 3D readability
    draw.polygon([(cx, 658), (cx - 34, 900), (cx + 24, 1110), (cx - 42, 1350), (cx + 8, 1520), (cx - 210, 1520), (cx - 140, 1020)], fill=(86, 62, 38, 255))
    draw.line([(cx, 658), (cx - 24, 920), (cx + 18, 1170), (cx - 18, 1510)], fill=(*GOLD_BRIGHT, 255), width=4)
    # Golden snow/mineral crest highlight at peak
    draw.polygon([(cx, 652), (cx - 40, 740), (cx - 12, 725), (cx + 16, 742), (cx + 42, 740)], fill=(*CREAM, 235), outline=(*GOLD_BRIGHT, 255))

    # Coiled Vasuki rope wrapping around Mount Mandara with scale dots
    for ry, rx in [(940, 138), (1095, 186), (1260, 240)]:
        draw.arc([cx - rx, ry - 38, cx + rx, ry + 38], start=10, end=170, fill=(*NAGA_GREEN, 255), width=30)
        draw.arc([cx - rx, ry - 38, cx + rx, ry + 38], start=10, end=170, fill=(*GOLD_BRIGHT, 255), width=4)
        for sx in range(cx - rx + 26, cx + rx - 20, 44):
            draw.ellipse([sx - 5, ry + 18, sx + 5, ry + 28], fill=(*GOLD_BRIGHT, 255))

    # Prominent hooded Vasuki serpent head peering off the right coil
    shx, shy = cx + 246, 1225
    draw.ellipse([shx - 26, shy - 46, shx + 62, shy + 36], fill=(*NAGA_GREEN, 255), outline=(*GOLD_BRIGHT, 255), width=4)
    draw.ellipse([shx - 6, shy - 26, shx + 42, shy + 18], fill=(*NAGA_CREAM, 255), outline=(*INK, 255), width=2)
    draw.ellipse([shx + 12, shy - 12, shx + 28, shy + 4], fill=(*INK, 255))
    draw.ellipse([shx + 16, shy - 9, shx + 22, shy - 3], fill=(*CREAM, 255))

    # Bright churning cream foam line around base
    for fx in range(cx - 340, cx + 360, 52):
        draw.ellipse([fx - 38, 1492, fx + 38, 1542], fill=(246, 238, 214, 245), outline=(*GOLD_DIM, 255), width=2)
    return img


def _draw_durvasa_puppet(layer: Image.Image, cx: float, floor_y: float, t: float, speaking: bool, glow: Image.Image) -> None:
    """Reusable Sage Durvasa shadow puppet (matted jata hair, rudraksha garland, curse staff)."""
    bob = math.sin(t * (5.0 if speaking else 2.2)) * (12 if speaking else 6)
    lean = math.sin(t * (2.8 if speaking else 1.2)) * (14 if speaking else 6)
    by = floor_y + bob
    hip_x = cx + lean * 0.4
    sh_x = cx + lean
    layer.alpha_composite(glow, (int(cx + lean * 0.5 - glow.width // 2), int(by - 360 - glow.height // 2)))
    draw = ImageDraw.Draw(layer)

    skin = (196, 138, 92, 255)
    saffron = (214, 108, 32, 255)
    _draw_capsule(layer, (hip_x - 30, by - 160), (cx - 42, by - 22), thickness=30, fill=skin)
    _draw_capsule(layer, (hip_x + 28, by - 160), (cx + 40, by - 22), thickness=30, fill=skin)
    draw.polygon([(hip_x - 62, by - 265), (hip_x + 62, by - 265), (hip_x + 76, by - 122), (hip_x - 76, by - 122)], fill=saffron, outline=(*INK, 255))
    draw.rounded_rectangle([hip_x - 66, by - 278, hip_x + 66, by - 252], radius=8, fill=(*GOLD_BRIGHT, 255), outline=(*INK, 255), width=3)
    draw.polygon([(sh_x - 66, by - 430), (sh_x + 66, by - 430), (hip_x + 48, by - 272), (hip_x - 48, by - 272)], fill=skin, outline=(*INK, 255))
    # Rudraksha garland
    draw.arc([sh_x - 48, by - 424, sh_x + 48, by - 310], start=10, end=170, fill=(92, 42, 24, 255), width=10)

    # Raised arm holding wooden sage staff (danda) with fiery glow
    sw = math.sin(t * 4.5) * 16 if speaking else 0
    sh = (sh_x + 62, by - 408)
    el = (sh[0] + 54, by - 342 + sw * 0.5)
    wr = (el[0] + 18, by - 422 + sw)
    _draw_capsule(layer, sh, el, thickness=26, fill=skin)
    _draw_capsule(layer, el, wr, thickness=22, fill=skin)
    draw.line([(wr[0], wr[1] + 280), (wr[0], wr[1] - 110)], fill=(120, 68, 34, 255), width=10)
    draw.ellipse([wr[0] - 20, wr[1] - 134, wr[0] + 20, wr[1] - 94], fill=(*VERMILION_BRIGHT, 255), outline=(*GOLD_BRIGHT, 255), width=3)

    # Free gesturing arm
    _draw_capsule(layer, (sh_x - 62, by - 408), (sh_x - 108, by - 320 - sw * 0.4), thickness=24, fill=skin)
    _draw_capsule(layer, (sh_x - 108, by - 320 - sw * 0.4), (sh_x - 136, by - 388 - sw * 0.7), thickness=20, fill=skin)

    # Head with fierce sage eyes, white beard & matted jata topknot
    hx, hy = sh_x, by - 500 + (math.sin(t * 8.5) * 7 if speaking else 0)
    draw.ellipse([hx - 36, hy - 112, hx + 36, hy - 44], fill=(56, 36, 24, 255), outline=(*INK, 255), width=3)
    draw.ellipse([hx - 50, hy - 54, hx + 50, hy + 52], fill=skin, outline=(*INK, 255), width=4)
    # Long flowing white sage beard
    draw.polygon([(hx - 38, hy + 18), (hx + 38, hy + 18), (hx, hy + 108)], fill=(*CREAM, 255), outline=(*INK, 255))
    draw.ellipse([hx - 24, hy - 18, hx - 10, hy - 6], fill=(*CREAM, 255))
    draw.ellipse([hx + 10, hy - 18, hx + 24, hy - 6], fill=(*CREAM, 255))
    draw.ellipse([hx - 20, hy - 15, hx - 14, hy - 9], fill=(*INK, 255))
    draw.ellipse([hx + 14, hy - 15, hx + 20, hy - 9], fill=(*INK, 255))
    draw.line([(hx - 26, hy - 28), (hx - 6, hy - 22)], fill=(*INK, 255), width=4)
    draw.line([(hx + 6, hy - 22), (hx + 26, hy - 28)], fill=(*INK, 255), width=4)
    # Vibhuti tilak
    draw.line([(hx - 20, hy - 34), (hx + 20, hy - 34)], fill=(*CREAM, 255), width=4)
    if speaking:
        mh = 8 + abs(math.sin(t * 14.0)) * 7
        draw.ellipse([hx - 12, hy + 14, hx + 12, hy + 14 + mh], fill=(*INK, 255))


def _build_storm_asura_bg(width: int, height: int) -> Image.Image:
    """Dramatic vermilion & charcoal storm stage representing Asura invasion."""
    img = Image.new("RGBA", (width, height), (28, 10, 10, 255))
    draw = ImageDraw.Draw(img)
    for y in range(height):
        t = y / height
        r = int(28 + 82 * math.sin(t * math.pi) ** 1.2)
        g = int(10 + 18 * math.sin(t * math.pi))
        b = int(12 + 16 * math.sin(t * math.pi))
        draw.line([(0, y), (width, y)], fill=(r, g, b, 255))
    # Jagged lightning slash & dark temple ruin silhouettes
    cx = width // 2
    draw.line([(cx + 120, 420), (cx - 10, 740), (cx + 85, 860), (cx - 95, 1340)], fill=(*GOLD_BRIGHT, 220), width=7)
    ruins = [(0, 1560), (0, 1180), (140, 1220), (220, 1020), (310, 1260), (420, 1120), (540, 1340), (680, 1080), (800, 1250), (910, 1040), (1080, 1190), (1080, 1560)]
    draw.polygon(ruins, fill=(18, 8, 8, 255), outline=(*VERMILION_BRIGHT, 255))
    draw.rectangle([0, 1560, width, height], fill=(12, 6, 6, 255))
    return img


def _build_amrita_vision_bg(width: int, height: int) -> Image.Image:
    """Radiant golden cosmic stage showcasing the glowing Amrita Kalash."""
    img = Image.new("RGBA", (width, height), (20, 14, 24, 255))
    draw = ImageDraw.Draw(img)
    for y in range(height):
        t = y / height
        r = int(24 + 54 * math.sin(t * math.pi) ** 1.2)
        g = int(18 + 38 * math.sin(t * math.pi) ** 1.3)
        b = int(32 + 24 * math.sin(t * math.pi))
        draw.line([(0, y), (width, y)], fill=(r, g, b, 255))
    cx, cy = width // 2, 1090
    img.alpha_composite(_make_radial_glow(820, GOLD_BRIGHT, max_alpha=125), (cx - 410, cy - 410))
    # Radiant sunburst rays
    for i in range(16):
        ang = i * (2 * math.pi / 16)
        pts = [
            (cx + math.cos(ang - 0.08) * 180, cy + math.sin(ang - 0.08) * 180),
            (cx + math.cos(ang) * 440, cy + math.sin(ang) * 440),
            (cx + math.cos(ang + 0.08) * 180, cy + math.sin(ang + 0.08) * 180),
        ]
        draw.polygon(pts, fill=(*GOLD_BRIGHT, 110))
    # Sacred Amrita Kalash (golden nectar pot)
    draw.ellipse([cx - 108, cy - 72, cx + 108, cy + 128], fill=(*GOLD_BRIGHT, 255), outline=(*INK, 255), width=5)
    draw.rounded_rectangle([cx - 64, cy - 118, cx + 64, cy - 66], radius=14, fill=(*GOLD, 255), outline=(*INK, 255), width=4)
    draw.polygon([(cx - 88, cy - 118), (cx + 88, cy - 118), (cx + 58, cy - 142), (cx - 58, cy - 142)], fill=(*GOLD_BRIGHT, 255), outline=(*INK, 255))
    # Glowing nectar crest
    draw.ellipse([cx - 32, cy - 188, cx + 32, cy - 122], fill=(*MINT, 255), outline=(*CREAM, 255), width=3)
    return img


def _build_kailash_bg(width: int, height: int) -> Image.Image:
    """Luminous snow-capped Mount Kailash under cosmic indigo stars."""
    img = Image.new("RGBA", (width, height), (18, 26, 48, 255))
    draw = ImageDraw.Draw(img)
    for y in range(height):
        t = y / height
        r = int(18 + 26 * math.sin(t * math.pi))
        g = int(26 + 44 * math.sin(t * math.pi) ** 1.2)
        b = int(48 + 72 * math.sin(t * math.pi) ** 1.1)
        draw.line([(0, y), (width, y)], fill=(r, g, b, 255))
    cx = width // 2
    # Distant flanking snow peaks
    draw.polygon([(0, 1560), (220, 1080), (430, 1560)], fill=(48, 62, 92, 255), outline=(186, 212, 238, 255))
    draw.polygon([(650, 1560), (880, 1040), (1080, 1560)], fill=(48, 62, 92, 255), outline=(186, 212, 238, 255))
    # Central Kailash summit
    draw.polygon([(140, 1560), (cx - 110, 1020), (cx, 820), (cx + 110, 1020), (940, 1560)], fill=(72, 92, 128, 255), outline=(228, 240, 255, 255))
    draw.polygon([(cx, 824), (cx - 104, 1020), (cx - 32, 995), (cx + 28, 1028), (cx + 104, 1020)], fill=(224, 236, 248, 245))
    draw.rectangle([0, 1560, width, height], fill=(22, 30, 48, 255))
    draw.line([(0, 1560), (width, 1560)], fill=(186, 212, 238, 220), width=3)
    img.alpha_composite(_make_radial_glow(760, (162, 206, 248), max_alpha=95), (cx - 380, 620))
    return img


def _build_halahala_bg(width: int, height: int) -> Image.Image:
    """Dramatic churning ocean overtaken by glowing emerald-charcoal Halahala poison smoke."""
    img = _build_ocean_bg(width, height)
    draw = ImageDraw.Draw(img)
    cx = width // 2
    # Rising toxic emerald-black smoke clouds from ocean surface
    for bx, by, r, col in [
        (cx - 220, 1320, 210, (24, 48, 36, 225)),
        (cx + 220, 1280, 220, (20, 42, 32, 225)),
        (cx, 1180, 250, (16, 36, 28, 235)),
        (cx - 140, 960, 190, (22, 58, 42, 200)),
        (cx + 150, 930, 190, (22, 58, 42, 200)),
        (cx, 790, 175, (28, 72, 52, 180)),
    ]:
        draw.ellipse([bx - r, by - r, bx + r, by + r], fill=col)
    img.alpha_composite(_make_radial_glow(640, (92, 238, 172), max_alpha=125), (cx - 320, 820))
    return img


def _draw_shiva_puppet(
    layer: Image.Image,
    cx: float,
    floor_y: float,
    t: float,
    speaking: bool,
    neelkanth: bool,
    glow: Image.Image,
) -> None:
    """Reusable Lord Shiva puppet (jata + crescent moon, trishul, third eye, glowing blue throat)."""
    bob = math.sin(t * (3.4 if speaking else 1.8)) * (11 if speaking else 6)
    lean = math.sin(t * (2.2 if speaking else 1.0)) * (12 if speaking else 5)
    by = floor_y + bob
    hip_x = cx + lean * 0.35
    sh_x = cx + lean
    layer.alpha_composite(glow, (int(cx + lean * 0.4 - glow.width // 2), int(by - 380 - glow.height // 2)))
    draw = ImageDraw.Draw(layer)

    skin = (156, 186, 212, 255)
    tiger = (204, 134, 42, 255)
    _draw_capsule(layer, (hip_x - 32, by - 160), (cx - 46, by - 22), thickness=32, fill=skin)
    _draw_capsule(layer, (hip_x + 30, by - 160), (cx + 44, by - 22), thickness=32, fill=skin)
    # Tiger-skin dhoti with dark stripes
    draw.polygon([(hip_x - 66, by - 265), (hip_x + 66, by - 265), (hip_x + 80, by - 122), (hip_x - 80, by - 122)], fill=tiger, outline=(*INK, 255))
    for sy in (-230, -192, -154):
        draw.line([(hip_x - 62, by + sy), (hip_x + 18, by + sy + 16)], fill=(*INK, 255), width=6)
    draw.rounded_rectangle([hip_x - 70, by - 278, hip_x + 70, by - 252], radius=8, fill=(*GOLD_BRIGHT, 255), outline=(*INK, 255), width=3)
    # Torso & rudraksha garland
    draw.polygon([(sh_x - 74, by - 432), (sh_x + 74, by - 432), (hip_x + 54, by - 272), (hip_x - 54, by - 272)], fill=skin, outline=(*INK, 255))
    draw.arc([sh_x - 54, by - 426, sh_x + 54, by - 316], start=10, end=170, fill=(92, 42, 24, 255), width=10)

    # Left arm holding Trishul (trident) with overlapping motion
    sw = math.sin(t * (3.2 if speaking else 1.5)) * 12
    lsh = (sh_x - 68, by - 410)
    lel = (lsh[0] - 58, by - 342 + sw * 0.5)
    lwr = (lel[0] - 24, by - 426 + sw)
    _draw_capsule(layer, lsh, lel, thickness=28, fill=skin)
    _draw_capsule(layer, lel, lwr, thickness=24, fill=skin)
    tx, ty = lwr
    draw.line([(tx, ty + 320), (tx, ty - 140)], fill=(*GOLD_BRIGHT, 255), width=8)
    draw.arc([tx - 38, ty - 135, tx + 38, ty - 62], start=0, end=180, fill=(*GOLD_BRIGHT, 255), width=8)
    draw.polygon([(tx - 10, ty - 125), (tx, ty - 185), (tx + 10, ty - 125)], fill=(*CREAM, 255), outline=(*INK, 255))
    draw.polygon([(tx - 44, ty - 105), (tx - 34, ty - 156), (tx - 24, ty - 105)], fill=(*CREAM, 255), outline=(*INK, 255))
    draw.polygon([(tx + 24, ty - 105), (tx + 34, ty - 156), (tx + 44, ty - 105)], fill=(*CREAM, 255), outline=(*INK, 255))

    # Right arm (blessing / holding poison cup)
    r_sw = math.sin((t - 0.35) * (3.4 if speaking else 1.5)) * 18
    rsh = (sh_x + 68, by - 410)
    rel = (rsh[0] + 54, by - 338 + r_sw * 0.5)
    rwr = (rel[0] + 18, by - 402 + r_sw if speaking else by - 278 + r_sw)
    _draw_capsule(layer, rsh, rel, thickness=28, fill=skin)
    _draw_capsule(layer, rel, rwr, thickness=24, fill=skin)

    # Head, glowing blue Neelkanth throat, matted jata & crescent moon
    hx, hy = sh_x + lean * 0.12, by - 500 + (math.sin(t * 7.5) * 6 if speaking else 0)
    if neelkanth:
        pulse = int(165 + 70 * math.sin(t * 4.5))
        t_glow = _make_radial_glow(110, (56, 152, 255), max_alpha=pulse)
        layer.alpha_composite(t_glow, (int(hx - 55), int(hy + 22 - 55)))
        draw.ellipse([hx - 24, hy + 28, hx + 24, hy + 68], fill=(42, 118, 232, 255), outline=(*CREAM, 255), width=3)

    draw.ellipse([hx - 40, hy - 114, hx + 40, hy - 44], fill=(48, 34, 24, 255), outline=(*INK, 255), width=3)
    # Crescent moon in Shiva's hair
    draw.ellipse([hx + 14, hy - 112, hx + 48, hy - 78], fill=(*CREAM, 255))
    draw.ellipse([hx + 24, hy - 116, hx + 56, hy - 82], fill=(22, 34, 58, 255))
    draw.ellipse([hx - 50, hy - 54, hx + 50, hy + 52], fill=skin, outline=(*INK, 255), width=4)
    # Third eye + vibhuti
    draw.ellipse([hx - 6, hy - 36, hx + 6, hy - 16], fill=(*VERMILION_BRIGHT, 255), outline=(*GOLD_BRIGHT, 255), width=2)
    draw.ellipse([hx - 26, hy - 14, hx - 12, hy - 2], fill=(*CREAM, 255))
    draw.ellipse([hx + 12, hy - 14, hx + 26, hy - 2], fill=(*CREAM, 255))
    draw.ellipse([hx - 22, hy - 11, hx - 16, hy - 5], fill=(*INK, 255))
    draw.ellipse([hx + 16, hy - 11, hx + 22, hy - 5], fill=(*INK, 255))
    if speaking:
        mh = 7 + abs(math.sin(t * 13.0)) * 6
        draw.ellipse([hx - 11, hy + 14, hx + 11, hy + 14 + mh], fill=(*INK, 255))
    else:
        draw.arc([hx - 14, hy + 12, hx + 14, hy + 26], start=10, end=170, fill=(*INK, 255), width=3)


def _draw_parvati_puppet(layer: Image.Image, cx: float, floor_y: float, t: float, reach: bool, speaking: bool, glow: Image.Image) -> None:
    """Reusable Goddess Parvati puppet (crimson-gold saree, crown, graceful reaching arm)."""
    bob = math.sin(t * (4.0 if speaking else 2.0) + 0.7) * (10 if speaking else 6)
    by = floor_y + bob
    layer.alpha_composite(glow, (int(cx - glow.width // 2), int(by - 360 - glow.height // 2)))
    draw = ImageDraw.Draw(layer)

    skin = (232, 188, 128, 255)
    saree = (188, 42, 48, 255)
    # Flowing saree skirt
    draw.polygon([(cx - 56, by - 270), (cx + 56, by - 270), (cx + 84, by - 16), (cx - 84, by - 16)], fill=saree, outline=(*GOLD_BRIGHT, 255))
    draw.line([(cx - 72, by - 36), (cx + 72, by - 36)], fill=(*GOLD_BRIGHT, 255), width=8)
    # Torso & gold dupatta sash
    draw.polygon([(cx - 54, by - 418), (cx + 54, by - 418), (cx + 48, by - 268), (cx - 48, by - 268)], fill=saree, outline=(*INK, 255))
    draw.line([(cx - 46, by - 412), (cx + 44, by - 276)], fill=(*GOLD_BRIGHT, 255), width=10)

    # Graceful left arm (reaches left toward Shiva's throat when reach=True!)
    sw = math.sin(t * 4.0) * 10
    if reach:
        _draw_capsule(layer, (cx - 50, by - 404), (cx - 128, by - 426 + sw * 0.4), thickness=22, fill=skin)
        _draw_capsule(layer, (cx - 128, by - 426 + sw * 0.4), (cx - 210, by - 436 + sw * 0.3), thickness=20, fill=skin)
    else:
        _draw_capsule(layer, (cx - 50, by - 404), (cx - 92, by - 318 + sw), thickness=22, fill=skin)
        _draw_capsule(layer, (cx - 92, by - 318 + sw), (cx - 118, by - 376 + sw), thickness=20, fill=skin)
    _draw_capsule(layer, (cx + 50, by - 404), (cx + 86, by - 318 - sw * 0.5), thickness=22, fill=skin)
    _draw_capsule(layer, (cx + 86, by - 318 - sw * 0.5), (cx + 68, by - 246), thickness=18, fill=skin)

    # Head, bindi, hair & golden crown
    hx, hy = cx, by - 484 + (math.sin(t * 8.0) * 5 if speaking else 0)
    draw.ellipse([hx - 48, hy - 50, hx + 48, hy + 52], fill=(32, 22, 16, 255))
    draw.ellipse([hx - 44, hy - 48, hx + 44, hy + 46], fill=skin, outline=(*INK, 255), width=4)
    draw.ellipse([hx - 6, hy - 28, hx + 6, hy - 16], fill=(*VERMILION_BRIGHT, 255))
    draw.ellipse([hx - 22, hy - 14, hx - 10, hy - 2], fill=(*CREAM, 255))
    draw.ellipse([hx + 10, hy - 14, hx + 22, hy - 2], fill=(*CREAM, 255))
    draw.ellipse([hx - 19, hy - 11, hx - 13, hy - 5], fill=(*INK, 255))
    draw.ellipse([hx + 13, hy - 11, hx + 19, hy - 5], fill=(*INK, 255))
    if speaking:
        mh = 6 + abs(math.sin(t * 14.0)) * 6
        draw.ellipse([hx - 10, hy + 14, hx + 10, hy + 14 + mh], fill=(*INK, 255))
    else:
        draw.arc([hx - 12, hy + 12, hx + 12, hy + 24], start=10, end=170, fill=(*INK, 255), width=3)
    _draw_crown(draw, hx, hy - 94, scale=0.92)


def _draw_lakshmi_puppet(layer: Image.Image, cx: float, floor_y: float, t: float, speaking: bool, glow: Image.Image) -> None:
    """Reusable Devi Lakshmi puppet (lotus throne, crimson-gold saree, 4 arms w/ lotuses)."""
    bob = math.sin(t * (3.6 if speaking else 2.0)) * (10 if speaking else 6)
    by = floor_y - 40 + bob
    layer.alpha_composite(glow, (int(cx - glow.width // 2), int(by - 360 - glow.height // 2)))
    draw = ImageDraw.Draw(layer)

    skin = (242, 200, 146, 255)
    saree = (204, 46, 72, 255)
    pink_lotus = (238, 128, 164, 255)

    # Blooming pink lotus pedestal
    for i in range(-4, 5):
        px = cx + math.sin(i * 0.25) * 145
        py = by - 26 + abs(i) * 5
        draw.ellipse([px - 44, py - 24, px + 44, py + 24], fill=pink_lotus, outline=(*INK, 255), width=3)
    draw.rounded_rectangle([cx - 95, by - 96, cx + 95, by - 30], radius=28, fill=(*GOLD_BRIGHT, 255), outline=(*INK, 255), width=3)

    # Saree & torso
    draw.polygon([(cx - 56, by - 270), (cx + 56, by - 270), (cx + 76, by - 88), (cx - 76, by - 88)], fill=saree, outline=(*GOLD_BRIGHT, 255))
    draw.polygon([(cx - 54, by - 418), (cx + 54, by - 418), (cx + 46, by - 268), (cx - 46, by - 268)], fill=saree, outline=(*INK, 255))
    draw.line([(cx - 44, by - 412), (cx + 42, by - 276)], fill=(*GOLD_BRIGHT, 255), width=9)

    # Upper pair of arms holding blooming pink lotuses
    sw = math.sin(t * 2.4) * 10
    _draw_capsule(layer, (cx - 50, by - 404), (cx - 135, by - 468 + sw), thickness=20, fill=skin)
    _draw_capsule(layer, (cx + 50, by - 404), (cx + 135, by - 468 - sw), thickness=20, fill=skin)
    for lx, ly in [(cx - 144, by - 486 + sw), (cx + 144, by - 486 - sw)]:
        draw.ellipse([lx - 24, ly - 18, lx + 24, ly + 18], fill=pink_lotus, outline=(*INK, 255), width=2)
        draw.ellipse([lx - 10, ly - 26, lx + 10, ly + 10], fill=(*CREAM, 255), outline=(*INK, 255), width=2)

    # Lower blessing arms
    gest = math.sin(t * 4.2) * 14 if speaking else 0
    _draw_capsule(layer, (cx - 48, by - 386), (cx - 96, by - 302 + gest), thickness=20, fill=skin)
    _draw_capsule(layer, (cx + 48, by - 386), (cx + 96, by - 302 - gest), thickness=20, fill=skin)

    # Head, bindi & golden mukut
    hx, hy = cx, by - 482 + (math.sin(t * 7.5) * 4 if speaking else 0)
    draw.ellipse([hx - 48, hy - 50, hx + 48, hy + 52], fill=(32, 22, 16, 255))
    draw.ellipse([hx - 44, hy - 48, hx + 44, hy + 46], fill=skin, outline=(*INK, 255), width=4)
    draw.ellipse([hx - 6, hy - 28, hx + 6, hy - 16], fill=(*VERMILION_BRIGHT, 255))
    draw.ellipse([hx - 22, hy - 14, hx - 10, hy - 2], fill=(*CREAM, 255))
    draw.ellipse([hx + 10, hy - 14, hx + 22, hy - 2], fill=(*CREAM, 255))
    draw.ellipse([hx - 19, hy - 11, hx - 13, hy - 5], fill=(*INK, 255))
    draw.ellipse([hx + 13, hy - 11, hx + 19, hy - 5], fill=(*INK, 255))
    draw.arc([hx - 12, hy + 10, hx + 12, hy + 24], start=10, end=170, fill=(*INK, 255), width=3)
    _draw_crown(draw, hx, hy - 94, scale=0.96)


def _draw_dhanvantari_puppet(layer: Image.Image, cx: float, floor_y: float, t: float, hold_kalash: bool, speaking: bool, glow: Image.Image) -> None:
    """Reusable Lord Dhanvantari puppet holding the glowing Amrita Kalash."""
    bob = math.sin(t * 2.4) * 9
    by = floor_y + bob
    layer.alpha_composite(glow, (int(cx - glow.width // 2), int(by - 360 - glow.height // 2)))
    draw = ImageDraw.Draw(layer)

    skin = (82, 148, 136, 255)
    dhoti = (224, 162, 48, 255)
    _draw_capsule(layer, (cx - 30, by - 160), (cx - 42, by - 22), thickness=30, fill=skin)
    _draw_capsule(layer, (cx + 30, by - 160), (cx + 42, by - 22), thickness=30, fill=skin)
    draw.polygon([(cx - 64, by - 265), (cx + 64, by - 265), (cx + 76, by - 122), (cx - 76, by - 122)], fill=dhoti, outline=(*INK, 255))
    draw.rounded_rectangle([cx - 68, by - 278, cx + 68, by - 252], radius=8, fill=(*GOLD_BRIGHT, 255), outline=(*INK, 255), width=3)
    draw.polygon([(cx - 70, by - 432), (cx + 70, by - 432), (cx + 50, by - 272), (cx - 50, by - 272)], fill=skin, outline=(*INK, 255))
    draw.arc([cx - 48, by - 424, cx + 48, by - 310], start=10, end=170, fill=(*CREAM, 240), width=6)

    # Arms cradling the Amrita Kalash forward
    _draw_capsule(layer, (cx - 66, by - 410), (cx - 98, by - 322), thickness=24, fill=skin)
    _draw_capsule(layer, (cx - 98, by - 322), (cx - 46, by - 294), thickness=22, fill=skin)
    _draw_capsule(layer, (cx + 66, by - 410), (cx + 98, by - 322), thickness=24, fill=skin)
    _draw_capsule(layer, (cx + 98, by - 322), (cx + 46, by - 294), thickness=22, fill=skin)

    if hold_kalash:
        kx, ky = cx, by - 300
        draw.ellipse([kx - 38, ky - 34, kx + 38, ky + 38], fill=(*GOLD_BRIGHT, 255), outline=(*INK, 255), width=3)
        draw.rounded_rectangle([kx - 24, ky - 50, kx + 24, ky - 30], radius=6, fill=(*GOLD, 255), outline=(*INK, 255), width=2)
        draw.ellipse([kx - 14, ky - 72, kx + 14, ky - 46], fill=(*MINT, 255), outline=(*CREAM, 255), width=2)

    hx, hy = cx, by - 500 + (math.sin(t * 7.0) * 4 if speaking else 0)
    draw.ellipse([hx - 48, hy - 52, hx + 48, hy + 50], fill=skin, outline=(*INK, 255), width=4)
    draw.ellipse([hx - 22, hy - 16, hx - 10, hy - 4], fill=(*CREAM, 255))
    draw.ellipse([hx + 10, hy - 16, hx + 22, hy - 4], fill=(*CREAM, 255))
    draw.ellipse([hx - 19, hy - 13, hx - 13, hy - 7], fill=(*INK, 255))
    draw.ellipse([hx + 13, hy - 13, hx + 19, hy - 7], fill=(*INK, 255))
    draw.arc([hx - 12, hy + 10, hx + 12, hy + 24], start=10, end=170, fill=(*INK, 255), width=3)
    _draw_crown(draw, hx, hy - 96, scale=1.0)


def _draw_mohini_puppet(layer: Image.Image, cx: float, floor_y: float, t: float, speaking: bool, glow: Image.Image) -> None:
    """Reusable Mohini Avatar puppet (celestial gold-purple dancer holding Amrita Kalash)."""
    bob = math.sin(t * 3.8) * 10
    sway = math.sin(t * 2.4) * 16
    by = floor_y + bob
    layer.alpha_composite(glow, (int(cx + sway * 0.4 - glow.width // 2), int(by - 360 - glow.height // 2)))
    draw = ImageDraw.Draw(layer)

    skin = (238, 198, 148, 255)
    silk = (128, 48, 146, 255)
    sh_x = cx + sway * 0.5
    draw.polygon([(cx - 54, by - 270), (cx + 54, by - 270), (cx + 82, by - 16), (cx - 82, by - 16)], fill=silk, outline=(*GOLD_BRIGHT, 255))
    draw.line([(cx - 70, by - 36), (cx + 70, by - 36)], fill=(*GOLD_BRIGHT, 255), width=8)
    draw.polygon([(sh_x - 52, by - 418), (sh_x + 52, by - 418), (cx + 46, by - 268), (cx - 46, by - 268)], fill=silk, outline=(*INK, 255))
    draw.line([(sh_x - 44, by - 412), (cx + 42, by - 276)], fill=(*GOLD_BRIGHT, 255), width=9)

    # Graceful dance-tilt arm holding Amrita Kalash left toward Devas
    sw = math.sin(t * 3.6) * 12
    l_el = (sh_x - 86, by - 356 + sw * 0.5)
    l_wr = (l_el[0] - 46, by - 410 + sw)
    _draw_capsule(layer, (sh_x - 48, by - 404), l_el, thickness=20, fill=skin)
    _draw_capsule(layer, l_el, l_wr, thickness=18, fill=skin)
    kx, ky = l_wr[0] - 6, l_wr[1] - 32
    draw.ellipse([kx - 28, ky - 26, kx + 28, ky + 28], fill=(*GOLD_BRIGHT, 255), outline=(*INK, 255), width=3)
    draw.ellipse([kx - 10, ky - 52, kx + 10, ky - 30], fill=(*MINT, 255), outline=(*CREAM, 255), width=2)

    # Expressive right dance hand
    r_el = (sh_x + 84, by - 332 - sw * 0.5)
    r_wr = (r_el[0] + 34, by - 388 - sw)
    _draw_capsule(layer, (sh_x + 48, by - 404), r_el, thickness=20, fill=skin)
    _draw_capsule(layer, r_el, r_wr, thickness=18, fill=skin)

    hx, hy = sh_x, by - 484 + (math.sin(t * 8.0) * 4 if speaking else 0)
    draw.ellipse([hx - 48, hy - 50, hx + 48, hy + 52], fill=(32, 22, 16, 255))
    draw.ellipse([hx - 44, hy - 48, hx + 44, hy + 46], fill=skin, outline=(*INK, 255), width=4)
    draw.ellipse([hx - 6, hy - 28, hx + 6, hy - 16], fill=(*VERMILION_BRIGHT, 255))
    draw.ellipse([hx - 22, hy - 14, hx - 10, hy - 2], fill=(*CREAM, 255))
    draw.ellipse([hx + 10, hy - 14, hx + 22, hy - 2], fill=(*CREAM, 255))
    draw.ellipse([hx - 19, hy - 11, hx - 13, hy - 5], fill=(*INK, 255))
    draw.ellipse([hx + 13, hy - 11, hx + 19, hy - 5], fill=(*INK, 255))
    if speaking:
        mh = 6 + abs(math.sin(t * 14.0)) * 5
        draw.ellipse([hx - 10, hy + 12, hx + 10, hy + 12 + mh], fill=(*INK, 255))
    else:
        draw.arc([hx - 12, hy + 10, hx + 12, hy + 22], start=10, end=170, fill=(*INK, 255), width=3)
    _draw_crown(draw, hx, hy - 94, scale=0.92)


def _draw_asura_puppet(layer: Image.Image, cx: float, floor_y: float, t: float, pull: float, speaking: bool, glow: Image.Image) -> None:
    """Reusable Asura leader shadow puppet (crimson-charcoal skin, golden horns, overlapping swing)."""
    bob = math.sin(t * (4.6 if speaking else 2.6) + 0.8) * (12 if speaking else 8)
    lean = pull * 28 + math.sin(t * 2.2) * 10
    by = floor_y + bob
    hip_x = cx + lean * 0.4
    sh_x = cx + lean
    layer.alpha_composite(glow, (int(cx + lean * 0.4 - glow.width // 2), int(by - 360 - glow.height // 2)))
    draw = ImageDraw.Draw(layer)

    skin = (92, 42, 46, 255)
    dhoti = (48, 20, 26, 255)
    _draw_capsule(layer, (hip_x - 32, by - 160), (cx - 48, by - 22), thickness=34, fill=skin)
    _draw_capsule(layer, (hip_x + 30, by - 160), (cx + 46, by - 22), thickness=34, fill=skin)
    draw.polygon([(hip_x - 68, by - 265), (hip_x + 68, by - 265), (hip_x + 84, by - 122), (hip_x - 84, by - 122)], fill=dhoti, outline=(*GOLD, 255))
    draw.line([(hip_x, by - 265), (hip_x, by - 112)], fill=(*VERMILION_BRIGHT, 255), width=6)
    draw.rounded_rectangle([hip_x - 72, by - 278, hip_x + 72, by - 252], radius=8, fill=(*GOLD_BRIGHT, 255), outline=(*INK, 255), width=3)
    draw.polygon([(sh_x - 78, by - 434), (sh_x + 78, by - 434), (hip_x + 58, by - 272), (hip_x - 58, by - 272)], fill=skin, outline=(*INK, 255))

    # Overlapping pulling arms reaching left toward Vasuki rope
    sw = math.sin(t * 4.2) * 14
    l_sh = (sh_x - 70, by - 410)
    l_el = (l_sh[0] - 68, l_sh[1] + 42 + sw * 0.6)
    l_wr = (l_el[0] - 66, l_el[1] + 10 + sw)
    _draw_capsule(layer, l_sh, l_el, thickness=30, fill=skin)
    _draw_capsule(layer, l_el, l_wr, thickness=26, fill=skin)

    r_sh = (sh_x + 68, by - 410)
    r_el = (r_sh[0] + 48, r_sh[1] + 72 - sw * 0.5)
    r_wr = (r_el[0] + 10, r_el[1] + 64 - sw * 0.8)
    _draw_capsule(layer, r_sh, r_el, thickness=28, fill=skin)
    _draw_capsule(layer, r_el, r_wr, thickness=24, fill=skin)

    # Head with fierce eyes, golden curved horns & speaking mouth
    hx, hy = sh_x + lean * 0.12, by - 500 + (math.sin(t * 8.0) * 8 if speaking else 0)
    # Curved horns
    draw.polygon([(hx - 34, hy - 34), (hx - 78, hy - 92), (hx - 14, hy - 48)], fill=(*GOLD_BRIGHT, 255), outline=(*INK, 255))
    draw.polygon([(hx + 34, hy - 34), (hx + 78, hy - 92), (hx + 14, hy - 48)], fill=(*GOLD_BRIGHT, 255), outline=(*INK, 255))
    draw.ellipse([hx - 52, hy - 54, hx + 52, hy + 52], fill=skin, outline=(*INK, 255), width=4)
    draw.ellipse([hx - 26, hy - 16, hx - 10, hy - 4], fill=(*GOLD_BRIGHT, 255))
    draw.ellipse([hx + 10, hy - 16, hx + 26, hy - 4], fill=(*GOLD_BRIGHT, 255))
    draw.ellipse([hx - 22, hy - 13, hx - 16, hy - 7], fill=(*INK, 255))
    draw.ellipse([hx + 14, hy - 13, hx + 20, hy - 7], fill=(*INK, 255))
    if speaking:
        mh = 8 + abs(math.sin(t * 13.0)) * 7
        draw.ellipse([hx - 14, hy + 14, hx + 14, hy + 14 + mh], fill=(*INK, 255))
    else:
        draw.arc([hx - 16, hy + 18, hx + 16, hy + 32], start=190, end=350, fill=(*CREAM, 255), width=3)
    _draw_crown(draw, hx, hy - 102, scale=0.96)


def _draw_kurma_avatar(layer: Image.Image, cx: float, cy: float, t: float, glow: Image.Image) -> None:
    """Reusable Kurma Avatar (divine golden tortoise) rising beneath Mount Mandara."""
    bob = math.sin(t * 2.2) * 12
    by = cy + bob
    layer.alpha_composite(glow, (int(cx - glow.width // 2), int(by - glow.height // 2)))
    draw = ImageDraw.Draw(layer)

    # Swimming flippers with gentle rhythmic flap
    flap = math.sin(t * 3.0) * 18
    draw.polygon([(cx - 190, by + 18), (cx - 295, by + 62 + flap), (cx - 235, by + 108 + flap), (cx - 150, by + 64)], fill=(*OCHRE, 255), outline=(*INK, 255))
    draw.polygon([(cx + 190, by + 18), (cx + 295, by + 62 - flap), (cx + 235, by + 108 - flap), (cx + 150, by + 64)], fill=(*OCHRE, 255), outline=(*INK, 255))
    # Tortoise head extending left with serene golden eyes
    hx, hy = cx - 265, by - 8 + math.sin(t * 2.0) * 6
    draw.ellipse([hx - 54, hy - 36, hx + 54, hy + 36], fill=(*GOLD, 255), outline=(*INK, 255), width=4)
    draw.ellipse([hx - 28, hy - 14, hx - 12, hy], fill=(*CREAM, 255))
    draw.ellipse([hx - 24, hy - 11, hx - 17, hy - 4], fill=(*INK, 255))
    # Giant patterned golden carapace shell
    draw.chord([cx - 220, by - 128, cx + 220, by + 112], start=180, end=360, fill=(*GOLD_BRIGHT, 255), outline=(*INK, 255), width=5)
    draw.ellipse([cx - 224, by - 14, cx + 224, by + 44], fill=(*OCHRE, 255), outline=(*INK, 255), width=4)
    # Traditional geometric shell plates
    for px in (-120, -40, 40, 120):
        draw.ellipse([cx + px - 34, by - 94, cx + px + 34, by - 26], fill=(*VERMILION, 255), outline=(*GOLD_BRIGHT, 255), width=3)


def _draw_indra_puppet(layer: Image.Image, cx: float, floor_y: float, t: float, speaking: bool, glow: Image.Image) -> None:
    """Dedicated Lord Indra puppet with fluid leaning, overlapping Vajra swing & reactive free arm."""
    bob = math.sin(t * (5.2 if speaking else 2.4)) * (14 if speaking else 8)
    lean = math.sin(t * (2.6 if speaking else 1.2)) * (18 if speaking else 7)
    by = floor_y + bob
    head_nod = math.sin(t * 7.8) * 10 if speaking else math.sin(t * 1.9) * 4
    layer.alpha_composite(glow, (int(cx + lean * 0.5 - glow.width // 2), int(by - 360 - glow.height // 2)))
    draw = ImageDraw.Draw(layer)

    gold_skin = (224, 178, 76, 255)
    royal_blue = (38, 66, 118, 255)
    # Slight hip weight-shift
    hip_x = cx + lean * 0.4
    sh_x = cx + lean
    _draw_capsule(layer, (hip_x - 32, by - 160), (cx - 46, by - 22), thickness=32, fill=gold_skin)
    _draw_capsule(layer, (hip_x + 30, by - 160), (cx + 44, by - 22), thickness=32, fill=gold_skin)
    draw.polygon([(hip_x - 66, by - 265), (hip_x + 66, by - 265), (hip_x + 82, by - 122), (hip_x - 82, by - 122)], fill=royal_blue, outline=(*INK, 255))
    draw.line([(hip_x, by - 265), (hip_x, by - 112)], fill=(*GOLD_BRIGHT, 255), width=6)
    draw.rounded_rectangle([hip_x - 70, by - 278, hip_x + 70, by - 252], radius=8, fill=(*GOLD_BRIGHT, 255), outline=(*INK, 255), width=3)
    draw.polygon([(sh_x - 74, by - 432), (sh_x + 74, by - 432), (hip_x + 54, by - 272), (hip_x - 54, by - 272)], fill=gold_skin, outline=(*INK, 255))
    draw.line([(sh_x - 52, by - 425), (hip_x + 44, by - 280)], fill=(*VERMILION_BRIGHT, 240), width=5)

    # Raised right arm wielding the Vajra with overlapping forearm lag
    a_up = math.sin(t * (3.6 if speaking else 1.6)) * (0.28 if speaking else 0.08)
    a_lo = math.sin((t - 0.35) * (3.6 if speaking else 1.6)) * (0.42 if speaking else 0.12)
    sh = (sh_x - 68, by - 412)
    el = (sh[0] - 64 - math.sin(a_up) * 32, sh[1] + 54 - math.cos(a_up) * 26)
    wr = (el[0] - 28 - math.sin(a_lo) * 44, el[1] - 88 - math.cos(a_lo) * 22)
    _draw_capsule(layer, sh, el, thickness=28, fill=gold_skin)
    _draw_capsule(layer, el, wr, thickness=24, fill=gold_skin)
    vx, vy = wr
    draw.polygon([(vx, vy - 82), (vx + 22, vy - 28), (vx, vy - 8), (vx - 22, vy - 28)], fill=(*CREAM, 255), outline=(*INK, 255))
    draw.polygon([(vx, vy + 66), (vx + 20, vy + 18), (vx, vy), (vx - 20, vy + 18)], fill=(*CREAM, 255), outline=(*INK, 255))
    draw.ellipse([vx - 16, vy - 14, vx + 16, vy + 14], fill=(*GOLD_BRIGHT, 255), outline=(*INK, 255), width=3)

    # Expressive left arm (lifts & opens when speaking)
    ls = (sh_x + 68, by - 412)
    l_sw = math.sin(t * (3.2 if speaking else 1.4) + 1.0) * (0.35 if speaking else 0.08)
    lel = (ls[0] + 42 + math.sin(l_sw) * 26, ls[1] + 86 - (36 if speaking else 0))
    lwr = (lel[0] - 10 + math.sin(l_sw + 0.5) * 46, lel[1] + 68 - (48 if speaking else 0))
    _draw_capsule(layer, ls, lel, thickness=26, fill=gold_skin)
    _draw_capsule(layer, lel, lwr, thickness=22, fill=gold_skin)

    # Head & royal crown with expressive tilt
    hx, hy = sh_x + lean * 0.15, by - 500 + head_nod
    draw.ellipse([hx - 50, hy - 54, hx + 50, hy + 52], fill=gold_skin, outline=(*INK, 255), width=4)
    draw.ellipse([hx - 24, hy - 18, hx - 10, hy - 6], fill=(*CREAM, 255), outline=(*INK, 255), width=2)
    draw.ellipse([hx + 10, hy - 18, hx + 24, hy - 6], fill=(*CREAM, 255), outline=(*INK, 255), width=2)
    draw.ellipse([hx - 20, hy - 15, hx - 14, hy - 9], fill=(*INK, 255))
    draw.ellipse([hx + 14, hy - 15, hx + 20, hy - 9], fill=(*INK, 255))
    draw.line([(hx, hy - 34), (hx, hy - 20)], fill=(*VERMILION_BRIGHT, 255), width=4)
    if speaking:
        mouth_h = 8 + abs(math.sin(t * 14.0)) * 7
        draw.ellipse([hx - 12, hy + 14, hx + 12, hy + 14 + mouth_h], fill=(*INK, 255))
    else:
        draw.arc([hx - 14, hy + 16, hx + 14, hy + 30], start=190, end=350, fill=(*INK, 255), width=3)
    _draw_crown(draw, hx, hy - 98, scale=1.06)

    # Alpha-blended control rods following Indra's moving wrists
    rod_draw = ImageDraw.Draw(layer, "RGBA")
    rod_draw.line([wr, (wr[0] - 24, floor_y + 240)], fill=(255, 240, 200, 52), width=2)
    rod_draw.line([lwr, (lwr[0] + 24, floor_y + 240)], fill=(255, 240, 200, 44), width=2)


def _draw_indraloka_fading(layer: Image.Image, width: int, height: int, t: float, lp: float) -> None:
    """Render Indraloka arch with a dimming sun & fading golden glow."""
    draw = ImageDraw.Draw(layer)
    # Sun dims gently from full bright to moody amber
    dim = 1.0 - 0.55 * lp
    _draw_sun_medallion(draw, width // 2, 560, 56 + 6 * math.sin(t * 2.0), rot=t * 0.09)
    # Soft darkening wash to show fading glory
    wash = Image.new("RGBA", (width, height), (14, 10, 6, int(85 * (1.0 - dim))))
    layer.alpha_composite(wash)


def _draw_vishnu_figure(layer: Image.Image, cx: float, floor_y: float, t: float, speaking: bool, glow: Image.Image) -> None:
    """Articulated Lord Vishnu puppet with serene sway, expressive 4-arm overlapping motion & halo."""
    bob = math.sin(t * (3.2 if speaking else 1.8)) * (15 if speaking else 9)
    sway_x = math.sin(t * 1.4) * 10
    cx = cx + sway_x
    by = floor_y - 120 + bob
    layer.alpha_composite(glow, (int(cx - glow.width // 2), int(by - 360 - glow.height // 2)))
    draw = ImageDraw.Draw(layer)

    # Radiant dark-blue & gold prabhavali halo (centered cleanly behind Vishnu's head!)
    hcx, hcy = cx, by - 405
    halo_r = 148
    for i in range(20):
        ang = t * 0.09 + i * (2 * math.pi / 20)
        pts = [
            (hcx + math.cos(ang - 0.13) * halo_r * 0.86, hcy + math.sin(ang - 0.13) * halo_r * 0.86),
            (hcx + math.cos(ang) * halo_r * 1.32, hcy + math.sin(ang) * halo_r * 1.32),
            (hcx + math.cos(ang + 0.13) * halo_r * 0.86, hcy + math.sin(ang + 0.13) * halo_r * 0.86),
        ]
        draw.polygon(pts, fill=(*GOLD_BRIGHT, 255), outline=(*INK, 255))
    draw.ellipse([hcx - halo_r, hcy - halo_r, hcx + halo_r, hcy + halo_r], fill=(24, 34, 62, 255), outline=(*GOLD, 255), width=4)

    # Seated lotus base
    for i in range(-4, 5):
        ang = i * 0.24
        px = cx + math.sin(ang) * 140
        py = by - 36 + abs(i) * 5
        draw.ellipse([px - 42, py - 24, px + 42, py + 24], fill=(*VERMILION_BRIGHT, 255), outline=(*INK, 255), width=3)
    draw.rounded_rectangle([cx - 110, by - 118, cx + 110, by - 42], radius=34, fill=(*GOLD, 255), outline=(*INK, 255), width=4)

    # Blue-jade royal torso + garland
    blue = (62, 114, 152, 255)
    draw.polygon([(cx - 78, by - 310), (cx + 78, by - 310), (cx + 58, by - 118), (cx - 58, by - 118)], fill=blue, outline=(*INK, 255))
    draw.arc([cx - 60, by - 310, cx + 60, by - 140], start=10, end=170, fill=(*GOLD_BRIGHT, 255), width=7)

    # 4 articulated arms (upper pair hold Sudarshan chakra & Shankha)
    sw = math.sin(t * 2.2) * 10
    _draw_capsule(layer, (cx - 72, by - 295), (cx - 156, by - 385 + sw), thickness=24, fill=blue)
    _draw_capsule(layer, (cx + 72, by - 295), (cx + 156, by - 385 - sw), thickness=24, fill=blue)
    # Spinning Sudarshan Chakra (left upper hand)
    ccx, ccy = cx - 166, by - 428 + sw
    for i in range(12):
        ang = t * 1.9 + i * (2 * math.pi / 12)
        draw.polygon([
            (ccx + math.cos(ang - 0.16) * 28, ccy + math.sin(ang - 0.16) * 28),
            (ccx + math.cos(ang) * 54, ccy + math.sin(ang) * 54),
            (ccx + math.cos(ang + 0.16) * 28, ccy + math.sin(ang + 0.16) * 28),
        ], fill=(*GOLD_BRIGHT, 255), outline=(*INK, 255))
    draw.ellipse([ccx - 28, ccy - 28, ccx + 28, ccy + 28], fill=(*GOLD, 255), outline=(*INK, 255), width=3)
    # Golden Shankha (right upper hand)
    scx, scy = cx + 166, by - 418 - sw
    draw.polygon([(scx, scy - 40), (scx + 32, scy + 18), (scx, scy + 38), (scx - 28, scy + 10)], fill=(*CREAM, 255), outline=(*INK, 255))

    # Lower blessing arms with fluid overlapping swing
    gest_l = math.sin(t * (3.8 if speaking else 1.6)) * (34 if speaking else 12)
    gest_r = math.sin((t - 0.35) * (3.8 if speaking else 1.6)) * (34 if speaking else 12)
    _draw_capsule(layer, (cx - 68, by - 275), (cx - 126, by - 196 + gest_l), thickness=26, fill=blue)
    _draw_capsule(layer, (cx + 68, by - 275), (cx + 126, by - 196 - gest_r), thickness=26, fill=blue)

    # Head & crown with sacred tilak & earrings
    hy = by - 385 + (math.sin(t * 7.0) * 4 if speaking else 0)
    draw.ellipse([cx - 52, hy - 54, cx + 52, hy + 52], fill=blue, outline=(*INK, 255), width=4)
    draw.ellipse([cx - 24, hy - 16, cx - 10, hy - 4], fill=(*CREAM, 255))
    draw.ellipse([cx + 10, hy - 16, cx + 24, hy - 4], fill=(*CREAM, 255))
    draw.ellipse([cx - 20, hy - 13, cx - 14, hy - 7], fill=(*INK, 255))
    draw.ellipse([cx + 14, hy - 13, cx + 20, hy - 7], fill=(*INK, 255))
    # Tilak & golden earrings
    draw.line([(cx - 4, hy - 36), (cx, hy - 20), (cx + 4, hy - 36)], fill=(*CREAM, 255), width=3)
    draw.ellipse([cx - 60, hy + 2, cx - 42, hy + 22], fill=(*GOLD_BRIGHT, 255), outline=(*INK, 255), width=2)
    draw.ellipse([cx + 42, hy + 2, cx + 60, hy + 22], fill=(*GOLD_BRIGHT, 255), outline=(*INK, 255), width=2)
    draw.arc([cx - 14, hy + 10, cx + 14, hy + 26], start=10, end=170, fill=(*INK, 255), width=3)
    _draw_crown(draw, cx, hy - 100, scale=1.08)


def _draw_divya_phal(layer: Image.Image, cx: float, cy: float, t: float, glow: Image.Image | None = None) -> None:
    """Draw the glowing golden Divya Phal (Fruit of Wisdom) on a lotus cup."""
    bob = math.sin(t * 2.8) * 5
    if glow is not None:
        layer.alpha_composite(glow, (int(cx - glow.width // 2), int(cy + bob - glow.height // 2)))
    d = ImageDraw.Draw(layer)
    # Lotus petals cup
    d.polygon([(cx - 30, cy + 16 + bob), (cx, cy + 32 + bob), (cx + 30, cy + 16 + bob), (cx + 18, cy + 28 + bob), (cx - 18, cy + 28 + bob)], fill=(*VERMILION_BRIGHT, 255), outline=INK)
    # Radiant golden mango/fruit
    d.ellipse([cx - 22, cy - 26 + bob, cx + 22, cy + 22 + bob], fill=(*GOLD_BRIGHT, 255), outline=INK, width=3)
    d.ellipse([cx - 10, cy - 18 + bob, cx + 4, cy - 4 + bob], fill=(*CREAM, 230))
    d.polygon([(cx, cy - 26 + bob), (cx + 16, cy - 40 + bob), (cx + 8, cy - 22 + bob)], fill=(*MINT, 255), outline=INK)


def _draw_ganesha_puppet(
    layer: Image.Image,
    cx: float,
    floor_y: float,
    t: float,
    pose: str = "calm",  # calm | think | bow | walk | victory
    speaking: bool = False,
    glow: Image.Image | None = None,
    scale: float = 1.0,
    facing: int = 1,
) -> None:
    """Draw detailed Lord Ganesha Tholu Bommalata puppet (elephant head, curved trunk, large ears, crown)."""
    s = scale
    bob = math.sin(t * (3.6 if speaking else 2.2)) * (6 if pose != "walk" else 9) * s
    lean = 18 * facing if pose == "bow" else (6 * facing if pose == "walk" else 0)
    if glow is not None:
        layer.alpha_composite(glow, (int(cx - glow.width // 2), int(floor_y - 340 * s - glow.height // 2)))
    d = ImageDraw.Draw(layer)
    base_y = floor_y + bob

    # Feet + legs (walking stride when pose == "walk")
    stride = math.sin(t * 7.0) * 26 * s if pose == "walk" else 0
    _draw_capsule(layer, (cx - 28 * s, base_y - 120 * s), (cx - 34 * s - stride, base_y - 14 * s), 34 * s, (*VERMILION, 255))
    _draw_capsule(layer, (cx + 28 * s, base_y - 120 * s), (cx + 34 * s + stride, base_y - 14 * s), 34 * s, (*VERMILION, 255))
    for fx in (cx - 34 * s - stride, cx + 34 * s + stride):
        d.ellipse([fx - 24 * s, base_y - 22 * s, fx + 24 * s, base_y], fill=(*GOLD_BRIGHT, 255), outline=INK, width=3)

    # Vermilion dhoti & round belly
    d.polygon([(cx - 64 * s, base_y - 205 * s), (cx + 64 * s, base_y - 205 * s), (cx + 76 * s, base_y - 95 * s), (cx - 76 * s, base_y - 95 * s)], fill=(*VERMILION_BRIGHT, 255), outline=INK, width=3)
    d.ellipse([cx - 68 * s + lean * 0.4, base_y - 325 * s, cx + 68 * s + lean * 0.4, base_y - 190 * s], fill=(*GOLD, 255), outline=INK, width=4)
    # Sacred thread + golden belt
    d.line([(cx - 44 * s + lean * 0.4, base_y - 315 * s), (cx + 46 * s + lean * 0.4, base_y - 210 * s)], fill=CREAM, width=max(2, int(4 * s)))
    d.rounded_rectangle([cx - 68 * s, base_y - 215 * s, cx + 68 * s, base_y - 192 * s], radius=max(2, int(6 * s)), fill=GOLD_BRIGHT, outline=INK, width=3)

    # Head with large elephant ears, crown, tilak, and curved trunk
    hx, hy = cx + lean, base_y - 385 * s
    # Large ears
    for es in (-1, 1):
        ex = hx + es * 58 * s
        d.ellipse([ex - 30 * s, hy - 36 * s, ex + 30 * s, hy + 42 * s], fill=(*OCHRE, 255), outline=INK, width=3)
        d.ellipse([ex - 16 * s, hy - 20 * s, ex + 16 * s, hy + 24 * s], fill=(*VERMILION, 255))
    # Main head
    d.ellipse([hx - 48 * s, hy - 48 * s, hx + 48 * s, hy + 44 * s], fill=(*GOLD_BRIGHT, 255), outline=INK, width=4)
    # Eyes + red tilak
    for es in (-1, 1):
        d.ellipse([hx + es * 18 * s - 7 * s, hy - 16 * s, hx + es * 18 * s + 7 * s, hy - 4 * s], fill=CREAM, outline=INK, width=2)
        d.ellipse([hx + es * 18 * s - 3 * s, hy - 13 * s, hx + es * 18 * s + 3 * s, hy - 7 * s], fill=INK)
    d.line([(hx, hy - 34 * s), (hx, hy - 18 * s)], fill=VERMILION_BRIGHT, width=max(2, int(5 * s)))
    # Curved trunk + single tusk
    sway_t = math.sin(t * (5.0 if speaking else 2.2)) * 8 * s
    trunk_pts = [
        (hx + 8 * s * facing, hy + 6 * s),
        (hx + 28 * s * facing + sway_t * 0.4, hy + 38 * s),
        (hx + 46 * s * facing + sway_t, hy + 62 * s),
        (hx + 26 * s * facing + sway_t, hy + 78 * s),
    ]
    d.line(trunk_pts, fill=(*GOLD, 255), width=max(6, int(18 * s)))
    d.line(trunk_pts, fill=INK, width=max(2, int(3 * s)))
    d.polygon([(hx - 14 * s * facing, hy + 18 * s), (hx - 28 * s * facing, hy + 42 * s), (hx - 8 * s * facing, hy + 26 * s)], fill=CREAM, outline=INK)
    _draw_crown(d, hx, hy - 94 * s, scale=0.88 * s)

    # Articulated arms
    sh_y = base_y - 305 * s
    if pose == "victory":
        l_hand = (cx - 88 * s, sh_y - 96 * s)
        r_hand = (cx + 88 * s, sh_y - 96 * s)
    elif pose == "think":
        l_hand = (cx - 66 * s, sh_y + 42 * s)
        r_hand = (hx + 22 * s * facing, hy + 28 * s)
    elif pose == "bow":
        l_hand = (cx + 20 * s * facing, sh_y + 20 * s)
        r_hand = (cx + 34 * s * facing, sh_y + 20 * s)
    else:
        l_hand = (cx - 74 * s, sh_y + 38 * s)
        r_hand = (cx + 82 * s, sh_y - 12 * s + math.sin(t * 4.0) * 8 * s)
    for sx, hd in [(-46 * s, l_hand), (46 * s, r_hand)]:
        sh = (cx + sx, sh_y)
        el = ((sh[0] + hd[0]) * 0.5 + (-14 if sx < 0 else 14) * s, (sh[1] + hd[1]) * 0.5 + 16 * s)
        _draw_capsule(layer, sh, el, 22 * s, (*GOLD, 255))
        _draw_capsule(layer, el, hd, 19 * s, (*GOLD, 255))
        d.ellipse([hd[0] - 11 * s, hd[1] - 11 * s, hd[0] + 11 * s, hd[1] + 11 * s], fill=(*GOLD_BRIGHT, 255), outline=INK, width=2)

    if pose == "victory":
        _draw_divya_phal(layer, r_hand[0], r_hand[1] - 26 * s, t, glow=glow)


def _draw_kartikeya_puppet(
    layer: Image.Image,
    cx: float,
    floor_y: float,
    t: float,
    riding_peacock: bool = False,
    speaking: bool = False,
    glow: Image.Image | None = None,
    scale: float = 1.0,
    facing: int = 1,
) -> None:
    """Draw Lord Kartikeya with Vel spear, golden armor, and optional emerald Peacock mount (Mayura)."""
    s = scale
    bob = math.sin(t * (4.5 if riding_peacock else 2.6)) * (10 if riding_peacock else 5) * s
    if glow is not None:
        layer.alpha_composite(glow, (int(cx - glow.width // 2), int(floor_y - 380 * s - glow.height // 2)))
    d = ImageDraw.Draw(layer)
    base_y = floor_y - (95 * s if riding_peacock else 0) + bob

    if riding_peacock:
        # Emerald-gold Peacock (Mayura) with fanned tail & wings
        py = floor_y - 75 * s + bob
        for fi_p in range(-3, 4):
            ang = math.radians(-90 + fi_p * 22 - facing * 28)
            tx = cx - facing * 30 * s + math.cos(ang) * 145 * s
            ty = py + math.sin(ang) * 145 * s
            d.line([(cx - facing * 20 * s, py), (tx, ty)], fill=(*JADE_BRIGHT, 235), width=max(3, int(8 * s)))
            d.ellipse([tx - 12 * s, ty - 12 * s, tx + 12 * s, ty + 12 * s], fill=(*GOLD_BRIGHT, 255), outline=INK, width=2)
        d.ellipse([cx - 68 * s, py - 34 * s, cx + 68 * s, py + 34 * s], fill=(*JADE, 255), outline=INK, width=3)
        # Neck & crest
        d.line([(cx + 42 * s * facing, py - 10 * s), (cx + 76 * s * facing, py - 84 * s)], fill=(*JADE_BRIGHT, 255), width=max(5, int(18 * s)))
        d.ellipse([cx + 62 * s * facing - 16 * s, py - 98 * s, cx + 62 * s * facing + 16 * s, py - 70 * s], fill=(*JADE_BRIGHT, 255), outline=INK, width=3)
        d.polygon([(cx + 74 * s * facing, py - 88 * s), (cx + 98 * s * facing, py - 82 * s), (cx + 74 * s * facing, py - 76 * s)], fill=GOLD_BRIGHT, outline=INK)

    # Kartikeya legs & crimson dhoti
    _draw_capsule(layer, (cx - 24 * s, base_y - 140 * s), (cx - 32 * s, base_y - 16 * s), 26 * s, (*OCHRE, 255))
    _draw_capsule(layer, (cx + 24 * s, base_y - 140 * s), (cx + 32 * s, base_y - 16 * s), 26 * s, (*OCHRE, 255))
    d.polygon([(cx - 52 * s, base_y - 235 * s), (cx + 52 * s, base_y - 235 * s), (cx + 64 * s, base_y - 115 * s), (cx - 64 * s, base_y - 115 * s)], fill=(*VERMILION, 255), outline=INK, width=3)
    # Torso + golden armor
    d.polygon([(cx - 56 * s, base_y - 385 * s), (cx + 56 * s, base_y - 385 * s), (cx + 44 * s, base_y - 238 * s), (cx - 44 * s, base_y - 238 * s)], fill=(*GOLD, 255), outline=INK, width=3)
    # Head + profile + crown
    hx, hy = cx, base_y - 442 * s
    d.ellipse([hx - 40 * s, hy - 42 * s, hx + 40 * s, hy + 40 * s], fill=(*GOLD_BRIGHT, 255), outline=INK, width=4)
    d.polygon([(hx + 34 * s * facing, hy - 8 * s), (hx + 52 * s * facing, hy + 6 * s), (hx + 34 * s * facing, hy + 16 * s)], fill=(*GOLD_BRIGHT, 255), outline=INK)
    d.ellipse([hx + 16 * s * facing - 7 * s, hy - 14 * s, hx + 16 * s * facing + 7 * s, hy - 2 * s], fill=CREAM, outline=INK, width=2)
    d.ellipse([hx + 18 * s * facing - 3 * s, hy - 11 * s, hx + 18 * s * facing + 3 * s, hy - 5 * s], fill=INK)
    _draw_crown(d, hx, hy - 86 * s, scale=0.88 * s)
    # Vel spear in front hand
    sh = (cx + 44 * s * facing, base_y - 365 * s)
    wr = (cx + 96 * s * facing, base_y - 315 * s + (math.sin(t * 5) * 8 * s if speaking else 0))
    _draw_capsule(layer, sh, wr, 20 * s, (*GOLD, 255))
    d.line([(wr[0], wr[1] + 150 * s), (wr[0], wr[1] - 180 * s)], fill=GOLD_BRIGHT, width=max(3, int(7 * s)))
    d.polygon([(wr[0] - 14 * s, wr[1] - 175 * s), (wr[0], wr[1] - 225 * s), (wr[0] + 14 * s, wr[1] - 175 * s)], fill=MINT, outline=INK)


def _draw_palace_pillar(layer: Image.Image, cx: float, floor_y: float, t: float, cracked: bool = False, glow: Image.Image | None = None) -> None:
    """Draw ornate palace stone pillar (intact or shattered with golden-crimson lightning)."""
    if glow is not None:
        layer.alpha_composite(glow, (int(cx - glow.width // 2), int(floor_y - 420 - glow.height // 2)))
    d = ImageDraw.Draw(layer)
    top_y = floor_y - 720
    # Pillar base & capital
    d.rounded_rectangle([cx - 64, floor_y - 44, cx + 64, floor_y], radius=6, fill=(58, 36, 22, 255), outline=GOLD_BRIGHT, width=3)
    d.rounded_rectangle([cx - 68, top_y, cx + 68, top_y + 42], radius=6, fill=(58, 36, 22, 255), outline=GOLD_BRIGHT, width=3)
    if not cracked:
        d.rectangle([cx - 42, top_y + 42, cx + 42, floor_y - 44], fill=(64, 42, 28, 255), outline=GOLD_BRIGHT, width=3)
        for ry in range(top_y + 110, floor_y - 80, 120):
            d.line([(cx - 40, ry), (cx + 40, ry)], fill=GOLD_DIM, width=4)
    else:
        # Shattered upper & lower pillar halves with blazing energy crack!
        d.polygon([(cx - 42, top_y + 42), (cx + 42, top_y + 42), (cx + 36, floor_y - 490), (cx - 12, floor_y - 520), (cx - 42, floor_y - 470)], fill=(54, 34, 22, 255), outline=GOLD_BRIGHT)
        d.polygon([(cx - 42, floor_y - 230), (cx + 12, floor_y - 260), (cx + 42, floor_y - 210), (cx + 42, floor_y - 44), (cx - 42, floor_y - 44)], fill=(54, 34, 22, 255), outline=GOLD_BRIGHT)
        bolt = [(cx - 18, floor_y - 510), (cx + 24, floor_y - 430), (cx - 22, floor_y - 340), (cx + 16, floor_y - 250)]
        d.line(bolt, fill=(*GOLD_BRIGHT, 255), width=14)
        d.line(bolt, fill=(*CREAM, 255), width=5)


def _draw_holika_fire(layer: Image.Image, cx: float, floor_y: float, t: float) -> None:
    """Draw animated Tholu Bommalata sacred fire tongues around Holika & Prahlada."""
    d = ImageDraw.Draw(layer, "RGBA")
    for i in range(-4, 5):
        fx = cx + i * 52
        fh = 260 + 65 * math.sin(t * 7.5 + i * 1.1)
        sw = math.sin(t * 9.0 + i) * 18
        d.polygon([(fx - 34, floor_y), (fx + sw, floor_y - fh), (fx + 34, floor_y)], fill=(232, 82, 24, 170))
        d.polygon([(fx - 18, floor_y), (fx + sw * 0.6, floor_y - fh * 0.65), (fx + 18, floor_y)], fill=(242, 202, 92, 195))


def _draw_prahlada_puppet(
    layer: Image.Image,
    cx: float,
    floor_y: float,
    t: float,
    pose: str = "pray",  # pray | calm
    speaking: bool = False,
    glow: Image.Image | None = None,
    scale: float = 0.82,
    facing: int = 1,
    has_shawl: bool = False,
) -> None:
    """Draw young prince Prahlada Tholu Bommalata puppet in golden-saffron dhoti."""
    s = scale
    bob = math.sin(t * (3.6 if speaking else 2.2)) * 5 * s
    if glow is not None:
        layer.alpha_composite(glow, (int(cx - glow.width // 2), int(floor_y - 310 * s - glow.height // 2)))
    d = ImageDraw.Draw(layer)
    base_y = floor_y + bob
    # Legs & feet
    _draw_capsule(layer, (cx - 20 * s, base_y - 125 * s), (cx - 26 * s, base_y - 14 * s), 24 * s, (*GOLD, 255))
    _draw_capsule(layer, (cx + 20 * s, base_y - 125 * s), (cx + 26 * s, base_y - 14 * s), 24 * s, (*GOLD, 255))
    for fx in (cx - 26 * s, cx + 26 * s):
        d.ellipse([fx - 18 * s, base_y - 20 * s, fx + 20 * s, base_y], fill=(*OCHRE, 255), outline=INK, width=3)
    # Saffron dhoti & torso
    d.polygon([(cx - 46 * s, base_y - 215 * s), (cx + 46 * s, base_y - 215 * s), (cx + 56 * s, base_y - 100 * s), (cx - 56 * s, base_y - 100 * s)], fill=(*GOLD_BRIGHT, 255), outline=INK, width=3)
    d.polygon([(cx - 48 * s, base_y - 345 * s), (cx + 48 * s, base_y - 345 * s), (cx + 38 * s, base_y - 218 * s), (cx - 38 * s, base_y - 218 * s)], fill=(*GOLD, 255), outline=INK, width=3)
    if has_shawl:
        d.arc([cx - 56 * s, base_y - 352 * s, cx + 56 * s, base_y - 258 * s], start=0, end=180, fill=(*GOLD_BRIGHT, 255), width=max(4, int(12 * s)))
        d.arc([cx - 56 * s, base_y - 352 * s, cx + 56 * s, base_y - 258 * s], start=0, end=180, fill=(*VERMILION_BRIGHT, 255), width=max(2, int(4 * s)))
    # Head + profile + Vaishnava tilak
    hx, hy = cx, base_y - 398 * s
    d.ellipse([hx - 36 * s, hy - 38 * s, hx + 36 * s, hy + 36 * s], fill=(*GOLD_BRIGHT, 255), outline=INK, width=4)
    d.polygon([(hx + 30 * s * facing, hy - 6 * s), (hx + 46 * s * facing, hy + 6 * s), (hx + 30 * s * facing, hy + 14 * s)], fill=(*GOLD_BRIGHT, 255), outline=INK)
    d.ellipse([hx + 14 * s * facing - 6 * s, hy - 14 * s, hx + 14 * s * facing + 6 * s, hy - 2 * s], fill=CREAM, outline=INK, width=2)
    d.ellipse([hx + 16 * s * facing - 3 * s, hy - 11 * s, hx + 16 * s * facing + 3 * s, hy - 5 * s], fill=INK)
    d.line([(hx + 22 * s * facing, hy - 28 * s), (hx + 22 * s * facing, hy - 12 * s)], fill=CREAM, width=max(2, int(4 * s)))
    _draw_crown(d, hx, hy - 74 * s, scale=0.72 * s)
    # Folded namaste arms when praying
    sh_y = base_y - 325 * s
    for side in (-1, 1):
        sh = (cx + side * 38 * s, sh_y)
        hd = (cx + (22 if pose == "pray" else side * 56) * s * facing, sh_y + (16 if pose == "pray" else 44) * s)
        el = ((sh[0] + hd[0]) * 0.5 + side * 14 * s, (sh[1] + hd[1]) * 0.5 + 18 * s)
        _draw_capsule(layer, sh, el, 18 * s, (*GOLD, 255))
        _draw_capsule(layer, el, hd, 16 * s, (*GOLD, 255))


def _draw_holika_puppet(
    layer: Image.Image,
    cx: float,
    floor_y: float,
    t: float,
    burning: bool = False,
    speaking: bool = False,
    glow: Image.Image | None = None,
    has_shawl: bool | None = None,
    facing: int = 1,
) -> None:
    """Draw detailed Asura princess Holika with side-profile, jewelry, and optional fireproof shawl."""
    show_shawl = (not burning) if has_shawl is None else has_shawl
    bob = math.sin(t * (3.8 if speaking else 2.8)) * 6
    if glow is not None:
        layer.alpha_composite(glow, (int(cx - glow.width // 2), int(floor_y - 420 - glow.height // 2)))
    d = ImageDraw.Draw(layer)
    hy = floor_y - 220 + bob
    sh_y = hy - 140
    # Pleated crimson-violet skirt + golden hem
    d.polygon([(cx - 46, hy), (cx + 46, hy), (cx + 74, floor_y - 10), (cx - 74, floor_y - 10)], fill=(96, 26, 44, 255), outline=GOLD_BRIGHT, width=3)
    d.line([(cx - 66, floor_y - 30), (cx + 66, floor_y - 30)], fill=GOLD_BRIGHT, width=5)
    d.polygon([(cx - 48, sh_y), (cx + 48, sh_y), (cx + 40, hy), (cx - 40, hy)], fill=(120, 32, 52, 255), outline=INK, width=3)
    if show_shawl:
        d.arc([cx - 64, sh_y - 14, cx + 64, sh_y + 92], start=0, end=180, fill=(*GOLD_BRIGHT, 255), width=14)
        d.arc([cx - 64, sh_y - 14, cx + 64, sh_y + 92], start=0, end=180, fill=(*VERMILION_BRIGHT, 255), width=4)
    hd_y = sh_y - 54
    d.ellipse([cx - 34, hd_y - 34, cx + 34, hd_y + 34], fill=(168, 128, 136, 255), outline=INK, width=4)
    d.polygon([(cx + 30 * facing, hd_y - 6), (cx + 46 * facing, hd_y + 8), (cx + 28 * facing, hd_y + 16)], fill=(168, 128, 136, 255), outline=INK)
    ex = cx + 16 * facing
    d.ellipse([ex - 8, hd_y - 14, ex + 8, hd_y - 2], fill=CREAM, outline=INK, width=2)
    d.ellipse([ex - 3 + 2 * facing, hd_y - 11, ex + 3 + 2 * facing, hd_y - 5], fill=INK)
    d.ellipse([cx - 12 * facing - 8, hd_y + 6, cx - 12 * facing + 8, hd_y + 22], fill=GOLD_BRIGHT, outline=INK, width=2)
    if speaking:
        d.line([(cx + 14 * facing, hd_y + 16), (cx + 26 * facing, hd_y + 18 + abs(math.sin(t * 12)) * 5)], fill=INK, width=3)
    _draw_crown(d, cx, hd_y - 70, scale=0.76)
    for side in (-1, 1):
        el = (cx + side * 44, sh_y + 42)
        hd = (cx + side * 66, sh_y + (6 if burning else 68))
        _draw_capsule(layer, (cx + side * 34, sh_y + 10), el, 16, (148, 108, 118, 255))
        _draw_capsule(layer, el, hd, 14, (148, 108, 118, 255))


def _draw_narasimha_puppet(
    layer: Image.Image,
    cx: float,
    floor_y: float,
    t: float,
    roar: bool = True,
    speaking: bool = False,
    glow: Image.Image | None = None,
) -> None:
    """Draw fierce, majestic Lord Narasimha (half-man, half-lion) with golden mane & chakra halo."""
    bob = math.sin(t * 3.8) * 8
    base_y = floor_y + bob
    if glow is not None:
        layer.alpha_composite(glow, (int(cx - glow.width // 2), int(base_y - 400 - glow.height // 2)))
    d = ImageDraw.Draw(layer)
    hcx, hcy = cx, base_y - 510
    # Blazing lion-mane halo
    for i in range(20):
        ang = t * 0.14 + i * (2 * math.pi / 20)
        pts = [
            (hcx + math.cos(ang - 0.15) * 95, hcy + math.sin(ang - 0.15) * 95),
            (hcx + math.cos(ang) * 155, hcy + math.sin(ang) * 155),
            (hcx + math.cos(ang + 0.15) * 95, hcy + math.sin(ang + 0.15) * 95),
        ]
        d.polygon(pts, fill=(*GOLD_BRIGHT, 255), outline=INK)
    # Legs & vermilion dhoti
    _draw_capsule(layer, (cx - 38, base_y - 165), (cx - 54, base_y - 22), 36, (*CREAM, 255))
    _draw_capsule(layer, (cx + 38, base_y - 165), (cx + 54, base_y - 22), 36, (*CREAM, 255))
    d.polygon([(cx - 72, base_y - 275), (cx + 72, base_y - 275), (cx + 86, base_y - 125), (cx - 86, base_y - 125)], fill=(*VERMILION_BRIGHT, 255), outline=INK, width=3)
    # Broad muscular torso
    d.polygon([(cx - 86, base_y - 445), (cx + 86, base_y - 445), (cx + 62, base_y - 275), (cx - 62, base_y - 275)], fill=(*CREAM, 255), outline=INK, width=4)
    # Fierce lion head, amber eyes, roaring jaw & fangs
    d.ellipse([hcx - 58, hcy - 58, hcx + 58, hcy + 54], fill=(*GOLD_BRIGHT, 255), outline=INK, width=4)
    for es in (-1, 1):
        d.ellipse([hcx + es * 22 - 10, hcy - 22, hcx + es * 22 + 10, hcy - 6], fill=VERMILION_BRIGHT, outline=INK, width=2)
        d.ellipse([hcx + es * 22 - 4, hcy - 17, hcx + es * 22 + 4, hcy - 11], fill=INK)
    jaw = 16 if (roar or speaking) else 4
    d.arc([hcx - 28, hcy + 6, hcx + 28, hcy + 28 + jaw], start=0, end=180, fill=INK, width=4)
    d.polygon([(hcx - 18, hcy + 14), (hcx - 12, hcy + 28), (hcx - 6, hcy + 14)], fill=CREAM, outline=INK)
    d.polygon([(hcx + 6, hcy + 14), (hcx + 12, hcy + 28), (hcx + 18, hcy + 14)], fill=CREAM, outline=INK)
    _draw_crown(d, hcx, hcy - 102, scale=1.05)
    # 4 fierce clawed arms!
    for side in (-1, 1):
        # Upper pair holding Chakra / Shankha aura
        sh_u = (cx + side * 78, base_y - 430)
        hd_u = (cx + side * 145, base_y - 520 + math.sin(t * 4 + side) * 10)
        el_u = ((sh_u[0] + hd_u[0]) * 0.5 + side * 20, (sh_u[1] + hd_u[1]) * 0.5 + 24)
        _draw_capsule(layer, sh_u, el_u, 26, (*CREAM, 255))
        _draw_capsule(layer, el_u, hd_u, 22, (*CREAM, 255))
        # Lower pair clawed forward
        sh_l = (cx + side * 72, base_y - 390)
        hd_l = (cx + side * 112, base_y - 310 + math.sin(t * 6 + side) * 12)
        el_l = ((sh_l[0] + hd_l[0]) * 0.5 + side * 24, (sh_l[1] + hd_l[1]) * 0.5 + 16)
        _draw_capsule(layer, sh_l, el_l, 26, (*CREAM, 255))
        _draw_capsule(layer, el_l, hd_l, 22, (*CREAM, 255))


def _draw_shiva_lingam(layer: Image.Image, cx: float, floor_y: float, t: float, radiant: bool = True, glow: Image.Image | None = None) -> None:
    """Draw sacred Shiva Lingam on ornate yoni-pitha pedestal with tripundra & bilva leaves."""
    if glow is not None and radiant:
        layer.alpha_composite(glow, (int(cx - glow.width // 2), int(floor_y - 170 - glow.height // 2)))
    d = ImageDraw.Draw(layer)
    # Tiered stone pedestal
    d.rounded_rectangle([cx - 95, floor_y - 42, cx + 95, floor_y], radius=8, fill=(48, 36, 30, 255), outline=GOLD_BRIGHT, width=3)
    d.rounded_rectangle([cx - 72, floor_y - 84, cx + 72, floor_y - 42], radius=8, fill=(58, 44, 36, 255), outline=GOLD_BRIGHT, width=3)
    # Sacred cylindrical Lingam
    d.rounded_rectangle([cx - 42, floor_y - 220, cx + 42, floor_y - 80], radius=38, fill=(38, 34, 44, 255), outline=GOLD_BRIGHT, width=4)
    # Tripundra (3 white sacred ash lines + vermilion dot)
    for ty in (floor_y - 172, floor_y - 158, floor_y - 144):
        d.line([(cx - 24, ty), (cx + 24, ty)], fill=CREAM, width=4)
    d.ellipse([cx - 6, floor_y - 164, cx + 6, floor_y - 152], fill=VERMILION_BRIGHT)
    # Bilva leaf & garland on top
    d.ellipse([cx - 18, floor_y - 232, cx, floor_y - 216], fill=MINT, outline=INK)
    d.ellipse([cx, floor_y - 232, cx + 18, floor_y - 216], fill=MINT, outline=INK)


def _draw_markandeya_puppet(
    layer: Image.Image,
    cx: float,
    floor_y: float,
    t: float,
    pose: str = "pray",  # pray | embrace | blessed
    speaking: bool = False,
    glow: Image.Image | None = None,
    facing: int = 1,
) -> None:
    """Draw young sage Markandeya with rudraksha beads, topknot (shikha), and saffron dhoti."""
    bob = math.sin(t * (3.6 if speaking else 2.2)) * 4
    if glow is not None:
        layer.alpha_composite(glow, (int(cx - glow.width // 2), int(floor_y - 290 - glow.height // 2)))
    d = ImageDraw.Draw(layer)
    base_y = floor_y + bob
    _draw_capsule(layer, (cx - 18, base_y - 115), (cx - 22, base_y - 12), 20, (*GOLD, 255))
    _draw_capsule(layer, (cx + 18, base_y - 115), (cx + 22, base_y - 12), 20, (*GOLD, 255))
    d.polygon([(cx - 42, base_y - 198), (cx + 42, base_y - 198), (cx + 50, base_y - 90), (cx - 50, base_y - 90)], fill=(232, 118, 34, 255), outline=INK, width=3)
    d.polygon([(cx - 42, base_y - 315), (cx + 42, base_y - 315), (cx + 34, base_y - 198), (cx - 34, base_y - 198)], fill=(*GOLD_BRIGHT, 255), outline=INK, width=3)
    # Rudraksha mala
    d.arc([cx - 26, base_y - 318, cx + 26, base_y - 270], start=0, end=180, fill=(110, 52, 24, 255), width=6)
    hx, hy = cx, base_y - 364
    d.ellipse([hx - 32, hy - 34, hx + 32, hy + 32], fill=(*GOLD_BRIGHT, 255), outline=INK, width=4)
    d.polygon([(hx + 28 * facing, hy - 6), (hx + 42 * facing, hy + 6), (hx + 28 * facing, hy + 14)], fill=(*GOLD_BRIGHT, 255), outline=INK)
    d.ellipse([hx + 12 * facing - 6, hy - 12, hx + 12 * facing + 6, hy - 2], fill=CREAM, outline=INK, width=2)
    d.ellipse([hx + 14 * facing - 3, hy - 9, hx + 14 * facing + 3, hy - 5], fill=INK)
    # Sage topknot (jata/shikha)
    d.ellipse([hx - 14, hy - 48, hx + 14, hy - 26], fill=INK)
    d.line([(hx - 12, hy - 46), (hx - 28, hy - 60)], fill=INK, width=5)
    sh_y = base_y - 295
    for side in (-1, 1):
        sh = (cx + side * 34, sh_y)
        if pose == "embrace":
            hd = (cx + 68 * facing, sh_y + 18)
        elif pose == "blessed":
            hd = (cx + side * 44, sh_y - 28)
        else:
            hd = (cx + 22 * facing, sh_y + 12)
        el = ((sh[0] + hd[0]) * 0.5 + side * 12, (sh[1] + hd[1]) * 0.5 + 16)
        _draw_capsule(layer, sh, el, 16, (*GOLD, 255))
        _draw_capsule(layer, el, hd, 14, (*GOLD, 255))


def _draw_yama_puppet(
    layer: Image.Image,
    cx: float,
    floor_y: float,
    t: float,
    cast_noose: bool = False,
    speaking: bool = False,
    glow: Image.Image | None = None,
    facing: int = -1,
) -> None:
    """Draw Lord Yama (God of Death) with horned crown, mace, and glowing Yama-Pasha noose."""
    bob = math.sin(t * 3.0) * 6
    base_y = floor_y + bob
    if glow is not None:
        layer.alpha_composite(glow, (int(cx - glow.width // 2), int(base_y - 380 - glow.height // 2)))
    d = ImageDraw.Draw(layer)
    _draw_capsule(layer, (cx - 32, base_y - 160), (cx - 42, base_y - 20), 32, (62, 54, 72, 255))
    _draw_capsule(layer, (cx + 32, base_y - 160), (cx + 42, base_y - 20), 32, (62, 54, 72, 255))
    d.polygon([(cx - 66, base_y - 265), (cx + 66, base_y - 265), (cx + 78, base_y - 122), (cx - 78, base_y - 122)], fill=(92, 24, 34, 255), outline=GOLD_BRIGHT, width=3)
    d.polygon([(cx - 72, base_y - 432), (cx + 72, base_y - 432), (cx + 52, base_y - 270), (cx - 52, base_y - 270)], fill=(54, 48, 66, 255), outline=GOLD_BRIGHT, width=3)
    hx, hy = cx, base_y - 492
    d.ellipse([hx - 48, hy - 48, hx + 48, hy + 48], fill=(74, 66, 86, 255), outline=INK, width=4)
    for es in (-1, 1):
        d.ellipse([hx + es * 18 - 8, hy - 14, hx + es * 18 + 8, hy - 2], fill=VERMILION_BRIGHT, outline=INK)
        d.ellipse([hx + es * 18 - 3, hy - 10, hx + es * 18 + 3, hy - 6], fill=INK)
    # Horned Yama crown
    d.polygon([(hx - 34, hy - 36), (hx - 62, hy - 84), (hx - 16, hy - 44)], fill=GOLD_BRIGHT, outline=INK)
    d.polygon([(hx + 34, hy - 36), (hx + 62, hy - 84), (hx + 16, hy - 44)], fill=GOLD_BRIGHT, outline=INK)
    _draw_crown(d, hx, hy - 94, scale=0.92)
    # Arm casting golden Yama-Pasha noose rope
    sh = (cx + 58 * facing, base_y - 410)
    hd = (cx + 125 * facing, base_y - 360 + (math.sin(t * 6) * 14 if cast_noose else 0))
    el = ((sh[0] + hd[0]) * 0.5, (sh[1] + hd[1]) * 0.5 + 22)
    _draw_capsule(layer, sh, el, 26, (74, 66, 86, 255))
    _draw_capsule(layer, el, hd, 22, (74, 66, 86, 255))
    if cast_noose:
        nx = hd[0] + 145 * facing
        ny = hd[1] + 55
        d.line([hd, (nx, ny)], fill=GOLD_BRIGHT, width=6)
        d.ellipse([nx - 34, ny - 24, nx + 34, ny + 24], outline=GOLD_BRIGHT, width=7)


def _draw_sita_puppet(
    layer: Image.Image,
    cx: float,
    floor_y: float,
    t: float,
    hold_garland: bool = False,
    praying: bool = False,
    speaking: bool = False,
    glow: Image.Image | None = None,
    facing: int = -1,  # -1 faces left, +1 faces right
) -> None:
    """Draw detailed Goddess Sita Tholu Bommalata puppet (facial profile, braid, jewelry, both arms)."""
    bob = math.sin(t * (3.2 if speaking else 2.2)) * 5
    if glow is not None:
        layer.alpha_composite(glow, (int(cx - 190), int(floor_y - 470 + bob)))
    d = ImageDraw.Draw(layer)
    hy = floor_y - 225 + bob
    sh_y = hy - 145
    hd_y = sh_y - 58 - (4 * abs(math.sin(t * 7.0)) if speaking else 0)

    # Feet + golden anklets
    for fx in (cx - 24, cx + 24):
        d.ellipse([fx - 18, floor_y - 20, fx + 22, floor_y], fill=(*OCHRE, 255), outline=INK, width=3)
        d.line([(fx - 12, floor_y - 22), (fx + 12, floor_y - 22)], fill=GOLD_BRIGHT, width=4)

    # Crimson & gold pleated bridal sari skirt
    d.polygon([(cx - 42, hy), (cx + 42, hy), (cx + 72, floor_y - 12), (cx - 72, floor_y - 12)], fill=(*VERMILION_BRIGHT, 255), outline=INK, width=3)
    for px in (-28, 0, 28):
        d.line([(cx + px * 0.5, hy + 8), (cx + px * 1.4, floor_y - 14)], fill=GOLD_BRIGHT, width=3)
    d.line([(cx - 62, floor_y - 34), (cx + 62, floor_y - 34)], fill=GOLD_BRIGHT, width=6)
    # Golden kamarbandh belt
    d.rounded_rectangle([cx - 46, hy - 12, cx + 46, hy + 10], radius=6, fill=GOLD_BRIGHT, outline=INK, width=3)

    # Torso + draped sari pallu + golden necklace
    d.polygon([(cx - 46, sh_y), (cx + 46, sh_y), (cx + 38, hy - 10), (cx - 38, hy - 10)], fill=(*VERMILION, 255), outline=INK, width=3)
    d.line([(cx - 36 * facing, sh_y + 4), (cx + 36 * facing, hy - 12)], fill=GOLD_BRIGHT, width=7)
    d.arc([cx - 26, sh_y - 4, cx + 26, sh_y + 32], start=0, end=180, fill=GOLD_BRIGHT, width=5)

    # Back arm (subtle darker gold)
    b_el = (cx - 26 * facing, sh_y + 44)
    b_hd = (cx + 22 * facing, sh_y + 18) if praying else (cx + 12 * facing, sh_y + 72)
    _draw_capsule(layer, (cx - 24 * facing, sh_y + 12), b_el, 15, (*OCHRE, 255))
    _draw_capsule(layer, b_el, b_hd, 13, (*OCHRE, 255))

    # Jasmine-adorned braid down the back
    bx, by = cx - 22 * facing, hd_y + 10
    for bi in range(5):
        nx, ny = bx - facing * (6 + bi * 2), by + 28
        d.line([(bx, by), (nx, ny)], fill=INK, width=10)
        d.ellipse([nx - 5, ny - 5, nx + 5, ny + 5], fill=CREAM, outline=INK)
        bx, by = nx, ny

    # Detailed side-profile head (nose, almond eye, bindi, jhumka earring, crown)
    d.ellipse([cx - 34, hd_y - 34, cx + 34, hd_y + 34], fill=(*GOLD_BRIGHT, 255), outline=INK, width=4)
    d.polygon([(cx + 30 * facing, hd_y - 6), (cx + 46 * facing, hd_y + 8), (cx + 28 * facing, hd_y + 16)], fill=(*GOLD_BRIGHT, 255), outline=INK)
    ex = cx + 16 * facing
    d.ellipse([ex - 8, hd_y - 14, ex + 8, hd_y - 2], fill=CREAM, outline=INK, width=2)
    d.ellipse([ex - 3 + 2 * facing, hd_y - 11, ex + 3 + 2 * facing, hd_y - 5], fill=INK)
    d.ellipse([cx + 24 * facing - 4, hd_y - 20, cx + 24 * facing + 4, hd_y - 12], fill=VERMILION_BRIGHT)
    # Golden jhumka earring
    d.ellipse([cx - 12 * facing - 9, hd_y + 6, cx - 12 * facing + 9, hd_y + 24], fill=GOLD_BRIGHT, outline=INK, width=2)
    if speaking:
        d.line([(cx + 16 * facing, hd_y + 16), (cx + 28 * facing, hd_y + 18 + abs(math.sin(t * 12)) * 4)], fill=INK, width=3)
    _draw_crown(d, cx, hd_y - 72, scale=0.76)

    # Front arm + bangles + optional varmala or namaste
    if praying:
        f_el = (cx + 12 * facing, sh_y + 46)
        f_hd = (cx + 32 * facing, sh_y + 14)
    elif hold_garland:
        f_el = (cx + 38 * facing, sh_y + 32)
        f_hd = (cx + 76 * facing, sh_y + 6 + math.sin(t * 3.0) * 5)
    else:
        sw = math.sin(t * 3.6) * 8 if speaking else math.sin(t * 2.0) * 4
        f_el = (cx + 32 * facing, sh_y + 40)
        f_hd = (cx + 62 * facing, sh_y + 18 + sw)
    _draw_capsule(layer, (cx + 22 * facing, sh_y + 12), f_el, 16, (*GOLD, 255))
    _draw_capsule(layer, f_el, f_hd, 14, (*GOLD, 255))
    d.ellipse([f_hd[0] - 8, f_hd[1] - 8, f_hd[0] + 8, f_hd[1] + 8], fill=VERMILION_BRIGHT, outline=INK, width=2)

    if hold_garland:
        gx, gy = f_hd[0] + 16 * facing, f_hd[1] + 10
        d.ellipse([gx - 28, gy - 36, gx + 28, gy + 36], outline=(*GOLD_BRIGHT, 255), width=7)
        for a_deg in range(0, 360, 45):
            fx = gx + math.cos(math.radians(a_deg)) * 28
            fy = gy + math.sin(math.radians(a_deg)) * 36
            d.ellipse([fx - 5, fy - 5, fx + 5, fy + 5], fill=(*VERMILION_BRIGHT, 255))


def _build_gauri_temple_bg(width: int, height: int) -> Image.Image:
    """Moonlit Gauri temple garden backdrop for Sita's prayer (unique non-darbar stage)."""
    img = Image.new("RGBA", (width, height), (12, 16, 26, 255))
    d = ImageDraw.Draw(img)
    for y in range(height):
        t = y / height
        d.line([(0, y), (width, y)], fill=(int(14 + 14 * t), int(20 + 22 * t), int(34 + 26 * t), 255))
    # Temple shikhara silhouette + glowing doorway
    d.polygon([(width // 2 - 220, 1400), (width // 2, 420), (width // 2 + 220, 1400)], fill=(28, 22, 18, 255), outline=GOLD_DIM)
    d.rounded_rectangle([width // 2 - 120, 820, width // 2 + 120, 1400], radius=90, fill=(44, 30, 18, 255), outline=GOLD_BRIGHT, width=4)
    # Hanging jasmine garlands
    for gx in (180, 320, 760, 900):
        d.line([(gx, 360), (gx, 580)], fill=CREAM, width=4)
        for gy in range(400, 580, 34):
            d.ellipse([gx - 7, gy - 7, gx + 7, gy + 7], fill=CREAM, outline=GOLD_DIM)
    # Lotus pond floor
    d.rectangle([0, 1400, width, height], fill=(10, 28, 34, 255))
    d.line([(0, 1400), (width, 1400)], fill=MINT, width=3)
    return img


def _draw_shiva_dhanush(layer: Image.Image, cx: float, floor_y: float, t: float, lift: float = 0.0, broken: bool = False, glow: Image.Image | None = None) -> None:
    """Draw the sacred Pinaka (Shiva Dhanush) bow on pedestal, lifted, or snapped in two."""
    d = ImageDraw.Draw(layer)
    # Ornate Mithila pedestal
    d.rounded_rectangle([cx - 110, floor_y - 44, cx + 110, floor_y], radius=8, fill=(58, 36, 22, 255), outline=GOLD_BRIGHT, width=3)
    by = floor_y - 54 - lift * 210
    if glow is not None:
        layer.alpha_composite(glow, (int(cx - 190), int(by - 220)))
    if not broken:
        # Intact glowing curved bow
        pts = [
            (cx - 160, by - 130),
            (cx - 90, by - 170),
            (cx, by - 182),
            (cx + 90, by - 170),
            (cx + 160, by - 130),
        ]
        d.line(pts, fill=(*GOLD_BRIGHT, 255), width=16)
        d.line(pts, fill=(*CREAM, 255), width=5)
        d.line([(cx - 154, by - 130), (cx + 154, by - 130)], fill=(*MINT, 220), width=4)
    else:
        # Snapped in two halves flying apart with golden-cyan energy flash!
        l_pts = [(cx - 185, by - 85), (cx - 115, by - 145), (cx - 24, by - 165)]
        r_pts = [(cx + 24, by - 165), (cx + 115, by - 145), (cx + 185, by - 85)]
        d.line(l_pts, fill=(*GOLD_BRIGHT, 255), width=16)
        d.line(r_pts, fill=(*GOLD_BRIGHT, 255), width=16)
        d.line(l_pts, fill=(*CREAM, 255), width=5)
        d.line(r_pts, fill=(*CREAM, 255), width=5)
        # Crack lightning burst at center
        bolt = [(cx, by - 250), (cx - 18, by - 195), (cx + 14, by - 155), (cx - 8, by - 105)]
        d.line(bolt, fill=(*MINT, 255), width=10)
        d.line(bolt, fill=(*CREAM, 255), width=3)


def _build_darbar_bg(width: int, height: int) -> Image.Image:
    img = Image.new("RGBA", (width, height), (*BG_DARK, 255))
    draw = ImageDraw.Draw(img)
    for y in range(height):
        t = y / height
        draw.line([(0, y), (width, y)], fill=(int(18 + 38 * math.sin(t * math.pi) ** 1.4), int(13 + 25 * math.sin(t * math.pi) ** 1.5), int(8 + 12 * math.sin(t * math.pi) ** 1.7), 255))
    for px in (92, width - 178):
        draw.rectangle([px, 500, px + 86, 1560], fill=(34, 24, 15, 255), outline=(*GOLD_DIM, 255), width=3)
        draw.rectangle([px - 10, 480, px + 96, 520], fill=(*GOLD_DIM, 255), outline=(*INK, 255), width=3)
        draw.ellipse([px + 13, 660, px + 73, 720], outline=(*VERMILION, 255), width=6)
        draw.ellipse([px + 13, 940, px + 73, 1000], outline=(*GOLD_DIM, 255), width=5)
    cx = width // 2
    for half_w, top_y, color in [(332, 600, (142, 46, 26, 255)), (286, 650, (*GOLD, 255)), (246, 700, (108, 36, 22, 255)), (210, 745, (62, 46, 22, 255))]:
        draw.ellipse([cx - half_w, top_y, cx + half_w, top_y + half_w * 2], fill=color, outline=(*INK, 255), width=4)
        draw.rectangle([cx - half_w, top_y + half_w, cx + half_w, 1560], fill=color, outline=(*INK, 255), width=4)
    img.alpha_composite(_make_radial_glow(560, (214, 160, 62), max_alpha=95), (cx - 280, 780))
    draw.rectangle([0, 1560, width, height], fill=(16, 11, 7, 255))
    draw.line([(0, 1560), (width, 1560)], fill=(*GOLD_DIM, 255), width=3)
    for gx in range(-200, width + 300, 160):
        draw.line([(cx + (gx - cx) * 0.45, 1560), (gx, height)], fill=(64, 46, 24, 120), width=2)
    return img


def _build_patala_bg(width: int, height: int, with_serpents: bool = False) -> Image.Image:
    img = Image.new("RGBA", (width, height), (*BG_PATALA, 255))
    draw = ImageDraw.Draw(img)
    for y in range(height):
        t = y / height
        r = int(10 + 18 * math.sin(t * math.pi))
        g = int(24 + 54 * math.sin(t * math.pi) ** 1.3)
        b = int(26 + 44 * math.sin(t * math.pi) ** 1.4)
        draw.line([(0, y), (width, y)], fill=(r, g, b, 255))
    # Stalactites framing the cavern ceiling
    peaks = [(0, 500), (95, 760), (190, 540), (290, 680), (410, 500), (540, 620), (670, 490), (790, 700), (895, 535), (990, 740), (1080, 500)]
    draw.polygon([(0, 0), *peaks, (1080, 0)], fill=(12, 16, 14, 255), outline=(*INK, 255))
    # Deep floor
    draw.rectangle([0, 1560, width, height], fill=(10, 18, 16, 255))
    draw.line([(0, 1560), (width, 1560)], fill=(*MINT, 150), width=3)
    img.alpha_composite(_make_radial_glow(740, (98, 198, 154), max_alpha=90), (width // 2 - 370, 820))

    if with_serpents:
        # Giant segmented coiled guardian serpents flanking left & right
        for side in (-1, 1):
            base_x = 115 if side == -1 else width - 115
            prev = (base_x, 1560)
            for i in range(14):
                ny = 1560 - i * 82
                nx = base_x + math.sin(i * 0.65) * 72 * side
                _draw_capsule(img, prev, (nx, ny), thickness=64 - i * 1.4, fill=(*NAGA_GREEN, 255), rivets=True)
                prev = (nx, ny)
        # Hanging glowing gems
        for gx, gy, col in [(250, 640, VERMILION_BRIGHT), (540, 540, MINT), (830, 660, GOLD_BRIGHT)]:
            draw.line([(gx, 380), (gx, gy)], fill=(100, 140, 120, 180), width=2)
            gem = [(gx, gy - 26), (gx + 18, gy), (gx, gy + 26), (gx - 18, gy)]
            draw.polygon(gem, fill=(*col, 255), outline=(*INK, 255))
    return img


def _draw_hanuman(
    layer: Image.Image,
    cx: float,
    floor_y: float,
    t: float,
    arm_raise: float,
    tail_lift: float,
    speaking: bool,
    glow: Image.Image,
    scale: float = 1.0,
    tilt_deg: float = 0.0,
) -> None:
    if speaking:
        glow = glow.copy()
    bob = math.sin(t * (4.8 if speaking else 2.2)) * (9 if speaking else 6)
    base_y = floor_y + bob
    head_nod = math.sin(t * 10.0) * 6 if speaking else math.sin(t * 1.8) * 2
    s = scale

    layer.alpha_composite(glow, (int(cx - glow.width // 2), int(base_y - 360 * s - glow.height // 2)))
    draw = ImageDraw.Draw(layer)

    # Segmented tail arching above crown
    tx, ty = cx - 44 * s, base_y - 230 * s
    base_angles = [-2.70, -2.28, -1.85, -1.42, -0.95, -0.45, 0.02]
    for i, base_a in enumerate(base_angles):
        ang = base_a + math.sin(t * (3.6 if speaking else 2.5) - i * 0.55) * 0.08 - tail_lift * 0.14 + math.radians(tilt_deg)
        seg_len = (84 - i * 4) * s
        nx, ny = tx + math.cos(ang) * seg_len, ty + math.sin(ang) * seg_len
        _draw_capsule(layer, (tx, ty), (nx, ny), thickness=(28 - i * 1.4) * s, fill=(*GOLD, 255), rivets=True)
        tx, ty = nx, ny
    draw.ellipse([tx - 15 * s, ty - 15 * s, tx + 15 * s, ty + 15 * s], fill=(*VERMILION_BRIGHT, 255), outline=(*INK, 255), width=3)

    # Legs & feet
    _draw_capsule(layer, (cx - 32 * s, base_y - 160 * s), (cx - 46 * s, base_y - 22 * s), thickness=34 * s, fill=(*GOLD, 255))
    _draw_capsule(layer, (cx + 30 * s, base_y - 160 * s), (cx + 42 * s, base_y - 22 * s), thickness=34 * s, fill=(*GOLD, 255))
    for fx in (cx - 46 * s, cx + 42 * s):
        draw.ellipse([fx - 26 * s, base_y - 28 * s, fx + 34 * s, base_y], fill=(*OCHRE, 255), outline=(*INK, 255), width=3)

    # Dhoti & belt
    draw.polygon([(cx - 64 * s, base_y - 265 * s), (cx + 64 * s, base_y - 265 * s), (cx + 78 * s, base_y - 122 * s), (cx - 78 * s, base_y - 122 * s)], fill=(*VERMILION, 255), outline=(*INK, 255))
    draw.line([(cx, base_y - 265 * s), (cx, base_y - 108 * s)], fill=(*GOLD_BRIGHT, 255), width=max(2, int(6 * s)))
    draw.rounded_rectangle([cx - 68 * s, base_y - 278 * s, cx + 68 * s, base_y - 252 * s], radius=max(2, int(8 * s)), fill=(*GOLD_BRIGHT, 255), outline=(*INK, 255), width=3)

    # Torso
    draw.polygon([(cx - 72 * s, base_y - 432 * s), (cx + 72 * s, base_y - 432 * s), (cx + 52 * s, base_y - 272 * s), (cx - 52 * s, base_y - 272 * s)], fill=(*GOLD, 255), outline=(*INK, 255))
    draw.line([(cx - 52 * s, base_y - 425 * s), (cx + 42 * s, base_y - 280 * s)], fill=(*CREAM, 230), width=max(2, int(4 * s)))

    # Back arm
    _draw_capsule(layer, (cx - 66 * s, base_y - 412 * s), (cx - 98 * s, base_y - 318 * s), thickness=28 * s, fill=(*OCHRE, 255))
    _draw_capsule(layer, (cx - 98 * s, base_y - 318 * s), (cx - 78 * s, base_y - 238 * s), thickness=24 * s, fill=(*OCHRE, 255))

    # Head with speaking nod
    hx, hy = cx + 6 * s, base_y - 500 * s + head_nod
    draw.ellipse([hx - 52 * s, hy - 54 * s, hx + 52 * s, hy + 52 * s], fill=(*GOLD, 255), outline=(*INK, 255), width=4)
    jaw_open = (abs(math.sin(t * 14.0)) * 8) if speaking else 0
    draw.ellipse([hx + 16 * s, hy - 12 * s, hx + 72 * s, hy + (42 + jaw_open) * s], fill=(*CREAM, 255), outline=(*INK, 255), width=3)
    draw.arc([hx + 34 * s, hy + 10 * s, hx + 66 * s, hy + (28 + jaw_open) * s], start=10, end=155, fill=(*INK, 255), width=3)
    draw.ellipse([hx + 14 * s, hy - 22 * s, hx + 30 * s, hy - 8 * s], fill=(*CREAM, 255), outline=(*INK, 255), width=2)
    draw.ellipse([hx + 20 * s, hy - 19 * s, hx + 27 * s, hy - 12 * s], fill=(*INK, 255))
    draw.ellipse([hx - 24 * s, hy + 8 * s, hx + 2 * s, hy + 34 * s], fill=(*GOLD_BRIGHT, 255), outline=(*INK, 255), width=3)
    _draw_crown(draw, hx - 4 * s, hy - 96 * s, scale=1.02 * s)

    # Articulated right arm + gada
    sh = (cx + 66 * s, base_y - 412 * s)
    el_ang = -0.35 - arm_raise * 0.55 + math.sin(t * (6.0 if speaking else 2.2)) * (0.14 if speaking else 0.05)
    el = (sh[0] + math.cos(el_ang) * 96 * s, sh[1] + math.sin(el_ang) * 96 * s + 44 * s)
    wr_ang = el_ang - 0.65 - arm_raise * 0.25
    wr = (el[0] + math.cos(wr_ang) * 90 * s, el[1] + math.sin(wr_ang) * 90 * s + 18 * s)
    _draw_capsule(layer, sh, el, thickness=30 * s, fill=(*GOLD, 255))
    _draw_capsule(layer, el, wr, thickness=26 * s, fill=(*GOLD, 255))

    gada_top = (wr[0] + 10 * s, wr[1] - 118 * s)
    draw.line([wr, gada_top], fill=(*GOLD_BRIGHT, 255), width=max(3, int(10 * s)))
    gx, gy = gada_top
    draw.ellipse([gx - 48 * s, gy - 48 * s, gx + 48 * s, gy + 48 * s], fill=(*GOLD_BRIGHT, 255), outline=(*INK, 255), width=4)
    for ox in (-20 * s, 0, 20 * s):
        draw.arc([gx + ox - 14 * s, gy - 44 * s, gx + ox + 14 * s, gy + 44 * s], start=0, end=360, fill=(*INK, 255), width=2)

    # Alpha-blended control rods
    rod_draw = ImageDraw.Draw(layer, "RGBA")
    rod_draw.line([wr, (wr[0] - 28 * s, floor_y + 240)], fill=(255, 240, 200, 62), width=2)
    rod_draw.line([(cx - 40 * s, base_y - 160 * s), (cx - 86 * s, floor_y + 240)], fill=(255, 240, 200, 44), width=2)


def _draw_rama(
    layer: Image.Image,
    cx: float,
    floor_y: float,
    t: float,
    arm_raise: float,
    speaking: bool,
    glow: Image.Image,
    hide_bow: bool = False,
    reach_target: tuple[float, float] | None = None,
) -> None:
    bob = math.sin(t * (4.4 if speaking else 2.0) + 1.1) * (8 if speaking else 6)
    base_y = floor_y + bob
    head_nod = math.sin(t * 9.0) * 5 if speaking else math.sin(t * 1.6) * 2
    layer.alpha_composite(glow, (int(cx - glow.width // 2), int(base_y - 360 - glow.height // 2)))
    draw = ImageDraw.Draw(layer)

    # Solar halo
    hcx, hcy = cx + 4, base_y - 498 + head_nod
    halo_r = 128
    for i in range(18):
        ang = t * 0.08 + i * (2 * math.pi / 18)
        pts = [
            (hcx + math.cos(ang - 0.14) * halo_r * 0.86, hcy + math.sin(ang - 0.14) * halo_r * 0.86),
            (hcx + math.cos(ang) * halo_r * 1.32, hcy + math.sin(ang) * halo_r * 1.32),
            (hcx + math.cos(ang + 0.14) * halo_r * 0.86, hcy + math.sin(ang + 0.14) * halo_r * 0.86),
        ]
        draw.polygon(pts, fill=(*VERMILION, 255), outline=(*INK, 255))
    draw.ellipse([hcx - halo_r, hcy - halo_r, hcx + halo_r, hcy + halo_r], fill=(42, 24, 16, 255), outline=(*GOLD_DIM, 255), width=3)

    _draw_capsule(layer, (cx - 32, base_y - 160), (cx - 44, base_y - 22), thickness=32, fill=(*JADE, 255))
    _draw_capsule(layer, (cx + 30, base_y - 160), (cx + 42, base_y - 22), thickness=32, fill=(*JADE, 255))
    for fx in (cx - 44, cx + 42):
        draw.ellipse([fx - 30, base_y - 26, fx + 26, base_y], fill=(*JADE_DEEP, 255), outline=(*INK, 255), width=3)
    draw.polygon([(cx - 64, base_y - 265), (cx + 64, base_y - 265), (cx + 76, base_y - 122), (cx - 76, base_y - 122)], fill=(*VERMILION, 255), outline=(*INK, 255))
    draw.line([(cx, base_y - 265), (cx, base_y - 110)], fill=(*GOLD_BRIGHT, 255), width=6)
    draw.rounded_rectangle([cx - 68, base_y - 278, cx + 68, base_y - 252], radius=8, fill=(*GOLD_BRIGHT, 255), outline=(*INK, 255), width=3)
    draw.polygon([(cx - 70, base_y - 432), (cx + 70, base_y - 432), (cx + 50, base_y - 272), (cx - 50, base_y - 272)], fill=(*JADE, 255), outline=(*INK, 255))
    draw.line([(cx - 48, base_y - 426), (cx + 40, base_y - 280)], fill=(*CREAM, 230), width=4)

    _draw_capsule(layer, (cx + 64, base_y - 412), (cx + 98, base_y - 318), thickness=26, fill=(*JADE_DEEP, 255))
    _draw_capsule(layer, (cx + 98, base_y - 318), (cx + 80, base_y - 238), thickness=22, fill=(*JADE_DEEP, 255))
    if not hide_bow:
        draw.arc([cx + 42, base_y - 540, cx + 148, base_y - 140], start=-70, end=70, fill=(*GOLD_BRIGHT, 255), width=10)
        draw.line([(cx + 108, base_y - 526), (cx + 108, base_y - 154)], fill=(*CREAM, 210), width=2)

    hx, hy = cx - 4, base_y - 500 + head_nod
    draw.ellipse([hx - 50, hy - 54, hx + 50, hy + 52], fill=(*JADE, 255), outline=(*INK, 255), width=4)
    draw.polygon([(hx - 44, hy - 8), (hx - 64, hy + 10), (hx - 42, hy + 20)], fill=(*JADE, 255), outline=(*INK, 255))
    draw.ellipse([hx - 30, hy - 22, hx - 14, hy - 8], fill=(*CREAM, 255), outline=(*INK, 255), width=2)
    draw.ellipse([hx - 27, hy - 19, hx - 20, hy - 12], fill=(*INK, 255))
    if speaking:
        draw.line([(hx - 34, hy + 20), (hx - 14, hy + 22 + abs(math.sin(t * 14.0)) * 5)], fill=(*INK, 255), width=3)
    draw.ellipse([hx + 8, hy + 6, hx + 32, hy + 30], fill=(*GOLD_BRIGHT, 255), outline=(*INK, 255), width=3)
    _draw_crown(draw, hx + 4, hy - 96, scale=1.02)

    sh = (cx - 64, base_y - 412)
    if reach_target is not None:
        wr = reach_target
        el = ((sh[0] + wr[0]) * 0.5 - 14, (sh[1] + wr[1]) * 0.5 + 22)
    else:
        el_ang = math.pi + 0.30 + arm_raise * 0.45 + math.sin(t * (5.5 if speaking else 2.0)) * (0.12 if speaking else 0.04)
        el = (sh[0] + math.cos(el_ang) * 94, sh[1] + math.sin(el_ang) * 94 + 34)
        wr_ang = el_ang + 0.50 - arm_raise * 0.35
        wr = (el[0] + math.cos(wr_ang) * 86, el[1] + math.sin(wr_ang) * 86 + 14)
    _draw_capsule(layer, sh, el, thickness=28, fill=(*JADE, 255))
    _draw_capsule(layer, el, wr, thickness=24, fill=(*JADE, 255))

    rod_draw = ImageDraw.Draw(layer, "RGBA")
    rod_draw.line([wr, (wr[0] + 24, floor_y + 240)], fill=(255, 240, 200, 62), width=2)
    rod_draw.line([(cx + 36, base_y - 160), (cx + 82, floor_y + 240)], fill=(255, 240, 200, 44), width=2)


def _draw_vasuki(layer: Image.Image, cx: float, floor_y: float, t: float, speaking: bool, glow: Image.Image) -> None:
    """Draw 7-hooded Naga king Vasuki rising from coiled emerald tail."""
    bob = math.sin(t * (4.2 if speaking else 1.8)) * (10 if speaking else 6)
    base_y = floor_y - 40 + bob
    layer.alpha_composite(glow, (int(cx - glow.width // 2), int(base_y - 340 - glow.height // 2)))
    draw = ImageDraw.Draw(layer)

    # 7 swaying serpent hoods behind head
    hcx, hcy = cx, base_y - 460
    for i in range(-3, 4):
        ang = math.radians(i * 21) + math.sin(t * 2.2 + i * 0.5) * 0.04
        hx = hcx + math.sin(ang) * 165
        hy = hcy - math.cos(ang) * 145
        pts = [
            (hcx + math.sin(ang - 0.14) * 28, hcy),
            (hx - 46 * math.cos(ang), hy - 46 * math.sin(ang)),
            (hx, hy - 38),
            (hx + 46 * math.cos(ang), hy + 46 * math.sin(ang)),
            (hcx + math.sin(ang + 0.14) * 28, hcy),
        ]
        draw.polygon(pts, fill=(*NAGA_GREEN, 255), outline=(*INK, 255))
        draw.ellipse([hx - 24, hy - 22, hx + 24, hy + 26], fill=(*NAGA_CREAM, 255), outline=(*INK, 255), width=2)
        draw.ellipse([hx - 6, hy - 6, hx + 6, hy + 6], fill=(*INK, 255))

    # Coiled base
    for ci, (rx, ry, oy) in enumerate([(170, 44, -20), (146, 38, -62), (118, 32, -100)]):
        draw.ellipse([cx - rx, base_y + oy - ry, cx + rx, base_y + oy + ry], fill=(*NAGA_GREEN, 255), outline=(*INK, 255), width=4)

    # Torso & speaking arms
    draw.polygon([(cx - 64, base_y - 310), (cx + 64, base_y - 310), (cx + 52, base_y - 120), (cx - 52, base_y - 120)], fill=(*NAGA_GREEN, 255), outline=(*INK, 255))
    draw.line([(cx - 46, base_y - 300), (cx + 42, base_y - 135)], fill=(*GOLD_BRIGHT, 255), width=4)
    gest = math.sin(t * 5.2) * 0.22 if speaking else 0.0
    _draw_capsule(layer, (cx - 60, base_y - 290), (cx - 110, base_y - 210 + gest * 40), thickness=26, fill=(*NAGA_GREEN, 255))
    _draw_capsule(layer, (cx + 60, base_y - 290), (cx + 112, base_y - 210 - gest * 35), thickness=26, fill=(*NAGA_GREEN, 255))

    # Head & crown
    head_y = base_y - 385 + (math.sin(t * 9.0) * 5 if speaking else 0)
    draw.ellipse([cx - 50, head_y - 52, cx + 50, head_y + 52], fill=(*NAGA_GREEN, 255), outline=(*INK, 255), width=4)
    draw.polygon([(cx - 42, head_y - 6), (cx - 62, head_y + 12), (cx - 42, head_y + 22)], fill=(*NAGA_GREEN, 255), outline=(*INK, 255))
    draw.ellipse([cx - 28, head_y - 20, cx - 12, head_y - 6], fill=(*CREAM, 255), outline=(*INK, 255), width=2)
    draw.ellipse([cx - 24, head_y - 16, cx - 18, head_y - 10], fill=(*INK, 255))
    draw.ellipse([cx + 10, head_y + 8, cx + 32, head_y + 30], fill=(*GOLD_BRIGHT, 255), outline=(*INK, 255), width=3)
    _draw_crown(draw, cx, head_y - 96, scale=0.95)


def _draw_caption(
    layer: Image.Image,
    caption: str,
    active_idx: int,
    width: int,
    y_center: int = 215,
) -> None:
    words = caption.split()
    if not words:
        return
    active_idx = min(len(words) - 1, max(0, active_idx))
    font = _load_serif_font(46, bold=True)
    draw = ImageDraw.Draw(layer)
    lines: list[list[tuple[int, str]]] = [[]]
    max_line_w = width - 140
    cur_w = 0.0
    space_w = draw.textlength("  ", font=font)
    for idx, word in enumerate(words):
        ww = draw.textlength(word, font=font)
        if lines[-1] and (cur_w + space_w + ww > max_line_w):
            lines.append([])
            cur_w = 0.0
        lines[-1].append((idx, word))
        cur_w += ww + (space_w if len(lines[-1]) > 1 else 0.0)
    line_h = 66
    sy = y_center - (len(lines) - 1) * line_h // 2
    for row_i, row in enumerate(lines):
        widths = [draw.textlength(w, font=font) for _, w in row]
        x = (width - (sum(widths) + space_w * max(0, len(row) - 1))) / 2.0
        y = sy + row_i * line_h
        for (idx, word), ww in zip(row, widths):
            color = (*MINT, 255) if idx == active_idx else (*CREAM, 248)
            draw.text((x + 3, y + 3), word, fill=(0, 0, 0, 220), font=font)
            draw.text((x, y), word, fill=color, font=font)
            x += ww + space_w


def _build_ambient_tanpura_wav(path: Path, duration_sec: float, sample_rate: int = 48000) -> Path:
    total = max(1, int(duration_sec * sample_rate))
    fade = min(int(0.8 * sample_rate), total // 4)
    with wave.open(str(path), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sample_rate)
        frames = bytearray()
        for i in range(total):
            env = 1.0
            if i < fade:
                env = i / max(1, fade)
            elif i > total - fade:
                env = (total - i) / max(1, fade)
            t = i / sample_rate
            s = 0.05 * env * (
                0.60 * math.sin(2 * math.pi * 130.81 * t)
                + 0.30 * math.sin(2 * math.pi * 196.00 * t)
                + 0.10 * math.sin(2 * math.pi * 261.63 * t)
            )
            frames += struct.pack("<h", int(max(-1.0, min(1.0, s)) * 32767))
        wf.writeframes(frames)
    return path


def render_shadow_puppet_demo(
    output_mp4: Path,
    duration_sec: float = 0.0,  # Ignored when auto-timed to spoken dialogue
    fps: int = 30,
    width: int = 1080,
    height: int = 1920,
    ffmpeg_bin: str = "ffmpeg",
    scenes: list[ActedScene] | None = None,
    progress_path: Path | None = None,
) -> Path:
    """Render a multi-scene, fully voiced, dialogue-acted 9:16 shadow-puppet episode."""
    active_scenes = scenes if scenes is not None else DEFAULT_ACTED_SCENES
    started_at = time.time()
    ffmpeg = shutil.which(ffmpeg_bin) or ffmpeg_bin
    if not Path(ffmpeg).is_file() and not shutil.which(ffmpeg):
        raise RuntimeError(f"FFmpeg not found: {ffmpeg_bin}")

    tmp_dir = output_mp4.parent / "_tmp_shadow"
    tmp_dir.mkdir(parents=True, exist_ok=True)
    output_mp4.parent.mkdir(parents=True, exist_ok=True)

    # 1. Synthesize natural slow Hindi narration & character voices via edge-tts
    ffprobe_bin = "ffprobe" if shutil.which("ffprobe") else str(Path(ffmpeg).with_name("ffprobe.exe"))
    scene_timings: list[tuple[ActedScene, float, float, Path, float, list[WordTiming]]] = []
    cursor = 0.0
    total_scenes = max(1, len(active_scenes))
    import os
    env_backend = os.getenv("STUDIO_TTS_BACKEND", "").strip().lower()
    _crt_fn = None
    try:
        import sys as _sys
        _mon_dir = Path(__file__).resolve().parents[5] / "shared" / "monitor"
        if _mon_dir.is_dir() and str(_mon_dir) not in _sys.path:
            _sys.path.insert(0, str(_mon_dir))
        from status import set_status as _crt_fn
    except Exception:
        _crt_fn = None

    def _crt(**kw: object) -> None:
        if _crt_fn is not None:
            try:
                _crt_fn(flow="p2d", started_at=started_at, **kw)
            except Exception:
                pass

    for idx_sc, sc in enumerate(active_scenes, start=1):
        backend = env_backend or (sc.tts_backend or "edge_hindi").strip().lower()
        if progress_path:
            update_job_progress(
                progress_path,
                tool="Indic Parler-TTS (Local GPU)" if backend == "indic_parler" else "edge-tts (Hindi Neural)",
                task=f"Synthesizing voice {idx_sc}/{total_scenes}: {sc.speaker} [{sc.emotion}]",
                progress=0.15 * ((idx_sc - 1) / total_scenes),
                started_at=started_at,
            )
        _crt(
            state="running",
            tool="Free Neural Voice",
            task=f"Synthesizing scene {idx_sc}/{total_scenes}: {sc.speaker} [{sc.emotion}]",
            percent=8.0 + 18.0 * ((idx_sc - 1) / total_scenes),
            active_nodes=["edgetts", "venv"],
            done_nodes=["runps1", "resolve"],
            detail=f"VOICE {idx_sc}/{total_scenes}",
        )
        if backend == "indic_parler":
            raw_aud = tmp_dir / f"{sc.scene_id}_raw.wav"
            dur, word_timings = synthesize_hindi_parler(
                text=sc.spoken_text,
                output_wav=raw_aud,
                speaker=sc.speaker,
                emotion=sc.emotion,
                ffprobe_bin=ffprobe_bin,
            )
        else:
            raw_aud = tmp_dir / f"{sc.scene_id}_raw.mp3"
            eff_rate, eff_pitch, _, _ = apply_emotion_prosody(sc.voice_rate, sc.voice_pitch, sc.voice_eq, sc.emotion)
            dur, word_timings = synthesize_hindi_edge(
                text=sc.spoken_text,
                output_mp3=raw_aud,
                voice=sc.voice_name,
                rate=eff_rate,
                pitch=eff_pitch,
                ffprobe_bin=ffprobe_bin,
            )
        scene_len = max(4.2, sc.pad_before + dur + sc.pad_after)
        scene_timings.append((sc, cursor, cursor + scene_len, raw_aud, dur, word_timings))
        cursor += scene_len
    total_dur = cursor

    # 2. Mix spoken Hindi tracks + warm tanpura ambient bed + procedural SFX to a normalized WAV
    _crt(
        state="running",
        tool="Voice & SFX Prep",
        task="Mixing tanpura ambient bed & temple SFX",
        percent=29.0,
        active_nodes=["p2d_shim", "audioio", "core"],
        done_nodes=["runps1", "resolve", "edgetts", "venv"],
        detail="48 kHz MIX",
    )
    bgm_wav = _build_ambient_tanpura_wav(tmp_dir / "tanpura.wav", total_dur + 0.5)
    sfx_bell = write_temple_bell_wav(tmp_dir / "sfx_bell.wav")
    sfx_ring = write_ring_clink_wav(tmp_dir / "sfx_ring.wav")
    sfx_crack = write_earth_crack_wav(tmp_dir / "sfx_crack.wav")
    sfx_whoosh = write_leap_whoosh_wav(tmp_dir / "sfx_whoosh.wav")
    sfx_cavern = write_cavern_shimmer_wav(tmp_dir / "sfx_cavern.wav")
    sfx_hook = write_hook_impact_wav(tmp_dir / "sfx_hook.wav")

    mixed_wav = tmp_dir / "mixed.wav"
    ff_inputs = ["-i", str(bgm_wav)]
    filter_parts = ["[0:a]volume=0.34[bgm]"]
    mix_labels = ["[bgm]"]
    in_idx = 1

    # Voice tracks with per-character studio EQ, emotion prosody & reverb
    for sc, start, _, aud_p, _, _ in scene_timings:
        ff_inputs.extend(["-i", str(aud_p)])
        delay_ms = int(round((start + sc.pad_before) * 1000))
        _, _, eff_eq, eff_vol = apply_emotion_prosody(sc.voice_rate, sc.voice_pitch, sc.voice_eq, sc.emotion)
        filter_parts.append(f"[{in_idx}:a]aresample=48000,{eff_eq},volume={eff_vol:.2f},adelay={delay_ms}|{delay_ms}[a{in_idx}]")
        mix_labels.append(f"[a{in_idx}]")
        in_idx += 1

    # Stage-synced SFX cues (auto-matched by stage type so any episode.json gets rich audio!)
    sfx_cues: list[tuple[Path, float, float]] = []
    for sc, start, _, _, _, _ in scene_timings:
        cue = sc.sfx
        if not cue:
            if sc.stage == "darbar":
                cue = "bell"
            elif sc.stage == "crack_fall":
                cue = "ring_crack"
            elif sc.stage == "patala_leap":
                cue = "whoosh"
            elif sc.stage in ("patala_vasuki", "ocean_vishnu", "ocean_plan", "ocean_dark"):
                cue = "cavern"
        if cue == "bell":
            sfx_cues.append((sfx_bell, start + 0.15, 0.42))
        elif cue == "ring_crack":
            sfx_cues.append((sfx_ring, start + 0.65, 0.55))
            sfx_cues.append((sfx_crack, start + 1.35, 0.55))
        elif cue == "whoosh":
            sfx_cues.append((sfx_whoosh, start + 0.25, 0.58))
        elif cue == "cavern":
            sfx_cues.append((sfx_cavern, start + 0.10, 0.44))
        elif cue == "hook_impact":
            sfx_cues.append((sfx_hook, start + 0.02, 0.85))
    for sfx_path, cue_sec, vol in sfx_cues:
        ff_inputs.extend(["-i", str(sfx_path)])
        delay_ms = int(round(max(0.0, cue_sec) * 1000))
        filter_parts.append(f"[{in_idx}:a]aresample=48000,volume={vol:.2f},adelay={delay_ms}|{delay_ms}[a{in_idx}]")
        mix_labels.append(f"[a{in_idx}]")
        in_idx += 1

    filter_parts.append(
        f"{''.join(mix_labels)}amix=inputs={len(mix_labels)}:duration=longest:dropout_transition=0,"
        "loudnorm=I=-14:TP=-1.5:LRA=11[aout]"
    )
    res_mix = subprocess.run(
        [ffmpeg, "-y", "-hide_banner", "-loglevel", "error", *ff_inputs, "-filter_complex", ";".join(filter_parts), "-map", "[aout]", "-ar", "48000", "-ac", "2", str(mixed_wav)],
        capture_output=True, text=True,
    )
    if res_mix.returncode != 0:
        raise RuntimeError(f"Audio mix failed: {res_mix.stderr.strip()[-400:]}")

    # 3. Pre-render stage backgrounds & glow sprites
    bg_darbar = _build_darbar_bg(width, height)
    bg_gauri = _build_gauri_temple_bg(width, height)
    bg_patala = _build_patala_bg(width, height, with_serpents=False)
    bg_vasuki = _build_patala_bg(width, height, with_serpents=True)
    bg_ocean = _build_ocean_bg(width, height)
    bg_mandara = _build_mandara_bg(width, height)
    bg_storm = _build_storm_asura_bg(width, height)
    bg_amrita = _build_amrita_vision_bg(width, height)
    bg_kailash = _build_kailash_bg(width, height)
    bg_halahala = _build_halahala_bg(width, height)
    glow_gold = _make_radial_glow(640, GOLD, max_alpha=125)
    glow_gold_hi = _make_radial_glow(700, GOLD_BRIGHT, max_alpha=165)
    glow_jade = _make_radial_glow(640, JADE_BRIGHT, max_alpha=115)
    glow_jade_hi = _make_radial_glow(700, MINT, max_alpha=160)
    glow_crimson = _make_radial_glow(660, VERMILION_BRIGHT, max_alpha=115)
    glow_cosmic = _make_radial_glow(780, (124, 178, 224), max_alpha=115)
    lamp_glow = _make_radial_glow(290, FLAME_ORANGE, max_alpha=115)
    ring_glow = _make_radial_glow(140, GOLD_BRIGHT, max_alpha=165)

    rng = random.Random(42)
    dust = [(rng.uniform(80, width - 80), rng.uniform(220, 1600), rng.uniform(14, 34), rng.uniform(2.0, 4.5), rng.uniform(0, 6.28)) for _ in range(36)]
    total_frames = int(round(total_dur * fps))
    floor_y = 1560

    cmd = [
        ffmpeg, "-y", "-hide_banner", "-loglevel", "error",
        "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{width}x{height}", "-r", str(fps), "-i", "-",
        "-i", str(mixed_wav),
        "-c:v", "libx264", "-crf", "18", "-preset", "medium", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "2",
        "-movflags", "+faststart", "-shortest", str(output_mp4),
    ]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stderr=subprocess.PIPE)
    assert proc.stdin is not None

    try:
        for f_idx in range(total_frames):
            t = f_idx / fps
            sc, s_start, s_end, _, speech_dur, word_timings = next(
                (item for item in scene_timings if item[1] <= t < item[2]),
                scene_timings[-1],
            )
            lt = t - s_start
            lp = lt / max(0.01, s_end - s_start)

            if sc.stage in ("darbar", "crack_fall"):
                frame = bg_darbar.copy()
                draw = ImageDraw.Draw(frame)
                _draw_sun_medallion(draw, width // 2, 560, 56, rot=t * 0.14)
                sway = math.sin(t * 1.1)
                _draw_hanging_moon(draw, 865, 360, 115, sway=sway * 0.09, bg_col=BG_DARK)
                _draw_hanging_star(draw, 140, 360, 92, 16, sway=math.sin(t * 1.3 + 0.8))
                _draw_hanging_star(draw, 250, 360, 140, 21, sway=math.sin(t * 1.0 + 1.9))
                _draw_hanging_star(draw, 745, 360, 86, 15, sway=math.sin(t * 1.4 + 0.4))
                _draw_hanging_star(draw, 955, 360, 155, 18, sway=math.sin(t * 1.2 + 2.5))
                _draw_lamp(frame, 132, floor_y, t, 0.0, lamp_glow)
                _draw_lamp(frame, width - 132, floor_y, t, 2.1, lamp_glow)

                rama_spk = sc.speaker == "rama"
                han_spk = sc.speaker == "hanuman"
                _draw_hanuman(frame, 335, floor_y, t, arm_raise=0.35 if sc.stage == "darbar" else 0.72, tail_lift=0.3 if sc.stage == "darbar" else 0.8, speaking=han_spk, glow=glow_gold_hi if han_spk else glow_gold)
                _draw_rama(frame, 745, floor_y, t, arm_raise=0.30 if sc.stage == "darbar" else 0.85, speaking=rama_spk, glow=glow_jade_hi if rama_spk else glow_jade)

                if sc.stage == "crack_fall":
                    drop = min(1.0, lp * 1.45)
                    rx = 555 - 16 * math.sin(drop * math.pi)
                    ry = 1135 + (drop * drop) * 440
                    if drop < 0.96:
                        frame.alpha_composite(ring_glow, (int(rx - 70), int(ry - 70)))
                        draw.ellipse([rx - 24, ry - 16, rx + 24, ry + 16], outline=(*GOLD_BRIGHT, 255), width=7)
                    span = int(190 * min(1.0, lp * 1.5))
                    cx_f = width // 2
                    pts = [(cx_f - span, floor_y + 42), (cx_f - span * 0.55, floor_y + 58), (cx_f, floor_y + 38), (cx_f + span * 0.55, floor_y + 58), (cx_f + span, floor_y + 44)]
                    draw.line(pts, fill=(*MINT, 240), width=8)
                    draw.line(pts, fill=(*CREAM, 255), width=2)

            elif sc.stage == "patala_leap":
                frame = bg_patala.copy()
                draw = ImageDraw.Draw(frame)
                # Hanuman leaping diagonally down through the emerald mist toward the floor
                lx = 300 + lp * 240
                ly = 820 + (lp * 0.92) * 740 - math.sin(lp * math.pi) * 140
                _draw_hanuman(frame, lx, ly, t, arm_raise=1.0, tail_lift=1.1, speaking=True, glow=glow_gold_hi, scale=0.82)
                # Glowing crack above
                draw.line([(480, 480), (540, 580), (505, 670), (560, 745)], fill=(*MINT, 240), width=10)
                draw.line([(480, 480), (540, 580), (505, 670), (560, 745)], fill=(*CREAM, 255), width=3)

            elif sc.stage == "sm1_durvasa":
                frame = bg_darbar.copy()
                draw = ImageDraw.Draw(frame)
                _draw_lamp(frame, 132, floor_y, t, 0.0, lamp_glow)
                _draw_lamp(frame, width - 132, floor_y, t, 2.1, lamp_glow)
                _draw_durvasa_puppet(frame, 305, floor_y, t, speaking=(sc.speaker == "durvasa"), glow=glow_crimson)
                _draw_indra_puppet(frame, 755, floor_y, t, speaking=(sc.speaker == "indra"), glow=glow_gold)
                # Glowing discarded divine garland on floor
                gx_m = 530 + math.sin(t * 2.0) * 8
                draw.ellipse([gx_m - 48, floor_y - 36, gx_m + 48, floor_y + 6], outline=(*GOLD_BRIGHT, 255), width=8)
                for ang in range(0, 360, 45):
                    px = gx_m + math.cos(math.radians(ang)) * 46
                    py = (floor_y - 15) + math.sin(math.radians(ang)) * 20
                    draw.ellipse([px - 7, py - 7, px + 7, py + 7], fill=(*VERMILION_BRIGHT, 255))

            elif sc.stage == "ocean_dark":
                frame = bg_darbar.copy()
                draw = ImageDraw.Draw(frame)
                _draw_lamp(frame, 132, floor_y, t, 0.0, lamp_glow)
                _draw_lamp(frame, width - 132, floor_y, t, 2.1, lamp_glow)
                _draw_indra_puppet(frame, 540, floor_y, t, speaking=(sc.speaker == "indra"), glow=glow_gold_hi if sc.speaker == "indra" else glow_gold)
                _draw_indraloka_fading(frame, width, height, t, lp)

            elif sc.stage == "ocean_storm":
                frame = bg_storm.copy()
                draw = ImageDraw.Draw(frame)
                _draw_indra_puppet(frame, 360 + lp * 20, floor_y, t, speaking=(sc.speaker == "indra"), glow=glow_gold)

            elif sc.stage == "ocean_vishnu":
                frame = bg_ocean.copy()
                draw = ImageDraw.Draw(frame)
                _draw_hanging_star(draw, 165, 360, 100, 16, sway=math.sin(t * 1.2 + 0.5))
                _draw_hanging_star(draw, 915, 360, 118, 18, sway=math.sin(t * 1.1 + 1.7))
                _draw_vishnu_figure(frame, 540, floor_y, t, speaking=(sc.speaker == "vishnu"), glow=glow_cosmic)

            elif sc.stage == "ocean_amrita":
                frame = bg_amrita.copy()
                draw = ImageDraw.Draw(frame)
                # Alive rotating golden sun halo behind the Amrita Kalash
                _draw_sun_medallion(draw, width // 2, 1090, 80 + 8 * math.sin(t * 3.0), rot=t * 0.45)
                _draw_hanging_star(draw, 180, 360, 96, 17, sway=math.sin(t * 1.4))
                _draw_hanging_star(draw, 900, 360, 112, 19, sway=math.sin(t * 1.2 + 1.6))

            elif sc.stage == "sm2_asura_deal":
                frame = bg_storm.copy()
                draw = ImageDraw.Draw(frame)
                _draw_indra_puppet(frame, 290, floor_y, t, speaking=(sc.speaker == "indra"), glow=glow_gold)
                _draw_asura_puppet(frame, 770, floor_y, t, pull=0.0, speaking=(sc.speaker == "asura"), glow=glow_crimson)

            elif sc.stage == "sm2_vasuki_ocean":
                frame = bg_ocean.copy()
                draw = ImageDraw.Draw(frame)
                _draw_hanging_star(draw, 165, 360, 96, 16, sway=math.sin(t * 1.2 + 0.4))
                _draw_hanging_star(draw, 915, 360, 112, 18, sway=math.sin(t * 1.1 + 1.5))
                # Reuse ONLY the Vasuki character rig inside the Samudra Manthan ocean backdrop (no Hanuman/Patala!)
                _draw_vasuki(frame, 540, floor_y + 20, t, speaking=(sc.speaker == "vasuki"), glow=glow_jade_hi)
                _draw_indra_puppet(frame, 185, floor_y, t, speaking=False, glow=glow_gold)
                _draw_asura_puppet(frame, 895, floor_y, t, pull=0.0, speaking=False, glow=glow_crimson)

            elif sc.stage == "sm2_tug":
                frame = bg_mandara.copy()
                draw = ImageDraw.Draw(frame)
                tug = math.sin(t * 2.8)
                # Churning rope tension linking Indra (left) -> Mandara -> Asura (right)
                draw.line([(255, 1185), (540, 1120 + tug * 12), (825, 1185)], fill=(*GOLD, 255), width=18)
                draw.line([(255, 1185), (540, 1120 + tug * 12), (825, 1185)], fill=(*INK, 255), width=3)
                _draw_indra_puppet(frame, 235 - tug * 24, floor_y, t, speaking=(sc.speaker == "indra"), glow=glow_gold)
                _draw_asura_puppet(frame, 845 - tug * 24, floor_y, t, pull=tug, speaking=(sc.speaker == "asura"), glow=glow_crimson)
                _draw_sun_medallion(draw, width // 2, 540, 62 + 6 * math.sin(t * 3.0), rot=t * 0.45)

            elif sc.stage == "sm2_sink":
                frame = bg_ocean.copy()
                draw = ImageDraw.Draw(frame)
                sink_y = int(lp * 180)
                mtn_sink = [(540 - 260, 1480 + sink_y), (540, 740 + sink_y), (540 + 260, 1480 + sink_y)]
                draw.polygon(mtn_sink, fill=(38, 28, 20, 255), outline=(*GOLD_BRIGHT, 255))
                draw.line([(540, 750 + sink_y), (540, 1480 + sink_y)], fill=(*GOLD_DIM, 255), width=4)
                for fx in range(250, 860, 64):
                    draw.ellipse([fx - 34, 1502, fx + 34, 1542], fill=(224, 214, 186, 220))

            elif sc.stage == "sm3_halahala_smoke":
                frame = bg_halahala.copy()
                draw = ImageDraw.Draw(frame)
                _draw_indra_puppet(frame, 235, floor_y, t, speaking=(sc.speaker == "indra"), glow=glow_jade)
                _draw_asura_puppet(frame, 845, floor_y, t, pull=0.0, speaking=(sc.speaker == "asura"), glow=glow_crimson)
                # Pulsing emerald poison skull/vapor orb rising center
                pr = 58 + 12 * math.sin(t * 4.2)
                draw.ellipse([540 - pr, 1080 - pr, 540 + pr, 1080 + pr], fill=(*MINT, 190), outline=(*CREAM, 255), width=4)

            elif sc.stage == "sm3_kailash":
                frame = bg_kailash.copy()
                draw = ImageDraw.Draw(frame)
                _draw_hanging_moon(draw, 865, 360, 110, sway=math.sin(t * 1.1) * 0.08, bg_col=(20, 30, 56))
                _draw_hanging_star(draw, 165, 360, 96, 16, sway=math.sin(t * 1.2 + 0.5))
                _draw_shiva_puppet(frame, 360, floor_y, t, speaking=(sc.speaker == "shiva"), neelkanth=False, glow=glow_cosmic)
                _draw_parvati_puppet(frame, 720, floor_y, t, reach=False, speaking=(sc.speaker == "parvati"), glow=glow_gold)

            elif sc.stage == "sm3_neelkanth":
                frame = bg_kailash.copy()
                draw = ImageDraw.Draw(frame)
                _draw_sun_medallion(draw, width // 2, 540, 62 + 6 * math.sin(t * 2.5), rot=t * 0.24)
                _draw_shiva_puppet(frame, 420, floor_y, t, speaking=(sc.speaker == "shiva"), neelkanth=True, glow=glow_cosmic)
                _draw_parvati_puppet(frame, 725, floor_y, t, reach=True, speaking=(sc.speaker == "parvati"), glow=glow_gold_hi)

            elif sc.stage == "sm4_lakshmi_rise":
                frame = bg_amrita.copy()
                draw = ImageDraw.Draw(frame)
                _draw_sun_medallion(draw, width // 2, 540, 62 + 6 * math.sin(t * 2.5), rot=t * 0.25)
                _draw_lakshmi_puppet(frame, 365, floor_y, t, speaking=(sc.speaker == "lakshmi"), glow=glow_gold_hi)
                _draw_vishnu_figure(frame, 735, floor_y, t, speaking=(sc.speaker == "vishnu"), glow=glow_cosmic)

            elif sc.stage == "sm4_dhanvantari":
                frame = bg_ocean.copy()
                draw = ImageDraw.Draw(frame)
                _draw_hanging_star(draw, 165, 360, 96, 16, sway=math.sin(t * 1.2))
                _draw_hanging_star(draw, 915, 360, 110, 18, sway=math.sin(t * 1.1 + 1.4))
                _draw_dhanvantari_puppet(frame, 540, floor_y, t, hold_kalash=True, speaking=(sc.speaker == "dhanvantari"), glow=glow_gold_hi)
                _draw_indra_puppet(frame, 190, floor_y, t, speaking=False, glow=glow_gold)
                _draw_asura_puppet(frame, 890, floor_y, t, pull=0.0, speaking=False, glow=glow_crimson)

            elif sc.stage == "sm4_asura_snatch":
                frame = bg_storm.copy()
                draw = ImageDraw.Draw(frame)
                _draw_indra_puppet(frame, 270, floor_y, t, speaking=(sc.speaker == "indra"), glow=glow_gold)
                _draw_asura_puppet(frame, 750, floor_y, t, pull=0.0, speaking=(sc.speaker == "asura"), glow=glow_crimson)
                # Snatched Amrita Kalash glowing beside the Asura
                kx, ky = 605, 1185 + math.sin(t * 4.0) * 10
                draw.ellipse([kx - 36, ky - 34, kx + 36, ky + 36], fill=(*GOLD_BRIGHT, 255), outline=(*INK, 255), width=3)
                draw.ellipse([kx - 14, ky - 66, kx + 14, ky - 40], fill=(*MINT, 255), outline=(*CREAM, 255), width=2)

            elif sc.stage == "sm4_mohini_distribute":
                frame = bg_amrita.copy()
                draw = ImageDraw.Draw(frame)
                _draw_sun_medallion(draw, width // 2, 540, 62 + 6 * math.sin(t * 2.5), rot=t * 0.25)
                _draw_indra_puppet(frame, 225, floor_y, t, speaking=(sc.speaker == "indra"), glow=glow_gold)
                _draw_mohini_puppet(frame, 540, floor_y, t, speaking=(sc.speaker == "mohini"), glow=glow_gold_hi)
                _draw_asura_puppet(frame, 855, floor_y, t, pull=0.0, speaking=False, glow=glow_crimson)

            elif sc.stage == "sm2_kurma":
                frame = bg_ocean.copy()
                draw = ImageDraw.Draw(frame)
                lift = int(math.sin(lp * math.pi / 2) * 110)
                # Mountain balanced triumphantly on Kurma's golden shell
                shell_y = 1440 - lift
                mtn_top = shell_y - 680
                draw.polygon([(540 - 210, shell_y - 20), (540, mtn_top), (540 + 210, shell_y - 20)], fill=(44, 32, 22, 255), outline=(*GOLD_BRIGHT, 255))
                _draw_kurma_avatar(frame, 540, shell_y, t, glow=glow_gold_hi)
                _draw_sun_medallion(draw, width // 2, 520, 58 + 7 * math.sin(t * 2.8), rot=t * 0.28)

            elif sc.stage == "ocean_plan":
                frame = bg_mandara.copy()
                draw = ImageDraw.Draw(frame)
                _draw_sun_medallion(draw, width // 2, 540, 62 + 8 * math.sin(t * 2.8), rot=t * 0.30)
                _draw_hanging_star(draw, 180, 360, 110, 17, sway=math.sin(t * 1.3))
                _draw_hanging_star(draw, 900, 360, 110, 17, sway=math.sin(t * 1.3 + 1.5))

            elif sc.stage == "sw_hook_dhanush":
                frame = bg_ocean.copy()
                draw = ImageDraw.Draw(frame)
                _draw_sun_medallion(draw, width // 2, 520, 68 + 8 * math.sin(t * 3.5), rot=t * 0.32)
                _draw_shiva_dhanush(frame, width // 2, floor_y - 40, t, lift=0.35 + 0.06 * math.sin(t * 4.0), broken=True, glow=glow_gold_hi)

            elif sc.stage == "mithila_swayamvar":
                frame = bg_darbar.copy()
                draw = ImageDraw.Draw(frame)
                _draw_sun_medallion(draw, width // 2, 540, 58, rot=t * 0.18)
                _draw_lamp(frame, 132, floor_y, t, 0.0, lamp_glow)
                _draw_lamp(frame, width - 132, floor_y, t, 2.1, lamp_glow)
                _draw_shiva_dhanush(frame, width // 2, floor_y, t, lift=0.0, broken=False, glow=glow_gold_hi)
                _draw_sita_puppet(frame, 835, floor_y, t, hold_garland=False, speaking=(sc.speaker == "sita"), glow=glow_jade_hi if sc.speaker == "sita" else glow_jade, facing=-1)

            elif sc.stage == "janak_vow_altar":
                frame = bg_mandara.copy()
                draw = ImageDraw.Draw(frame)
                _draw_sun_medallion(draw, width // 2, 500, 64 + 6 * math.sin(t * 2.5), rot=t * 0.22)
                _draw_lamp(frame, 180, floor_y, t, 0.5, lamp_glow)
                _draw_lamp(frame, width - 180, floor_y, t, 2.6, lamp_glow)
                _draw_shiva_dhanush(frame, width // 2, floor_y - 30, t, lift=0.04 * math.sin(t * 2.0), broken=False, glow=glow_gold_hi)

            elif sc.stage == "kings_fail":
                frame = bg_darbar.copy()
                draw = ImageDraw.Draw(frame)
                _draw_sun_medallion(draw, width // 2, 540, 54, rot=t * 0.12)
                _draw_lamp(frame, 132, floor_y, t, 0.0, lamp_glow)
                _draw_lamp(frame, width - 132, floor_y, t, 2.1, lamp_glow)
                _draw_shiva_dhanush(frame, width // 2, floor_y, t, lift=0.02 * abs(math.sin(t * 7.0)), broken=False, glow=glow_crimson)
                _draw_asura_puppet(frame, 365, floor_y, t, pull=0.95, speaking=False, glow=glow_crimson)
                _draw_sita_puppet(frame, 835, floor_y, t, hold_garland=False, speaking=False, glow=glow_jade, facing=-1)

            elif sc.stage == "kings_collapse":
                frame = bg_storm.copy()
                draw = ImageDraw.Draw(frame)
                _draw_shiva_dhanush(frame, 610, floor_y, t, lift=0.0, broken=False, glow=glow_gold)
                _draw_asura_puppet(frame, 290 - lp * 60, floor_y + lp * 25, t, pull=0.25, speaking=False, glow=glow_crimson)

            elif sc.stage == "sita_temple_prayer":
                frame = bg_gauri.copy()
                draw = ImageDraw.Draw(frame)
                _draw_lamp(frame, 210, 1400, t, 0.0, lamp_glow)
                _draw_lamp(frame, width - 210, 1400, t, 1.8, lamp_glow)
                _draw_sita_puppet(frame, width // 2, 1400, t, hold_garland=False, praying=True, speaking=(sc.speaker == "sita"), glow=glow_gold_hi, facing=+1)

            elif sc.stage == "sage_blessing":
                frame = bg_darbar.copy()
                draw = ImageDraw.Draw(frame)
                _draw_sun_medallion(draw, width // 2, 540, 60, rot=t * 0.20)
                _draw_lamp(frame, 132, floor_y, t, 0.0, lamp_glow)
                _draw_lamp(frame, width - 132, floor_y, t, 2.1, lamp_glow)
                _draw_durvasa_puppet(frame, 290, floor_y, t, speaking=(sc.speaker == "vishwamitra"), glow=glow_gold_hi)
                _draw_rama(frame, 760, floor_y, t, arm_raise=0.20, speaking=False, glow=glow_jade_hi, hide_bow=True)

            elif sc.stage == "rama_approach":
                frame = bg_darbar.copy()
                draw = ImageDraw.Draw(frame)
                _draw_sun_medallion(draw, width // 2, 540, 62, rot=t * 0.22)
                _draw_lamp(frame, 132, floor_y, t, 0.0, lamp_glow)
                _draw_lamp(frame, width - 132, floor_y, t, 2.1, lamp_glow)
                _draw_shiva_dhanush(frame, 500, floor_y, t, lift=0.0, broken=False, glow=glow_gold_hi)
                _draw_sita_puppet(frame, 225, floor_y, t, hold_garland=False, speaking=False, glow=glow_jade, facing=+1)
                rx_walk = 830 - lp * 145
                _draw_rama(frame, rx_walk, floor_y, t, arm_raise=0.35, speaking=(sc.speaker == "rama"), glow=glow_jade_hi, hide_bow=True)

            elif sc.stage == "dhanush_lift":
                frame = bg_darbar.copy()
                draw = ImageDraw.Draw(frame)
                _draw_sun_medallion(draw, width // 2, 540, 64, rot=t * 0.28)
                _draw_lamp(frame, 132, floor_y, t, 0.0, lamp_glow)
                _draw_lamp(frame, width - 132, floor_y, t, 2.1, lamp_glow)
                lift_amt = min(1.0, lp * 1.1)
                bow_grip = (510, floor_y - 230 - lift_amt * 210)
                _draw_sita_puppet(frame, 215, floor_y, t, hold_garland=False, speaking=False, glow=glow_jade, facing=+1)
                _draw_shiva_dhanush(frame, 500, floor_y, t, lift=lift_amt, broken=False, glow=glow_gold_hi)
                _draw_rama(frame, 685, floor_y, t, arm_raise=0.75, speaking=False, glow=glow_jade_hi, hide_bow=True, reach_target=bow_grip)

            elif sc.stage == "dhanush_break":
                frame = bg_darbar.copy()
                draw = ImageDraw.Draw(frame)
                _draw_sun_medallion(draw, width // 2, 540, 68 + 8 * math.sin(t * 3.5), rot=t * 0.35)
                _draw_lamp(frame, 132, floor_y, t, 0.0, lamp_glow)
                _draw_lamp(frame, width - 132, floor_y, t, 2.1, lamp_glow)
                bow_grip = (510, floor_y - 440)
                _draw_sita_puppet(frame, 215, floor_y, t, hold_garland=False, speaking=False, glow=glow_jade, facing=+1)
                _draw_shiva_dhanush(frame, 500, floor_y, t, lift=1.0, broken=True, glow=glow_gold_hi)
                _draw_rama(frame, 685, floor_y, t, arm_raise=0.90, speaking=False, glow=glow_jade_hi, hide_bow=True, reach_target=bow_grip)

            elif sc.stage == "sita_varmala":
                frame = bg_darbar.copy()
                draw = ImageDraw.Draw(frame)
                _draw_sun_medallion(draw, width // 2, 520, 68 + 6 * math.sin(t * 2.8), rot=t * 0.25)
                _draw_lamp(frame, 132, floor_y, t, 0.0, lamp_glow)
                _draw_lamp(frame, width - 132, floor_y, t, 2.1, lamp_glow)
                _draw_sita_puppet(frame, 260 + lp * 145, floor_y, t, hold_garland=True, speaking=(sc.speaker == "sita"), glow=glow_gold_hi, facing=+1)
                _draw_rama(frame, 685, floor_y, t, arm_raise=0.40, speaking=(sc.speaker == "rama"), glow=glow_jade_hi, hide_bow=True)

            elif sc.stage == "gk_hook_race":
                frame = bg_kailash.copy()
                draw = ImageDraw.Draw(frame)
                _draw_kartikeya_puppet(frame, 360 + lp * 220, floor_y - 360 - lp * 180, t, riding_peacock=True, speaking=False, glow=glow_jade_hi, scale=0.85, facing=+1)
                _draw_divya_phal(frame, 810, floor_y - 340, t, glow=glow_gold_hi)

            elif sc.stage == "gk_kailash_court":
                frame = bg_kailash.copy()
                draw = ImageDraw.Draw(frame)
                _draw_shiva_puppet(frame, 340, floor_y, t, speaking=(sc.speaker == "shiva"), neelkanth=False, glow=glow_jade_hi)
                _draw_parvati_puppet(frame, 720, floor_y, t, reach=False, speaking=(sc.speaker == "parvati"), glow=glow_gold_hi)
                _draw_divya_phal(frame, width // 2, floor_y - 310, t, glow=glow_gold_hi)

            elif sc.stage == "gk_divine_fruit":
                frame = bg_mandara.copy()
                draw = ImageDraw.Draw(frame)
                _draw_sun_medallion(draw, width // 2, 480, 68 + 8 * math.sin(t * 3.0), rot=t * 0.25)
                _draw_divya_phal(frame, width // 2, floor_y - 320, t, glow=glow_gold_hi)
                _draw_kartikeya_puppet(frame, 260, floor_y, t, riding_peacock=False, speaking=False, glow=glow_jade, scale=0.90, facing=+1)
                _draw_ganesha_puppet(frame, 820, floor_y, t, pose="calm", speaking=False, glow=glow_gold, scale=0.90, facing=-1)

            elif sc.stage == "gk_kartikeya_launch":
                frame = bg_ocean.copy()
                draw = ImageDraw.Draw(frame)
                _draw_sun_medallion(draw, 840, 480, 56, rot=t * 0.2)
                kx = 180 + lp * 720
                ky = floor_y - 160 - math.sin(lp * math.pi * 0.7) * 520
                _draw_kartikeya_puppet(frame, kx, ky, t, riding_peacock=True, speaking=(sc.speaker == "kartikeya"), glow=glow_jade_hi, scale=0.92, facing=+1)

            elif sc.stage == "gk_ganesha_think":
                frame = bg_gauri.copy()
                draw = ImageDraw.Draw(frame)
                _draw_lamp(frame, 210, 1400, t, 0.0, lamp_glow)
                _draw_lamp(frame, width - 210, 1400, t, 1.8, lamp_glow)
                _draw_ganesha_puppet(frame, width // 2, 1400, t, pose="think", speaking=(sc.speaker == "ganesha"), glow=glow_gold_hi, scale=1.05, facing=+1)

            elif sc.stage == "gk_ganesha_bow":
                frame = bg_darbar.copy()
                draw = ImageDraw.Draw(frame)
                _draw_lamp(frame, 132, floor_y, t, 0.0, lamp_glow)
                _draw_lamp(frame, width - 132, floor_y, t, 2.1, lamp_glow)
                _draw_shiva_puppet(frame, 280, floor_y, t, speaking=False, neelkanth=False, glow=glow_jade)
                _draw_parvati_puppet(frame, 480, floor_y, t, reach=False, speaking=False, glow=glow_gold)
                _draw_ganesha_puppet(frame, 770, floor_y, t, pose="bow", speaking=False, glow=glow_gold_hi, scale=0.95, facing=-1)

            elif sc.stage == "gk_parikrama_orbit":
                frame = bg_kailash.copy()
                draw = ImageDraw.Draw(frame)
                # Glowing golden parikrama orbit ring around Shiva & Parvati!
                draw.ellipse([210, floor_y - 40, 870, floor_y + 70], outline=(*GOLD_BRIGHT, 220), width=6)
                _draw_shiva_puppet(frame, 430, floor_y, t, speaking=False, neelkanth=False, glow=glow_jade)
                _draw_parvati_puppet(frame, 650, floor_y, t, reach=False, speaking=False, glow=glow_gold)
                ang = lp * math.pi * 2.0
                gx = width // 2 + math.cos(ang) * 290
                gy = floor_y + math.sin(ang) * 32
                _draw_ganesha_puppet(frame, gx, gy, t, pose="walk", speaking=False, glow=glow_gold_hi, scale=0.85, facing=-1 if math.sin(ang) > 0 else 1)

            elif sc.stage == "gk_ganesha_wisdom":
                frame = bg_darbar.copy()
                draw = ImageDraw.Draw(frame)
                _draw_sun_medallion(draw, width // 2, 520, 62, rot=t * 0.2)
                _draw_ganesha_puppet(frame, 360, floor_y, t, pose="calm", speaking=(sc.speaker == "ganesha"), glow=glow_gold_hi, scale=1.0, facing=+1)
                _draw_parvati_puppet(frame, 760, floor_y, t, reach=True, speaking=False, glow=glow_gold)

            elif sc.stage == "gk_kartikeya_return":
                frame = bg_storm.copy()
                draw = ImageDraw.Draw(frame)
                _draw_kartikeya_puppet(frame, 290, floor_y - (1.0 - lp) * 260, t, riding_peacock=True, speaking=(sc.speaker == "kartikeya"), glow=glow_crimson, scale=0.92, facing=+1)
                _draw_ganesha_puppet(frame, 770, floor_y, t, pose="calm", speaking=False, glow=glow_gold_hi, scale=0.95, facing=-1)

            elif sc.stage == "gk_shiva_verdict":
                frame = bg_kailash.copy()
                draw = ImageDraw.Draw(frame)
                _draw_shiva_puppet(frame, 290, floor_y, t, speaking=(sc.speaker == "shiva"), neelkanth=False, glow=glow_jade_hi)
                _draw_divya_phal(frame, 490 + lp * 160, floor_y - 310, t, glow=glow_gold_hi)
                _draw_ganesha_puppet(frame, 760, floor_y, t, pose="calm", speaking=False, glow=glow_gold_hi, scale=0.98, facing=-1)

            elif sc.stage == "gk_ganesha_victory":
                frame = bg_amrita.copy()
                draw = ImageDraw.Draw(frame)
                _draw_sun_medallion(draw, width // 2, 480, 72 + 8 * math.sin(t * 3.0), rot=t * 0.28)
                _draw_ganesha_puppet(frame, width // 2, floor_y, t, pose="victory", speaking=False, glow=glow_gold_hi, scale=1.08, facing=+1)

            elif sc.stage == "np_tapasya":
                frame = bg_mandara.copy()
                draw = ImageDraw.Draw(frame)
                _draw_sun_medallion(draw, width // 2, 480, 62, rot=t * 0.16)
                _draw_asura_puppet(frame, width // 2, floor_y, t, pull=0.0, speaking=False, glow=glow_gold_hi)

            elif sc.stage == "np_brahma_boon":
                frame = bg_amrita.copy()
                draw = ImageDraw.Draw(frame)
                _draw_sun_medallion(draw, width // 2, 460, 74 + 6 * math.sin(t * 2.5), rot=t * 0.25)
                _draw_durvasa_puppet(frame, 310, floor_y, t, speaking=(sc.speaker == "brahma"), glow=glow_gold_hi)
                _draw_asura_puppet(frame, 750, floor_y, t, pull=0.1, speaking=False, glow=glow_crimson)

            elif sc.stage == "np_gurukul":
                frame = bg_darbar.copy()
                draw = ImageDraw.Draw(frame)
                _draw_lamp(frame, 132, floor_y, t, 0.0, lamp_glow)
                _draw_lamp(frame, width - 132, floor_y, t, 2.1, lamp_glow)
                _draw_prahlada_puppet(frame, 380, floor_y, t, pose="pray", speaking=(sc.speaker == "prahlada"), glow=glow_gold_hi, facing=+1)
                _draw_durvasa_puppet(frame, 760, floor_y, t, speaking=False, glow=glow_crimson)

            elif sc.stage == "np_prahlada_reply":
                frame = bg_kailash.copy()
                draw = ImageDraw.Draw(frame)
                _draw_sun_medallion(draw, width // 2, 520, 60, rot=t * 0.22)
                _draw_prahlada_puppet(frame, 360, floor_y, t, pose="pray", speaking=(sc.speaker == "prahlada"), glow=glow_gold_hi, scale=0.88, facing=+1)
                _draw_vishnu_figure(frame, 740, floor_y, t, speaking=False, glow=glow_jade_hi)

            elif sc.stage == "np_king_rage_2":
                frame = bg_storm.copy()
                draw = ImageDraw.Draw(frame)
                _draw_asura_puppet(frame, 350, floor_y, t, pull=0.95, speaking=(sc.speaker == "hiranyakashipu"), glow=glow_crimson)
                _draw_prahlada_puppet(frame, 780, floor_y + lp * 35, t, pose="pray", speaking=False, glow=glow_gold_hi, facing=-1)

            elif sc.stage == "np_hook_boon":
                frame = bg_storm.copy()
                draw = ImageDraw.Draw(frame)
                _draw_asura_puppet(frame, 360, floor_y, t, pull=0.5, speaking=False, glow=glow_crimson)
                _draw_prahlada_puppet(frame, 740, floor_y, t, pose="pray", speaking=False, glow=glow_gold_hi, facing=-1)

            elif sc.stage == "np_asura_rule":
                frame = bg_darbar.copy()
                draw = ImageDraw.Draw(frame)
                _draw_lamp(frame, 132, floor_y, t, 0.0, lamp_glow)
                _draw_lamp(frame, width - 132, floor_y, t, 2.1, lamp_glow)
                _draw_asura_puppet(frame, 540, floor_y, t, pull=0.4, speaking=(sc.speaker == "hiranyakashipu"), glow=glow_crimson)

            elif sc.stage == "np_prahlada_chant":
                frame = bg_gauri.copy()
                draw = ImageDraw.Draw(frame)
                _draw_lamp(frame, 210, 1400, t, 0.0, lamp_glow)
                _draw_lamp(frame, width - 210, 1400, t, 1.8, lamp_glow)
                _draw_prahlada_puppet(frame, width // 2, 1400, t, pose="pray", speaking=(sc.speaker == "prahlada"), glow=glow_gold_hi, facing=+1)

            elif sc.stage == "np_king_rage":
                frame = bg_darbar.copy()
                draw = ImageDraw.Draw(frame)
                _draw_palace_pillar(frame, width // 2, floor_y, t, cracked=False, glow=glow_gold)
                _draw_asura_puppet(frame, 310, floor_y, t, pull=0.85, speaking=(sc.speaker == "hiranyakashipu"), glow=glow_crimson)
                _draw_prahlada_puppet(frame, 780, floor_y, t, pose="pray", speaking=False, glow=glow_gold, facing=-1)

            elif sc.stage == "np_hook_holika":
                frame = bg_storm.copy()
                draw = ImageDraw.Draw(frame)
                _draw_holika_fire(frame, width // 2, floor_y, t)
                _draw_prahlada_puppet(frame, width // 2, floor_y, t, pose="pray", speaking=False, glow=glow_gold_hi, facing=+1)

            elif sc.stage == "np_poison_trial":
                frame = bg_halahala.copy()
                draw = ImageDraw.Draw(frame)
                _draw_prahlada_puppet(frame, 360, floor_y, t, pose="pray", speaking=False, glow=glow_gold_hi, facing=+1)
                _draw_vishnu_figure(frame, 740, floor_y, t, speaking=False, glow=glow_jade_hi)

            elif sc.stage == "np_serpent_pit":
                frame = bg_vasuki.copy()
                draw = ImageDraw.Draw(frame)
                _draw_prahlada_puppet(frame, 340, floor_y, t, pose="pray", speaking=False, glow=glow_gold_hi, facing=+1)
                _draw_vasuki(frame, 735, floor_y, t, speaking=False, glow=glow_jade_hi)

            elif sc.stage == "np2_cliff_fall":
                frame = bg_mandara.copy()
                draw = ImageDraw.Draw(frame)
                _draw_sun_medallion(draw, 840, 480, 56, rot=t * 0.18)
                py_fall = 760 + lp * 520
                _draw_prahlada_puppet(frame, 360, py_fall, t, pose="pray", speaking=False, glow=glow_gold_hi, facing=+1)
                _draw_vishnu_figure(frame, 750, floor_y, t, speaking=False, glow=glow_jade_hi)

            elif sc.stage == "np2_holika_plan":
                frame = bg_darbar.copy()
                draw = ImageDraw.Draw(frame)
                _draw_lamp(frame, 132, floor_y, t, 0.0, lamp_glow)
                _draw_lamp(frame, width - 132, floor_y, t, 2.1, lamp_glow)
                _draw_asura_puppet(frame, 320, floor_y, t, pull=0.35, speaking=False, glow=glow_crimson)
                _draw_holika_puppet(frame, 750, floor_y, t, burning=False, speaking=(sc.speaker == "holika"), glow=glow_gold_hi, has_shawl=True, facing=-1)

            elif sc.stage == "np2_holika_boon_rule":
                frame = bg_amrita.copy()
                draw = ImageDraw.Draw(frame)
                _draw_sun_medallion(draw, width // 2, 460, 70 + 6 * math.sin(t * 2.5), rot=t * 0.24)
                _draw_holika_puppet(frame, width // 2, floor_y, t, burning=False, speaking=False, glow=glow_gold_hi, has_shawl=True, facing=+1)

            elif sc.stage == "np2_holika_lure":
                frame = bg_storm.copy()
                draw = ImageDraw.Draw(frame)
                _draw_holika_puppet(frame, 420, floor_y, t, burning=False, speaking=False, glow=glow_crimson, has_shawl=True, facing=+1)
                _draw_prahlada_puppet(frame, 660, floor_y, t, pose="pray", speaking=False, glow=glow_gold_hi, facing=-1, has_shawl=False)
                _draw_holika_fire(frame, 540, floor_y, t)

            elif sc.stage == "np2_shawl_flies":
                frame = bg_kailash.copy()
                draw = ImageDraw.Draw(frame)
                _draw_holika_puppet(frame, 410, floor_y, t, burning=True, speaking=False, glow=glow_crimson, has_shawl=False, facing=+1)
                _draw_prahlada_puppet(frame, 670, floor_y, t, pose="pray", speaking=(sc.speaker == "prahlada"), glow=glow_gold_hi, facing=-1, has_shawl=(lp > 0.7))
                if lp <= 0.75:
                    sx = 410 + (lp / 0.75) * 260
                    sy = floor_y - 380 - math.sin((lp / 0.75) * math.pi) * 90
                    draw.arc([sx - 64, sy - 20, sx + 64, sy + 70], start=0, end=180, fill=(*GOLD_BRIGHT, 255), width=14)
                    draw.arc([sx - 64, sy - 20, sx + 64, sy + 70], start=0, end=180, fill=(*VERMILION_BRIGHT, 255), width=4)
                _draw_holika_fire(frame, 540, floor_y, t)

            elif sc.stage == "np_holika_fire":
                frame = bg_halahala.copy()
                draw = ImageDraw.Draw(frame)
                _draw_holika_puppet(frame, 420, floor_y, t, burning=True, speaking=(sc.speaker == "holika"), glow=glow_crimson, has_shawl=False, facing=+1)
                _draw_prahlada_puppet(frame, 660, floor_y, t, pose="pray", speaking=False, glow=glow_gold_hi, facing=-1, has_shawl=True)
                _draw_holika_fire(frame, 540, floor_y, t)

            elif sc.stage == "np_pillar_challenge":
                frame = bg_darbar.copy()
                draw = ImageDraw.Draw(frame)
                _draw_sun_medallion(draw, width // 2, 520, 62, rot=t * 0.2)
                _draw_palace_pillar(frame, 540, floor_y, t, cracked=False, glow=glow_gold_hi)
                _draw_asura_puppet(frame, 300, floor_y, t, pull=0.9, speaking=(sc.speaker == "hiranyakashipu"), glow=glow_crimson)
                _draw_prahlada_puppet(frame, 800, floor_y, t, pose="pray", speaking=(sc.speaker == "prahlada"), glow=glow_gold, facing=-1)

            elif sc.stage == "np3_king_strikes_pillar":
                frame = bg_darbar.copy()
                draw = ImageDraw.Draw(frame)
                _draw_lamp(frame, 132, floor_y, t, 0.0, lamp_glow)
                _draw_lamp(frame, width - 132, floor_y, t, 2.1, lamp_glow)
                _draw_palace_pillar(frame, 620, floor_y, t, cracked=(lp > 0.65), glow=glow_crimson)
                _draw_asura_puppet(frame, 360 + lp * 90, floor_y, t, pull=1.0, speaking=(sc.speaker == "hiranyakashipu"), glow=glow_crimson)

            elif sc.stage == "np_pillar_shatters":
                frame = bg_storm.copy()
                draw = ImageDraw.Draw(frame)
                _draw_palace_pillar(frame, width // 2, floor_y, t, cracked=True, glow=glow_gold_hi)
                _draw_narasimha_puppet(frame, width // 2, floor_y - (1.0 - lp) * 80, t, roar=True, speaking=False, glow=glow_gold_hi)

            elif sc.stage == "np3_narasimha_roar":
                frame = bg_halahala.copy()
                draw = ImageDraw.Draw(frame)
                _draw_sun_medallion(draw, width // 2, 460, 74 + 8 * math.sin(t * 4.0), rot=t * 0.35)
                _draw_narasimha_puppet(frame, width // 2, floor_y, t, roar=True, speaking=(sc.speaker == "narasimha"), glow=glow_gold_hi)

            elif sc.stage == "np3_twilight_door":
                frame = bg_mandara.copy()
                draw = ImageDraw.Draw(frame)
                # Twilight threshold arch + dusk sun half-set
                _draw_sun_medallion(draw, 840, 620, 56, rot=t * 0.12)
                draw.rectangle([390, floor_y - 34, 690, floor_y], fill=(78, 52, 34, 255), outline=GOLD_BRIGHT, width=3)
                _draw_narasimha_puppet(frame, 440, floor_y, t, roar=True, speaking=False, glow=glow_gold_hi)
                _draw_asura_puppet(frame, 680 - lp * 90, floor_y, t, pull=0.2, speaking=False, glow=glow_crimson)

            elif sc.stage == "np3_lap_claws":
                frame = bg_storm.copy()
                draw = ImageDraw.Draw(frame)
                _draw_narasimha_puppet(frame, 490, floor_y, t, roar=True, speaking=(sc.speaker == "narasimha"), glow=glow_gold_hi)
                # Defeated Hiranyakashipu held across Narasimha's lap off the ground
                _draw_asura_puppet(frame, 620, floor_y - 190, t, pull=0.05, speaking=False, glow=glow_crimson)

            elif sc.stage == "np_narasimha_boon":
                frame = bg_darbar.copy()
                draw = ImageDraw.Draw(frame)
                _draw_narasimha_puppet(frame, 420, floor_y, t, roar=True, speaking=(sc.speaker == "narasimha"), glow=glow_gold_hi)
                _draw_asura_puppet(frame, 760, floor_y + lp * 60, t, pull=0.1, speaking=False, glow=glow_crimson)

            elif sc.stage == "np3_prahlada_calms":
                frame = bg_gauri.copy()
                draw = ImageDraw.Draw(frame)
                _draw_lamp(frame, 210, 1400, t, 0.0, lamp_glow)
                _draw_lamp(frame, width - 210, 1400, t, 1.8, lamp_glow)
                _draw_narasimha_puppet(frame, 380, 1400, t, roar=False, speaking=False, glow=glow_gold_hi)
                _draw_prahlada_puppet(frame, 720, 1400, t, pose="pray", speaking=(sc.speaker == "prahlada"), glow=glow_gold_hi, facing=-1)

            elif sc.stage == "np_prahlada_blessed":
                frame = bg_amrita.copy()
                draw = ImageDraw.Draw(frame)
                _draw_sun_medallion(draw, width // 2, 480, 68 + 6 * math.sin(t * 2.8), rot=t * 0.25)
                _draw_narasimha_puppet(frame, 380, floor_y, t, roar=False, speaking=(sc.speaker == "narasimha"), glow=glow_gold_hi)
                _draw_prahlada_puppet(frame, 740, floor_y, t, pose="pray", speaking=False, glow=glow_gold_hi, facing=-1)

            elif sc.stage == "mk_hook_yama":
                frame = bg_storm.copy()
                draw = ImageDraw.Draw(frame)
                _draw_shiva_lingam(frame, 360, floor_y, t, radiant=True, glow=glow_gold_hi)
                _draw_markandeya_puppet(frame, 250, floor_y, t, pose="embrace", speaking=False, glow=glow_gold_hi, facing=+1)
                _draw_yama_puppet(frame, 760, floor_y, t, cast_noose=True, speaking=False, glow=glow_crimson, facing=-1)

            elif sc.stage == "mk_mrikandu_boon":
                frame = bg_kailash.copy()
                draw = ImageDraw.Draw(frame)
                _draw_sun_medallion(draw, width // 2, 480, 62, rot=t * 0.2)
                _draw_shiva_puppet(frame, 330, floor_y, t, speaking=(sc.speaker == "shiva"), neelkanth=False, glow=glow_jade_hi)
                _draw_durvasa_puppet(frame, 740, floor_y, t, speaking=False, glow=glow_gold)

            elif sc.stage == "mk_child_grows":
                frame = bg_gauri.copy()
                draw = ImageDraw.Draw(frame)
                _draw_lamp(frame, 210, 1400, t, 0.0, lamp_glow)
                _draw_lamp(frame, width - 210, 1400, t, 1.8, lamp_glow)
                _draw_markandeya_puppet(frame, 430, 1400, t, pose="pray", speaking=False, glow=glow_gold_hi, facing=+1)
                _draw_shiva_lingam(frame, 660, 1400, t, radiant=True, glow=glow_gold_hi)

            elif sc.stage == "mk_birthday_sixteen":
                frame = bg_mandara.copy()
                draw = ImageDraw.Draw(frame)
                _draw_sun_medallion(draw, 840, 480, 56, rot=t * 0.16)
                _draw_shiva_lingam(frame, width // 2, floor_y, t, radiant=True, glow=glow_gold_hi)
                _draw_markandeya_puppet(frame, width // 2 - 110, floor_y, t, pose="pray", speaking=(sc.speaker == "markandeya"), glow=glow_gold_hi, facing=+1)

            elif sc.stage == "mk_yama_arrives":
                frame = bg_halahala.copy()
                draw = ImageDraw.Draw(frame)
                _draw_yama_puppet(frame, 740 - lp * 90, floor_y, t, cast_noose=False, speaking=(sc.speaker == "yama"), glow=glow_crimson, facing=-1)
                _draw_markandeya_puppet(frame, 300, floor_y, t, pose="pray", speaking=False, glow=glow_gold, facing=+1)

            elif sc.stage == "mk_lingam_embrace":
                frame = bg_darbar.copy()
                draw = ImageDraw.Draw(frame)
                _draw_shiva_lingam(frame, 420, floor_y, t, radiant=True, glow=glow_gold_hi)
                _draw_markandeya_puppet(frame, 290, floor_y, t, pose="embrace", speaking=(sc.speaker == "markandeya"), glow=glow_gold_hi, facing=+1)
                _draw_yama_puppet(frame, 780, floor_y, t, cast_noose=True, speaking=False, glow=glow_crimson, facing=-1)

            elif sc.stage == "mk_shiva_emerges":
                frame = bg_storm.copy()
                draw = ImageDraw.Draw(frame)
                _draw_shiva_lingam(frame, 320, floor_y, t, radiant=True, glow=glow_gold_hi)
                _draw_shiva_puppet(frame, 520, floor_y - (1.0 - lp) * 60, t, speaking=(sc.speaker == "shiva"), neelkanth=True, glow=glow_gold_hi)
                _draw_yama_puppet(frame, 810, floor_y, t, cast_noose=False, speaking=False, glow=glow_crimson, facing=-1)

            elif sc.stage == "mk_yama_defeated":
                frame = bg_halahala.copy()
                draw = ImageDraw.Draw(frame)
                _draw_shiva_puppet(frame, 380, floor_y, t, speaking=(sc.speaker == "shiva"), neelkanth=True, glow=glow_gold_hi)
                _draw_yama_puppet(frame, 740 + lp * 80, floor_y + lp * 40, t, cast_noose=False, speaking=False, glow=glow_crimson, facing=-1)

            elif sc.stage == "mk_chiranjeevi_boon":
                frame = bg_amrita.copy()
                draw = ImageDraw.Draw(frame)
                _draw_sun_medallion(draw, width // 2, 480, 72 + 6 * math.sin(t * 2.8), rot=t * 0.25)
                _draw_shiva_puppet(frame, 360, floor_y, t, speaking=False, neelkanth=True, glow=glow_gold_hi)
                _draw_markandeya_puppet(frame, 710, floor_y, t, pose="blessed", speaking=False, glow=glow_gold_hi, facing=-1)

            else:  # patala_vasuki
                frame = bg_vasuki.copy()
                draw = ImageDraw.Draw(frame)
                _draw_hanuman(frame, 305, floor_y, t, arm_raise=0.55, tail_lift=0.6, speaking=False, glow=glow_gold, scale=0.88)
                _draw_vasuki(frame, 735, floor_y, t, speaking=(sc.speaker == "vasuki"), glow=glow_jade_hi)

            # Drifting golden dust motes
            for dx0, dy0, spd, rad, ph in dust:
                dy = (dy0 - t * spd) % 1480 + 140
                dx = dx0 + math.sin(t * 0.9 + ph) * 14
                draw.ellipse([dx - rad, dy - rad, dx + rad, dy + rad], fill=(*GOLD_BRIGHT, int(120 + 60 * math.sin(t * 2.2 + ph))))

            # Synced Hinglish caption mapped to real Hindi speech word boundaries
            speech_t = lt - sc.pad_before
            cap_words = sc.caption.split()
            if speech_t <= 0.0:
                active_word = 0
            elif speech_t >= speech_dur:
                active_word = max(0, len(cap_words) - 1)
            elif word_timings:
                # Find which spoken Hindi word is active, then map proportionally onto Hinglish caption words
                spoken_idx = 0
                for wi, wt in enumerate(word_timings):
                    if speech_t >= wt.start_sec:
                        spoken_idx = wi
                frac = spoken_idx / max(1, len(word_timings) - 1) if len(word_timings) > 1 else 0.0
                active_word = int(round(frac * max(0, len(cap_words) - 1)))
            else:
                frac = speech_t / max(0.1, speech_dur)
                active_word = int(frac * len(cap_words))
            _draw_caption(frame, sc.caption, active_word, width=width, y_center=215)

            # Subtle live camera push-in (1.00 -> 1.045) for organic cinematic motion
            zoom = 1.0 + 0.045 * lp
            if zoom > 1.001:
                crop_w = int(width / zoom)
                crop_h = int(height / zoom)
                left = (width - crop_w) // 2
                top = (height - crop_h) // 2
                frame = frame.crop((left, top, left + crop_w, top + crop_h)).resize((width, height), Image.Resampling.BILINEAR)

            # Gentle global fade-in (0.35s) and fade-out (0.35s)
            if lt < 0.35:
                black = Image.new("RGBA", (width, height), (0, 0, 0, int((1.0 - lt / 0.35) * 255)))
                frame.alpha_composite(black)
            elif (s_end - t) < 0.35:
                black = Image.new("RGBA", (width, height), (0, 0, 0, int((1.0 - (s_end - t) / 0.35) * 255)))
                frame.alpha_composite(black)

            proc.stdin.write(frame.convert("RGB").tobytes())
            if f_idx % 15 == 0 or f_idx == total_frames - 1:
                if progress_path:
                    update_job_progress(
                        progress_path,
                        tool="Shadow-Puppet + FFmpeg",
                        task=f"Rendering {output_mp4.name} ({sc.scene_id})",
                        progress=0.18 + 0.80 * ((f_idx + 1) / max(1, total_frames)),
                        started_at=started_at,
                        detail=f"Frame {f_idx + 1}/{total_frames}",
                    )
                _crt(
                    state="running",
                    tool="Puppet Animator",
                    task=f"Drawing {sc.scene_id} ({f_idx + 1}/{total_frames})",
                    percent=32.0 + 66.0 * ((f_idx + 1) / max(1, total_frames)),
                    active_nodes=["p2d_ren", "ffmpeg"],
                    done_nodes=["runps1", "resolve", "edgetts", "venv", "core", "audioio", "p2d_shim"],
                    detail=f"FRAME {f_idx + 1}/{total_frames}",
                )
    except Exception as exc:
        if progress_path:
            update_job_progress(progress_path, tool="Shadow-Puppet + FFmpeg", task=f"Failed: {exc}", progress=0.0, started_at=started_at, state="error")
        _crt(state="error", tool="Puppet Animator", task=f"Failed: {exc}", percent=0.0, active_nodes=["p2d_ren"], done_nodes=["runps1", "resolve"])
        raise
    finally:
        proc.stdin.close()
        stderr = proc.stderr.read().decode("utf-8", errors="replace") if proc.stderr else ""
        rc = proc.wait()
        if rc != 0:
            if progress_path:
                update_job_progress(progress_path, tool="Shadow-Puppet + FFmpeg", task="FFmpeg encode failed", progress=0.0, started_at=started_at, state="error")
            _crt(state="error", tool="Media Encoder", task="FFmpeg encode failed", percent=0.0, active_nodes=["ffmpeg"], done_nodes=["runps1", "resolve"])
            raise RuntimeError(f"FFmpeg shadow puppet encode failed: {stderr[-400:]}")
        shutil.rmtree(tmp_dir, ignore_errors=True)

    if progress_path:
        update_job_progress(
            progress_path,
            tool="Shadow-Puppet + FFmpeg",
            task=f"Completed {output_mp4.name}",
            progress=1.0,
            started_at=started_at,
            state="done",
        )
    _crt(
        state="done",
        tool="Mythology Video",
        task=f"Completed {output_mp4.name}",
        percent=100.0,
        active_nodes=[],
        done_nodes=["runps1", "resolve", "edgetts", "venv", "core", "audioio", "p2d_shim", "p2d_ren", "ffmpeg", "out_2d"],
        detail="DONE",
    )
    return output_mp4
