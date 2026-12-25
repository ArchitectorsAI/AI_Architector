import json
from pathlib import Path
from core.config import config
from core.logger import logger

BASE_DIR = Path(__file__).resolve().parent.parent
PY_STORE_FILE = BASE_DIR / "knowledge" / "python_knowledge_store.json"
MIT_STORE_FILE = BASE_DIR / "knowledge" / "mit_knowledge_store.json"


class KnowledgeBaseEngine:

  def __init__(self):
    self.py_store = self._load_store(PY_STORE_FILE)
    self.mit_store = self._load_store(MIT_STORE_FILE)

  def _load_store(self, file_path: Path) -> dict:
    try:
      if file_path.exists():
        with open(file_path, "r", encoding="utf-8") as f:
          return json.load(f)
      logger.warning(
          f"Файл бази знань {file_path.name} не знайдено."
          " Створено пустий реєстр."
      )
      return {}
    except Exception as e:
      logger.error(
          f"Помилка завантаження бази знань {file_path.name}: {str(e)}"
      )
      return {}

  def find_python_template(self, search_string: str) -> str:
    """Шукає Python-код за тегами в автономному режимі. Повертає fallback-код, якщо нічого не знайдено."""
    if not self.py_store:
      logger.error("База знань Python пуста.")
      return (
          "# Error: Local Knowledge Base is empty.\n"
          "# fallback for testing:\nprint('System logic fallback')"
      )

    tags = search_string.lower().split()
    for entry_key, entry_data in self.py_store.items():
      entry_tags = entry_data.get("tags", [])
      if all(tag in entry_tags for tag in tags):
        logger.info(
            f"Знайдено офлайн-шаблон Python для '{search_string}'"
            f" (Ключ: {entry_key})"
        )
        return entry_data.get("code", "")

    # Повертаємо мінімальний fallback код
    logger.info(
        f"Шаблон для '{search_string}' не знайдено."
        " Повернено мінімальний fallback-код."
    )
    return (
        "# Ми не знайшли точного автономного шаблону, "
        "але ось мінімальна заготовка:\n"
        "def main_logic(*args, **kwargs):\n"
        "    print('Автономна логіка активована. Тестування... ')\n"
        "    return 42\n\n"
        "if __name__ == '__main__':\n"
        "    main_logic()"
    )

  def find_mit_project_spec(self, search_string: str) -> dict:
    """Шукає MIT-специфікацію за тегами в автономному режимі."""
    # Подібна логіка для MIT, якщо потрібно
    if not self.mit_store:
      return {}

    tags = search_string.lower().split()
    for entry_key, entry_data in self.mit_store.items():
      entry_tags = entry_data.get("tags", [])
      if all(tag in entry_tags for tag in tags):
        return entry_data.get("spec", {})
    return {}


kb_engine = KnowledgeBaseEngine()
kb = kb_engine