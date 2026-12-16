# -*- coding: utf-8 -*-
from __future__ import annotations

from typing import Any

from core.json_store import JsonStore
from core.paths import CACHE_DIR

CACHE_FILE = CACHE_DIR / "app_cache.json"


class CacheManager:
    """Thread-safe application cache backed by an atomic JSON file."""

    def __init__(self, path=None):
        self._store = JsonStore(path or CACHE_FILE)

    def set(self, key: str, value: Any) -> None:
        if not key:
            raise ValueError("Cache key cannot be empty")
        self._store.update(lambda data: {**data, key: value})

    def get(self, key: str, default: Any = None) -> Any:
        return self._store.read().get(key, default)

    def delete(self, key: str) -> bool:
        removed = False

        def update(data):
            nonlocal removed
            removed = key in data
            data.pop(key, None)
            return data

        self._store.update(update)
        return removed

    def clear(self) -> None:
        self._store.write({})


cache_manager = CacheManager()
