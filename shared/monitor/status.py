"""Shared real-time monitor status writer for all GenAnimation pipelines."""

from __future__ import annotations

import argparse
import json
import math
import time
from pathlib import Path
from typing import Any

MONITOR_DIR = Path(__file__).resolve().parent
STATUS_FILE = MONITOR_DIR / "active_job.json"


def _write_json_atomic(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    text = json.dumps(payload, indent=2)
    tmp = path.with_suffix(".tmp")
    for attempt in range(4):
        try:
            tmp.write_text(text, encoding="utf-8")
            tmp.replace(path)
            return
        except PermissionError:
            time.sleep(0.02 * (attempt + 1))
    try:
        path.write_text(text, encoding="utf-8")
    except OSError:
        pass


def read_status() -> dict[str, Any]:
    if not STATUS_FILE.is_file():
        return {
            "flow": "all",
            "state": "idle",
            "tool": "STANDBY — READY",
            "task": "Waiting for video job...",
            "detail": "POLL: /api/status (750ms)",
            "percent": 0.0,
            "elapsed_sec": 0.0,
            "eta_sec": None,
            "active_nodes": [],
            "done_nodes": [],
            "updated_at": time.time(),
        }
    try:
        data = json.loads(STATUS_FILE.read_text(encoding="utf-8"))
        if data.get("state") == "running" and data.get("started_at"):
            elapsed = max(0.0, time.time() - float(data["started_at"]))
            data["elapsed_sec"] = round(elapsed, 1)
            pct = float(data.get("percent", 0.0))
            if pct > 2.0:
                data["eta_sec"] = round(max(0.0, elapsed * (100.0 - pct) / pct), 1)
        return data
    except (OSError, json.JSONDecodeError):
        return {"flow": "all", "state": "idle", "tool": "STANDBY", "task": "Idle", "percent": 0.0, "active_nodes": [], "done_nodes": []}


def set_status(
    *,
    flow: str = "all",
    state: str = "running",
    tool: str = "",
    task: str = "",
    percent: float = 0.0,
    active_nodes: list[str] | None = None,
    done_nodes: list[str] | None = None,
    detail: str = "",
    started_at: float | None = None,
    reset_timer: bool = False,
) -> dict[str, Any]:
    now = time.time()
    prev = read_status() if not reset_timer else {}
    t0 = started_at if started_at is not None else (
        now if (reset_timer or prev.get("state") != "running" or prev.get("flow") != flow)
        else float(prev.get("started_at", now))
    )
    raw_pct = float(percent)
    pct = max(0.0, min(100.0, raw_pct)) if math.isfinite(raw_pct) else 0.0
    elapsed = max(0.0, now - t0)
    eta: float | None = None
    if state == "running" and pct > 2.0:
        eta = round(max(0.0, elapsed * (100.0 - pct) / pct), 1)
    elif state == "done":
        eta = 0.0

    payload: dict[str, Any] = {
        "flow": flow,
        "state": state,
        "tool": tool,
        "task": task,
        "detail": detail,
        "percent": round(pct, 1),
        "elapsed_sec": round(elapsed, 1),
        "eta_sec": eta,
        "started_at": t0,
        "active_nodes": list(active_nodes or []),
        "done_nodes": list(done_nodes or []),
        "updated_at": now,
    }
    _write_json_atomic(STATUS_FILE, payload)
    return payload


def main() -> None:
    p = argparse.ArgumentParser(description="Update GenAnimation live monitor status")
    p.add_argument("--flow", default="all", choices=["all", "p25d", "p2d", "roblox", "shared"])
    p.add_argument("--state", default="running", choices=["idle", "running", "done", "error"])
    p.add_argument("--tool", default="")
    p.add_argument("--task", default="")
    p.add_argument("--percent", type=float, default=0.0)
    p.add_argument("--active", default="", help="Comma-separated active node IDs")
    p.add_argument("--done", default="", help="Comma-separated completed node IDs")
    p.add_argument("--detail", default="")
    p.add_argument("--reset", action="store_true")
    args = p.parse_args()

    set_status(
        flow=args.flow,
        state=args.state,
        tool=args.tool,
        task=args.task,
        percent=args.percent,
        active_nodes=[x.strip() for x in args.active.split(",") if x.strip()],
        done_nodes=[x.strip() for x in args.done.split(",") if x.strip()],
        detail=args.detail,
        reset_timer=args.reset,
    )


if __name__ == "__main__":
    main()
