# -*- coding: utf-8 -*-
from __future__ import annotations

from core.json_store import JsonStore
from core.paths import LOG_DIR

STATS_FILE = LOG_DIR / "usage_stats.json"
DEFAULT_STATS = {"total_generations": 0, "offline_mode_count": 0}


class AnalyticsTracker:
    """Local-only usage counters; no data is sent to an external service."""

    def __init__(self, path=None):
        self._store = JsonStore(path or STATS_FILE, DEFAULT_STATS)

    def log_generation(self, is_offline: bool = False) -> None:
        def update(data):
            data["total_generations"] = int(data.get("total_generations", 0)) + 1
            if is_offline:
                data["offline_mode_count"] = int(data.get("offline_mode_count", 0)) + 1
            return data

        try:
            self._store.update(update)
        except OSError:
            # Analytics must never block or break the main workflow.
            pass

    def get_stats(self) -> dict[str, int]:
        data = self._store.read()
        return {
            "total_generations": int(data.get("total_generations", 0)),
            "offline_mode_count": int(data.get("offline_mode_count", 0)),
        }


analytics = AnalyticsTracker()
