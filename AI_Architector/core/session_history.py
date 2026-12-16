# -*- coding: utf-8 -*-
"""Persistent, privacy-friendly history of the latest desktop workspace sessions."""
from __future__ import annotations

import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from core.json_store import JsonStore
from core.paths import APP_DATA_DIR

SESSION_HISTORY_FILE = APP_DATA_DIR / "session_history.json"
MAX_SESSION_ITEMS = 10
VALID_MODES = {"android", "python", "web"}


class SessionHistory:
    """Store the last ten requests in an atomic JSON file.

    API credentials are deliberately not accepted by this store.  Only the
    generated source, prompt and non-sensitive project metadata are retained.
    """

    def __init__(self, path: Path | str = SESSION_HISTORY_FILE, limit: int = MAX_SESSION_ITEMS):
        self.path = Path(path)
        self.limit = max(1, min(int(limit), MAX_SESSION_ITEMS))
        self._store = JsonStore(self.path, {"schema_version": 1, "items": []})

    def list(self) -> list[dict[str, Any]]:
        data = self._store.read()
        items = data.get("items", [])
        if not isinstance(items, list):
            return []
        valid: list[dict[str, Any]] = []
        for item in items:
            if not isinstance(item, dict):
                continue
            if not isinstance(item.get("prompt"), str) or not isinstance(item.get("mode"), str):
                continue
            mode = item.get("mode")
            if mode == "mit":
                item = {**item, "mode": "android"}
                mode = "android"
            if mode not in VALID_MODES:
                continue
            if not isinstance(item.get("code", ""), str):
                continue
            valid.append(item)
        return valid[: self.limit]

    def add(
        self,
        *,
        mode: str,
        prompt: str,
        code: str = "",
        app_name: str = "",
        sample_input: str = "",
        source: str = "",
        project_path: str = "",
    ) -> dict[str, Any]:
        normalized_mode = "android" if mode == "mit" else str(mode or "")
        if normalized_mode not in VALID_MODES:
            raise ValueError(f"Unsupported session mode: {mode!r}")
        entry = {
            "id": uuid.uuid4().hex,
            "mode": normalized_mode,
            "prompt": str(prompt or ""),
            "code": str(code or ""),
            "app_name": str(app_name or ""),
            "sample_input": str(sample_input or ""),
            "source": str(source or ""),
            "project_path": str(project_path or ""),
            "created_at": datetime.now(timezone.utc).isoformat(),
        }

        def update(data: dict[str, Any]) -> dict[str, Any]:
            items = data.get("items", [])
            if not isinstance(items, list):
                items = []
            data["schema_version"] = 1
            data["items"] = [entry, *items][: self.limit]
            return data

        self._store.update(update)
        return entry

    def get(self, entry_id: str) -> dict[str, Any] | None:
        return next((item for item in self.list() if item.get("id") == entry_id), None)

    def delete(self, entry_id: str) -> bool:
        removed = False

        def update(data: dict[str, Any]) -> dict[str, Any]:
            nonlocal removed
            items = data.get("items", [])
            if not isinstance(items, list):
                items = []
            filtered = [item for item in items if not (isinstance(item, dict) and item.get("id") == entry_id)]
            removed = len(filtered) != len(items)
            data["items"] = filtered[: self.limit]
            return data

        self._store.update(update)
        return removed

    def clear(self) -> None:
        self._store.write({"schema_version": 1, "items": []})


session_history = SessionHistory()
