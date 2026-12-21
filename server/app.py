"""Private GenAnimation Job Server (Hardened FastAPI).

Keeps pipeline templates, orchestration logic, and ALL intermediate elements
on the server while rendering runs on the USER's GPU/server.

Security controls:
  - Separate GENANIM_ADMIN_KEY (admin endpoints) vs GENANIM_API_KEYS (user keys)
  - Per-user job ownership (sha256(api_key)); blocks cross-user hijacking (403)
  - Per-user rate limiting, cooldown, max active jobs, and disk cleanup (429)
  - Short-lived HMAC-signed ONE-TIME bundle downloads (410 on replay)
  - Monotonic, locked progress updates (409 after completion, 400 on rollback)
"""

from __future__ import annotations

import hashlib
import hmac
import io
import json
import os
import re
import secrets
import shutil
import threading
import time
import uuid
import zipfile
from collections import defaultdict, deque
from pathlib import Path
from typing import Any, Literal

from fastapi import Depends, FastAPI, Header, HTTPException, Query, Request
from fastapi.responses import FileResponse, HTMLResponse
from starlette.background import BackgroundTask
from pydantic import BaseModel, Field

BASE_DIR = Path(__file__).resolve().parent
WORKSPACE_ROOT = BASE_DIR.parent
UI_FILE = BASE_DIR / "ui.html"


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

KEYS_FILE = Path(os.getenv("GENANIM_KEYS_FILE", str(BASE_DIR / "keys.json")))
if not KEYS_FILE.is_absolute():
    KEYS_FILE = BASE_DIR / KEYS_FILE
INITIAL_KEY_COUNT = int(os.getenv("GENANIM_INITIAL_KEY_COUNT", "25"))
KEY_CLAIM_COOLDOWN_SEC = int(os.getenv("GENANIM_KEY_CLAIM_COOLDOWN_SEC", "86400"))

BUNDLE_TTL_SECONDS = int(os.getenv("GENANIM_BUNDLE_TTL_SECONDS", "900"))
MAX_ACTIVE_JOBS_PER_USER = int(os.getenv("GENANIM_MAX_ACTIVE_JOBS_PER_USER", "1"))
MAX_JOBS_PER_HOUR = int(os.getenv("GENANIM_MAX_JOBS_PER_HOUR", "10"))
MIN_JOB_INTERVAL_SEC = float(os.getenv("GENANIM_MIN_JOB_INTERVAL_SEC", "15"))
JOB_RETENTION_SEC = int(os.getenv("GENANIM_JOB_RETENTION_SEC", "86400"))
MAX_STORED_JOBS = int(os.getenv("GENANIM_MAX_STORED_JOBS", "200"))

SIGNING_SECRET = os.getenv("GENANIM_SIGNING_SECRET") or secrets.token_hex(32)
ADMIN_KEY = os.getenv("GENANIM_ADMIN_KEY", "").strip()
RAW_API_KEYS = os.getenv("GENANIM_API_KEYS", "")
STATIC_USER_KEYS = {k.strip() for k in RAW_API_KEYS.split(",") if k.strip()}

_RATE_LOCK = threading.Lock()
_KEYS_LOCK = threading.Lock()
_JOB_TIMESTAMPS: dict[str, deque[float]] = defaultdict(deque)
_LAST_PROGRESS_TS: dict[str, float] = {}

app = FastAPI(
    title="GenAnimation Private Job Server",
    version="0.3.0",
    docs_url=None,
    redoc_url=None,
    openapi_url=None,
)


class CreateJobRequest(BaseModel):
    pipeline: Literal["2.5d", "2d", "roblox"]
    title: str = Field(..., min_length=1, max_length=120)
    script: str = Field(..., min_length=1, max_length=20000)
    options: dict[str, Any] = Field(default_factory=dict)


class CompleteJobRequest(BaseModel):
    status: Literal["done", "failed"]
    detail: str = Field(default="", max_length=2000)
    output_filename: str = Field(default="", max_length=255)


class ProgressJobRequest(BaseModel):
    stage: str = Field(default="Preparing", max_length=120)
    tool: str = Field(default="", max_length=120)
    active_nodes: list[str] = Field(default_factory=list, max_length=12)
    progress: float = Field(..., ge=0.0, le=100.0)
    eta_sec: float | None = Field(default=None, ge=0.0)
    detail: str = Field(default="", max_length=500)


def _load_key_pool() -> list[dict[str, Any]]:
    if not KEYS_FILE.is_file():
        return []
    try:
        data = json.loads(KEYS_FILE.read_text(encoding="utf-8"))
        return data if isinstance(data, list) else []
    except (OSError, json.JSONDecodeError):
        return []


def _save_key_pool(pool: list[dict[str, Any]]) -> None:
    KEYS_FILE.parent.mkdir(parents=True, exist_ok=True)
    tmp = KEYS_FILE.with_suffix(".tmp")
    tmp.write_text(json.dumps(pool, indent=2), encoding="utf-8")
    tmp.replace(KEYS_FILE)


def _ensure_initial_key_pool() -> None:
    """Seed an initial random user API key pool on fresh deploys (e.g. Render)."""
    if KEYS_FILE.is_file() or INITIAL_KEY_COUNT <= 0:
        return
    now = time.time()
    pool: list[dict[str, Any]] = []
    seen: set[str] = set()
    while len(pool) < INITIAL_KEY_COUNT:
        candidate = "ga_" + secrets.token_urlsafe(24)
        if candidate in seen:
            continue
        seen.add(candidate)
        pool.append({"key": candidate, "status": "available", "created_at": now})
    _save_key_pool(pool)


_ensure_initial_key_pool()


def _client_ip_hash(request: Request) -> str:
    fwd = request.headers.get("cf-connecting-ip") or request.headers.get("x-forwarded-for", "").split(",")[0].strip()
    ip = fwd or (request.client.host if request.client else "unknown")
    return hashlib.sha256(f"{SIGNING_SECRET}:{ip}".encode("utf-8")).hexdigest()[:24]


def _mask_key(key: str) -> str:
    if len(key) <= 10:
        return "***"
    return f"{key[:6]}...{key[-4:]}"


def _hash_key(api_key: str) -> str:
    return hashlib.sha256(api_key.encode("utf-8")).hexdigest()[:24]


def _is_admin_key(candidate: str) -> bool:
    return bool(ADMIN_KEY and candidate and hmac.compare_digest(candidate, ADMIN_KEY))


def _is_user_key(candidate: str) -> bool:
    if not candidate:
        return False
    if any(hmac.compare_digest(candidate, k) for k in STATIC_USER_KEYS):
        return True
    with _KEYS_LOCK:
        for entry in _load_key_pool():
            if entry.get("status") == "claimed" and hmac.compare_digest(candidate, str(entry.get("key", ""))):
                return True
    return False


def require_admin_key(x_api_key: str = Header(default="", alias="X-API-Key")) -> str:
    if not ADMIN_KEY:
        raise HTTPException(status_code=503, detail="Admin key is not configured.")
    if not _is_admin_key(x_api_key):
        # User keys get 403; missing/unknown keys get 401
        if _is_user_key(x_api_key):
            raise HTTPException(status_code=403, detail="Admin privileges required.")
        raise HTTPException(status_code=401, detail="Invalid or missing X-API-Key.")
    return x_api_key


def require_user_key(x_api_key: str = Header(default="", alias="X-API-Key")) -> str:
    if not STATIC_USER_KEYS and not ADMIN_KEY and not _load_key_pool():
        raise HTTPException(
            status_code=503,
            detail="Server misconfigured: set GENANIM_API_KEYS before accepting requests.",
        )
    if _is_user_key(x_api_key) or _is_admin_key(x_api_key):
        return x_api_key
    raise HTTPException(status_code=401, detail="Invalid or missing X-API-Key.")


def _assert_job_owner(meta: dict[str, Any], caller_key: str) -> None:
    if _is_admin_key(caller_key):
        return
    owner_hash = str(meta.get("owner_hash", ""))
    if not owner_hash or not hmac.compare_digest(owner_hash, _hash_key(caller_key)):
        raise HTTPException(status_code=403, detail="You do not own this job.")


def _enforce_rate_limit(owner_hash: str) -> None:
    now = time.time()
    cutoff = now - 3600.0
    with _RATE_LOCK:
        dq = _JOB_TIMESTAMPS[owner_hash]
        while dq and dq[0] < cutoff:
            dq.popleft()
        if dq and MIN_JOB_INTERVAL_SEC > 0 and (now - dq[-1]) < MIN_JOB_INTERVAL_SEC:
            wait_s = int(MIN_JOB_INTERVAL_SEC - (now - dq[-1])) + 1
            raise HTTPException(
                status_code=429,
                detail=f"Too many requests. Please wait {wait_s}s before creating another job.",
            )
        if len(dq) >= MAX_JOBS_PER_HOUR:
            raise HTTPException(
                status_code=429,
                detail=f"Hourly job limit reached ({MAX_JOBS_PER_HOUR}/hour).",
            )
        dq.append(now)


def _count_active_jobs_for_owner(owner_hash: str) -> int:
    if not JOBS_DIR.is_dir():
        return 0
    now = time.time()
    count = 0
    for entry in JOBS_DIR.iterdir():
        sf = entry / "status.json"
        if not entry.is_dir() or not sf.is_file():
            continue
        try:
            meta = json.loads(sf.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            continue
        if (
            meta.get("owner_hash") == owner_hash
            and meta.get("status") in ("ready", "running")
            and (now - float(meta.get("updated_at", 0))) < BUNDLE_TTL_SECONDS
        ):
            count += 1
    return count


def _cleanup_old_jobs() -> None:
    """Remove expired intermediate folders and prune old/excess job directories."""
    if not JOBS_DIR.is_dir():
        return
    now = time.time()
    entries: list[tuple[float, Path]] = []
    for entry in JOBS_DIR.iterdir():
        if not entry.is_dir():
            continue
        sf = entry / "status.json"
        updated = entry.stat().st_mtime
        if sf.is_file():
            try:
                meta = json.loads(sf.read_text(encoding="utf-8"))
                updated = float(meta.get("updated_at", updated))
                # Wipe intermediates or stale bundle.zip if bundle expired or job finished
                inter = entry / "intermediates"
                bzip = entry / "bundle.zip"
                should_wipe = (
                    meta.get("status") in ("done", "failed")
                    or meta.get("bundle_downloaded")
                    or (now - float(meta.get("created_at", updated))) > BUNDLE_TTL_SECONDS
                )
                if should_wipe:
                    if inter.is_dir():
                        shutil.rmtree(inter, ignore_errors=True)
                    if bzip.is_file():
                        bzip.unlink(missing_ok=True)
            except (OSError, json.JSONDecodeError):
                pass
        if (now - updated) > JOB_RETENTION_SEC:
            shutil.rmtree(entry, ignore_errors=True)
            continue
        entries.append((updated, entry))

    if len(entries) > MAX_STORED_JOBS:
        entries.sort(key=lambda item: item[0])
        for _, old_dir in entries[: len(entries) - MAX_STORED_JOBS]:
            shutil.rmtree(old_dir, ignore_errors=True)


def _sign_bundle(job_id: str, expires: int, nonce: str) -> str:
    msg = f"{job_id}:{expires}:{nonce}".encode("utf-8")
    return hmac.new(SIGNING_SECRET.encode("utf-8"), msg, hashlib.sha256).hexdigest()


def _verify_signature(job_id: str, expires: int, nonce: str, sig: str) -> None:
    if int(time.time()) > expires:
        raise HTTPException(status_code=403, detail="Signed bundle URL has expired.")
    expected = _sign_bundle(job_id, expires, nonce)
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


def _copy_tree_filtered(
    src: Path,
    dst: Path,
    skip_dirs: set[str],
    skip_files: set[str] | None = None,
    skip_suffixes: tuple[str, ...] = (".pyc", ".pyo", ".mp4", ".mov", ".log", ".tmp"),
) -> None:
    """Copy a directory tree skipping caches, venvs, node_modules, secrets, and temp outputs."""
    if not src.is_dir():
        return
    skip_files_set = skip_files or set()
    for root, dirs, files in os.walk(src):
        dirs[:] = [d for d in dirs if d not in skip_dirs]
        rel = Path(root).relative_to(src)
        target_dir = dst / rel
        target_dir.mkdir(parents=True, exist_ok=True)
        for fname in files:
            if fname in skip_files_set or fname.startswith(".env"):
                continue
            if fname.lower().endswith(skip_suffixes):
                continue
            shutil.copy2(Path(root) / fname, target_dir / fname)


def _render_entry_script(pipeline: str) -> str:
    """Self-contained entrypoint executed inside %TEMP% on the user's GPU/PC."""
    if pipeline == "2.5d":
        return '''"""Ephemeral entrypoint for 2.5D Stickman (Remotion) rendering."""
from __future__ import annotations

import argparse
import os
import shutil
import subprocess
import sys
from pathlib import Path


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--work-dir", required=True)
    parser.add_argument("--output", required=True)
    args = parser.parse_args()

    work = Path(args.work_dir).resolve()
    pipe = work / "pipeline"
    remotion_dir = pipe / "remotion"
    shared_dir = work / "shared"
    ep_path = work / "episode.json"
    out_mp4 = Path(args.output).resolve()

    if not (remotion_dir / "node_modules").is_dir():
        npm_cmd = shutil.which("npm.cmd") or shutil.which("npm")
        if not npm_cmd:
            raise SystemExit("npm not found on PATH. Install Node.js LTS.")
        subprocess.run([npm_cmd, "ci", "--no-audit", "--no-fund"], cwd=remotion_dir, check=True)

    env = os.environ.copy()
    env["PYTHONPATH"] = f"{pipe / 'src'}{os.pathsep}{shared_dir}"
    subprocess.run(
        [sys.executable, "-m", "studio", "render-style", str(ep_path), "--output", str(out_mp4)],
        cwd=pipe,
        env=env,
        check=True,
    )
    return 0 if out_mp4.is_file() else 1


if __name__ == "__main__":
    raise SystemExit(main())
'''
    if pipeline == "2d":
        return '''"""Ephemeral entrypoint for 2D Shadow-Puppet (Mythology) rendering."""
from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--work-dir", required=True)
    parser.add_argument("--output", required=True)
    args = parser.parse_args()

    work = Path(args.work_dir).resolve()
    pipe = work / "pipeline"
    shared_dir = work / "shared"
    ep_path = work / "episode.json"
    out_mp4 = Path(args.output).resolve()
    ep_data = json.loads(ep_path.read_text(encoding="utf-8"))
    ep_id = ep_data["episode_id"]

    env = os.environ.copy()
    env["PYTHONPATH"] = f"{pipe / 'src'}{os.pathsep}{shared_dir}"
    # Use user's local HF_TOKEN if present; otherwise let pipeline fall back cleanly
    if not env.get("STUDIO_TTS_BACKEND") and not env.get("HF_TOKEN"):
        env["STUDIO_TTS_BACKEND"] = "edge_hindi"

    subprocess.run(
        [sys.executable, "-m", "studio", "render-style", str(ep_path)],
        cwd=pipe,
        env=env,
        check=True,
    )
    produced = pipe / "projects" / ep_id / "output" / f"{ep_id}.mp4"
    if not produced.is_file():
        matches = list((pipe / "projects").rglob("*.mp4"))
        if not matches:
            raise SystemExit("2D render finished but no output MP4 was produced.")
        produced = matches[0]
    out_mp4.parent.mkdir(parents=True, exist_ok=True)
    shutil.move(str(produced), str(out_mp4))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
'''
    return '''"""Ephemeral entrypoint for Roblox 3D Shorts rendering."""
from __future__ import annotations

import argparse
import os
import shutil
import subprocess
import sys
from pathlib import Path


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--work-dir", required=True)
    parser.add_argument("--output", required=True)
    args = parser.parse_args()

    work = Path(args.work_dir).resolve()
    engine = work / "pipeline" / "engine"
    out_mp4 = Path(args.output).resolve()
    shutil.copy2(work / "story.json", engine / "story.json")

    node_cmd = shutil.which("node")
    if not node_cmd:
        raise SystemExit("node not found on PATH. Install Node.js LTS.")

    if not (engine / "node_modules").is_dir():
        subprocess.run([node_cmd, "setup.mjs"], cwd=engine, check=True)
    if (engine / "fetch-models.mjs").is_file():
        subprocess.run([node_cmd, "fetch-models.mjs"], cwd=engine, check=False)

    env = os.environ.copy()
    env["STUDIO_SHARED_PYTHON"] = sys.executable

    voice_mp3 = engine / "voice" / "voice.mp3"
    cb_res = subprocess.run([sys.executable, "chatterbox_voice.py"], cwd=engine, env=env, check=False)
    if cb_res.returncode != 0 or not voice_mp3.is_file():
        # Fall back cleanly to the shared free Edge TTS route when GPU Chatterbox isn't installed
        subprocess.run([node_cmd, "voice.mjs", "make", "--provider", "free"], cwd=engine, env=env, check=True)
    subprocess.run([node_cmd, "mouth.mjs"], cwd=engine, env=env, check=True)
    subprocess.run([node_cmd, "plan-scene.mjs", "story", "--force"], cwd=engine, env=env, check=True)
    subprocess.run([node_cmd, "render.mjs", "world"], cwd=engine, env=env, check=True)
    subprocess.run([node_cmd, "render.mjs", "video", "--out", str(out_mp4)], cwd=engine, env=env, check=True)
    return 0 if out_mp4.is_file() else 1


if __name__ == "__main__":
    raise SystemExit(main())
'''


def _pack_renderer_code(pipeline: str, out_dir: Path) -> None:
    """Include the exact renderer source + shared/ in the one-time ephemeral bundle."""
    base_skip_dirs = {"__pycache__", ".venv", "venv", "node_modules", "out", "dist", "stills", ".git", ".agents", "docs", "examples", "projects"}
    shared_src = WORKSPACE_ROOT / "shared"
    _copy_tree_filtered(shared_src, out_dir / "shared", base_skip_dirs)

    pipe_dst = out_dir / "pipeline"
    pipe_dst.mkdir(parents=True, exist_ok=True)

    if pipeline == "2.5d":
        src_root = WORKSPACE_ROOT / "2.5D(stickman)"
        for sub in ("config", "src", "scripts", "remotion"):
            _copy_tree_filtered(src_root / sub, pipe_dst / sub, base_skip_dirs)
        pyproj = src_root / "pyproject.toml"
        if pyproj.is_file():
            shutil.copy2(pyproj, pipe_dst / "pyproject.toml")
    elif pipeline == "2d":
        src_root = WORKSPACE_ROOT / "2D_characters"
        for sub in ("config", "src", "memory"):
            _copy_tree_filtered(src_root / sub, pipe_dst / sub, base_skip_dirs)
        pyproj = src_root / "pyproject.toml"
        if pyproj.is_file():
            shutil.copy2(pyproj, pipe_dst / "pyproject.toml")
    else:
        src_root = WORKSPACE_ROOT / "Roblox_characters" / "engine"
        rb_skip = base_skip_dirs | {"voice", "trends", "models", "outfits", "hair", "faces"}
        rb_skip_files = {".fk-gl", "bg.mp3", "world.json", "world.txt", "ledger.txt", "storyboard.txt", "story.ep12.backup.json"}
        _copy_tree_filtered(src_root, pipe_dst / "engine", rb_skip, skip_files=rb_skip_files)
        # Keep only models/index.json so raw restricted .glb packs are never served from the server
        idx_file = src_root / "models" / "index.json"
        if idx_file.is_file():
            (pipe_dst / "engine" / "models").mkdir(parents=True, exist_ok=True)
            shutil.copy2(idx_file, pipe_dst / "engine" / "models" / "index.json")
        # Include lightweight JSON catalog metadata required by plan-scene.mjs / character.mjs / lists.mjs
        for rel_json in ("outfits/catalog.json", "hair/index.json", "faces/pack.json", "faces/catalog.json"):
            jf = src_root / rel_json
            if jf.is_file():
                target = pipe_dst / "engine" / rel_json
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(jf, target)

    (out_dir / "render_entry.py").write_text(_render_entry_script(pipeline), encoding="utf-8")


def _build_intermediates(req: CreateJobRequest, job_id: str, job_dir: Path) -> None:
    """Create pipeline-specific intermediates + renderer code zipped once on disk."""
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

    _pack_renderer_code(req.pipeline, intermediates)

    manifest = {
        "job_id": job_id,
        "pipeline": req.pipeline,
        "title": req.title,
        "entry_file": entry_file,
        "entry_script": "render_entry.py",
        "files": files,
        "generated_at": time.time(),
    }
    _write_json(intermediates / "manifest.json", manifest)

    # Pre-build bundle.zip on disk and remove raw intermediates folder to save disk & RAM
    bundle_zip = job_dir / "bundle.zip"
    with zipfile.ZipFile(bundle_zip, mode="w", compression=zipfile.ZIP_DEFLATED, compresslevel=6) as zf:
        for file_path in sorted(intermediates.rglob("*")):
            if file_path.is_file():
                arcname = file_path.relative_to(intermediates).as_posix()
                zf.write(file_path, arcname=arcname)
    shutil.rmtree(intermediates, ignore_errors=True)


def _compute_eta_sec(started_at: float, progress: float, provided: float | None = None) -> float | None:
    if provided is not None:
        return round(max(0.0, float(provided)), 1)
    if progress >= 100.0:
        return 0.0
    if progress <= 2.0:
        return None
    elapsed = max(0.0, time.time() - started_at)
    return round(max(0.0, elapsed * (100.0 - progress) / progress), 1)


def _pipeline_render_node(pipeline: str) -> str:
    return {"2.5d": "p25_rem", "2d": "p2d_ren", "roblox": "rb_eng"}.get(pipeline, "p25_rem")


def _pipeline_output_node(pipeline: str) -> str:
    return {"2.5d": "out_25d", "2d": "out_2d", "roblox": "out_rb"}.get(pipeline, "out_25d")


def _sanitize_live_job(meta: dict[str, Any]) -> dict[str, Any]:
    """Return strictly non-sensitive live telemetry (no scripts, titles, keys, or URLs)."""
    now = time.time()
    created_at = float(meta.get("created_at", now))
    updated_at = float(meta.get("updated_at", created_at))
    status = str(meta.get("status", "idle"))
    progress = float(meta.get("progress", 0.0))
    elapsed = round(max(0.0, (updated_at if status in ("done", "failed") else now) - created_at), 1)
    eta = meta.get("eta_sec")
    if status in ("ready", "running") and eta is None:
        eta = _compute_eta_sec(created_at, progress)
    if status == "done":
        progress = 100.0
        eta = 0.0
    return {
        "job_ref": str(meta.get("job_id", ""))[:6],
        "pipeline": str(meta.get("pipeline", "")),
        "status": status,
        "stage": str(meta.get("stage", "")),
        "tool": str(meta.get("tool", "")),
        "active_nodes": list(meta.get("active_nodes", [])),
        "progress": round(progress, 1),
        "elapsed_sec": elapsed,
        "eta_sec": eta,
        "detail": str(meta.get("detail", ""))[:200],
        "updated_at": updated_at,
    }


def _strip_private_meta(meta: dict[str, Any]) -> dict[str, Any]:
    """Strip internal fields like owner_hash and bundle_nonce from API responses."""
    return {k: v for k, v in meta.items() if k not in ("owner_hash", "bundle_nonce")}


@app.get("/", response_class=HTMLResponse)
def root() -> HTMLResponse:
    if UI_FILE.is_file():
        return HTMLResponse(
            content=UI_FILE.read_text(encoding="utf-8"),
            headers={"Cache-Control": "no-store"},
        )
    return HTMLResponse(content="<h1>GenAnimation</h1><p>UI file missing.</p>", status_code=503)


class RevokeKeyRequest(BaseModel):
    key: str = Field(..., min_length=4, max_length=200)


@app.get("/api/keys/availability")
def key_availability() -> dict[str, int]:
    """Public count only — never leaks any key values."""
    with _KEYS_LOCK:
        pool = _load_key_pool()
    return {"available": sum(1 for e in pool if e.get("status") == "available")}


@app.post("/api/keys/claim")
def claim_random_key(request: Request) -> dict[str, Any]:
    """Assign one random available user API key (limited per IP cooldown)."""
    ip_hash = _client_ip_hash(request)
    now = time.time()
    with _KEYS_LOCK:
        pool = _load_key_pool()
        if not pool:
            raise HTTPException(status_code=503, detail="No API key pool configured yet.")

        # Block rapid repeat claims from the same IP hash
        for entry in pool:
            if (
                entry.get("claimed_ip_hash") == ip_hash
                and (now - float(entry.get("claimed_at", 0))) < KEY_CLAIM_COOLDOWN_SEC
            ):
                wait_h = max(1, int((KEY_CLAIM_COOLDOWN_SEC - (now - float(entry.get("claimed_at", 0)))) / 3600))
                raise HTTPException(
                    status_code=429,
                    detail=f"You already claimed a key recently. Try again in ~{wait_h}h.",
                )

        available_indices = [i for i, e in enumerate(pool) if e.get("status") == "available"]
        if not available_indices:
            raise HTTPException(status_code=409, detail="All API keys are currently claimed. Ask the owner to generate more.")

        idx = secrets.choice(available_indices)
        chosen = pool[idx]
        chosen["status"] = "claimed"
        chosen["claimed_at"] = now
        chosen["claimed_ip_hash"] = ip_hash
        _save_key_pool(pool)
        remaining = len(available_indices) - 1

    return {
        "api_key": chosen["key"],
        "remaining": remaining,
        "notice": "Save this key now — it is shown only once.",
    }


@app.get("/api/admin/keys")
def admin_list_keys(_admin: str = Depends(require_admin_key)) -> dict[str, Any]:
    with _KEYS_LOCK:
        pool = _load_key_pool()
    return {
        "total": len(pool),
        "available": sum(1 for e in pool if e.get("status") == "available"),
        "claimed": sum(1 for e in pool if e.get("status") == "claimed"),
        "revoked": sum(1 for e in pool if e.get("status") == "revoked"),
        "keys": [
            {
                "masked": _mask_key(str(e.get("key", ""))),
                "status": e.get("status"),
                "claimed_at": e.get("claimed_at"),
            }
            for e in pool
        ],
    }


@app.post("/api/admin/keys/generate")
def admin_generate_keys(
    count: int = Query(default=10, ge=1, le=200),
    _admin: str = Depends(require_admin_key),
) -> dict[str, Any]:
    now = time.time()
    with _KEYS_LOCK:
        pool = _load_key_pool()
        existing = {str(e.get("key", "")) for e in pool}
        added = 0
        while added < count:
            candidate = "ga_" + secrets.token_urlsafe(24)
            if candidate in existing:
                continue
            existing.add(candidate)
            pool.append({"key": candidate, "status": "available", "created_at": now})
            added += 1
        _save_key_pool(pool)
        avail = sum(1 for e in pool if e.get("status") == "available")
    return {"added": added, "available": avail, "total": len(pool)}


@app.post("/api/admin/keys/revoke")
def admin_revoke_key(
    body: RevokeKeyRequest,
    _admin: str = Depends(require_admin_key),
) -> dict[str, Any]:
    with _KEYS_LOCK:
        pool = _load_key_pool()
        found = False
        for entry in pool:
            k = str(entry.get("key", ""))
            if hmac.compare_digest(k, body.key) or _mask_key(k) == body.key:
                entry["status"] = "revoked"
                entry["revoked_at"] = time.time()
                found = True
        if not found:
            raise HTTPException(status_code=404, detail="Key not found.")
        _save_key_pool(pool)
    return {"status": "revoked"}


@app.get("/api/info")
def api_info(_admin: str = Depends(require_admin_key)) -> dict[str, Any]:
    return {
        "service": "GenAnimation Private Job Server",
        "status": "online",
        "pipelines": ["2.5d", "2d", "roblox"],
        "limits": {
            "bundle_ttl_seconds": BUNDLE_TTL_SECONDS,
            "max_active_jobs_per_user": MAX_ACTIVE_JOBS_PER_USER,
            "max_jobs_per_hour": MAX_JOBS_PER_HOUR,
            "min_job_interval_sec": MIN_JOB_INTERVAL_SEC,
        },
    }


@app.get("/health")
def health(_admin: str = Depends(require_admin_key)) -> dict[str, str]:
    return {"status": "ok"}


@app.get("/api/live")
def live_status() -> dict[str, Any]:
    """Sanitized real-time status feed for the dashboard (no scripts, secrets, or bundle URLs)."""
    _cleanup_old_jobs()
    now = time.time()
    all_jobs: list[dict[str, Any]] = []
    if JOBS_DIR.is_dir():
        for entry in JOBS_DIR.iterdir():
            sf = entry / "status.json"
            if not entry.is_dir() or not sf.is_file():
                continue
            try:
                all_jobs.append(json.loads(sf.read_text(encoding="utf-8")))
            except (OSError, json.JSONDecodeError):
                continue

    all_jobs.sort(key=lambda m: float(m.get("updated_at", 0)), reverse=True)
    active = [
        _sanitize_live_job(m)
        for m in all_jobs
        if m.get("status") in ("ready", "running") and (now - float(m.get("updated_at", 0))) < BUNDLE_TTL_SECONDS
    ]
    recent = [_sanitize_live_job(m) for m in all_jobs[:6]]
    return {
        "status": "online",
        "server_time": now,
        "active_count": len(active),
        "total_jobs": len(all_jobs),
        "completed_count": sum(1 for m in all_jobs if m.get("status") == "done"),
        "failed_count": sum(1 for m in all_jobs if m.get("status") == "failed"),
        "active_job": active[0] if active else None,
        "recent_jobs": recent,
    }


@app.post("/api/jobs")
def create_job(
    req: CreateJobRequest,
    request: Request,
    caller_key: str = Depends(require_user_key),
) -> dict[str, Any]:
    _cleanup_old_jobs()
    owner_hash = _hash_key(caller_key)

    if not _is_admin_key(caller_key):
        active_for_user = _count_active_jobs_for_owner(owner_hash)
        if active_for_user >= MAX_ACTIVE_JOBS_PER_USER:
            raise HTTPException(
                status_code=429,
                detail=f"You already have {active_for_user} active job(s). Finish it before starting another.",
            )
        _enforce_rate_limit(owner_hash)

    job_id = uuid.uuid4().hex
    bundle_nonce = secrets.token_hex(16)
    job_dir = _safe_job_dir(job_id)
    job_dir.mkdir(parents=True, exist_ok=True)

    _build_intermediates(req, job_id, job_dir)

    now = time.time()
    meta = {
        "job_id": job_id,
        "owner_hash": owner_hash,
        "bundle_nonce": bundle_nonce,
        "bundle_downloaded": False,
        "pipeline": req.pipeline,
        "title": req.title,
        "status": "ready",
        "stage": "Job plan ready on server",
        "tool": "Private Server Planner",
        "active_nodes": ["runps1", "core", "resolve"],
        "progress": 10.0,
        "eta_sec": None,
        "created_at": now,
        "updated_at": now,
        "detail": "Waiting for user's GPU runner to download one-time job bundle.",
    }
    _write_json(job_dir / "status.json", meta)

    expires = int(now) + BUNDLE_TTL_SECONDS
    sig = _sign_bundle(job_id, expires, bundle_nonce)
    base = str(request.base_url).rstrip("/")

    return {
        "job_id": job_id,
        "pipeline": req.pipeline,
        "status": "ready",
        "expires_at": expires,
        "bundle_url": f"{base}/api/jobs/{job_id}/bundle?expires={expires}&nonce={bundle_nonce}&sig={sig}",
        "progress_url": f"{base}/api/jobs/{job_id}/progress",
        "complete_url": f"{base}/api/jobs/{job_id}/complete",
    }


@app.get("/api/jobs/{job_id}/bundle")
def download_bundle(
    job_id: str,
    expires: int = Query(...),
    nonce: str = Query(...),
    sig: str = Query(...),
) -> FileResponse:
    _verify_signature(job_id, expires, nonce, sig)
    job_dir = _safe_job_dir(job_id)
    status_file = job_dir / "status.json"
    bundle_zip = job_dir / "bundle.zip"

    if not status_file.is_file():
        raise HTTPException(status_code=404, detail="Job not found.")

    meta = json.loads(status_file.read_text(encoding="utf-8"))
    if not hmac.compare_digest(str(meta.get("bundle_nonce", "")), nonce):
        raise HTTPException(status_code=403, detail="Invalid bundle nonce.")
    if meta.get("bundle_downloaded"):
        raise HTTPException(status_code=410, detail="One-time job bundle has already been downloaded.")
    if not bundle_zip.is_file():
        raise HTTPException(status_code=410, detail="Job bundle is no longer available.")

    pipe = str(meta.get("pipeline", ""))
    meta["bundle_downloaded"] = True
    meta["status"] = "running"
    meta["stage"] = "Sending temporary files to user's GPU"
    meta["tool"] = "One-Time Job Transfer"
    meta["active_nodes"] = ["core", "venv", _pipeline_render_node(pipe)]
    meta["progress"] = max(float(meta.get("progress", 0.0)), 22.0)
    meta["updated_at"] = time.time()
    meta["detail"] = "One-time bundle delivered; server copy removed after transfer."
    _write_json(status_file, meta)

    def _delete_bundle() -> None:
        try:
            bundle_zip.unlink(missing_ok=True)
        except OSError:
            pass

    return FileResponse(
        path=bundle_zip,
        media_type="application/zip",
        filename=f"genanim-{job_id}.zip",
        headers={"Cache-Control": "no-store"},
        background=BackgroundTask(_delete_bundle),
    )


@app.post("/api/jobs/{job_id}/progress")
def report_progress(
    job_id: str,
    body: ProgressJobRequest,
    caller_key: str = Depends(require_user_key),
) -> dict[str, Any]:
    job_dir = _safe_job_dir(job_id)
    status_file = job_dir / "status.json"
    if not status_file.is_file():
        raise HTTPException(status_code=404, detail="Job not found.")

    meta = json.loads(status_file.read_text(encoding="utf-8"))
    _assert_job_owner(meta, caller_key)

    if meta.get("status") in ("done", "failed"):
        raise HTTPException(status_code=409, detail="Job is already finalized and locked.")

    prev_progress = float(meta.get("progress", 0.0))
    if body.progress < prev_progress:
        raise HTTPException(status_code=400, detail="Progress cannot move backwards.")

    now = time.time()
    with _RATE_LOCK:
        last_ts = _LAST_PROGRESS_TS.get(job_id, 0.0)
        if (now - last_ts) < 0.4:
            raise HTTPException(status_code=429, detail="Progress updates sent too quickly.")
        _LAST_PROGRESS_TS[job_id] = now

    created_at = float(meta.get("created_at", now))
    meta["status"] = "running"
    meta["stage"] = body.stage
    meta["tool"] = body.tool or meta.get("tool", "")
    meta["active_nodes"] = body.active_nodes or meta.get("active_nodes", [])
    meta["progress"] = round(body.progress, 1)
    meta["eta_sec"] = _compute_eta_sec(created_at, body.progress, body.eta_sec)
    meta["detail"] = body.detail
    meta["updated_at"] = now
    _write_json(status_file, meta)
    return _sanitize_live_job(meta)


@app.post("/api/jobs/{job_id}/complete")
def complete_job(
    job_id: str,
    body: CompleteJobRequest,
    caller_key: str = Depends(require_user_key),
) -> dict[str, Any]:
    job_dir = _safe_job_dir(job_id)
    status_file = job_dir / "status.json"
    if not status_file.is_file():
        raise HTTPException(status_code=404, detail="Job not found.")

    meta = json.loads(status_file.read_text(encoding="utf-8"))
    _assert_job_owner(meta, caller_key)

    if meta.get("status") in ("done", "failed"):
        raise HTTPException(status_code=409, detail="Job is already finalized and locked.")

    pipe = str(meta.get("pipeline", ""))
    meta["status"] = body.status
    meta["detail"] = body.detail
    meta["output_filename"] = body.output_filename
    if body.status == "done":
        meta["stage"] = "Completed — MP4 saved & temp files deleted"
        meta["tool"] = "Cleanup Complete"
        meta["active_nodes"] = [_pipeline_output_node(pipe)]
        meta["progress"] = 100.0
        meta["eta_sec"] = 0.0
    else:
        meta["stage"] = "Failed — temp files cleaned up"
        meta["tool"] = "Error Handler"
        meta["active_nodes"] = []
        meta["eta_sec"] = None
    meta["updated_at"] = time.time()
    _write_json(status_file, meta)
    shutil.rmtree(job_dir / "intermediates", ignore_errors=True)
    (job_dir / "bundle.zip").unlink(missing_ok=True)
    with _RATE_LOCK:
        _LAST_PROGRESS_TS.pop(job_id, None)
    return _strip_private_meta(meta)


@app.get("/api/jobs/{job_id}")
def get_job(job_id: str, caller_key: str = Depends(require_user_key)) -> dict[str, Any]:
    job_dir = _safe_job_dir(job_id)
    status_file = job_dir / "status.json"
    if not status_file.is_file():
        raise HTTPException(status_code=404, detail="Job not found.")
    meta = json.loads(status_file.read_text(encoding="utf-8"))
    _assert_job_owner(meta, caller_key)
    return _strip_private_meta(meta)
