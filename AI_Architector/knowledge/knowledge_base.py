# -*- coding: utf-8 -*-
from __future__ import annotations

import json
import re
from collections import defaultdict
from pathlib import Path

from core.logger import logger
from core.paths import RESOURCE_ROOT

STORE_ROOT = RESOURCE_ROOT / "knowledge" / "store"
MIT_STORE_FILE = RESOURCE_ROOT / "knowledge" / "mit_knowledge_store.json"


class KnowledgeBaseEngine:
    """Fast, read-only index over the offline knowledge catalogue."""

    def __init__(self, store_root: Path | str | None = None):
        self.store_root = Path(store_root) if store_root else STORE_ROOT
        self._entries: list[dict] = []
        self._tag_index: dict[str, list[dict]] = defaultdict(list)
        self._index_ready = False
        self._dynamic_components: dict[str, dict] = {}
        logger.info("KnowledgeBaseEngine: offline catalogue configured.")

    @staticmethod
    def _tokens(text: str) -> set[str]:
        return {token for token in re.findall(r"[\w-]{2,}", (text or "").lower())}

    def _build_index(self) -> None:
        if self._index_ready:
            return
        self._entries.clear()
        self._tag_index.clear()
        if self.store_root.exists():
            for json_file in self.store_root.rglob("model_spec.json"):
                try:
                    data = json.loads(json_file.read_text(encoding="utf-8"))
                except (OSError, UnicodeError, json.JSONDecodeError):
                    continue
                tags = [str(tag).lower() for tag in data.get("tags", [])]
                entry = {
                    "tags": tags,
                    "code": data.get("code", ""),
                    "spec": data.get("spec", {}),
                    "source": str(json_file),
                }
                self._entries.append(entry)
                for tag in tags:
                    self._tag_index[tag].append(entry)
        self._index_ready = True

    def _best(self, prompt: str, field: str):
        self._build_index()
        query_tokens = self._tokens(prompt)
        if not query_tokens:
            return None
        candidates: dict[int, dict] = defaultdict(int)
        for token in query_tokens:
            for entry in self._tag_index.get(token, ()):
                candidates[id(entry)] += 4
            for entry in self._entries:
                tags = set(entry["tags"])
                if token in tags:
                    continue
                if any(token in tag or tag in token for tag in tags):
                    candidates[id(entry)] += 1
        if not candidates:
            return None
        best = max(candidates.items(), key=lambda item: item[1])[0]
        entry = next((item for item in self._entries if id(item) == best), None)
        if entry is None or not entry.get(field):
            return None
        return entry[field]

    def find_python_template(self, prompt: str) -> str:
        code = self._best(prompt, "code")
        return code or self._fallback_python_code(prompt)

    def find_mit_project_spec(self, prompt: str) -> dict:
        spec = self._best(prompt, "spec")
        return spec or {"component": "VerticalArrangement", "action": "Initialize"}

    def get_component_info(self, component: str) -> dict | None:
        name = (component or "").strip()
        if not name:
            return None
        if name in self._dynamic_components:
            return dict(self._dynamic_components[name])

        defaults = {
            "Button": {
                "category": "User Interface",
                "description": "Interactive button that raises a Click event.",
                "properties": {"Text": "Button"},
                "events": ["Click()"],
                "methods": [],
            },
            "TinyDB": {
                "category": "Storage",
                "description": "Persistent key-value database component.",
                "properties": {},
                "events": [],
                "methods": ["StoreValue(tag, value)", "GetValue(tag, default)", "Clear()"],
            },
        }
        if name in defaults:
            return defaults[name]

        try:
            data = json.loads(MIT_STORE_FILE.read_text(encoding="utf-8"))
            component_data = data.get("components", {}).get(name)
        except (OSError, UnicodeError, json.JSONDecodeError):
            component_data = None
        if not component_data:
            return None
        return {
            "category": "User Interface",
            "description": component_data.get("description", ""),
            "properties": component_data.get("properties", {}),
            "events": [],
            "methods": [],
        }

    def add_component_knowledge(self, component: str, info: dict) -> None:
        if component and isinstance(info, dict):
            self._dynamic_components[component] = dict(info)

    def _fallback_python_code(self, prompt: str) -> str:
        safe_prompt = (prompt or "").replace('"""', "'''")[:180]
        return f"""import sys

def main():
    data = sys.stdin.read().strip()
    print(data if data else 'Offline knowledge template ready')

# Request: {safe_prompt}
if __name__ == '__main__':
    main()
"""


kb_engine = KnowledgeBaseEngine()
kb = kb_engine
knowledge_base = kb_engine
