# -*- coding: utf-8 -*-
from __future__ import annotations

from generators.apk_generator import apk_generator
from generators.python_generator import python_generator


class CoreEngine:
    """Central facade for project generation."""

    @staticmethod
    def generate_project(project_type: str, data: dict) -> dict:
        if not isinstance(data, dict):
            return {"status": "error", "logs": "[ERROR] Project data must be a dictionary"}
        normalized = str(project_type or "").strip().lower()
        try:
            if normalized in {"apk", "android", "mobile"}:
                result = apk_generator.generate_apk_project(data)
            elif normalized == "python":
                result = python_generator.generate_python_project(data)
            else:
                return {
                    "status": "error",
                    "logs": f"[ERROR] Unknown project type: {project_type}",
                }
        except Exception as exc:
            return {"status": "error", "logs": f"[ERROR] {exc}"}
        result.setdefault("status", "success" if result.get("success", True) else "error")
        return result


core_engine = CoreEngine()
