"""Delegates environment checking to shared/studio_core/checker.py."""

import studio.config  # noqa: F401 - ensures shared/ is on sys.path
from studio_core.checker import CheckResult, format_checks, run_all_checks

__all__ = ["CheckResult", "format_checks", "run_all_checks"]
