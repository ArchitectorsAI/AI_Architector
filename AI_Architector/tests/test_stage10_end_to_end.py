import sys
from pathlib import Path

BASE_DIR = Path(r"C:\Users\User\Desktop\AI_Architector")
sys.path.append(str(BASE_DIR))

from core.logger import logger
from core.planner import app_planner
from database.db_manager import db
from generators.aia_generator import aia_generator
from search.rag_search import rag_search


def run_end_to_end_test():
  logger.info("=== Запуск наскрізного тесту системи MIT AI Architector ===")

  user_prompt = (
      "Створи мобільний застосунок для ведення нотаток з можливістю додавання"
      " та перегляду списку."
  )

  # 1. Тест RAG пошуку
  search_results = rag_search.search_relevant_context(user_prompt)
  logger.info(
      f"[1/4] RAG пошук успішний. Знайдено компонентів:"
      f" {list(search_results['components'].keys())}"
  )
  assert len(search_results["components"]) > 0, "Помилка RAG: нічого не знайдено!"

  # 2. Тест планувальника
  plan = app_planner.plan_application(user_prompt)
  project_name = plan.get("project_name", "NoteTakerApp")
  logger.info(
      f"[2/4] Планувальник сформував специфікацію для проєкту: {project_name}"
  )
  assert plan is not None, "Помилка планувальника: специфікація відсутня!"

  # 3. Тест генератора .aia архітектури
  gen_result = aia_generator.generate_project_files(plan)
  aia_path = Path(gen_result["aia_path"])
  logger.info(f"[3/4] Успішно створено .aia архів: {aia_path}")
  assert aia_path.exists(), "Помилка генератора: .aia файл не створено!"

  # 4. Тест збереження та відновлення з бази даних
  db.save_project(
      project_id=project_name.lower(),
      name=project_name,
      description=plan.get("description", ""),
      version="1.0.0",
      generation_state="completed",
      screen_structure={"screens": plan.get("screens", [])},
      component_list=plan.get("components_per_screen", {}),
      file_paths=gen_result,
  )
  loaded_proj = db.get_project(project_name.lower())
  logger.info(
      "[4/4] Дані проєкту успішно збережено та перевірено у базі SQLite:"
      f" {loaded_proj['name']}"
  )
  assert (
      loaded_proj is not None and loaded_proj["name"] == project_name
  ), "Помилка бази даних!"

  logger.info(
      "[УСПІХ] Наскрізний тест (Stage 10) успішно пройдено! Вся система працює"
      " як єдиний механізм."
  )


if __name__ == "__main__":
  run_end_to_end_test()