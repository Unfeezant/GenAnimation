"""Remotion integration adapter — invokes `npx remotion render` from `studio render-style`."""

from __future__ import annotations

import json
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

from studio.adapters.styles.base import VideoStyleAdapter, register_style
from studio.config import StudioConfig
from studio.runtime_state import update_job_progress


def _report_crt(
    repo_root: Path,
    *,
    state: str,
    tool: str,
    task: str,
    percent: float,
    active_nodes: list[str],
    done_nodes: list[str],
    detail: str = "",
    started_at: float | None = None,
) -> None:
    try:
        mon_dir = repo_root.parent / "shared" / "monitor"
        if not mon_dir.is_dir():
            return
        if str(mon_dir) not in sys.path:
            sys.path.insert(0, str(mon_dir))
        from status import set_status

        set_status(
            flow="p25d",
            state=state,
            tool=tool,
            task=task,
            percent=percent,
            active_nodes=active_nodes,
            done_nodes=done_nodes,
            detail=detail,
            started_at=started_at,
        )
    except Exception:
        pass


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
        base_done = ["runps1", "resolve", "core", "venv", "p25_shim", "audioio"]
        if progress_path is not None:
            update_job_progress(progress_path, tool="Vector Animator", task=f"Rendering {comp_id}", progress=0.1, started_at=started_at)
        _report_crt(
            cfg.repo_root, state="running", tool="Vector Animator",
            task=f"Bundling & starting {comp_id}", percent=28.0,
            active_nodes=["p25_rem", "node"], done_nodes=base_done,
            detail="REMOTION", started_at=started_at,
        )

        proc = subprocess.Popen(
            [npx_bin, "remotion", "render", comp_id, str(output_mp4), "--is-production=false"],
            cwd=str(remotion_dir),
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            bufsize=1,
        )
        tail_lines: list[str] = []
        render_re = re.compile(r"Rendered\s+(\d+)/(\d+)")
        encode_re = re.compile(r"Encoded\s+(\d+)/(\d+)")
        last_push = 0.0
        assert proc.stdout is not None
        for line in proc.stdout:
            s = line.strip()
            if s:
                tail_lines.append(s)
                if len(tail_lines) > 25:
                    tail_lines.pop(0)
            now = time.time()
            m_ren = render_re.search(s)
            if m_ren and (now - last_push >= 0.45 or m_ren.group(1) == m_ren.group(2)):
                cur, tot = int(m_ren.group(1)), max(1, int(m_ren.group(2)))
                pct = 30.0 + (cur / tot) * 56.0
                _report_crt(
                    cfg.repo_root, state="running", tool="Vector Animator",
                    task=f"Rendering {comp_id} frames ({cur}/{tot})", percent=pct,
                    active_nodes=["p25_rem", "node"], done_nodes=base_done,
                    detail=f"FRAME {cur}/{tot}", started_at=started_at,
                )
                last_push = now
            m_enc = encode_re.search(s)
            if m_enc and (now - last_push >= 0.45 or m_enc.group(1) == m_enc.group(2)):
                cur, tot = int(m_enc.group(1)), max(1, int(m_enc.group(2)))
                pct = 86.0 + (cur / tot) * 13.0
                _report_crt(
                    cfg.repo_root, state="running", tool="Media Encoder",
                    task=f"Encoding {output_mp4.name} ({cur}/{tot})", percent=pct,
                    active_nodes=["ffmpeg", "out_25d"], done_nodes=base_done + ["p25_rem", "node"],
                    detail="H.264 / AAC", started_at=started_at,
                )
                last_push = now

        rc = proc.wait(timeout=600)
        if rc != 0:
            _report_crt(
                cfg.repo_root, state="error", tool="Vector Animator",
                task=f"Render failed (code {rc})", percent=0.0,
                active_nodes=["p25_rem"], done_nodes=base_done,
                detail="ERROR", started_at=started_at,
            )
            raise RuntimeError(f"Remotion render failed (code {rc}): {' | '.join(tail_lines[-6:])}")

        if progress_path is not None:
            update_job_progress(progress_path, tool="Vector Animator", task=f"Finished {comp_id}", progress=1.0, started_at=started_at, state="done")
        _report_crt(
            cfg.repo_root, state="done", tool="Stickman Video",
            task=f"Completed {output_mp4.name}", percent=100.0,
            active_nodes=[], done_nodes=base_done + ["p25_rem", "node", "ffmpeg", "out_25d"],
            detail="DONE", started_at=started_at,
        )
        return output_mp4
