"""Thin ephemeral local GPU runner for GenAnimation (Python stdlib only).

Workflow:
  1. Downloads a single signed job bundle from the private server into a temp dir.
  2. Runs the local render command using the user's GPU.
  3. Moves ONLY the final .mp4 into --output-dir.
  4. Always deletes the temp directory in a finally block (even on error).
"""

from __future__ import annotations

import argparse
import json
import os
import shlex
import shutil
import stat
import subprocess
import sys
import tempfile
import urllib.error
import urllib.request
import zipfile
from pathlib import Path
from typing import Any

CONFIG_PATH = Path.home() / ".genanim" / "config.json"


def _resolve_tools_python() -> str:
    """Prefer the persistent tools-only venv created by setup.ps1 (public packages only)."""
    local_app = os.environ.get("LOCALAPPDATA")
    if local_app:
        win_venv = Path(local_app) / "GenAnimation" / "venv" / "Scripts" / "python.exe"
        if win_venv.is_file():
            return str(win_venv)
    posix_venv = Path.home() / ".genanim" / "venv" / "bin" / "python"
    if posix_venv.is_file():
        return str(posix_venv)
    return sys.executable


def _load_config() -> dict[str, str]:
    if not CONFIG_PATH.is_file():
        return {}
    return json.loads(CONFIG_PATH.read_text(encoding="utf-8"))


def _http_json(url: str, api_key: str, method: str = "GET", payload: dict[str, Any] | None = None) -> dict[str, Any]:
    data = json.dumps(payload).encode("utf-8") if payload is not None else None
    headers = {"X-API-Key": api_key}
    if data is not None:
        headers["Content-Type"] = "application/json"
    req = urllib.request.Request(url, data=data, headers=headers, method=method)
    with urllib.request.urlopen(req, timeout=60) as resp:
        return json.loads(resp.read().decode("utf-8"))


def _safe_extract_zip(zip_path: Path, target_dir: Path) -> None:
    """Extract zip safely while blocking zip-slip path traversal."""
    root = target_dir.resolve()
    with zipfile.ZipFile(zip_path, "r") as zf:
        for member in zf.infolist():
            dest = (root / member.filename).resolve()
            if root not in dest.parents and dest != root:
                raise RuntimeError(f"Blocked unsafe zip entry: {member.filename}")
        zf.extractall(root)


def _force_rmtree(path: Path) -> None:
    """Remove a directory tree on Windows/POSIX even if files are marked read-only."""
    def _on_err(func: Any, p: str, _exc: Any) -> None:
        try:
            os.chmod(p, stat.S_IWRITE)
            func(p)
        except OSError:
            pass
    shutil.rmtree(path, onerror=_on_err)


def _check_tools() -> int:
    tools = ["python", "ffmpeg", "ffprobe", "node", "npm", "npx"]
    missing = []
    print(f"{'Tool':<10} {'Status':<8} Path")
    print("-" * 64)
    for t in tools:
        found = shutil.which(t)
        if found:
            print(f"{t:<10} {'OK':<8} {found}")
        else:
            print(f"{t:<10} {'MISSING':<8} not found on PATH")
            missing.append(t)
    return 0 if not missing else 1


def _render_job(args: argparse.Namespace) -> int:
    cfg = _load_config()
    server_url = (args.server or cfg.get("server_url", "")).rstrip("/")
    api_key = args.api_key or cfg.get("api_key", "")
    output_dir = Path(args.output_dir).expanduser().resolve()
    output_dir.mkdir(parents=True, exist_ok=True)

    job_id = args.job_id
    bundle_url = args.bundle_url
    progress_url = ""
    complete_url = ""
    active_pipeline = args.pipeline or "2.5d"

    if not bundle_url:
        if not server_url or not api_key:
            raise SystemExit("Missing --server/--api-key (or run setup.ps1 to save ~/.genanim/config.json).")
        if not job_id:
            if not args.pipeline or not args.title or not args.script:
                raise SystemExit("Provide either --bundle-url OR (--pipeline, --title, --script).")
            created = _http_json(
                f"{server_url}/api/jobs",
                api_key=api_key,
                method="POST",
                payload={
                    "pipeline": args.pipeline,
                    "title": args.title,
                    "script": args.script,
                },
            )
            job_id = created["job_id"]
            bundle_url = created["bundle_url"]
            progress_url = created.get("progress_url", "")
            complete_url = created["complete_url"]
        else:
            raise SystemExit("Provide --bundle-url for an existing --job-id.")

    if not progress_url and server_url and job_id:
        progress_url = f"{server_url}/api/jobs/{job_id}/progress"
    if not complete_url and server_url and job_id:
        complete_url = f"{server_url}/api/jobs/{job_id}/complete"

    pipe_node = {"2.5d": "p25_rem", "2d": "p2d_ren", "roblox": "rb_eng"}.get(active_pipeline, "p25_rem")
    prep_node = {"2.5d": "p25_shim", "2d": "p2d_shim", "roblox": "rb_voice"}.get(active_pipeline, "p25_shim")
    out_node = {"2.5d": "out_25d", "2d": "out_2d", "roblox": "out_rb"}.get(active_pipeline, "out_25d")

    def report(stage: str, tool: str, active_nodes: list[str], progress: float, detail: str = "") -> None:
        if not progress_url or not api_key:
            return
        try:
            _http_json(
                progress_url,
                api_key=api_key,
                method="POST",
                payload={
                    "stage": stage,
                    "tool": tool,
                    "active_nodes": active_nodes,
                    "progress": progress,
                    "detail": detail,
                },
            )
        except (urllib.error.URLError, OSError):
            pass

    temp_root = Path(tempfile.mkdtemp(prefix=f"genanim-job-{job_id or 'local'}-"))
    zip_path = temp_root / "bundle.zip"
    work_dir = temp_root / "work"
    work_dir.mkdir(parents=True, exist_ok=True)
    final_mp4: Path | None = None
    status = "failed"
    detail = ""

    try:
        print("[1/4] Downloading signed intermediates into temp workspace...")
        report(
            "Downloading temporary job files",
            "Tool & Path Finder",
            ["resolve", "core"],
            20,
            "Fetching single-job intermediates into isolated temp folder.",
        )
        urllib.request.urlretrieve(bundle_url, zip_path)
        report(
            "Unpacking & preparing scenes",
            "Planner & Checks",
            ["core", "venv", prep_node],
            35,
            "Safely extracting job bundle for local GPU rendering.",
        )
        _safe_extract_zip(zip_path, work_dir)
        zip_path.unlink(missing_ok=True)

        temp_out = work_dir / "render_output.mp4"
        manifest_path = work_dir / "manifest.json"
        entry_script = ""
        if manifest_path.is_file():
            try:
                entry_script = str(json.loads(manifest_path.read_text(encoding="utf-8")).get("entry_script", ""))
            except (OSError, json.JSONDecodeError):
                entry_script = ""

        if args.render_cmd:
            cmd_str = args.render_cmd.format(work_dir=str(work_dir), output=str(temp_out))
            print("[2/4] Running custom local GPU render command...")
            report(
                "Rendering video on user's GPU",
                "Local Renderer & FFmpeg",
                ["venv", "node", "ffmpeg", pipe_node],
                60,
                "Running selected pipeline renderer and encoding video.",
            )
            proc = subprocess.run(shlex.split(cmd_str, posix=(os.name != "nt")), check=False)
            if proc.returncode != 0:
                raise RuntimeError(f"Render command exited with code {proc.returncode}.")
        elif entry_script and (work_dir / entry_script).is_file():
            print(f"[2/4] Running bundled {active_pipeline} renderer on your GPU...")
            report(
                "Rendering video on user's GPU",
                "Bundled Style Renderer & FFmpeg",
                ["venv", "node", "ffmpeg", pipe_node],
                60,
                "Rendering frames locally inside isolated temp folder.",
            )
            script_path = (work_dir / entry_script).resolve()
            if work_dir.resolve() not in script_path.parents:
                raise RuntimeError("Blocked unsafe entry_script path in manifest.json.")
            tools_py = _resolve_tools_python()
            proc = subprocess.run(
                [tools_py, str(script_path), "--work-dir", str(work_dir), "--output", str(temp_out)],
                cwd=work_dir,
                check=False,
            )
            if proc.returncode != 0:
                raise RuntimeError(f"Bundled renderer exited with code {proc.returncode}.")
        else:
            raise RuntimeError("Job bundle is missing manifest entry_script and no --render-cmd was given.")

        if not temp_out.is_file():
            raise RuntimeError("Render finished but no MP4 was created at {output}.")

        final_mp4 = output_dir / f"{job_id or 'video'}.mp4"
        print(f"[3/4] Moving final MP4 to {final_mp4}...")
        report(
            "Saving final MP4",
            "Video & Audio Engine (FFmpeg)",
            ["ffmpeg", out_node],
            92,
            "Moving finished MP4 into output folder.",
        )
        shutil.move(str(temp_out), str(final_mp4))
        status = "done"
        detail = "Rendered and cleaned up temp intermediates."
        print(f"DONE: {final_mp4}")
        return 0
    except Exception as exc:
        detail = str(exc)
        print(f"ERROR: {detail}")
        return 1
    finally:
        print("[4/4] Deleting temporary renderer & intermediate files from local disk...")
        _force_rmtree(temp_root)
        if complete_url and api_key:
            try:
                _http_json(
                    complete_url,
                    api_key=api_key,
                    method="POST",
                    payload={
                        "status": status,
                        "detail": detail,
                        "output_filename": final_mp4.name if final_mp4 else "",
                    },
                )
            except (urllib.error.URLError, OSError):
                pass


def main() -> int:
    parser = argparse.ArgumentParser(description="GenAnimation ephemeral local GPU runner")
    sub = parser.add_subparsers(dest="cmd", required=True)

    sub.add_parser("check", help="Check required local tools on PATH")

    rp = sub.add_parser("render-job", help="Download signed bundle, render locally, delete intermediates")
    rp.add_argument("--server", default="", help="Private server base URL")
    rp.add_argument("--api-key", default="", help="User API key")
    rp.add_argument("--job-id", default="", help="Existing job ID (optional)")
    rp.add_argument("--bundle-url", default="", help="Signed bundle URL (optional)")
    rp.add_argument("--pipeline", choices=["2.5d", "2d", "roblox"], default="")
    rp.add_argument("--title", default="")
    rp.add_argument("--script", default="")
    rp.add_argument("--output-dir", default="./output", help="Folder where ONLY the final .mp4 is saved")
    rp.add_argument(
        "--render-cmd",
        default="",
        help='Local renderer command template supporting {work_dir} and {output}',
    )

    args = parser.parse_args()
    if args.cmd == "check":
        return _check_tools()
    return _render_job(args)


if __name__ == "__main__":
    raise SystemExit(main())
