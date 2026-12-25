# -*- coding: utf-8 -*-
from __future__ import annotations

from datetime import datetime
from pathlib import Path
import shutil
import zipfile

from core.paths import ANDROID_WORKSPACE, APP_DATA_DIR, BACKUP_DIR, WORKSPACE_DIR


class BackupManager:
    def __init__(self, backup_dir: Path | str | None = None):
        self.backup_dir = Path(backup_dir) if backup_dir else BACKUP_DIR
        self.backup_dir.mkdir(parents=True, exist_ok=True)

    def create_workspace_backup(self) -> str:
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        backup_path = self.backup_dir / f"workspace_backup_{timestamp}.zip"
        with zipfile.ZipFile(backup_path, "w", zipfile.ZIP_DEFLATED) as bundle:
            if WORKSPACE_DIR.exists():
                for item in sorted(WORKSPACE_DIR.rglob("*")):
                    if item.is_file():
                        bundle.write(item, Path("workspace") / item.relative_to(WORKSPACE_DIR))

            if ANDROID_WORKSPACE.exists():
                for item in sorted(ANDROID_WORKSPACE.rglob("*")):
                    if item.is_file():
                        bundle.write(
                            item,
                            Path("android_workspace") / item.relative_to(ANDROID_WORKSPACE),
                        )

            database = APP_DATA_DIR / "database" / "ai_architector.db"
            if database.exists():
                bundle.write(database, "database/ai_architector.db")

            session_history = APP_DATA_DIR / "session_history.json"
            if session_history.exists():
                bundle.write(session_history, "session_history.json")

            config = APP_DATA_DIR / "config.json"
            if config.exists():
                bundle.write(config, "config.json")

        return f"Backup created: {backup_path}"


backup_manager = BackupManager()
