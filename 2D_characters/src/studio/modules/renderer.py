"""Module F: FFmpeg 1080p renderer with smooth camera motion, ASS subtitles & loudnorm."""

from __future__ import annotations

import json
import shutil
import subprocess
from pathlib import Path

from studio.config import StudioConfig
from studio.models.schemas import AssetManifest, AudioMixPlan, Storyboard


def _format_ass_time(seconds: float) -> str:
    h = int(seconds // 3600)
    m = int((seconds % 3600) // 60)
    s = seconds % 60
    return f"{h}:{m:02d}:{s:05.2f}"


def write_ass_subtitles(
    storyboard: Storyboard,
    output_path: Path,
    width: int = 1920,
    height: int = 1080,
    font_name: str = "Nirmala UI",
    font_size: int = 46,
) -> Path:
    """Create Devanagari-safe ASS subtitle file with bottom YouTube safe margin."""
    output_path.parent.mkdir(parents=True, exist_ok=True)
    header = "\n".join([
        "[Script Info]",
        f"Title: {storyboard.title}",
        "ScriptType: v4.00+",
        f"PlayResX: {width}",
        f"PlayResY: {height}",
        "WrapStyle: 0",
        "",
        "[V4+ Styles]",
        "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, "
        "Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, "
        "Alignment, MarginL, MarginR, MarginV, Encoding",
        f"Style: Default,{font_name},{font_size},&H00E7F8FF,&H0000FFFF,&H00121824,&H80000000,"
        "0,0,0,0,100,100,0,0,1,3,1,2,90,90,64,1",
        f"Style: Speaker,{font_name},{font_size},&H006BC7F5,&H0000FFFF,&H00121824,&H80000000,"
        "1,0,0,0,100,100,0,0,1,3,1,2,90,90,64,1",
        "",
        "[Events]",
        "Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text",
    ])

    events: list[str] = []
    cursor = 0.0
    for scene in storyboard.scenes:
        pad = 0.35
        usable = max(0.8, scene.duration_sec - (2 * pad))
        segments: list[tuple[str, str, int]] = []
        if scene.narration.strip():
            segments.append(("Default", scene.narration.replace("\n", "\\N"), max(10, len(scene.narration))))
        for line in scene.dialogues:
            if line.text.strip():
                formatted = f"{line.speaker}: {line.text.replace(chr(10), '\\N')}"
                segments.append(("Speaker", formatted, max(10, len(line.text))))

        if segments:
            total_weight = sum(w for _, _, w in segments)
            seg_cursor = cursor + pad
            for idx, (style_name, text, weight) in enumerate(segments):
                if idx == len(segments) - 1:
                    seg_end = cursor + pad + usable
                else:
                    seg_len = usable * (weight / total_weight)
                    seg_end = seg_cursor + max(0.6, seg_len)
                events.append(
                    f"Dialogue: 0,{_format_ass_time(seg_cursor)},{_format_ass_time(seg_end)},{style_name},,0,0,0,,{text}"
                )
                seg_cursor = seg_end
        cursor += scene.duration_sec

    output_path.write_text(header + "\n" + "\n".join(events) + "\n", encoding="utf-8")
    return output_path


def _zoompan_filter(move: str, frames: int, width: int, height: int, fps: int) -> str:
    """Build smooth FFmpeg zoompan expression for a single still image."""
    denom = max(1, frames - 1)
    if move == "zoom_in":
        z = f"1.0+0.10*(on/{denom})"
        x = "iw/2-(iw/zoom/2)"
        y = "ih/2-(ih/zoom/2)"
    elif move == "zoom_out":
        z = f"1.10-0.10*(on/{denom})"
        x = "iw/2-(iw/zoom/2)"
        y = "ih/2-(ih/zoom/2)"
    elif move == "pan_right":
        z = "1.08"
        x = f"(iw-iw/zoom)*(on/{denom})"
        y = "ih/2-(ih/zoom/2)"
    elif move == "pan_left":
        z = "1.08"
        x = f"(iw-iw/zoom)*(1-on/{denom})"
        y = "ih/2-(ih/zoom/2)"
    else:
        z = "1.0"
        x = "iw/2-(iw/zoom/2)"
        y = "ih/2-(ih/zoom/2)"
    return (
        f"scale={width * 2}:{height * 2}:force_original_aspect_ratio=increase,"
        f"crop={width * 2}:{height * 2},"
        f"zoompan=z='{z}':x='{x}':y='{y}':d={frames}:s={width}x{height}:fps={fps}"
    )


def _escape_ass_path_for_ffmpeg(path: Path) -> str:
    # Escape Windows drive colon and backslashes for FFmpeg subtitles/ass filter
    return str(path.resolve()).replace("\\", "/").replace(":", "\\:")


def render_episode(
    cfg: StudioConfig,
    storyboard: Storyboard,
    episode_dir: Path,
    allow_placeholders: bool = True,
) -> Path:
    """Render episode scenes, audio, fades, and ASS subtitles to a 1080p YouTube-ready MP4."""
    # Quality gate: block placeholder assets in production mode unless explicitly allowed
    manifest_path = episode_dir / "assets" / "manifest.json"
    if manifest_path.is_file() and not allow_placeholders:
        manifest = AssetManifest.model_validate(json.loads(manifest_path.read_text(encoding="utf-8")))
        bad = [a.asset_id for a in manifest.assets if a.source == "placeholder" or a.status != "approved"]
        if bad:
            raise RuntimeError(
                f"Quality gate blocked render: unapproved/placeholder assets remain: {', '.join(bad)}"
            )

    ffmpeg = shutil.which(cfg.ffmpeg) or cfg.ffmpeg
    if not Path(ffmpeg).is_file() and not shutil.which(ffmpeg):
        raise RuntimeError(f"FFmpeg not found: {cfg.ffmpeg}")

    mix_plan_path = episode_dir / "audio" / "mix_plan.json"
    audio_map: dict[str, str] = {}
    dialogue_map: dict[str, list[Path]] = {}
    if mix_plan_path.is_file():
        mix = AudioMixPlan.model_validate(json.loads(mix_plan_path.read_text(encoding="utf-8")))
        audio_map = {t.scene_id: t.narration_path for t in mix.tracks}
        for dt in mix.dialogue_tracks:
            p = episode_dir / dt.audio_path
            if dt.source != "pending" and p.is_file():
                dialogue_map.setdefault(dt.scene_id, []).append(p)

    out_dir = episode_dir / "output"
    tmp_dir = out_dir / "_tmp"
    out_dir.mkdir(parents=True, exist_ok=True)
    tmp_dir.mkdir(parents=True, exist_ok=True)

    fade_sec = float(cfg.render.get("transition_duration_sec", 0.6))
    crf = str(cfg.render.get("crf", 19))
    preset = str(cfg.render.get("preset", "medium"))
    sample_rate = str(cfg.render.get("audio_sample_rate", 48000))
    audio_bitrate = str(cfg.render.get("audio_bitrate", "192k"))
    loudnorm = str(cfg.render.get("loudnorm_filter", "loudnorm=I=-14:TP=-1.5:LRA=11"))

    clip_paths: list[Path] = []
    for scene in storyboard.scenes:
        img = episode_dir / scene.image_path
        aud = episode_dir / audio_map.get(scene.scene_id, scene.audio_path)
        if not img.is_file():
            raise FileNotFoundError(f"Missing scene image: {img}")
        if not aud.is_file():
            raise FileNotFoundError(f"Missing scene audio: {aud}")

        frames = max(1, int(round(scene.duration_sec * cfg.fps)))
        fade_out_start = max(0.0, scene.duration_sec - fade_sec)
        vf = (
            f"{_zoompan_filter(scene.camera_movement, frames, cfg.width, cfg.height, cfg.fps)},"
            f"fade=t=in:st=0:d={fade_sec:.2f},"
            f"fade=t=out:st={fade_out_start:.2f}:d={fade_sec:.2f},"
            "format=yuv420p"
        )
        clip = tmp_dir / f"{scene.scene_id}.mp4"
        extra_dialogues = dialogue_map.get(scene.scene_id, [])
        if extra_dialogues:
            # Concatenate narration + available character dialogue WAVs with a short breath gap
            inputs: list[str] = ["-loop", "1", "-i", str(img), "-i", str(aud)]
            for dp in extra_dialogues:
                inputs.extend(["-i", str(dp)])
            a_labels = ["[1:a]"]
            prep_filters = ["[1:a]aresample=48000,aformat=channel_layouts=stereo[a0]"]
            for i in range(len(extra_dialogues)):
                prep_filters.append(f"[{i + 2}:a]aresample=48000,aformat=channel_layouts=stereo,adelay=250|250[a{i + 1}]")
            concat_in = "".join(f"[a{i}]" for i in range(len(extra_dialogues) + 1))
            filter_complex = (
                f"[0:v]{vf}[vout];"
                + ";".join(prep_filters)
                + f";{concat_in}concat=n={len(extra_dialogues) + 1}:v=0:a=1,apad,{loudnorm}[aout]"
            )
            cmd = [
                ffmpeg, "-y", "-hide_banner", "-loglevel", "error",
                *inputs,
                "-filter_complex", filter_complex,
                "-map", "[vout]", "-map", "[aout]",
                "-t", f"{scene.duration_sec:.3f}",
                "-c:v", "libx264", "-crf", crf, "-preset", preset, "-pix_fmt", "yuv420p",
                "-r", str(cfg.fps),
                "-c:a", "aac", "-b:a", audio_bitrate, "-ar", sample_rate, "-ac", "2",
                "-shortest",
                str(clip),
            ]
        else:
            cmd = [
                ffmpeg, "-y", "-hide_banner", "-loglevel", "error",
                "-loop", "1", "-i", str(img),
                "-i", str(aud),
                "-t", f"{scene.duration_sec:.3f}",
                "-vf", vf,
                "-af", f"apad,{loudnorm}",
                "-c:v", "libx264", "-crf", crf, "-preset", preset, "-pix_fmt", "yuv420p",
                "-r", str(cfg.fps),
                "-c:a", "aac", "-b:a", audio_bitrate, "-ar", sample_rate, "-ac", "2",
                "-shortest",
                str(clip),
            ]
        res = subprocess.run(cmd, capture_output=True, text=True)
        if res.returncode != 0:
            raise RuntimeError(f"FFmpeg scene render failed ({scene.scene_id}): {res.stderr.strip()[-400:]}")
        clip_paths.append(clip)

    concat_list = tmp_dir / "concat.txt"
    concat_list.write_text(
        "\n".join(f"file '{p.resolve().as_posix()}'" for p in clip_paths) + "\n",
        encoding="utf-8",
    )

    ass_path = write_ass_subtitles(
        storyboard=storyboard,
        output_path=out_dir / "subtitles.ass",
        width=cfg.width,
        height=cfg.height,
        font_name=str(cfg.render.get("subtitle_font", "Nirmala UI")),
        font_size=int(cfg.render.get("subtitle_font_size", 46)),
    )

    final_mp4 = out_dir / "final_1080p.mp4"
    escaped_ass = _escape_ass_path_for_ffmpeg(ass_path)
    cmd_final = [
        ffmpeg, "-y", "-hide_banner", "-loglevel", "error",
        "-f", "concat", "-safe", "0", "-i", str(concat_list),
        "-vf", f"ass='{escaped_ass}'",
        "-c:v", "libx264", "-crf", crf, "-preset", preset, "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", audio_bitrate, "-ar", sample_rate,
        "-movflags", "+faststart",
        str(final_mp4),
    ]
    res_final = subprocess.run(cmd_final, capture_output=True, text=True)
    if res_final.returncode != 0:
        raise RuntimeError(f"FFmpeg final concat/subtitle failed: {res_final.stderr.strip()[-400:]}")
    return final_mp4
