"""Delegates logging setup to shared/studio_core/logging_utils.py."""

import studio.config  # noqa: F401 - ensures shared/ is on sys.path
from studio_core.logging_utils import setup_logging

__all__ = ["setup_logging"]
