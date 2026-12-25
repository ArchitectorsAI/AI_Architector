# -*- coding: utf-8 -*-
"""Central path helpers for source runs and PyInstaller builds.

The application keeps read-only resources next to the executable, while mutable
state (databases, cache, logs and generated projects) is written to the user's
LocalAppData directory in frozen builds.  Source runs keep using the project
folder to preserve the existing workspace and data.
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

APP_NAME = "AI Architector"


def is_frozen() -> bool:
    """Return ``True`` when running from a PyInstaller bundle."""
    return bool(getattr(sys, "frozen", False))


def resource_root() -> Path:
    """Root containing bundled read-only resources."""
    bundle_root = getattr(sys, "_MEIPASS", None)
    if bundle_root:
        return Path(bundle_root)
    return Path(__file__).resolve().parent.parent


def app_data_dir() -> Path:
    """Writable per-user directory used by a frozen application."""
    if not is_frozen():
        return resource_root()

    base = os.environ.get("LOCALAPPDATA") or os.environ.get("APPDATA")
    root = Path(base) / APP_NAME if base else Path.home() / f".{APP_NAME.lower().replace(' ', '_')}"
    root.mkdir(parents=True, exist_ok=True)
    return root


def ensure_app_dirs() -> None:
    """Create all writable application directories."""
    for relative in ("cache", "logs", "database", "workspace", "android_workspace", "backups", "workspace/web_workspace"):
        (app_data_dir() / relative).mkdir(parents=True, exist_ok=True)


RESOURCE_ROOT = resource_root()
APP_DATA_DIR = app_data_dir()
WORKSPACE_DIR = APP_DATA_DIR / "workspace"
PYTHON_WORKSPACE = WORKSPACE_DIR / "python_workspace"
WEB_WORKSPACE = WORKSPACE_DIR / "web_workspace"
MOBILE_WORKSPACE = WORKSPACE_DIR / "mobile_workspace"
ANDROID_WORKSPACE = APP_DATA_DIR / "android_workspace"
CACHE_DIR = APP_DATA_DIR / "cache"
LOG_DIR = APP_DATA_DIR / "logs"
DATABASE_DIR = APP_DATA_DIR / "database"
BACKUP_DIR = APP_DATA_DIR / "backups"

ensure_app_dirs()
