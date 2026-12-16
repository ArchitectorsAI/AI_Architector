import sys
from pathlib import Path

BASE_DIR = Path(r"C:\Users\User\Desktop\AI_Architector")
sys.path.append(str(BASE_DIR))

from core.logger import logger
from search.rag_search import rag_search


def run_stage5_tests():
  logger.info("--- Запуск верифікації Stage 5 ---")

  # Тестовий запит користувача, що стосується збереження даних та кнопок
  query = "Як зберегти дані за допомогою бази даних та обробити натискання кнопки?"

  search_results = rag_search.search_relevant_context(query)
  logger.info(f"Знайдені компоненти: {list(search_results['components'].keys())}")

  # Перевіряємо, чи знайшовся TinyDB або Button
  assert (
      "TinyDB" in search_results["components"]
      or "Button" in search_results["components"]
  ), "Помилка RAG: не знайдено ключових компонентів за запитом!"

  # Перевіряємо побудову розширеного промпту
  augmented_prompt = rag_search.build_augmented_prompt(query)
  logger.info(
      f"Згенерований RAG промпт (перші 200 символів):\n"
      f"{augmented_prompt[:200]}..."
  )

  assert len(augmented_prompt) > 50, "Помилка: Промпт занадто короткий або порожній!"

  logger.info(
      "[УСПІХ] Stage 5 успішно пройдено: локальний пошук та RAG працюють"
      " бездоганно!"
  )


if __name__ == "__main__":
  run_stage5_tests()