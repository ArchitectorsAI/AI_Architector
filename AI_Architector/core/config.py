# -*- coding: utf-8 -*-
from __future__ import annotations

import json
from pathlib import Path

from core.paths import RESOURCE_ROOT

SETTINGS_FILE = RESOURCE_ROOT / "settings" / "config.json"
DEFAULT_CONFIG = {
    "app_name": "AI Architector Workspace",
    "project_name": "MIT AI Architector",
    "parent_system": "AI Architector",
    "default_language": "uk",
    "local_llm_url": "http://localhost:1234/v1",
    "local_model": "phi3:latest",
    "version": "2.1.0",
    "workspace_dir": "workspace",
    "timeout": 30,
}


class ConfigManager:
    """Read-only configuration with safe defaults and backwards compatibility."""

    def __init__(self, path: Path | str | None = None):
        self.path = Path(path) if path else SETTINGS_FILE
        self.data = self._load_config()

    def _load_config(self) -> dict:
        data = dict(DEFAULT_CONFIG)
        if self.path.exists():
            try:
                loaded = json.loads(self.path.read_text(encoding="utf-8"))
                if isinstance(loaded, dict):
                    data.update(loaded)
            except (OSError, UnicodeError, json.JSONDecodeError):
                pass
        return data

    def get(self, key, default=None):
        return self.data.get(key, DEFAULT_CONFIG.get(key, default))

    def as_dict(self) -> dict:
        return dict(self.data)


config = ConfigManager()
