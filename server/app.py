"""Private GenAnimation Job Server (FastAPI).

Keeps pipeline templates, orchestration logic, and ALL intermediate elements
on the server. Issues short-lived HMAC-signed single-job bundles to the
user's local ephemeral GPU runner, which renders to MP4 and deletes its temp
copy immediately afterward.
"""

from __future__ import annotations

import hashlib
import hmac
import io
import json
import os
import re
import secrets
import time
import uuid
import zipfile
from pathlib import Path
from typing import Any, Literal

from fastapi import Depends, FastAPI, Header, HTTPException, Query, Request
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field

BASE_DIR = Path(__file__).resolve().parent
WORKSPACE_ROOT = BASE_DIR.parent


def _load_dotenv(dotenv_path: Path) -> None:
    """Minimal stdlib .env loader; never overrides existing environment vars."""
    if not dotenv_path.is_file():
        return
    for raw in dotenv_path.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        key = key.strip()
        value = value.strip().strip('"').strip("'")
        if key and key not in os.environ:
            os.environ[key] = value


_load_dotenv(BASE_DIR / ".env")

JOBS_DIR = Path(os.getenv("GENANIM_JOBS_DIR", str(BASE_DIR / "jobs")))
if not JOBS_DIR.is_absolute():
    JOBS_DIR = BASE_DIR / JOBS_DIR

BUNDLE_TTL_SECONDS = int(os.getenv("GENANIM_BUNDLE_TTL_SECONDS", "900"))
SIGNING_SECRET = os.getenv("GENANIM_SIGNING_SECRET") or secrets.token_hex(32)
RAW_API_KEYS = os.getenv("GENANIM_API_KEYS", "")
VALID_API_KEYS = {k.strip() for k in RAW_API_KEYS.split(",") if k.strip()}

app = FastAPI(title="GenAnimation Private Job Server", version="0.2.0")


class CreateJobRequest(BaseModel):
    pipeline: Literal["2.5d", "2d", "roblox"]
    title: str = Field(..., min_length=1, max_length=120)
    script: str = Field(..., min_length=1, max_length=20000)
    options: dict[str, Any] = Field(default_factory=dict)


class CompleteJobRequest(BaseModel):
    status: Literal["done", "failed"]
    detail: str = Field(default="", max_length=2000)
    output_filename: str = Field(default="", max_length=255)


def require_api_key(x_api_key: str = Header(default="", alias="X-API-Key")) -> str:
    if not VALID_API_KEYS:
        raise HTTPException(
            status_code=503,
            detail="Server misconfigured: set GENANIM_API_KEYS before accepting requests.",
        )
    if not any(hmac.compare_digest(x_api_key, key) for key in VALID_API_KEYS):
        raise HTTPException(status_code=401, detail="Invalid or missing X-API-Key.")
    return x_api_key


def _sign_bundle(job_id: str, expires: int) -> str:
    msg = f"{job_id}:{expires}".encode("utf-8")
    return hmac.new(SIGNING_SECRET.encode("utf-8"), msg, hashlib.sha256).hexdigest()


def _verify_signature(job_id: str, expires: int, sig: str) -> None:
    if int(time.time()) > expires:
        raise HTTPException(status_code=403, detail="Signed bundle URL has expired.")
    expected = _sign_bundle(job_id, expires)
    if not hmac.compare_digest(expected, sig):
        raise HTTPException(status_code=403, detail="Invalid bundle signature.")


def _safe_job_dir(job_id: str) -> Path:
    if not job_id or "/" in job_id or "\\" in job_id or ".." in job_id:
        raise HTTPException(status_code=400, detail="Invalid job_id.")
    job_dir = (JOBS_DIR / job_id).resolve()
    if JOBS_DIR.resolve() not in job_dir.parents:
        raise HTTPException(status_code=400, detail="Invalid job path.")
    return job_dir


def _split_script_lines(script: str) -> list[str]:
    """Split a script into clean non-empty narration lines/sentences."""
    lines: list[str] = []
    for raw_line in script.splitlines():
        cleaned = raw_line.strip()
        if not cleaned:
            continue
        parts = [p.strip() for p in re.split(r"(?<=[.!?।])\s+", cleaned) if p.strip()]
        lines.extend(parts or [cleaned])
    return lines or [script.strip()]


def _slugify(text: str) -> str:
    slug = re.sub(r"[^a-zA-Z0-9]+", "_", text.lower()).strip("_")
    return slug[:48] or "episode"


def _write_json(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")


def _build_25d_intermediates(req: CreateJobRequest, job_id: str, out_dir: Path) -> list[str]:
    opts = req.options
    ep_id = f"{_slugify(req.title)}_{job_id[:6]}"
    lines = _split_script_lines(req.script)
    scenes = [
        {
            "scene_id": f"s{idx:02d}",
            "caption": line.upper(),
            "spoken_text": line,
            "duration_sec": max(2.2, round(len(line.split()) * 0.42, 2)),
            "sfx": "whoosh" if idx == 0 else ("triumph" if idx == len(lines) - 1 else "footstep"),
        }
        for idx, line in enumerate(lines)
    ]
    episode = {
        "episode_id": ep_id,
        "title": req.title,
        "style": str(opts.get("style", "remotion_stickman")),
        "composition_id": str(opts.get("composition_id", "StandOutFromCrowd")),
        "moral": str(opts.get("moral", lines[-1])),
        "resolution": {"width": int(opts.get("width", 1080)), "height": int(opts.get("height", 1920))},
        "fps": int(opts.get("fps", 30)),
        "scenes": scenes,
    }
    _write_json(out_dir / "episode.json", episode)
    return ["episode.json"]


def _build_2d_intermediates(req: CreateJobRequest, job_id: str, out_dir: Path) -> list[str]:
    opts = req.options
    ep_id = f"{_slugify(req.title)}_{job_id[:6]}"
    lines = _split_script_lines(req.script)
    tts_backend = str(opts.get("voice_backend", "edge_hindi"))
    voice_name = str(opts.get("voice_name", "hi-IN-MadhurNeural"))
    scenes = [
        {
            "scene_id": f"s{idx:02d}",
            "stage": f"stage_{idx:02d}",
            "speaker": "narrator",
            "tts_backend": tts_backend,
            "emotion": "hook_intense" if idx == 0 else ("devotion" if idx == len(lines) - 1 else "narration"),
            "caption": line.upper(),
            "spoken_text": line,
            "voice_name": voice_name,
            "pad_before": 0.14,
            "pad_after": 0.36,
            "sfx": "hook_impact" if idx == 0 else "bell",
        }
        for idx, line in enumerate(lines)
    ]
    episode = {
        "episode_id": ep_id,
        "title": req.title,
        "series": str(opts.get("series", "GenAnimation 2D")),
        "part": int(opts.get("part", 1)),
        "total_parts": int(opts.get("total_parts", 1)),
        "aspect_ratio": str(opts.get("aspect_ratio", "16:9")),
        "style": str(opts.get("style", "tholu_bommalata_shadow_puppet")),
        "scenes": scenes,
    }
    _write_json(out_dir / "episode.json", episode)
    return ["episode.json"]


def _build_roblox_intermediates(req: CreateJobRequest, job_id: str, out_dir: Path) -> list[str]:
    opts = req.options
    lines = _split_script_lines(req.script)
    beats = [
        {
            "index": idx,
            "line": line,
            "place": str(opts.get("place", "town square")),
            "style": "cinematic",
            "scene": "hook" if idx == 0 else f"beat_{idx:02d}",
            "see": line,
            "shots": [
                {
                    "on": 0,
                    "who": [],
                    "subject": str(opts.get("place", "town square")),
                    "camera": "wide" if idx == 0 else "front",
                    "frame": "wide" if idx == 0 else "medium",
                    "duration": max(2.2, round(len(line.split()) * 0.42, 2)),
                }
            ],
        }
        for idx, line in enumerate(lines)
    ]
    story = {
        "title": req.title,
        "format": str(opts.get("format", "vertical")),
        "fps": int(opts.get("fps", 30)),
        "genre": str(opts.get("genre", "comedy")),
        "premise": req.script[:400],
        "captionCase": "upper",
        "captionSize": 0.08,
        "captionY": 0.78,
        "captionKeyColor": "#E8452C",
        "captionColor": "#FFE600",
        "captionStroke": 0.18,
        "captionShadow": 0.35,
        "captionWords": 3,
        "captions": True,
        "music": "score",
        "cast": opts.get("cast", [{"name": "narrator", "outfit": "press", "role": "kid", "personality": "calm"}]),
        "beats": beats,
    }
    _write_json(out_dir / "story.json", story)
    return ["story.json"]


def _build_intermediates(req: CreateJobRequest, job_id: str, job_dir: Path) -> None:
    """Create pipeline-specific intermediate elements for a single job on the server."""
    intermediates = job_dir / "intermediates"
    intermediates.mkdir(parents=True, exist_ok=True)

    if req.pipeline == "2.5d":
        files = _build_25d_intermediates(req, job_id, intermediates)
        entry_file = "episode.json"
    elif req.pipeline == "2d":
        files = _build_2d_intermediates(req, job_id, intermediates)
        entry_file = "episode.json"
    else:
        files = _build_roblox_intermediates(req, job_id, intermediates)
        entry_file = "story.json"

    manifest = {
        "job_id": job_id,
        "pipeline": req.pipeline,
        "title": req.title,
        "entry_file": entry_file,
        "files": files,
        "generated_at": time.time(),
    }
    _write_json(intermediates / "manifest.json", manifest)


@app.get("/")
def root() -> dict[str, Any]:
    return {
        "service": "GenAnimation Private Job Server",
        "status": "online",
        "pipelines": ["2.5d", "2d", "roblox"],
        "endpoints": {
            "health": "/health",
            "docs": "/docs",
            "create_job": "POST /api/jobs",
            "get_job": "GET /api/jobs/{job_id}",
            "download_bundle": "GET /api/jobs/{job_id}/bundle?expires=...&sig=...",
            "complete_job": "POST /api/jobs/{job_id}/complete",
        },
    }


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/api/jobs")
def create_job(
    req: CreateJobRequest,
    request: Request,
    _key: str = Depends(require_api_key),
) -> dict[str, Any]:
    job_id = uuid.uuid4().hex
    job_dir = _safe_job_dir(job_id)
    job_dir.mkdir(parents=True, exist_ok=True)

    _build_intermediates(req, job_id, job_dir)

    meta = {
        "job_id": job_id,
        "pipeline": req.pipeline,
        "title": req.title,
        "status": "ready",
        "created_at": time.time(),
        "updated_at": time.time(),
        "detail": "",
    }
    _write_json(job_dir / "status.json", meta)

    expires = int(time.time()) + BUNDLE_TTL_SECONDS
    sig = _sign_bundle(job_id, expires)
    base = str(request.base_url).rstrip("/")

    return {
        "job_id": job_id,
        "pipeline": req.pipeline,
        "status": "ready",
        "expires_at": expires,
        "bundle_url": f"{base}/api/jobs/{job_id}/bundle?expires={expires}&sig={sig}",
        "complete_url": f"{base}/api/jobs/{job_id}/complete",
    }


@app.get("/api/jobs/{job_id}/bundle")
def download_bundle(
    job_id: str,
    expires: int = Query(...),
    sig: str = Query(...),
) -> StreamingResponse:
    _verify_signature(job_id, expires, sig)
    job_dir = _safe_job_dir(job_id)
    intermediates = job_dir / "intermediates"
    if not intermediates.is_dir():
        raise HTTPException(status_code=404, detail="Job bundle not found.")

    mem = io.BytesIO()
    with zipfile.ZipFile(mem, mode="w", compression=zipfile.ZIP_DEFLATED) as zf:
        for file_path in sorted(intermediates.rglob("*")):
            if file_path.is_file():
                arcname = file_path.relative_to(intermediates).as_posix()
                zf.write(file_path, arcname=arcname)
    mem.seek(0)

    headers = {
        "Content-Disposition": f'attachment; filename="genanim-{job_id}.zip"',
        "Cache-Control": "no-store",
    }
    return StreamingResponse(mem, media_type="application/zip", headers=headers)


@app.post("/api/jobs/{job_id}/complete")
def complete_job(
    job_id: str,
    body: CompleteJobRequest,
    _key: str = Depends(require_api_key),
) -> dict[str, Any]:
    job_dir = _safe_job_dir(job_id)
    status_file = job_dir / "status.json"
    if not status_file.is_file():
        raise HTTPException(status_code=404, detail="Job not found.")

    meta = json.loads(status_file.read_text(encoding="utf-8"))
    meta["status"] = body.status
    meta["detail"] = body.detail
    meta["output_filename"] = body.output_filename
    meta["updated_at"] = time.time()
    _write_json(status_file, meta)
    return meta


@app.get("/api/jobs/{job_id}")
def get_job(job_id: str, _key: str = Depends(require_api_key)) -> dict[str, Any]:
    job_dir = _safe_job_dir(job_id)
    status_file = job_dir / "status.json"
    if not status_file.is_file():
        raise HTTPException(status_code=404, detail="Job not found.")
    return json.loads(status_file.read_text(encoding="utf-8"))
