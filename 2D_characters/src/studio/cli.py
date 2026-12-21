"""Compact CLI entrypoint for Mythology Animation Studio."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from studio.adapters.animation.ffmpeg_motion import FFmpegMotionAdapter
from studio.adapters.animation.opentoonz import OpenToonzAdapter
from studio.adapters.animation.shadow_puppet import render_shadow_puppet_demo
from studio.adapters.image.comfyui import ComfyUIAdapter
from studio.adapters.image.placeholder import PlaceholderImageAdapter
from studio.adapters.styles.base import get_style_adapter, list_styles
from studio.adapters.tts.local_file import LocalFileTTSAdapter
from studio.checker import format_checks, run_all_checks
from studio.config import load_config
from studio.logging_utils import setup_logging
from studio.modules.animation import plan_animation
from studio.modules.assets import generate_assets
from studio.modules.audio import prepare_audio
from studio.modules.renderer import render_episode
from studio.modules.story import create_demo_script, load_script, save_script
from studio.modules.storyboard import build_storyboard, load_storyboard, save_storyboard
from studio.runtime_state import progress_file
from studio.web.server import serve_dashboard


def _cmd_check(args: argparse.Namespace) -> int:
    cfg = load_config()
    results = run_all_checks(cfg)
    print(format_checks(results))
    missing_critical = any(r.name in {"FFmpeg", "FFprobe"} and r.status != "OK" for r in results)
    return 1 if missing_critical else 0


def _cmd_init_episode(args: argparse.Namespace) -> int:
    cfg = load_config()
    ep_dir = cfg.episode_dir(args.episode_id)
    script_path = ep_dir / "script.json"
    if script_path.is_file() and not args.overwrite:
        print(f"Episode already exists: {script_path} (use --overwrite to replace)")
        return 0
    script = create_demo_script(args.episode_id)
    save_script(script, ep_dir)
    print(f"Initialized {args.episode_id} -> {ep_dir}")
    return 0


def _cmd_build(args: argparse.Namespace) -> int:
    cfg = load_config()
    ep_dir = cfg.episode_dir(args.episode_id)
    script_path = ep_dir / "script.json"
    if not script_path.is_file():
        script = create_demo_script(args.episode_id)
        save_script(script, ep_dir)
    else:
        script = load_script(script_path)

    sb = build_storyboard(script, ep_dir)
    save_storyboard(sb, ep_dir)

    img_adapter_name = args.image_adapter or cfg.image_adapter
    if img_adapter_name == "comfyui":
        img_adapter = ComfyUIAdapter(
            base_url=cfg.comfyui_url,
            checkpoint=cfg.comfyui_checkpoint,
            gen_width=cfg.comfyui_gen_width,
            gen_height=cfg.comfyui_gen_height,
            steps=cfg.comfyui_steps,
            cfg_scale=cfg.comfyui_cfg,
        )
    else:
        img_adapter = PlaceholderImageAdapter()
    manifest = generate_assets(script, sb, ep_dir, img_adapter, cfg.width, cfg.height, overwrite=args.overwrite)

    anim_mode = args.animation_mode or cfg.animation_adapter
    anim_adapter = OpenToonzAdapter() if anim_mode == "opentoonz" else FFmpegMotionAdapter()
    anim_plan = plan_animation(sb, ep_dir, anim_adapter, cfg.width, cfg.height, cfg.fps)

    audio_plan = prepare_audio(sb, ep_dir, LocalFileTTSAdapter(), sample_rate=int(cfg.render.get("audio_sample_rate", 48000)))

    print(
        f"Built {args.episode_id}: {len(sb.scenes)} scenes, {sb.total_duration_sec:.1f}s, "
        f"{len(manifest.assets)} assets ({img_adapter.name}), {len(audio_plan.tracks)} audio tracks, "
        f"mode={anim_plan.mode}"
    )
    return 0


def _cmd_render(args: argparse.Namespace) -> int:
    cfg = load_config()
    ep_dir = cfg.episode_dir(args.episode_id)
    sb = load_storyboard(ep_dir)
    allow_placeholders = args.allow_placeholders or bool(cfg.render.get("allow_placeholders_in_test", False))
    if args.strict:
        allow_placeholders = False
    out = render_episode(cfg, sb, ep_dir, allow_placeholders=allow_placeholders)
    size_mb = out.stat().st_size / (1024 * 1024)
    print(f"Rendered: {out} ({size_mb:.2f} MB)")
    return 0


def _cmd_shadow_demo(args: argparse.Namespace) -> int:
    cfg = load_config()
    out_path = cfg.episode_dir(args.episode_id) / "output" / "shadow_puppet_9x16.mp4"
    out = render_shadow_puppet_demo(
        output_mp4=out_path,
        duration_sec=args.duration,
        fps=cfg.fps,
        width=1080,
        height=1920,
        ffmpeg_bin=cfg.ffmpeg,
        progress_path=progress_file(cfg),
    )
    size_mb = out.stat().st_size / (1024 * 1024)
    print(f"Rendered shadow-puppet demo: {out} ({size_mb:.2f} MB)")
    return 0


def _cmd_shadow_render(args: argparse.Namespace) -> int:
    cfg = load_config()
    ep_json = Path(args.episode_json)
    if not ep_json.is_file():
        raise FileNotFoundError(f"Episode JSON not found: {ep_json}")
    data = json.loads(ep_json.read_text(encoding="utf-8"))
    style_id = args.style or data.get("style") or "tholu_bommalata_shadow_puppet"
    adapter = get_style_adapter(style_id)
    out_path = Path(args.output) if args.output else ep_json.parent / "output" / f"{ep_json.parent.name}.mp4"
    out = adapter.render_from_json(
        episode_json=ep_json,
        output_mp4=out_path,
        cfg=cfg,
        progress_path=progress_file(cfg),
    )
    size_mb = out.stat().st_size / (1024 * 1024)
    print(f"Rendered [{adapter.style_id}] from {ep_json.name}: {out} ({size_mb:.2f} MB)")
    return 0


def _cmd_list_styles(args: argparse.Namespace) -> int:
    for s in list_styles():
        print(f"{s['style_id']:<32} | {s['display_name']} — {s['description']}")
    return 0


def _cmd_dashboard(args: argparse.Namespace) -> int:
    serve_dashboard(host=args.host, port=args.port)
    return 0


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="studio", description="Mythology Animation Studio CLI")
    sub = p.add_subparsers(dest="command", required=True)

    c = sub.add_parser("check", help="Check Python 3.12, GPU, FFmpeg, ComfyUI, and creative apps")
    c.set_defaults(func=_cmd_check)

    i = sub.add_parser("init-episode", help="Scaffold a demo script.json and script.md")
    i.add_argument("episode_id")
    i.add_argument("--overwrite", action="store_true")
    i.set_defaults(func=_cmd_init_episode)

    b = sub.add_parser("build", help="Generate storyboard, assets, animation plan, and audio plan")
    b.add_argument("episode_id")
    b.add_argument("--image-adapter", choices=["placeholder", "comfyui"], default=None)
    b.add_argument("--animation-mode", choices=["still_motion", "opentoonz"], default=None)
    b.add_argument("--overwrite", action="store_true")
    b.set_defaults(func=_cmd_build)

    r = sub.add_parser("render", help="Render episode to 1080p MP4 via FFmpeg")
    r.add_argument("episode_id")
    r.add_argument("--allow-placeholders", action="store_true")
    r.add_argument("--strict", action="store_true", help="Block render if any placeholder/unapproved asset exists")
    r.set_defaults(func=_cmd_render)

    sd = sub.add_parser("shadow-demo", help="Render 9:16 articulated Tholu Bommalata shadow-puppet prototype")
    sd.add_argument("episode_id", nargs="?", default="ep002_shadow_puppet_demo")
    sd.add_argument("--duration", type=float, default=15.0)
    sd.set_defaults(func=_cmd_shadow_demo)

    sr = sub.add_parser("shadow-render", help="Render an episode.json using its configured style (default: shadow puppet)")
    sr.add_argument("episode_json")
    sr.add_argument("--output", default=None)
    sr.add_argument("--style", default=None, help="Override style adapter ID")
    sr.set_defaults(func=_cmd_shadow_render)

    rs = sub.add_parser("render-style", help="Render an episode.json using any registered video style adapter")
    rs.add_argument("episode_json")
    rs.add_argument("--output", default=None)
    rs.add_argument("--style", default=None, help="Override style adapter ID")
    rs.set_defaults(func=_cmd_shadow_render)

    ls = sub.add_parser("list-styles", help="List available video animation & editing styles")
    ls.set_defaults(func=_cmd_list_styles)

    db = sub.add_parser("dashboard", help="Run the minimalist 3-page local studio web UI")
    db.add_argument("--host", default="127.0.0.1")
    db.add_argument("--port", type=int, default=8765)
    db.set_defaults(func=_cmd_dashboard)
    return p


def main(argv: list[str] | None = None) -> int:
    setup_logging()
    args = build_parser().parse_args(argv)
    return int(args.func(args))


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
