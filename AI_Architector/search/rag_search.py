# -*- coding: utf-8 -*-
from __future__ import annotations

import json
import re

from core.paths import RESOURCE_ROOT

PYTHON_STORE = RESOURCE_ROOT / "knowledge" / "python_knowledge_store.json"
COMPONENT_NAMES = ("Button", "TinyDB", "Label", "TextInput", "ListView", "Canvas", "Spinner")


class RAGSearchEngine:
    """Lightweight local retrieval used to enrich generation prompts."""

    def __init__(self, store_path=None):
        self.store_path = store_path or PYTHON_STORE
        self._data = None

    def _load(self) -> dict:
        if self._data is None:
            try:
                data = json.loads(self.store_path.read_text(encoding="utf-8"))
                self._data = data if isinstance(data, dict) else {}
            except (OSError, UnicodeError, json.JSONDecodeError):
                self._data = {}
        return self._data

    def search_knowledge(self, query: str) -> list[dict]:
        query_lower = (query or "").lower()
        results = []
        data = self._load()
        templates = data.get("templates", [])
        if isinstance(templates, dict):
            templates = [dict(value, name=key) for key, value in templates.items() if isinstance(value, dict)]
        for template in templates:
            if not isinstance(template, dict):
                continue
            tags = [str(tag).lower() for tag in template.get("tags", [])]
            if any(tag in query_lower or query_lower in tag for tag in tags):
                results.append(template)
        return results

    def search_relevant_context(self, query: str) -> dict:
        query_lower = (query or "").lower()
        components = {
            name: {"name": name, "score": 2}
            for name in COMPONENT_NAMES
            if name.lower() in query_lower
        }
        if not components:
            components = {"Button": {"name": "Button", "score": 1}}
        return {
            "query": query,
            "components": components,
            "templates": self.search_knowledge(query),
        }

    def build_augmented_prompt(self, query: str) -> str:
        context = self.search_relevant_context(query)
        component_names = ", ".join(context["components"].keys())
        template_text = "\n".join(
            str(item.get("code", item.get("description", "")))
            for item in context["templates"][:3]
        )
        return (
            f"User request: {query}\n"
            f"Relevant MIT components: {component_names}\n"
            f"Offline reference context:\n{template_text}\n"
            "Use the reference only when relevant and keep the final app self-contained."
        )


rag_search = RAGSearchEngine()
