# -*- coding: utf-8 -*-
"""Compatibility generator for MIT App Inventor ``.aia`` project archives."""
from __future__ import annotations

import json
import re
import zipfile
from pathlib import Path

from core.paths import WORKSPACE_DIR


class AIAProjectGenerator:
    def generate_project_files(self, spec: dict) -> dict:
        spec = spec or {}
        raw_name = str(spec.get("project_name") or "AIApp")
        project_name = re.sub(r"[^A-Za-z0-9_]", "", raw_name) or "AIApp"
        project_dir = WORKSPACE_DIR / project_name
        project_dir.mkdir(parents=True, exist_ok=True)

        project = {
            "projectName": project_name,
            "description": spec.get("description", ""),
            "screens": spec.get("screens", ["Screen1"]),
            "componentsPerScreen": spec.get("components_per_screen", {}),
            "aiArchitectorVersion": "2.1.0",
        }
        project_json = project_dir / "project.json"
        project_json.write_text(
            json.dumps(project, ensure_ascii=False, indent=2), encoding="utf-8"
        )
        (project_dir / "README.txt").write_text(
            "AI Architector project. Import the .aia archive in MIT App Inventor.\n",
            encoding="utf-8",
        )

        aia_path = WORKSPACE_DIR / f"{project_name}.aia"
        with zipfile.ZipFile(aia_path, "w", zipfile.ZIP_DEFLATED) as archive:
            archive.write(project_json, "project.json")
            archive.write(project_dir / "README.txt", "README.txt")
        return {
            "aia_path": str(aia_path),
            "project_dir": str(project_dir),
            "created_files_count": 2,
            "project_name": project_name,
        }


aia_generator = AIAProjectGenerator()
