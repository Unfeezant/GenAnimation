"""Shared structured logging utilities with compact console output."""

from __future__ import annotations

import logging
import os


def setup_logging(level: str | None = None) -> logging.Logger:
    """Configure root studio logger once."""
    resolved = (level or os.getenv("STUDIO_LOG_LEVEL", "INFO")).upper()
    logger = logging.getLogger("studio")
    if not logger.handlers:
        handler = logging.StreamHandler()
        handler.setFormatter(logging.Formatter("[%(levelname)s] %(message)s"))
        logger.addHandler(handler)
    logger.setLevel(getattr(logging, resolved, logging.INFO))
    logger.propagate = False
    return logger
