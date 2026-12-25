import sys
from pathlib import Path

BASE_DIR = Path(r"C:\Users\User\Desktop\AI_Architector")
sys.path.append(str(BASE_DIR))

from core.logger import logger
from generators.aia_generator import aia_generator


def run_stage8_tests():
  logger.info("--- Запуск верифікації Stage 8 ---")

  # Тестова специфікація застосунку
  test_spec = {
      "project_name": "ExpenseTrackerApp",
      "screens": ["Screen1", "HistoryScreen"],
      "components_per_screen": {
          "Screen1": [
              {
                  "type": "TextBox",
                  "name": "AmountInput",
                  "properties": {"Hint": "Введіть суму", "NumbersOnly": True},
              },
              {
                  "type": "Button",
                  "name": "AddBtn",
                  "properties": {"Text": "Додати"},
              },
          ],
          "HistoryScreen": [
              {"type": "ListView", "name": "HistoryList", "properties": {}}
          ],
      },
  }

  result = aia_generator.generate_project_files(test_spec)
  logger.info(f"Результат генерації проєкту: {result}")

  aia_file = Path(result["aia_path"])
  logger.info(f"Шлях до створеного .aia архіву: {aia_file}")

  # Асерти перевірки
  assert aia_file.exists(), "Помилка: .aia архів не було створено!"
  assert result["created_files_count"] > 0, "Помилка: Файли проєкту відсутні!"

  # Перевіряємо, що архів є валідним ZIP-файлом
  import zipfile

  assert zipfile.is_zipfile(
      aia_file
  ), "Помилка: Згенерований файл не є валідним ZIP/.aia архівом!"

  logger.info(
      "[УСПІХ] Stage 8 успішно пройдено: генерація та перевірка файлів MIT App"
      " Inventor працюють бездоганно!"
  )


if __name__ == "__main__":
  run_stage8_tests()