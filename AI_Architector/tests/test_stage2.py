import sys
from pathlib import Path

# Додаємо корінь проєкту до системного шляху
BASE_DIR = Path(r"C:\Users\User\Desktop\AI_Architector")
sys.path.append(str(BASE_DIR))

from core.config import config
from core.logger import logger


def run_stage2_tests():
  logger.info("--- Запуск верифікації Stage 2 ---")

  # Перевірка зчитування конфігурації
  project_name = config.get("project_name")
  parent_system = config.get("parent_system")
  local_model = config.get("local_model")

  logger.info(f"Назва проєкту: {project_name}")
  logger.info(f"Батьківська система: {parent_system}")
  logger.info(f"Налаштування моделі: {local_model}")

  # Асерти для перевірки коректності
  assert (
      project_name == "MIT AI Architector"
  ), "Помилка: Назва проєкту не збігається!"
  assert parent_system == "AI Architector", "Помилка: Батьківська система не збігається!"
  assert (
      local_model is not None
  ), "Помилка: Відсутні налаштування локальної моделі!"

  logger.info(
      "[УСПІХ] Stage 2 успішно пройдено: логування та конфігурація працюють"
      " бездоганно!"
  )


if __name__ == "__main__":
  run_stage2_tests()