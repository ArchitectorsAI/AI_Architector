import sys
from pathlib import Path

BASE_DIR = Path(r"C:\Users\User\Desktop\AI_Architector")
sys.path.append(str(BASE_DIR))

from core.logger import logger
from core.planner import app_planner


def run_stage7_tests():
  logger.info("--- Запуск верифікації Stage 7 ---")

  user_prompt = "Створи мобільний застосунок для особистих витрат з категоріями та історією."

  plan = app_planner.plan_application(user_prompt)
  logger.info(f"Згенерована специфікація проєкту: {plan.get('project_name')}")
  logger.info(f"Екрани застосунку: {plan.get('screens')}")

  # Асерти для перевірки структури
  assert plan is not None, "Помилка: План застосунку відсутній!"
  assert (
      "screens" in plan
      and len(plan["screens"]) > 0
  ), "Помилка: Відсутні екрани у специфікації!"
  assert (
      "components_per_screen" in plan
  ), "Помилка: Відсутній опис компонентів екранів!"

  logger.info(
      "[УСПІХ] Stage 7 успішно пройдено: планувальник та структурована"
      " специфікація працюють бездоганно!"
  )


if __name__ == "__main__":
  run_stage7_tests()