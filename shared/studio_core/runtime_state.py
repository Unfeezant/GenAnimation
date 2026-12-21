"""Shared live runtime job progress and active tool detection."""

from __future__ import annotations

import json
import subprocess
import time
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any

from studio_core.config import StudioConfig


def progress_file(cfg: StudioConfig) -> Path:
    return cfg.projects_dir / "_runtime" / "active_job.json"


def update_job_progress(
    progress_path: Path,
    tool: str,
    task: str,
    progress: float,
    started_at: float,
    state: str = "running",
    detail: str = "",
) -> None:
    """Atomically write current job progress and computed ETA."""
    progress_path.parent.mkdir(parents=True, exist_ok=True)
    clamped = max(0.0, min(1.0, float(progress)))
    elapsed = max(0.0, time.time() - started_at)
    eta_sec: float | None = None
    if state == "running" and clamped > 0.02:
        eta_sec = max(0.0, elapsed * (1.0 - clamped) / clamped)
    elif state == "done":
        eta_sec = 0.0

    payload = {
        "tool": tool,
        "task": task,
        "progress": round(clamped, 4),
        "percent": round(clamped * 100, 1),
        "elapsed_sec": round(elapsed, 1),
        "eta_sec": round(eta_sec, 1) if eta_sec is not None else None,
        "state": state,
        "detail": detail,
        "updated_at": time.time(),
    }
    text = json.dumps(payload, indent=2)
    tmp = progress_path.with_suffix(".tmp")
    for attempt in range(4):
        try:
            tmp.write_text(text, encoding="utf-8")
            tmp.replace(progress_path)
            return
        except PermissionError:
            time.sleep(0.02 * (attempt + 1))
    # Best-effort fallback: never crash a render over a status file lock
    try:
        progress_path.write_text(text, encoding="utf-8")
    except OSError:
        pass


def read_active_job(cfg: StudioConfig) -> dict[str, Any]:
    pf = progress_file(cfg)
    if not pf.is_file():
        return {
            "tool": "None",
            "task": "Idle — no active studio render",
            "progress": 0.0,
            "percent": 0.0,
            "elapsed_sec": 0.0,
            "eta_sec": None,
            "state": "idle",
            "detail": "",
        }
    try:
        data = json.loads(pf.read_text(encoding="utf-8"))
        # Mark stale running jobs (> 120s without update) as idle
        if data.get("state") == "running" and (time.time() - float(data.get("updated_at", 0))) > 120:
            data["state"] = "idle"
            data["task"] = "Idle (last job timed out or closed)"
        return data
    except (OSError, json.JSONDecodeError):
        return {"tool": "None", "task": "Idle", "progress": 0.0, "percent": 0.0, "state": "idle"}


def detect_running_tools(cfg: StudioConfig) -> list[dict[str, Any]]:
    """Detect which studio tools are currently running locally."""
    watched = {
        "ffmpeg.exe": ("FFmpeg", "Video & audio rendering"),
        "krita.exe": ("Krita", "Illustration & layer cleanup"),
        "OpenToonz.exe": ("OpenToonz", "2D scene/camera animation"),
        "Audacity4.exe": ("Audacity", "Narration & audio editing"),
        "kdenlive.exe": ("Kdenlive", "Final timeline editing"),
    }
    running_procs: set[str] = set()
    try:
        out = subprocess.check_output(
            ["tasklist", "/FO", "CSV", "/NH"],
            text=True,
            timeout=3,
            stderr=subprocess.DEVNULL,
        )
        for line in out.splitlines():
            parts = [p.strip('"') for p in line.split('","')]
            if parts and parts[0]:
                running_procs.add(parts[0].lower())
    except Exception:
        pass

    tools: list[dict[str, Any]] = []
    for exe, (label, role) in watched.items():
        is_up = exe.lower() in running_procs
        tools.append({
            "name": label,
            "role": role,
            "status": "running" if is_up else "idle",
            "task": "Active process detected" if is_up else "Standby",
        })

    comfy_status = "offline"
    comfy_task = "Server not running"
    try:
        with urllib.request.urlopen(f"{cfg.comfyui_url.rstrip('/')}/queue", timeout=0.8) as resp:
            if resp.status == 200:
                q = json.loads(resp.read().decode("utf-8"))
                q_run = len(q.get("queue_running", []))
                q_pend = len(q.get("queue_pending", []))
                if q_run > 0:
                    comfy_status = "running"
                    comfy_task = f"Generating ({q_run} running, {q_pend} queued)"
                else:
                    comfy_status = "ready"
                    comfy_task = f"Online & idle ({cfg.comfyui_url})"
    except (urllib.error.URLError, TimeoutError, OSError, json.JSONDecodeError):
        pass

    tools.insert(0, {"name": "ComfyUI", "role": "Local AI image generation", "status": comfy_status, "task": comfy_task})
    return tools
