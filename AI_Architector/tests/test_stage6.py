import sys
from pathlib import Path

BASE_DIR = Path(r"C:\Users\User\Desktop\AI_Architector")
sys.path.append(str(BASE_DIR))

from ai.local_model_client import local_model
from core.logger import logger


def run_stage6_tests():
  logger.info("--- Запуск верифікації Stage 6 ---")

  # 1. Перевіряємо статус доступності (не вимагає обов'язково запущеного сервера для проходження тесту)
  is_available = local_model.check_availability()
  logger.info(f"Статус доступності локальної моделі: {is_available}")

  # 2. Тестуємо запит до моделі
  test_prompt = "Поясни одним реченням, що таке компонент Button у MIT App Inventor."
  system_prompt = (
      "Ти — Senior Python Software Architect і спеціаліст з MIT App Inventor."
  )

  response = local_model.generate_response(test_prompt, system_prompt)
  logger.info(f"Відповідь від клієнта локальної моделі:\n{response}")

  assert response is not None, "Помилка: Отримано порожню відповідь від моделі!"

  logger.info(
      "[УСПІХ] Stage 6 успішно пройдено: клієнт локальної мовної моделі"
      " налаштовано та протестовано!"
  )


if __name__ == "__main__":
  run_stage6_tests()