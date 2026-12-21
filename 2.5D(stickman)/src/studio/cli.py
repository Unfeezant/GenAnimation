"""Compact CLI entrypoint for local tool connectivity & dashboard."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from studio.adapters.styles.base import get_style_adapter, list_styles
from studio.checker import format_checks, run_all_checks
from studio.config import load_config
from studio.logging_utils import setup_logging
from studio.runtime_state import progress_file
from studio.web.server import serve_dashboard


def _cmd_check(args: argparse.Namespace) -> int:
    cfg = load_config()
    results = run_all_checks(cfg)
    print(format_checks(results))
    missing_critical = any(r.name in {"FFmpeg", "FFprobe"} and r.status != "OK" for r in results)
    return 1 if missing_critical else 0


def _cmd_dashboard(args: argparse.Namespace) -> int:
    serve_dashboard(host=args.host, port=args.port)
    return 0


def _cmd_list_styles(args: argparse.Namespace) -> int:
    for s in list_styles():
        print(f"{s['style_id']:<24} | {s['display_name']} — {s['description']}")
    return 0


def _cmd_render_style(args: argparse.Namespace) -> int:
    cfg = load_config()
    ep_json = Path(args.episode_json)
    if not ep_json.is_file():
        raise FileNotFoundError(f"Episode JSON not found: {ep_json}")
    data = json.loads(ep_json.read_text(encoding="utf-8"))
    style_id = args.style or data.get("style") or "remotion_stickman"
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


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="studio", description="Local-first Animation Studio CLI")
    sub = p.add_subparsers(dest="command", required=True)

    c = sub.add_parser("check", help="Check Python 3.12, GPU, FFmpeg, ComfyUI, and creative apps")
    c.set_defaults(func=_cmd_check)

    ls = sub.add_parser("list-styles", help="List available video animation & editing styles")
    ls.set_defaults(func=_cmd_list_styles)

    rs = sub.add_parser("render-style", help="Render an episode.json using a registered video style adapter")
    rs.add_argument("episode_json")
    rs.add_argument("--output", default=None)
    rs.add_argument("--style", default=None, help="Override style adapter ID")
    rs.set_defaults(func=_cmd_render_style)

    db = sub.add_parser("dashboard", help="Run the local studio web UI (127.0.0.1:8765)")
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
