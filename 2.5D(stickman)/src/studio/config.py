"""Delegates configuration loading to shared/studio_core/config.py."""

from __future__ import annotations

import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
_SHARED_DIR = REPO_ROOT.parent / "shared"
if str(_SHARED_DIR) not in sys.path:
    sys.path.insert(0, str(_SHARED_DIR))

from studio_core.config import StudioConfig, _load_dotenv_file, load_config as _shared_load_config


def load_config(config_path: Path | None = None, repo_root: Path | None = None) -> StudioConfig:
    return _shared_load_config(
        config_path=config_path,
        repo_root=repo_root or REPO_ROOT,
        default_width=1080,
        default_height=1920,
        default_language="en",
    )


__all__ = ["REPO_ROOT", "StudioConfig", "_load_dotenv_file", "load_config"]
