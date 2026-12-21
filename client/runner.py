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
import subprocess
import tempfile
import urllib.error
import urllib.request
import zipfile
from pathlib import Path
from typing import Any

CONFIG_PATH = Path.home() / ".genanim" / "config.json"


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
    complete_url = ""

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
            complete_url = created["complete_url"]
        else:
            raise SystemExit("Provide --bundle-url for an existing --job-id.")

    temp_root = Path(tempfile.mkdtemp(prefix=f"genanim-job-{job_id or 'local'}-"))
    zip_path = temp_root / "bundle.zip"
    work_dir = temp_root / "work"
    work_dir.mkdir(parents=True, exist_ok=True)
    final_mp4: Path | None = None
    status = "failed"
    detail = ""

    try:
        print(f"[1/4] Downloading signed intermediates into temp workspace...")
        urllib.request.urlretrieve(bundle_url, zip_path)
        _safe_extract_zip(zip_path, work_dir)
        zip_path.unlink(missing_ok=True)

        temp_out = work_dir / "render_output.mp4"
        if args.render_cmd:
            cmd_str = args.render_cmd.format(work_dir=str(work_dir), output=str(temp_out))
            print(f"[2/4] Running local GPU render command...")
            proc = subprocess.run(shlex.split(cmd_str, posix=(os.name != "nt")), check=False)
            if proc.returncode != 0:
                raise RuntimeError(f"Render command exited with code {proc.returncode}.")
        else:
            raise RuntimeError(
                "No --render-cmd specified. Pass your local compiled renderer command "
                "using placeholders {work_dir} and {output}."
            )

        if not temp_out.is_file():
            raise RuntimeError("Render finished but no MP4 was created at {output}.")

        final_mp4 = output_dir / f"{job_id or 'video'}.mp4"
        print(f"[3/4] Moving final MP4 to {final_mp4}...")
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
        print("[4/4] Deleting temporary intermediate files from local disk...")
        shutil.rmtree(temp_root, ignore_errors=True)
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
