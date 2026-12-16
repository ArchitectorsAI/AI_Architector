# -*- coding: utf-8 -*-
from __future__ import annotations

import shutil
from pathlib import Path

from core.logger import logger
from core.paths import WORKSPACE_DIR


class BuildSystem:
    def __init__(self, workspace_dir: Path | str | None = None):
        self.workspace_dir = Path(workspace_dir) if workspace_dir else WORKSPACE_DIR
        self.workspace_dir.mkdir(parents=True, exist_ok=True)

    def package_project(self, project_name: str, format_type: str = "zip") -> str:
        safe_name = Path(project_name).name
        if not safe_name or safe_name in {".", ".."}:
            raise ValueError("Invalid project name")
        if format_type not in {"zip", "tar", "gztar", "bztar", "xztar"}:
            raise ValueError(f"Unsupported archive format: {format_type}")

        project_dir = self.workspace_dir / safe_name
        if not project_dir.is_dir():
            raise FileNotFoundError(f"Project {safe_name} was not found in the workspace")

        archive_base = str(self.workspace_dir / f"{safe_name}_package")
        archive_path = shutil.make_archive(archive_base, format_type, project_dir)
        logger.info("Project packaged successfully: %s", archive_path)
        return archive_path


build_system = BuildSystem()
