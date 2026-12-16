import unittest
from pathlib import Path

from generators.name_generator import name_generator
from generators.python_generator import python_generator
from generators.apk_generator import apk_generator
from knowledge.knowledge_base import kb_engine
from analytics.metrics import analytics
from cache.cache_manager import cache_manager
from backup.backup_manager import backup_manager
from database.db_manager import db_manager
from security.code_executor import code_executor


class TestAIArchitectorComprehensive(unittest.TestCase):

  def test_01_name_generator(self):
    """Тест генератора інтелектуальних назв проєктів."""
    name = name_generator.generate_from_prompt("калькулятор", "DefaultApp")
    self.assertTrue(len(name) > 0)
    self.assertIn("App", name)

  def test_02_knowledge_base(self):
    """Тест офлайн бази знань (Knowledge Base)."""
    code = kb_engine.find_python_template("послідовність чисел")
    self.assertIsNotNone(code)
    self.assertIn("def", code)

  def test_03_analytics_tracking(self):
    """Тест модуля збору локальної аналітики."""
    try:
      analytics.log_generation(is_offline=True)
      self.assertTrue(True)
    except Exception as e:
      self.fail(f"Помилка аналітики: {e}")

  def test_04_cache_manager(self):
    """Тест системи кешування."""
    cache_manager.set("olympiad_key", "gold_medal_value")
    val = cache_manager.get("olympiad_key")
    self.assertEqual(val, "gold_medal_value")

  def test_05_database_operations(self):
    """Тест роботи з базою даних SQLite (збереження та вибірка)."""
    try:
      db_manager.save_project(
          project_id="test_olympiad_app",
          name="OlympiadTestApp",
          prompt="Test prompt for olympiad",
          version="1.0.0",
          status="completed",
          proj_type="python",
          code_content="print('Olympiad 2026')",
          path="workspace/OlympiadTestApp",
      )
      projects = db_manager.get_projects_by_type("python")
      self.assertIsInstance(projects, list)
      self.assertTrue(len(projects) > 0)
    except Exception as e:
      self.fail(f"Помилка бази даних: {e}")

  def test_06_mit_apk_generator(self):
    """Тест генератора мобільних додатків (MIT AI Architector)."""
    try:
      res = apk_generator.generate_apk_project(
          {"project_name": "OlympiadMobileApp"}
      )
      self.assertIn("path", res)
      self.assertTrue(Path(res["path"]).exists())
    except Exception as e:
      self.fail(f"Помилка MIT APK генератора: {e}")

  def test_07_code_executor_sandbox(self):
    """Тест безпечного виконання коду в пісочниці."""
    output = code_executor.execute_code("print(100 + 23)")
    self.assertEqual(output, "123")

  def test_08_security_sandbox_blocking(self):
    """Розширений тест безпеки: перевірка блокування небезпечних системних викликів."""
    from security.python_sandbox import python_sandbox

    malicious_code = "__import__('os').system('echo hack')"
    is_safe = python_sandbox.validate_safety(malicious_code)
    self.assertFalse(
      is_safe,
      "Пісочниця повинна блокувати небезпечні системні команди!",
    )

  def test_09_localization_completeness(self):
    """Розширений тест локалізації: перевірка наявності ключових мовних пакетів (UA/EN)."""
    # Імпортуємо локалізацію з app_ui або перевіряємо цілісність
    from ui.app_ui import LOCALIZATION

    self.assertIn("uk", LOCALIZATION)
    self.assertIn("en", LOCALIZATION)
    self.assertIn("btn_gen_py", LOCALIZATION["uk"])
    self.assertIn("btn_gen_py", LOCALIZATION["en"])

if __name__ == "__main__":
  unittest.main()
