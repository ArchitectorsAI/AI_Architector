# -*- coding: utf-8 -*-
from __future__ import annotations

import shutil
import zipfile
from pathlib import Path

from core.logger import logger
from core.paths import WORKSPACE_DIR


class ProjectImporter:
    def __init__(self, workspace_dir: Path | str | None = None):
        self.workspace_dir = Path(workspace_dir) if workspace_dir else WORKSPACE_DIR
        self.workspace_dir.mkdir(parents=True, exist_ok=True)

    def import_archive(self, archive_path: str) -> str:
        archive = Path(archive_path).expanduser().resolve()
        if not archive.is_file():
            raise FileNotFoundError(f"Archive {archive_path} was not found.")
        if archive.suffix.lower() != ".zip":
            raise ValueError("Only ZIP project archives are supported.")

        target_name = archive.stem.replace("_package", "")
        target_dir = (self.workspace_dir / target_name).resolve()
        if self.workspace_dir.resolve() not in target_dir.parents:
            raise ValueError("Invalid archive target path.")
        if target_dir.exists():
            shutil.rmtree(target_dir)
        target_dir.mkdir(parents=True)

        with zipfile.ZipFile(archive, "r") as bundle:
            for member in bundle.infolist():
                destination = (target_dir / member.filename).resolve()
                if target_dir != destination and target_dir not in destination.parents:
                    raise ValueError(f"Unsafe path in archive: {member.filename}")
            bundle.extractall(target_dir)

        logger.info("Project imported into workspace: %s", target_dir)
        return str(target_dir)


project_importer = ProjectImporter()
