# -*- coding: utf-8 -*-
from __future__ import annotations

import re

from generators.name_generator import name_generator


class TaskPlanner:
    """Tracks generation stages and creates a deterministic application plan."""

    def __init__(self):
        self.current_stage = "Initialization"
        self.history: list[str] = []

    def set_stage(self, stage_name: str) -> None:
        self.current_stage = str(stage_name)
        self.history.append(self.current_stage)

    def get_current_stage(self) -> str:
        return self.current_stage

    @staticmethod
    def _keywords(prompt: str) -> set[str]:
        words = re.findall(r"[\w-]{3,}", (prompt or "").lower(), flags=re.UNICODE)
        stop = {"для", "та", "що", "як", "the", "and", "for", "with", "app", "застосунок"}
        return {word for word in words if word not in stop}

    def plan_application(self, prompt: str) -> dict:
        keywords = self._keywords(prompt)
        screens = ["MainScreen"]
        components = {
            "MainScreen": [
                {"type": "TextView", "name": "TitleLabel", "properties": {"Text": "AI Architector"}},
                {"type": "EditText", "name": "UserInput", "properties": {"Hint": "Введіть значення"}},
                {"type": "Button", "name": "PrimaryButton", "properties": {"Text": "Виконати"}},
            ]
        }
        if keywords & {"нотат", "замет", "todo", "список", "list", "note"}:
            screens.append("HistoryScreen")
            components["HistoryScreen"] = [
                {"type": "ListView", "name": "HistoryList", "properties": {}}
            ]
        if keywords & {"витрат", "фінанс", "expense", "budget", "категор", "category"}:
            screens.append("CategoriesScreen")
            components["CategoriesScreen"] = [
                {"type": "Spinner", "name": "CategoryPicker", "properties": {}}
            ]
        project_name = name_generator.generate_from_prompt(prompt, "SmartApp")
        self.set_stage("Application planned")
        return {
            "project_name": project_name,
            "description": prompt.strip(),
            "screens": screens,
            "components_per_screen": components,
            "keywords": sorted(keywords),
        }


planner = TaskPlanner()
app_planner = planner
