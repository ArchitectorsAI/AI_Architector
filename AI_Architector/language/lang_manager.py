# -*- coding: utf-8 -*-
from __future__ import annotations

import importlib
from pathlib import Path

from core.json_store import JsonStore
from core.paths import APP_DATA_DIR

CONFIG_FILE = Path(APP_DATA_DIR) / "config.json"
AVAILABLE_LANGUAGES = [
    {"code": "uk", "name": "Українська"},
    {"code": "en", "name": "English"},
    {"code": "es", "name": "Español"},
    {"code": "de", "name": "Deutsch"},
    {"code": "ja", "name": "日本語"},
    {"code": "fr", "name": "Français"},
    {"code": "pt", "name": "Português"},
    {"code": "cs", "name": "Čeština"},
    {"code": "zh", "name": "中文"},
    {"code": "it", "name": "Italiano"},
    {"code": "nl", "name": "Nederlands"},
    {"code": "pl", "name": "Polski"},
]
_VALID_CODES = {item["code"] for item in AVAILABLE_LANGUAGES}


class LanguageManager:
    def __init__(self):
        self._store = JsonStore(CONFIG_FILE)
        self.current_lang = self._load_saved_lang()

    def _load_saved_lang(self) -> str:
        code = self._store.read().get("language", "uk")
        return code if code in _VALID_CODES else "uk"

    def _save_lang(self) -> None:
        def update(data):
            data["language"] = self.current_lang
            return data

        try:
            self._store.update(update)
        except OSError:
            pass

    def set_language(self, lang_code: str) -> bool:
        if lang_code not in _VALID_CODES:
            raise ValueError(f"Unsupported language code: {lang_code}")
        self.current_lang = lang_code
        self._save_lang()
        return True

    def toggle_language(self) -> str:
        self.current_lang = "en" if self.current_lang == "uk" else "uk"
        self._save_lang()
        return self.current_lang

    def get_dict(self) -> dict:
        try:
            module = importlib.import_module(f"language.{self.current_lang}")
            translations = getattr(module, "TRANSLATIONS", {})
            if isinstance(translations, dict):
                return translations
        except (ImportError, AttributeError):
            pass
        module = importlib.import_module("language.uk")
        return getattr(module, "TRANSLATIONS", {})

    def get_available_languages(self) -> list[dict[str, str]]:
        return [dict(item) for item in AVAILABLE_LANGUAGES]


lang_manager = LanguageManager()
