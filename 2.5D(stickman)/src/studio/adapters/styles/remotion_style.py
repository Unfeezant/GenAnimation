"""Remotion integration adapter — invokes `npx remotion render` from `studio render-style`."""

from __future__ import annotations

import json
import shutil
import subprocess
import time
from pathlib import Path

from studio.adapters.styles.base import VideoStyleAdapter, register_style
from studio.config import StudioConfig
from studio.runtime_state import update_job_progress


@register_style
class RemotionStickmanAdapter(VideoStyleAdapter):
    style_id = "remotion_stickman"
    display_name = "Remotion SVG Articulated Stickman"
    description = (
        "Official Remotion React+SVG articulated stickman pipeline with "
        "squash/stretch, anticipation, follow-through, and TransitionSeries."
    )

    def render_from_json(
        self,
        episode_json: Path,
        output_mp4: Path,
        cfg: StudioConfig,
        progress_path: Path | None = None,
    ) -> Path:
        data = json.loads(episode_json.read_text(encoding="utf-8"))
        comp_id = str(data.get("composition_id", "DemoDuel"))

        remotion_dir = (cfg.repo_root / "remotion").resolve()
        if not remotion_dir.is_dir():
            raise FileNotFoundError(f"Remotion project directory not found: {remotion_dir}")
        if not (remotion_dir / "node_modules").is_dir():
            raise RuntimeError(
                f"Remotion dependencies missing in {remotion_dir}. Run: cd remotion && npm ci"
            )

        npx_bin = shutil.which("npx.cmd") or shutil.which("npx")
        if not npx_bin:
            raise RuntimeError("npx not found on PATH. Install Node.js (>= 20.19 / 22.13 / 24+).")

        output_mp4 = output_mp4.resolve()
        output_mp4.parent.mkdir(parents=True, exist_ok=True)
        started_at = time.time()
        if progress_path is not None:
            update_job_progress(
                progress_path,
                tool="Remotion CLI",
                task=f"Rendering {comp_id}",
                progress=0.1,
                started_at=started_at,
            )

        res = subprocess.run(
            [npx_bin, "remotion", "render", comp_id, str(output_mp4), "--is-production=false"],
            cwd=str(remotion_dir),
            capture_output=True,
            text=True,
            timeout=600,
        )
        if res.returncode != 0:
            raise RuntimeError(f"Remotion render failed (code {res.returncode}): {res.stderr[-500:]}")

        if progress_path is not None:
            update_job_progress(
                progress_path,
                tool="Remotion CLI",
                task=f"Finished {comp_id}",
                progress=1.0,
                started_at=started_at,
                state="done",
            )
        return output_mp4
