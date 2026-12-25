# -*- coding: utf-8 -*-
"""Small, reliable JSON store used for cache, analytics and settings."""
from __future__ import annotations

import json
import os
import tempfile
import threading
from pathlib import Path
from typing import Any


class JsonStore:
    """Atomic JSON file storage with corruption recovery.

    Writes are performed to a temporary file in the same directory and then
    atomically replaced.  A malformed file is moved aside instead of crashing
    the whole application.
    """

    def __init__(self, path: Path | str, default: dict[str, Any] | None = None):
        self.path = Path(path)
        self.default = dict(default or {})
        self._lock = threading.RLock()
        self.path.parent.mkdir(parents=True, exist_ok=True)

    def _recover_corrupt_file(self, error: Exception) -> dict[str, Any]:
        backup = self.path.with_suffix(self.path.suffix + ".corrupt")
        try:
            if self.path.exists():
                self.path.replace(backup)
        except OSError:
            pass
        return dict(self.default)

    def read(self) -> dict[str, Any]:
        with self._lock:
            if not self.path.exists():
                return dict(self.default)
            try:
                data = json.loads(self.path.read_text(encoding="utf-8"))
                if not isinstance(data, dict):
                    raise ValueError("JSON root must be an object")
                return data
            except (OSError, UnicodeError, json.JSONDecodeError, ValueError):
                return self._recover_corrupt_file(ValueError("invalid JSON"))

    def write(self, data: dict[str, Any]) -> None:
        with self._lock:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            fd, temp_name = tempfile.mkstemp(
                prefix=f".{self.path.stem}.", suffix=".tmp", dir=str(self.path.parent)
            )
            try:
                with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as handle:
                    json.dump(data, handle, ensure_ascii=False, indent=2)
                    handle.write("\n")
                    handle.flush()
                    os.fsync(handle.fileno())
                os.replace(temp_name, self.path)
            except Exception:
                try:
                    os.unlink(temp_name)
                except OSError:
                    pass
                raise

    def update(self, updater) -> dict[str, Any]:
        """Atomically read, transform and write the stored object."""
        with self._lock:
            data = self.read()
            updated = updater(data)
            if not isinstance(updated, dict):
                updated = data
            self.write(updated)
            return updated
