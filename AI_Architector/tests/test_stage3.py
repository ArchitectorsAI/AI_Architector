import sys
from pathlib import Path

BASE_DIR = Path(r"C:\Users\User\Desktop\AI_Architector")
sys.path.append(str(BASE_DIR))

from core.logger import logger
from database.db_manager import db


def run_stage3_tests():
  logger.info("--- Запуск верифікації Stage 3 ---")

  test_project_id = "test_expense_app_01"
  name = "Особисті витрати"
  description = "Мобільний застосунок для обліку фінансів та категорій витрат."
  version = "1.0.0"
  generation_state = "planned"

  screen_structure = {
      "screens": ["Screen1", "CategoriesScreen", "HistoryScreen"]
  }
  component_list = [
      {"type": "Button", "name": "AddExpenseBtn", "screen": "Screen1"},
      {
          "type": "ListView",
          "name": "ExpensesList",
          "screen": "HistoryScreen",
      },
  ]
  file_paths = {
      "aia": "workspace/test_expense_app_01.aia",
      "src": "workspace/test_expense_app_01/",
  }

  # 1. Зберігаємо проєкт
  db.save_project(
      project_id=test_project_id,
      name=name,
      description=description,
      version=version,
      generation_state=generation_state,
      screen_structure=screen_structure,
      component_list=component_list,
      file_paths=file_paths,
  )

  # 2. Додаємо рішення
  db.add_decision(
      test_project_id,
      "Обрано локальну базу даних TinyDB для зберігання транзакцій усередині"
      " MIT App Inventor.",
  )

  # 3. Перевіряємо повторне відкриття (читання з БД)
  loaded_project = db.get_project(test_project_id)
  logger.info(f"Завантажений проєкт із БД: {loaded_project['name']}")

  # Асерти перевірки
  assert loaded_project is not None, "Помилка: Проєкт не знайдено в базі даних!"
  assert (
      loaded_project["name"] == name
  ), "Помилка: Назва проєкту не збігається!"
  assert (
      len(loaded_project["screen_structure"]["screens"]) == 3
  ), "Помилка: Структура екранів порушена!"
  assert (
      len(loaded_project["component_list"]) == 2
  ), "Помилка: Список компонентів пошкоджено!"

  logger.info(
      "[УСПІХ] Stage 3 успішно пройдено: локальна база даних та сховище"
      " проєктів працюють бездоганно!"
  )


if __name__ == "__main__":
  run_stage3_tests()