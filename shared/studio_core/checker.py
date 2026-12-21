"""Shared environment, GPU, tool path, and local ComfyUI connectivity checker."""

from __future__ import annotations

import json
import shutil
import subprocess
import sys
import urllib.error
import urllib.request
from dataclasses import dataclass
from pathlib import Path

from studio_core.config import StudioConfig


@dataclass(slots=True)
class CheckResult:
    name: str
    status: str  # OK | WARN | MISSING | OFFLINE
    detail: str


def _resolve_binary(value: str) -> str | None:
    if not value:
        return None
    if Path(value).is_file():
        return value
    return shutil.which(value)


def _check_python() -> CheckResult:
    ver = f"{sys.version_info.major}.{sys.version_info.minor}.{sys.version_info.micro}"
    if sys.version_info.major == 3 and sys.version_info.minor == 12:
        return CheckResult("Python", "OK", f"{ver} ({sys.executable})")
    return CheckResult("Python", "WARN", f"Expected 3.12, got {ver} ({sys.executable})")


def _check_gpu() -> CheckResult:
    nvsmi = shutil.which("nvidia-smi")
    if not nvsmi:
        return CheckResult("GPU (NVIDIA)", "MISSING", "nvidia-smi not found on PATH")
    try:
        out = subprocess.check_output(
            [nvsmi, "--query-gpu=name,memory.total,memory.free,driver_version", "--format=csv,noheader"],
            text=True,
            timeout=5,
        ).strip()
        return CheckResult("GPU (NVIDIA)", "OK", out.splitlines()[0] if out else "Detected")
    except (subprocess.SubprocessError, OSError) as exc:
        return CheckResult("GPU (NVIDIA)", "WARN", f"nvidia-smi failed: {exc}")


def _check_cli_tool(name: str, configured: str) -> CheckResult:
    resolved = _resolve_binary(configured)
    if not resolved:
        return CheckResult(name, "MISSING", f"Not found: {configured}")
    try:
        first = subprocess.check_output([resolved, "-version"], text=True, timeout=5, stderr=subprocess.STDOUT).splitlines()[0]
    except Exception:
        first = resolved
    return CheckResult(name, "OK", first)


def _check_app_path(name: str, configured: str) -> CheckResult:
    if configured and Path(configured).is_file():
        return CheckResult(name, "OK", configured)
    return CheckResult(name, "MISSING", f"Not found: {configured or '<unset>'}")


def _check_comfyui(cfg: StudioConfig) -> CheckResult:
    launcher_ok = bool(cfg.comfyui_launcher and Path(cfg.comfyui_launcher).is_file())
    url = f"{cfg.comfyui_url.rstrip('/')}/system_stats"
    try:
        req = urllib.request.Request(url, method="GET")
        with urllib.request.urlopen(req, timeout=2.0) as resp:
            if resp.status == 200:
                payload = json.loads(resp.read().decode("utf-8", errors="replace"))
                ver = payload.get("system", {}).get("comfyui_version", "unknown")
                return CheckResult("ComfyUI API", "OK", f"Online at {cfg.comfyui_url} (v{ver})")
    except (urllib.error.URLError, TimeoutError, OSError, json.JSONDecodeError):
        pass

    if launcher_ok:
        return CheckResult(
            "ComfyUI API",
            "OFFLINE",
            f"Installed at {cfg.comfyui_launcher}, server not running ({cfg.comfyui_url})",
        )
    return CheckResult("ComfyUI API", "MISSING", f"Launcher not found and {cfg.comfyui_url} unreachable")


def run_all_checks(cfg: StudioConfig) -> list[CheckResult]:
    """Run all local environment and tool connectivity checks."""
    return [
        _check_python(),
        _check_gpu(),
        _check_cli_tool("FFmpeg", cfg.ffmpeg),
        _check_cli_tool("FFprobe", cfg.ffprobe),
        _check_comfyui(cfg),
        _check_app_path("Krita", cfg.krita),
        _check_app_path("OpenToonz", cfg.opentoonz),
        _check_app_path("Audacity", cfg.audacity),
        _check_app_path("Kdenlive", cfg.kdenlive),
    ]


def format_checks(results: list[CheckResult]) -> str:
    lines = [f"{'Component':<14} {'Status':<8} Detail", "-" * 72]
    for r in results:
        lines.append(f"{r.name:<14} {r.status:<8} {r.detail}")
    return "\n".join(lines)
